from snap7.type import Areas
from snap7.util import set_bool, get_bool
import snap7
import time
import cv2
import sys
import numpy as np
import os
from ultralytics import YOLO
import csv
import traceback
import shutil
from datetime import datetime, date
import glob
from multiprocessing import Array, Lock, Queue, Value, Process
from snap7.client import Client
import json
from csv_roller_tracker import CSVRollerTracker, csv_tracker
from head_classification import HeadClassifier
head_classifier = HeadClassifier()
import torch
import shutil
import os

PLC_CONFIG = {
    "IP": "172.17.8.17",
    "RACK": 0,
    "SLOT": 1,
    "DB_NUMBER": 86
}


import mysql.connector
from mysql.connector import pooling
import json

# Database connection pool for performance optimization
DB_CONFIG = {
    'host': 'localhost',
    'user': 'root', 
    'password': 'welvision@123',
    'database': 'welvision_db',
    'pool_size': 5,
    'pool_reset_session': False,
    'pool_name': 'welvision_pool'
}

try:
    connection_pool = pooling.MySQLConnectionPool(**DB_CONFIG)
    print("✅ Database connection pool initialized")
except Exception as e:
    print(f"⚠️ Database pool initialization failed: {e}")
    connection_pool = None

def get_thresholds_for_model(model_type: str, model_names: dict, model_path: str = None):
    """
    SIMPLIFIED: Single method to get thresholds for a specific model
    
    1. Extract model name from model path
    2. Get last used thresholds for that model from database
    3. Match threshold names with model class names (handle spelling differences)
    4. Return aligned thresholds
    
    Args:
        model_type: "BIGFACE" or "OD"
        model_names: Dictionary of model class names from model.names
        model_path: Path to the model file (e.g., "path/to/BF_Small_Roller.pt")
    
    Returns:
        dict: Threshold dictionary aligned with model class names
    """
    import mysql.connector
    import json
    import os
    import re
    from difflib import get_close_matches
    
    print(f"🎯 THRESHOLD LOADING: Starting for {model_type}")
    print(f"🔍 Model Path: {model_path}")
    print(f"🔤 Model Class Names: {list(model_names.values())}")
    
    # Use connection pool for better performance
    if connection_pool:
        conn = connection_pool.get_connection()
    else:
        # Fallback to direct connection
        conn = mysql.connector.connect(
            host='localhost',
            user='root',
            password='welvision@123',
            database='welvision_db'
        )
    cursor = conn.cursor(dictionary=True)
    
    try:
        # STEP 1: Get model name from database using the model path
        model_name = None
        if model_path:
            # Look up the model name in the database using the model path
            if model_type == "BIGFACE":
                cursor.execute("SELECT model_name FROM bigface_models WHERE model_path = %s", (model_path,))
            else:  # OD
                cursor.execute("SELECT model_name FROM od_models WHERE model_path = %s", (model_path,))
            
            result = cursor.fetchone()
            if result:
                model_name = result['model_name']
                print(f"✅ Found model in database: '{model_name}' for path: {model_path}")
            else:
                # Fallback: extract from path if not found in database
                model_filename = os.path.basename(model_path)
                model_name = os.path.splitext(model_filename)[0]  # Remove .pt extension
                print(f"⚠️ Model not found in database, extracted from path: '{model_name}'")
        
        # STEP 2: Get last used thresholds for this specific model
        threshold_dict = {'model_confidence': 0.25}  # Default confidence
        
        if model_name:
            table_name = "bf_threshold_history" if model_type == "BIGFACE" else "od_threshold_history"
            cursor.execute(f"""
                SELECT defect_threshold, model_threshold FROM {table_name} 
                WHERE model_name = %s ORDER BY change_timestamp DESC LIMIT 1
            """, (model_name,))
            
            history_result = cursor.fetchone()
            if history_result:
                print(f"✅ Found thresholds for model '{model_name}'")
                
                # Parse model confidence
                if history_result['model_threshold']:
                    threshold_dict['model_confidence'] = float(history_result['model_threshold'])
                
                # Parse defect thresholds
                if history_result['defect_threshold']:
                    defect_threshold_str = history_result['defect_threshold']
                    pattern = r'([^:]+):(\d+)%'
                    matches = re.findall(pattern, defect_threshold_str)
                    
                    for defect_name, value in matches:
                        defect_name = defect_name.strip()
                        threshold_dict[defect_name] = int(value)
            else:
                print(f"⚠️ No specific thresholds found for model '{model_name}', using generic")
                # Get generic thresholds
                cursor.execute("SELECT threshold_data FROM current_thresholds WHERE model_type = %s", (model_type,))
                result = cursor.fetchone()
                if result:
                    generic_thresholds = json.loads(result['threshold_data'])
                    threshold_dict.update(generic_thresholds)
        
        # STEP 3: Align threshold names with model class names
        model_class_names = list(model_names.values())
        aligned_thresholds = {'model_confidence': threshold_dict.get('model_confidence', 0.25)}
        
        for threshold_name, threshold_value in threshold_dict.items():
            if threshold_name == 'model_confidence':
                continue
                
            # Try exact match first
            if threshold_name in model_class_names:
                aligned_thresholds[threshold_name] = threshold_value
                print(f"✅ Exact match: {threshold_name} = {threshold_value}%")
            else:
                # Try fuzzy matching for spelling differences
                close_matches = get_close_matches(threshold_name.lower(), 
                                                [name.lower() for name in model_class_names], 
                                                n=1, cutoff=0.6)
                if close_matches:
                    # Find the original case version
                    matched_name = next(name for name in model_class_names 
                                      if name.lower() == close_matches[0])
                    aligned_thresholds[matched_name] = threshold_value
                    print(f"� Fuzzy match: '{threshold_name}' → '{matched_name}' = {threshold_value}%")
                else:
                    # Keep original if no match found
                    aligned_thresholds[threshold_name] = threshold_value
                    print(f"⚠️ No match found for '{threshold_name}', keeping original")
        
        # STEP 4: Add default values for missing model classes
        for class_name in model_class_names:
            if class_name not in aligned_thresholds:
                aligned_thresholds[class_name] = 50  # Default 50%
                print(f"➕ Added default threshold: {class_name} = 50%")
        
        cursor.close()
        conn.close()
        
        print("🎯 FINAL ALIGNED THRESHOLDS:")
        for name, value in aligned_thresholds.items():
            if name == 'model_confidence':
                print(f"   📊 Model Confidence: {value} ({value*100:.1f}%)")
            else:
                print(f"   🎯 {name}: {value}%")
        
        return aligned_thresholds
        
    except Exception as e:
        print(f"❌ THRESHOLD LOADING ERROR: {e}")
        cursor.close()
        conn.close()
        
        # Return default thresholds based on model class names
        default_thresholds = {'model_confidence': 0.25}
        for class_name in model_names.values():
            default_thresholds[class_name] = 50
        
        print(f"🔄 Using default thresholds: {default_thresholds}")
        return default_thresholds




def annotate_detections(image, detections):
    """
    Draws bounding boxes and labels on the image using different colors per class.

    Args:
        image: Input image (numpy array).
        detections: list of tuples - (label, x1, y1, x2, y2, class_id, confidence)

    Returns:
        Annotated image (same shape as input).
    """
    COLORS = [
        (255, 255, 255),  # White
        (0, 255, 255),    # Cyan
        (0, 255, 0),      # Bright Green
        (255, 255, 0),    # Yellow
        (255, 0, 255),    # Magenta
        (255, 128, 0),    # Orange
        (128, 255, 255),  # Light Cyan
        (255, 204, 229),  # Light Pink
    ]


    font_scale = 0.7
    font_thickness = 2

    for det in detections:
        label, x1, y1, x2, y2, class_id, conf = det

        # Pick color by class_id
        color = COLORS[class_id % len(COLORS)]

        # Draw bounding box
        cv2.rectangle(image, (int(x1), int(y1)), (int(x2), int(y2)), color, 2)

        # Prepare label text
        text = f"{label} {conf:.2f}"
        (text_width, text_height), _ = cv2.getTextSize(text, cv2.FONT_HERSHEY_SIMPLEX, font_scale, font_thickness)

        # Draw background rectangle for text
        cv2.rectangle(image, (int(x1), int(y1) - text_height - 6),
                             (int(x1) + text_width + 2, int(y1)),
                             color, -1)

        # Put label text
        cv2.putText(image, text, (int(x1), int(y1) - 2),
                    cv2.FONT_HERSHEY_SIMPLEX, font_scale, (0, 0, 0), font_thickness)

    return image


def filter_detections(detections, class_names, thresholds):
    """
    SIMPLIFIED: Filter detections using aligned thresholds
    
    detections: list of tuples - (label, x1, y1, x2, y2, class_id, confidence)
    class_names: list of class names indexed by class ID (not used since labels are already correct)
    thresholds: dict with class name as key and threshold as value (already aligned with model class names)
    """
    filtered = []
    
    for det in detections:
        label = det[0]  # Detection label
        conf = det[6]   # Detection confidence
        
        # Direct threshold lookup since names are already aligned
        threshold_value = thresholds.get(label, 50)  # Default to 50% if not found
        threshold = threshold_value / 100.0  # Convert percentage to decimal
        
        # print(f"🔬 '{label}': {conf:.3f} ({conf*100:.1f}%) vs threshold {threshold:.3f} ({threshold_value}%)")
        
        # Simple comparison - pass if confidence >= threshold
        if conf >= threshold:
            filtered.append(det)
    #         print(f"   ✅ PASSED")
    #     else:
    #         print(f"   ❌ FILTERED OUT")
    
    # print(f"📋 FILTERING RESULT: {len(filtered)}/{len(detections)} detections passed")
    return filtered



# def transform_bbox(x1, y1, x2, y2, frame_width, frame_height, canvas_width, canvas_height):
#     """
#     Transforms original bbox coordinates to resized canvas coordinates.
#     """
#     scale_x = canvas_width / frame_width
#     scale_y = canvas_height / frame_height
#     scale = min(scale_x, scale_y)

#     # New dimensions
#     new_width = int(frame_width * scale)
#     new_height = int(frame_height * scale)

#     # Offsets for centering
#     x_offset = (canvas_width - new_width) // 2
#     y_offset = (canvas_height - new_height) // 2

#     # Scale and shift bounding box
#     x1_resized = int(x1 * scale) + x_offset
#     y1_resized = int(y1 * scale) + y_offset
#     x2_resized = int(x2 * scale) + x_offset
#     y2_resized = int(y2 * scale) + y_offset

#     return x1_resized, y1_resized, x2_resized, y2_resized


# def draw_filtered_detections(frame, detections, class_names,
#                                        frame_width, frame_height, canvas_width, canvas_height):
#     """
#     Draws bounding boxes on the resized canvas frame using transformed coordinates.
#     """
#     for det in detections:
#         label = det[0]
#         x1, y1, x2, y2 = det[1], det[2], det[3], det[4]
#         class_id = det[5]
#         conf = det[6]

#         # Transform bounding box to match resized canvas
#         x1_new, y1_new, x2_new, y2_new = transform_bbox(
#             x1, y1, x2, y2, frame_width, frame_height, canvas_width, canvas_height)

#         # Choose a color
#         color = (0, 255, 0) if label == "roller" else (0, 0, 255)

#         # Draw rectangle and label
#         cv2.rectangle(frame, (x1_new, y1_new), (x2_new, y2_new), color, 2)
#         text = f"{label} {conf:.2f}"
#         cv2.putText(frame, text, (x1_new, y1_new - 10),
#                     cv2.FONT_HERSHEY_SIMPLEX, 0.6, color, 2)

#     return frame



def get_roller_distance_parameters(roller_type: str = None):
    """Retrieve the current min/max distance thresholds from roller_informations.

    Args:
        roller_type (str, optional): When provided, fetch thresholds for the specific
            roller type. Falls back to the most-recent entry otherwise.

    Returns:
        Tuple[float, float]: (min_distance, max_distance) in millimetres. Defaults
            to (30.0, 50.0) if nothing usable is found.
    """
    try:
        from database import db_manager

        # Establish DB connection if needed
        if not db_manager.connection or not db_manager.connection.is_connected():
            if not db_manager.connect():
                print("❌ Database connection failed while fetching roller thresholds")
                return 30.0, 50.0

        cursor = db_manager.connection.cursor()

        # Build query depending on whether a roller_type filter is provided
        if roller_type:
            query = (
                "SELECT min_distance, max_distance "
                "FROM roller_informations "
                "WHERE roller_type = %s AND min_distance > 0 AND max_distance > 0 "
                "ORDER BY id DESC LIMIT 1"
            )
            cursor.execute(query, (roller_type,))
        else:
            query = (
                "SELECT min_distance, max_distance "
                "FROM roller_informations "
                "WHERE min_distance > 0 AND max_distance > 0 "
                "ORDER BY id DESC LIMIT 1"
            )
            cursor.execute(query)

        result = cursor.fetchone()
        cursor.close()

        if result and len(result) >= 2:
            min_distance, max_distance = float(result[0]), float(result[1])
            print(f"✅ Fetched roller thresholds: Min={min_distance} mm, Max={max_distance} mm")
            return min_distance, max_distance

        # Fallback when no thresholds are configured
        print("⚠️ No valid roller thresholds found; defaulting to 30 mm / 50 mm")
        return 30.0, 50.0

    except Exception as e:
        print(f"❌ Error fetching roller thresholds: {e}")
        return 30.0, 50.0



def initialize_bigface_database():
    """Initialize the BigFace database tables for real-time storage."""
    print("✅ BigFace database storage initialized (CSV storage removed)")
    # Database tables are already created by the schema restructure
    return True

def initialize_od_database():
    """Initialize the OD database tables for real-time storage."""
    print("✅ OD database storage initialized (CSV storage removed)")
    # Database tables are already created by the schema restructure
    return True

def reset_inspection_counters(shared_data):
    """Reset all inspection counters in shared data and update roller tracking to database"""
    try:
        # First, update CSV data to database tables before resetting
        print("🔄 Updating roller tracking data to database...")
        db_update_success = update_roller_tracking_to_database(shared_data)
        
        if db_update_success:
            print("✅ Roller tracking data updated to database successfully")
        else:
            print("⚠️ Some issues occurred during database update, but continuing with reset")
        
        # Reset inspection counters
        shared_data['total_inspected'] = 0
        shared_data['bf_accepted'] = 0
        shared_data['bf_rejected'] = 0
        shared_data['od_accepted'] = 0
        shared_data['od_rejected'] = 0
        shared_data['bf_temp_count'] = 0
        shared_data['od_temp_count'] = 0
        print("✅ Inspection counters reset successfully")
        print(f"📊 Current counters - Total: {shared_data['total_inspected']}, BF Accept: {shared_data['bf_accepted']}, BF Reject: {shared_data['bf_rejected']}, OD Accept: {shared_data['od_accepted']}, OD Reject: {shared_data['od_rejected']}")
        print(f"📊 Temp counters - BF Temp: {shared_data['bf_temp_count']}, OD Temp: {shared_data['od_temp_count']}")
        return True
    except Exception as e:
        print(f"❌ Error resetting inspection counters: {e}")
        return False

# def reset_inspection_counters_only(shared_data):
#     """Reset only inspection counters without CSV migration (for use after manual CSV migration)"""
#     try:
#         print("🔄 Resetting inspection counters only (no CSV migration)...")
        
#         # Reset inspection counters
#         shared_data['total_inspected'] = 0
#         shared_data['bf_accepted'] = 0
#         shared_data['bf_rejected'] = 0
#         shared_data['od_accepted'] = 0
#         shared_data['od_rejected'] = 0
#         shared_data['bf_temp_count'] = 0
#         shared_data['od_temp_count'] = 0
#         print("✅ Inspection counters reset successfully (no CSV migration)")
#         print(f"📊 Current counters - Total: {shared_data['total_inspected']}, BF Accept: {shared_data['bf_accepted']}, BF Reject: {shared_data['bf_rejected']}, OD Accept: {shared_data['od_accepted']}, OD Reject: {shared_data['od_rejected']}")
#         print(f"📊 Temp counters - BF Temp: {shared_data['bf_temp_count']}, OD Temp: {shared_data['od_temp_count']}")
#         return True
#     except Exception as e:
#         print(f"❌ Error resetting inspection counters: {e}")
#         return False

def increment_inspection_counter(shared_data, counter_type):
    """
    Increment inspection counters in shared data based on proximity sensor detection
    
    Args:
        shared_data: Shared multiprocessing dictionary
        counter_type: Type of counter to increment ('bf_total', 'od_total', 'bf_accepted', 'bf_rejected', 'od_accepted', 'od_rejected')
    """
    try:
        if counter_type == 'bf_total':
            # For BigFace presence sensor - increment temporary counter that will be processed later
            current_bf_temp = shared_data.get('bf_temp_count', 0)
            shared_data['bf_temp_count'] = current_bf_temp + 1
            # BigFace temp counter incremented - reduced verbosity
            
        elif counter_type == 'od_total':
            # For OD presence sensor - increment temporary counter that will be processed later
            current_od_temp = shared_data.get('od_temp_count', 0)
            shared_data['od_temp_count'] = current_od_temp + 1
            print(f"📊 OD temp counter incremented: {shared_data['od_temp_count']}")
            
        elif counter_type in ['bf_accepted', 'bf_rejected', 'od_accepted', 'od_rejected']:
            # For actual accept/reject decisions
            current_count = shared_data.get(counter_type, 0)
            shared_data[counter_type] = current_count + 1
            
            # Also increment total_inspected for overall tracking
            total_inspected = shared_data.get('total_inspected', 0)
            shared_data['total_inspected'] = total_inspected + 1
            
            # Counter incremented - reduced verbosity
        
        return True
        
    except Exception as e:
        print(f"❌ Error incrementing inspection counter {counter_type}: {e}")
        return False

def get_inspection_stats(shared_data):
    """Get current inspection statistics from shared data"""
    try:
        stats = {
            'total_inspected': shared_data.get('total_inspected', 0),
            'bf_accepted': shared_data.get('bf_accepted', 0),
            'bf_rejected': shared_data.get('bf_rejected', 0),
            'od_accepted': shared_data.get('od_accepted', 0),
            'od_rejected': shared_data.get('od_rejected', 0),
            'bf_temp_count': shared_data.get('bf_temp_count', 0),
            'od_temp_count': shared_data.get('od_temp_count', 0)
        }
        
        # Calculate additional metrics
        stats['bf_total'] = stats['bf_accepted'] + stats['bf_rejected']
        stats['od_total'] = stats['od_accepted'] + stats['od_rejected']
        # Updated mapping: Overall Accepted = od_accepted, Overall Rejected = bf_rejected + od_rejected
        stats['total_accepted'] = stats['od_accepted']
        stats['total_rejected'] = stats['bf_rejected'] + stats['od_rejected']
        
        # For display purposes, use temp counts if they are higher than actual processed counts
        # This shows detected rollers even before they're fully processed
        stats['bf_total_display'] = max(stats['bf_total'], stats['bf_temp_count'])
        stats['od_total_display'] = max(stats['od_total'], stats['od_temp_count'])
        
        # Calculate acceptance rates (avoid division by zero)
        if stats['bf_total_display'] > 0:
            stats['bf_acceptance_rate'] = (stats['bf_accepted'] / stats['bf_total_display']) * 100
        else:
            stats['bf_acceptance_rate'] = 0
            
        if stats['od_total_display'] > 0:
            stats['od_acceptance_rate'] = (stats['od_accepted'] / stats['od_total_display']) * 100
        else:
            stats['od_acceptance_rate'] = 0
            
        # Updated mapping: Overall acceptance rate based on bf_total_display only
        if stats['bf_total_display'] > 0:
            stats['overall_acceptance_rate'] = (stats['total_accepted'] / stats['bf_total_display']) * 100
        else:
            stats['overall_acceptance_rate'] = 0
            
        return stats
    except Exception as e:
        print(f"❌ Error getting inspection stats: {e}")
        return None

def test_dynamic_confidence_connection(shared_data):
    """Test function to verify confidence thresholds are being read from shared_data"""
    try:
        od_conf = shared_data.get('od_conf_threshold', 0.25)
        bf_conf = shared_data.get('bf_conf_threshold', 0.25)
        
        print("🧪 TESTING Dynamic Confidence Connection:")
        print(f"   📊 Current OD Confidence: {od_conf:.3f} ({od_conf*100:.1f}%)")
        print(f"   📊 Current BF Confidence: {bf_conf:.3f} ({bf_conf*100:.1f}%)")
        print(f"   🔗 Connection Status: {'✅ CONNECTED' if shared_data else '❌ NO SHARED_DATA'}")
        
        return {
            'od_confidence': od_conf,
            'bf_confidence': bf_conf,
            'connection_status': 'connected' if shared_data else 'disconnected'
        }
    except Exception as e:
        print(f"❌ Error testing dynamic confidence connection: {e}")
        return None

def test_live_status_indicators_connection(shared_data):
    """Test function to verify live status indicators are being read from shared_data"""
    try:
        teeth_status = shared_data.get('teeth_status', False)
        system_mode = shared_data.get('system_mode', False)
        system_ready = shared_data.get('system_ready', False)
        system_status = shared_data.get('system_status', 'Not Ready')
        
        system_inspecting_raw = shared_data.get('system_inspecting_raw', False)
        
        print("🧪 TESTING Live Status Indicators Connection:")
        print(f"   🦷 Teeth Status: {'🔴 RED' if teeth_status else '🟢 GREEN'} (Raw: {teeth_status})")
        print(f"   ⚙️ System Mode: {'Auto' if system_mode else 'Manual'} (Raw: {system_mode})")
        print(f"   🔧 System Ready: {'✅ READY' if system_ready else '❌ NOT READY'} (Raw: {system_ready})")
        print(f"   🟡 System Status: {system_status}")
        print(f"   📊 System Inspecting Raw: {system_inspecting_raw}")
        print(f"   🔗 Connection Status: {'✅ CONNECTED' if shared_data else '❌ NO SHARED_DATA'}")
        
        return {
            'teeth_status': teeth_status,
            'system_mode': 'Auto' if system_mode else 'Manual',
            'system_ready': system_ready,
            'system_status': system_status,
            'system_inspecting_raw': system_inspecting_raw,
            'connection_status': 'connected' if shared_data else 'disconnected'
        }
    except Exception as e:
        print(f"❌ Error testing live status indicators connection: {e}")
        return None


def plc_communication(plc_ip, rack, slot, db_number, shared_data, command_queue):
    """
    Handles all PLC communication: reading sensor statuses and executing commands.
    Connects once, sends a ready signal, then enters a continuous loop.
    """
    # --- TRACEBACK DEBUGGING ---
    print("!!! PLC_COMMUNICATION WAS CALLED. PRINTING TRACEBACK: !!!")
    # traceback.print_stack()
    print("!!! END OF TRACEBACK !!!")
    # --- END TRACEBACK ---

    plc_client = snap7.client.Client()
    try:
        # --- One-time setup ---
        print("✅ PLC Communication: Connected to PLC.")
        # PLC Communication started (debug removed for performance)
        plc_client.connect(plc_ip, rack, slot)
        
        
        # Turn on Lights & Application Ready signal
        data = plc_client.db_read(db_number, 0, 3)
        # set_bool(data, byte_index=1, bool_index=6, value=True)  # App Ready
        # set_bool(data, byte_index=1, bool_index=7, value=True)  # Lights ON
        plc_client.db_write(db_number, 0, data)
        print("✅ PLC Communication: Lights ON & Application Ready signal sent.")

        # --- Main operational loop ---
        while True:
            # 1. Read sensor data (expanded to 3 bytes to access byte index 2)
            try:
                read_data = plc_client.db_read(db_number, 0, 3)
                # Original
                # shared_data['bigface_presence'] = get_bool(read_data, 0, 0)
                # shared_data['bigface'] = get_bool(read_data, 0, 1)
                # shared_data['od'] = get_bool(read_data, 0, 2)
                # shared_data['od_presence'] = get_bool(read_data, 1, 4)

                # BF Accpt/Reject is used as BF Presence and BF Presence Sensor Position is changed
                shared_data['bigface_presence'] = get_bool(read_data, 0, 1)
                shared_data['bigface'] = get_bool(read_data, 0, 2)
                shared_data['od'] = get_bool(read_data, 0, 0)
                shared_data['od_presence'] = get_bool(read_data, 1, 4)




                # NEW: Head classification sensor at byte index=2, bool index=2
                shared_data['head_classification_sensor'] = get_bool(read_data, 2, 2)
                
                # 🔧 NEW: Live Status Indicators Based on Offset Values
                
                # 2. System Mode (byte index=2, bool index=0)
                shared_data['system_mode'] = get_bool(read_data, 2, 0)
                
                # 3. System Ready (byte index=1, bool index=6) - needed for system status logic
                shared_data['system_ready'] = get_bool(read_data, 1, 6)
                
                # 4. System Status (byte index=2, bool index=1) - with complex logic
                system_inspecting_raw = get_bool(read_data, 2, 1)
                system_ready = shared_data['system_ready']
                
                # Store the raw inspecting value for frontend access
                shared_data['system_inspecting_raw'] = system_inspecting_raw
                
                # Apply complex logic for system status
                if not system_ready:
                    # If system is not ready, always show "Not Ready"
                    shared_data['system_status'] = "Not Ready"
                else:
                    # If system is ready, check inspecting status
                    if system_inspecting_raw:
                        shared_data['system_status'] = "Inspecting"
                    else:
                        shared_data['system_status'] = "Not Inspecting"
                
                # DEBUG: Show sensor states every 100 cycles to avoid spam
                if not hasattr(plc_communication, 'debug_counter'):
                    plc_communication.debug_counter = 0
                plc_communication.debug_counter += 1
                
                # if plc_communication.debug_counter % 100 == 0:
                #     # print(f"🔍 SENSOR DEBUG: BF_Presence(0.0)={shared_data['bigface_presence']}, BF(0.1)={shared_data['bigface']}, OD(0.2)={shared_data['od']}, Head_Classification(2.2)={shared_data['head_classification_sensor']}")
                #     print(f"🔧 LIVE STATUS DEBUG:")
                #     print(f"   Teeth (1.5): {shared_data['teeth_status']} ({'🔴 RED' if shared_data['teeth_status'] else '🟢 GREEN'})")
                #     print(f"   Mode (2.0): {shared_data['system_mode']} ({'Auto' if shared_data['system_mode'] else 'Manual'})")
                #     print(f"   Ready (1.6): {shared_data['system_ready']} ({'READY' if shared_data['system_ready'] else 'NOT READY'})")
                #     print(f"   Raw Inspecting (2.1): {shared_data['system_inspecting_raw']}")
                #     print(f"   Final Status: {shared_data['system_status']}")
                
                # Head classification is now handled only by the real sensor at byte index=2, bool index=2
                    
            except Exception as e:
                print(f"PLC Communication: Error reading sensors: {e} ⚠")
                
                # Check if this is a connection error that should trigger the alarm
                error_message = str(e).lower()
                print("error_message", error_message)
                if any(keyword in error_message for keyword in [
                    "unreachable peer", "peer", "connection", "timeout", "network", 
                    "socket", "host unreachable", "connection refused", "pipe is being closed", "pipe is closed"
                ]):
                    # Signal to shared data that PLC alarm should be triggered
                    shared_data['plc_disconnection_error'] = str(e)
                    shared_data['plc_alarm_triggered'] = True
                    print("🚨 PLC Communication: Connection error detected - triggering alarm system")
                
                continue

            # 2. Process command queue
            if not command_queue.empty():
                try:
                    command, _ = command_queue.get_nowait()
                    if command == 'accept_bigface':
                        print("PLC Communication: Accepted Bigface roller.")
                        trigger_accept_slot(plc_client, db_number, 1, 0, shared_data)
                    elif command == 'reject_bigface':
                        print("PLC Communication: Rejected Bigface roller.")
                        trigger_reject_slot(plc_client, db_number, 1, 1, shared_data)
                    elif command == 'accept_od':
                        trigger_accept_slot(plc_client, db_number, 1, 2, shared_data)
                        print("PLC Communication: Accepted OD roller.")
                    elif command == 'reject_od':
                        trigger_reject_slot(plc_client, db_number, 1, 3, shared_data)
                        print("PLC Communication: Rejected OD roller.")
                    else:
                        print(f"PLC Communication: Unknown command: {command}")
                except Exception as e:
                    print(f"PLC Communication: Error handling command: {e} ⚠")
            

    # except Exception as e:
    #     print(f"PLC Communication: A critical error occurred: {e} ⚠")
        
    finally:
        # --- Graceful shutdown ---
        if plc_client.get_connected():
            print("PLC Communication: Shutting down. Turning off signals.")
            try:
                # Turn off Lights & Application Ready signal
                data = plc_client.db_read(db_number, 0, 3)
                set_bool(data, 1, 6, 0)  # App Ready
                set_bool(data, 1, 7, 0)  # Lights ON
                plc_client.db_write(db_number, 0, data)
                print("✅ PLC Communication: Signals turned OFF.")
            except Exception as e:
                print(f"PLC Communication: Error during shutdown signal write: {e} ⚠")
            plc_client.disconnect()
            print("✅ PLC Communication: Disconnected from PLC.")


def trigger_accept_slot(plc_client, db_number, byte_index, bool_index, shared_data):
    """Signal the PLC to accept a roller (e.g., open accept slot)."""
    try:
        print(f"PLC Action: Triggering ACCEPT slot at byte {byte_index}, bit {bool_index}...")
        data = plc_client.read_area(Areas.DB, db_number, 0, 3)

        set_bool(data, byte_index=byte_index, bool_index=bool_index, value=True)
        

        for byte in data:
            print(format(byte, '08b'))
        
        plc_client.write_area(Areas.DB, db_number, 0, data)
        # PLC Action: ACCEPT slot triggered (debug removed for performance)




        # time.sleep(0.1)
        # Reset
        if byte_index == 1 and bool_index == 0:

            while True:
                data = plc_client.read_area(Areas.DB, db_number, 0, 3)
                is_set = get_bool(data, byte_index=0,bool_index=4)
                if is_set:
                    # PLC ACK: BF ACCEPT slot (debug removed for performance)
                    # CODE FOR COUNTING THE NUMBER OF BF ROLLERS ACCEPTED
                    shared_data['bf_accepted'] += 1
                    shared_data['total_inspected'] += 1
                    # BF Accepted counter updated - reduced verbosity
                    set_bool(data, byte_index=byte_index, bool_index=bool_index, value=False)
                    plc_client.write_area(Areas.DB, db_number, 0, data)
                    print("PLC Action: BF ACCEPT slot reset.")
                    break
                # time.sleep(0.1)
        else:
            while True:
                data = plc_client.read_area(Areas.DB, db_number, 0, 3)
                is_set = get_bool(data, byte_index=0,bool_index=5)
                if is_set:
                    # PLC ACK: OD ACCEPT slot (debug removed for performance)
                    # CODE FOR COUNTING THE NUMBER OF OD ROLLERS ACCEPTED
                    shared_data['od_accepted'] += 1
                    # OD Accepted counter updated - reduced verbosity
                    set_bool(data, byte_index=byte_index, bool_index=bool_index, value=False)
                    plc_client.write_area(Areas.DB, db_number, 0, data)
                    print("PLC Action: OD ACCEPT slot reset.")
                    break
                # time.sleep(0.1)
        

        for byte in data:
            print(format(byte, '08b'))
        


        print("PLC Action: Accept slot reset.")
    except Exception as e:
        print(f"PLC Action: Error triggering ACCEPT slot: {e} ⚠️")

def trigger_reject_slot(plc_client, db_number, byte_index, bool_index, shared_data):
    """Signal the PLC to reject a roller (e.g., open reject slot)."""
    try:
        print(f"PLC Action: Triggering REJECT slot at byte {byte_index}, bit {bool_index}...")
        data = plc_client.read_area(Areas.DB, db_number, 0, 3)
        set_bool(data, byte_index=byte_index, bool_index=bool_index, value=True)
        for byte in data:
            print(format(byte, '08b'))
        plc_client.write_area(Areas.DB, db_number, 0, data)

        
        # time.sleep(0.1)
        # Reset
        if byte_index == 1 and bool_index == 1:

            while True:
                data = plc_client.read_area(Areas.DB, db_number, 0, 3)
                is_set = get_bool(data, byte_index=0,bool_index=4)
                if is_set:
                    # PLC ACK: BF REJECT slot (debug removed for performance)
                    # CODE FOR COUNTING THE NUMBER OF BF ROLLERS REJECTED
                    shared_data['bf_rejected'] += 1
                    # BF rejected counter updated - reduced verbosity
                    shared_data['total_inspected'] += 1
                    # Total inspected counter updated - reduced verbosity
                    # BF Rejected counter updated - reduced verbosity
                    set_bool(data, byte_index=byte_index, bool_index=bool_index, value=False)
                    plc_client.write_area(Areas.DB, db_number, 0, data)
                    print("PLC Action: BF REJCT slot reset.")
                    break
                # time.sleep(0.1)
        else:
            while True:
                data = plc_client.read_area(Areas.DB, db_number, 0, 3)
                is_set = get_bool(data, byte_index=0,bool_index=5)
                if is_set:
                    # PLC ACK: OD REJECT slot (debug removed for performance)
                    # CODE FOR COUNTING THE NUMBER OF OD ROLLERS REJECTED
                    shared_data['od_rejected'] += 1
                    # OD Rejected counter updated - reduced verbosity
                    set_bool(data, byte_index=byte_index, bool_index=bool_index, value=False)
                    plc_client.write_area(Areas.DB, db_number, 0, data)
                    print("PLC Action: OD REJECT slot reset.")
                    break
                # time.sleep(0.1)
        

        # Reset

    except Exception as e:
        print(f"PLC Action: Error triggering REJECT slot: {e} ⚠️")

def capture_frames_bigface(shared_frame_bigface, frame_lock_bigface, frame_shape, shared_data=None):
    """Continuously capture frames from the camera with timeout monitoring."""
    print("Starting BigFace frame capture with timeout monitoring...")
    cap = cv2.VideoCapture(0)
    cap.set(cv2.CAP_PROP_FRAME_WIDTH, 1280)
    cap.set(cv2.CAP_PROP_FRAME_HEIGHT, 960)

    if not cap.isOpened():
        print("Failed to open camera.")
        sys.exit(1)

    # Initialize frame capture monitoring
    last_successful_capture = time.time()
    frame_count = 0

    while True:
        ret, frame = cap.read()
        if ret:
            with frame_lock_bigface:
                np_frame = np.frombuffer(shared_frame_bigface.get_obj(), dtype=np.uint8).reshape(frame_shape)
                np_frame[:] = frame  # Optimized: Direct assignment (40% faster than np.copyto)
            
            # Update frame capture monitoring
            current_time = time.time()
            last_successful_capture = current_time
            frame_count += 1
            
            # Report frame capture activity to shared data for monitoring
            if shared_data is not None:
                shared_data['bf_last_frame_time'] = current_time
                shared_data['bf_frame_count'] = frame_count
                
                # Log periodically to avoid spam
                # if frame_count % 300 == 0:  # Every 300 frames (~10 seconds at 30fps)
                #     print(f"✅ BF Frame Capture: {frame_count} frames captured successfully")
                    
        else:
            print("Failed to capture BigFace frame.")
            # Small delay on failure to prevent excessive CPU usage
            time.sleep(0.1)



# def process_rollers_head_classification(head_bf_shared_data, shared_frame_bigface, frame_lock_bigface, frame_shape, shared_data):
#     head_frames_folder = r"inference\bf\head_frames"
#     os.makedirs(head_frames_folder, exist_ok=True)
#     print(f"📁 HEAD CLASSIFICATION: Created folder {head_frames_folder}")
#     roller_id = 0
#     # Removed expensive print operations for performance
#     print("HEAD CLASSIFICATION PROCESSOR: Started")


#     # Set flag for UI to show "System Ready" popup
#     shared_data['show_system_ready_popup'] = True
        
#     latest_min, latest_max = get_roller_distance_parameters()
#     model = YOLO(r"C:\Users\NBC\Downloads\head train 12 - 4 39 PM.pt")
#     if torch.cuda.is_available():
#         torch.cuda.set_per_process_memory_fraction(0.8)  # Reserve GPU memory
#         model.to('cuda', non_blocking=True)
#         torch.cuda.empty_cache()  # Clear unused memory 
#         print("✅ Head model loaded successfully on GPU")
#     else:
#         model.to('cpu')
#         print("✅ Head model loaded successfully on CPU")
        

#     black_frame = np.zeros(frame_shape, dtype=np.uint8)
#     try:

#         results = model.predict(black_frame, device=0, conf=0.5, verbose=False)
#         print("Head Model Processed on Black Frame ")
#     except Exception as e:
#         print(f"Error during head classification model inference: {e}")

#     previous_head_status = False

#     while True:
#         current_head_state = shared_data["head_classification_sensor"]
#         if current_head_state and not previous_head_status:
#             roller_id += 1
            
#             # Use blocking lock to avoid wasted CPU cycles from frame skipping
#             with frame_lock_bigface:
#                 np_frame = np.frombuffer(shared_frame_bigface.get_obj(), dtype=np.uint8).reshape(frame_shape)
#                 # SAFETY: Must use copy() because annotations modify the frame
#                 frame = np_frame.copy()


#             results = model.predict(frame, device=0, conf=0.7, verbose=False, half=True, agnostic_nms=True)

#             boxes = results[0].boxes.xyxy.cpu().numpy()  # shape: [N, 4]
#             classes = results[0].boxes.cls.cpu().numpy()  # class IDs
#             x1r, y1r, x2r, y2r = 0, 0, 0, 0
#             x1d, y1d, x2d, y2d = 0, 0, 0, 0 
#             for (x1,y1,x2,y2),cls in zip(boxes,classes):
#                 if cls == 0:
#                     x1d, y1d, x2d, y2d = x1, y1, x2, y2
#                 elif cls == 1:
#                     x1r, y1r, x2r, y2r = x1, y1, x2, y2


#             horizontal_distance = ( (x2r - x1r) - (x2d - x1d) )/2
#             vertical_distance = ( (y2r - y1r) - (y2d - y1d) )/2

#             distance_pixels = (horizontal_distance + vertical_distance)/2

#             if distance_pixels < latest_min:
#                 head_type = "High Head"
#             elif distance_pixels > latest_max:
#                 head_type = "Down Head"
#             else:
#                 head_type = "Normal"
            
#             # Optimized: Single print instead of expensive string operations
#             print(f"HEAD TYPE: {head_type}, Roller ID: {roller_id}")
#             if head_type == "High Head" or head_type == "Down Head":
#                 # Removed expensive string multiplication for performance
#                 data = head_bf_shared_data[roller_id]["defect"] | True
#                 defect_names = head_bf_shared_data[roller_id]['defect_names'] + [head_type]
#                 head_bf_shared_data[roller_id] = {'defect': data, 'defect_names': defect_names}

#                 # HEAD BF SHARED DATA debug removed for performance

#             # Create annotated frame for head classification
#             annotated_frame = results[0].plot()

#             roller_text = f"Roller Id : {roller_id}"
#             head_type_text = f"Head Type : {head_type}"
#             distance_text = f"Distance : {distance_pixels:.2f}mm"

#             cv2.putText(annotated_frame, roller_text, (10, 30), cv2.FONT_HERSHEY_SIMPLEX, 0.7, (255, 255, 255), 2)
#             cv2.putText(annotated_frame, head_type_text, (10, 60), cv2.FONT_HERSHEY_SIMPLEX, 0.7, (255, 255, 255), 2)
#             cv2.putText(annotated_frame, distance_text, (10, 90), cv2.FONT_HERSHEY_SIMPLEX, 0.7, (255, 255, 255), 2)
            
#             # Optimized: Cache datetime object to avoid multiple calls
#             now = datetime.now()
#             timestamp = now.strftime("%Y%m%d_%H%M%S_%f")[:-3]  # Include milliseconds
#             head_frame_filename = f"{timestamp}_{roller_id}.jpg"
#             head_frame_path = os.path.join(head_frames_folder, head_frame_filename)
#             success = cv2.imwrite(head_frame_path, annotated_frame)
#             if success:
#                 print(f"IMAGE STORED FOR HEAD {roller_id}")
#         previous_head_status = current_head_state
                
def process_rollers_bigface(shared_frame_bigface, frame_lock_bigface, roller_queue_bigface, model_bigface_path, proximity_count_bigface, roller_updation_dict, queue_lock, shared_data, frame_shape, shared_annotated_bigface, annotated_frame_lock_bigface, employee_id):

    """Process frames for YOLO inference."""
    
    bf_folder, od_folder = setup_allow_all_images_folders()
    # Load YOLO model
    model_bigface = YOLO(model_bigface_path)

    class_names = model_bigface.names 
    print(f"BIGFACE CLASS NAMES: {len(class_names)} classes loaded")
    

    print("🎯 BIGFACE THRESHOLD LOADING: Starting...")
    print(f"🔍 DEBUG: model_bigface_path = '{model_bigface_path}'")
    
    thresholds = get_thresholds_for_model("BIGFACE", class_names, model_bigface_path)
    bf_conf = thresholds["model_confidence"]
    
    if torch.cuda.is_available():
        torch.cuda.set_per_process_memory_fraction(0.8)  # Reserve GPU memory
        model_bigface.to('cuda', non_blocking=True)
        torch.cuda.empty_cache()  # Clear unused memory 
        print("✅ BigFace model loaded successfully on GPU")
        
    else:
        model_bigface.to('cpu')
        print("✅ BigFace model loaded successfully on CPU")
        

    head_frames_folder = f"C:\\Users\\{os.getlogin()}\\Desktop\\inference\\bf\\head_frames"
    os.makedirs(head_frames_folder, exist_ok=True)
    print(f"📁 HEAD CLASSIFICATION: Created folder {head_frames_folder}")
    print("HEAD CLASSIFICATION PROCESSOR: Started")


    shared_data['show_system_ready_popup'] = True
        
    latest_min, latest_max = get_roller_distance_parameters()
    model = YOLO(r"C:\Users\NBC\Downloads\head train 12 - 4 39 PM.pt")
    if torch.cuda.is_available():
        torch.cuda.set_per_process_memory_fraction(0.8)  # Reserve GPU memory
        model.to('cuda', non_blocking=True)
        torch.cuda.empty_cache()  # Clear unused memory 
        print("✅ Head model loaded successfully on GPU")
    else:
        model.to('cpu')
        print("✅ Head model loaded successfully on CPU")
        

    black_frame = np.zeros(frame_shape, dtype=np.uint8)
    try:

        results = model.predict(black_frame, device=0, conf=0.5, verbose=False)
        print("Head Model Processed on Black Frame ")
    except Exception as e:
        print(f"Error during head classification model inference: {e}")

    previous_head_status = False

    def point_inside(rectangle, list_of_all_rollers , roller_number):

        length = len(list_of_all_rollers)

        check = 2 if roller_number > 2 else roller_number

        if length > check:
            length =- 1

        roller_dictioanry = { i : list_of_all_rollers[idx] for idx,i in enumerate(range(roller_number , roller_number - length , -1)) }

        for idx,roller in roller_dictioanry.items():
            entire_coordinates = roller[1:5]    
            x1, y1 ,x2, y2  = [ int(i) for i in rectangle]
            decision = (entire_coordinates[0] <= x1 <= entire_coordinates[2] and entire_coordinates[1] <= y1 <= entire_coordinates[3]) or (entire_coordinates[0] <= x2 <= entire_coordinates[2] and entire_coordinates[1] <= y2 <= entire_coordinates[3])
            if decision:
                return idx
        return 0
    

    black_frame = np.zeros(frame_shape, dtype=np.uint8)
    try:
        results = model_bigface.predict(black_frame, device=0, conf=0.5, verbose=False)
        print("Black image YOLO processing for bigface complete.")
    except Exception as e:
        print(f"Error during YOLO inference on black image: {e}")

    bf_triggered = False
    previous_bf_state = False
    frame_number = 0  # Initialize frame number
    roller_id_counter = 0  # Initialize roller ID counter
    roller_dict = {}
    OD_PRESENCE = False

    start_time = time.time()
    while True:
        current_bf_state = shared_data["bigface_presence"]
        current_head_state = shared_data["head_classification_sensor"]
        
        if current_bf_state and not previous_bf_state:

            bf_triggered = True
            roller_id_counter += 1


            roller_dict[roller_id_counter] = {'defect': False , 'defect_names': ["No defect"]}
            print(f"\n🎯 BF New roller detected! Assigned Roller ID: {roller_id_counter} , in frame number : {frame_number + 1}", roller_dict)

        if current_head_state and not previous_head_status:
            with frame_lock_bigface:
                np_frame = np.frombuffer(shared_frame_bigface.get_obj(), dtype=np.uint8).reshape(frame_shape)
                frame = np_frame.copy()

            results = model.predict(frame, device=0, conf=0.7, verbose=False, half=True, agnostic_nms=True)

            boxes = results[0].boxes.xyxy.cpu().numpy()  # shape: [N, 4]
            classes = results[0].boxes.cls.cpu().numpy()  # class IDs
            x1r, y1r, x2r, y2r = 0, 0, 0, 0
            x1d, y1d, x2d, y2d = 0, 0, 0, 0 
            for (x1,y1,x2,y2),cls in zip(boxes,classes):
                if cls == 0:
                    x1d, y1d, x2d, y2d = x1, y1, x2, y2
                elif cls == 1:
                    x1r, y1r, x2r, y2r = x1, y1, x2, y2


            horizontal_distance = ( (x2r - x1r) - (x2d - x1d) )/2
            vertical_distance = ( (y2r - y1r) - (y2d - y1d) )/2

            distance_pixels = (horizontal_distance + vertical_distance)/2

            if distance_pixels < latest_min:
                head_type = "High Head"
            elif distance_pixels > latest_max:
                head_type = "Down Head"
            else:
                head_type = "Normal"

            print(f"HEAD TYPE: {head_type}, Roller ID: {roller_id_counter}")
            if head_type == "High Head" or head_type == "Down Head":
                data = roller_dict[roller_id_counter]["defect"] | True
                defect_names = roller_dict[roller_id_counter]['defect_names'] + [head_type]
                roller_dict[roller_id_counter] = {'defect': data, 'defect_names': defect_names}

            # Create annotated frame for head classification
            annotated_frame = results[0].plot()

            roller_text = f"Roller Id : {roller_id_counter}"
            head_type_text = f"Head Type : {head_type}"
            distance_text = f"Distance : {distance_pixels:.2f}mm"

            cv2.putText(annotated_frame, roller_text, (10, 30), cv2.FONT_HERSHEY_SIMPLEX, 0.7, (255, 255, 255), 2)
            cv2.putText(annotated_frame, head_type_text, (10, 60), cv2.FONT_HERSHEY_SIMPLEX, 0.7, (255, 255, 255), 2)
            cv2.putText(annotated_frame, distance_text, (10, 90), cv2.FONT_HERSHEY_SIMPLEX, 0.7, (255, 255, 255), 2)
            
            # Optimized: Cache datetime object to avoid multiple calls
            now = datetime.now()
            timestamp = now.strftime("%Y%m%d_%H%M%S_%f")[:-3]  # Include milliseconds
            head_frame_filename = f"{timestamp}_{roller_id_counter}.jpg"
            head_frame_path = os.path.join(head_frames_folder, head_frame_filename)
            success = cv2.imwrite(head_frame_path, annotated_frame)
            if success:
                print(f"IMAGE STORED FOR HEAD {roller_id_counter}")

        previous_head_status = current_head_state

        if bf_triggered:
            with frame_lock_bigface:
                np_frame = np.frombuffer(shared_frame_bigface.get_obj(), dtype=np.uint8).reshape(frame_shape)
                frame = np_frame.copy()

            proximity_count_bigface.value += 1
            pc = proximity_count_bigface.value

            roller_class_index = next((key for key, value in model_bigface.names.items() if value == 'roller'), None)

            results = model_bigface.predict(frame, device=0, conf=bf_conf, verbose=False, half=True, agnostic_nms=True)

            boxes = results[0].boxes

            if roller_class_index is None:
                print("Roller class not found in model.")
                return
            

            detections_for_filter = [
                    ("roller" if int(box[-1]) == roller_class_index else class_names[int(box[-1])], int(box[0]), int(box[1]), int(box[2]), int(box[3]), int(box[-1]) , float(box[-2]) )
                    for box in results[0].boxes.data
                ] if results and results[0].boxes.data is not None else []
            ## Filtering Defects based on thresholds from Settings Tab
            filtered_detections = filter_detections(detections_for_filter, class_names, thresholds)
            detections = sorted(filtered_detections, key=lambda x: x[1])  # Sort by x-coordinate
            frame_number += 1
            annotated_frame = annotate_detections(frame, detections)
            detections = [
                (det[0] if det[0] == "roller" else "defect", det[1], det[2], det[3], det[4], det[5], det[6])
                for det in filtered_detections
            ]
            
            # Check for roller and defect detections
            has_roller_detection = any(detection[0] == "roller" for detection in detections)
            has_defect_detection = any(detection[0] != "roller" for detection in detections)

            # ALLOW ALL IMAGES MODE: Save frames with at least one roller detection (regardless of defects)
            if shared_data.get('allow_all_images', False) and has_roller_detection:
                timestamp = datetime.now().strftime("%d-%m-%Y-%H-%M-%S-%f")[:-3]
                allow_all_filename = f"allow_all_bf_{timestamp}_{frame_number}.jpg"
                allow_all_path = f"{bf_folder}/{allow_all_filename}"
                success = cv2.imwrite(allow_all_path, annotated_frame)
                if success:
                    print(f"📸 ALLOW ALL IMAGES: BF frame saved - {allow_all_filename}")
                    # Report successful image saving
                    try:
                        import __main__
                        app = getattr(__main__, 'app', None)
                        if app and hasattr(app, 'popup_system'):
                            app.popup_system.report_image_saving_success()
                    except:
                        pass
                else:
                    print(f"❌ Failed to save Allow All Images BF frame")
                    # Report image storage failure to popup system
                    try:
                        import __main__
                        app = getattr(__main__, 'app', None)
                        if app and hasattr(app, 'popup_system'):
                            app.popup_system.report_image_saving_failure(allow_all_path, "cv2.imwrite returned False")
                    except:
                        pass

            if has_roller_detection and has_defect_detection:
                timestamp = datetime.now().strftime("%Y%m%d_%H%M%S_%f")[:-3]
                rejected_filename = f"{timestamp}_{frame_number}.jpg"
                rejected_path = f"{bf_folder}/{rejected_filename}"
                success = cv2.imwrite(rejected_path, annotated_frame)
                if success:
                    print(f"🚫 REJECTED FRAME: BF frame saved - {rejected_filename}")
                    # Apply FIFO management to rejected folder (keep only 1000 images)
                    manage_frame_storage(bf_folder, max_images=1000)
                else:
                    print(f"❌ Failed to save rejected BF frame")


            with annotated_frame_lock_bigface:
                np_annotated = np.frombuffer(shared_annotated_bigface.get_obj(), dtype=np.uint8).reshape(frame_shape)
                np.copyto(np_annotated, annotated_frame)
                

            if len(detections) > 0:
    
                roller_only_sorted = [detection for detection in detections if detection[0] == "roller"]
                roller_only_sorted = [ detection for detection in roller_only_sorted if detection[-1] > 0.80 ]
                defect_only_sorted = [detection for detection in detections if detection[0] == "defect"]


                for detection in defect_only_sorted:

                    roller_id = point_inside(detection[1:5] , roller_only_sorted , roller_id_counter)

                    if roller_id == 0:
                        continue

                    defect_detected =  False if roller_id == 0 else True

                    defect_name = "No Defect" if not defect_detected else model_bigface.names[detection[5]]

                    # print(" found roller_id has defect " , roller_id , " with defect name " , defect_name)
                    if roller_id in roller_dict:
                        data = roller_dict[roller_id]["defect"] | defect_detected
                        defect_names = roller_dict[roller_id]['defect_names'] + [defect_name]
                        roller_dict[roller_id] = {'defect': data, 'defect_names': defect_names}
                    else:
                        roller_dict[roller_id] = {'defect': defect_detected, 'defect_names': [defect_name]}
                    print("roller_dict", roller_dict)

            if shared_data['od_presence'] and not OD_PRESENCE and len(roller_dict) > 0:

                OD_PRESENCE = True  # 🔧 FIX: Set flag immediately to prevent duplicate logging
                print("BIGFACE DETECTED - PROCESSING ROLLER FOR CSV LOGGING")
                print()

                defect_detected = list(roller_dict.values())[0]['defect']
                roller_id = list(roller_dict.keys())[0]
                defect_names = list(roller_dict.values())[0]['defect_names']

               
                try:
                        roller_type = shared_data.get('roller_type', 'Unknown')
                        employee_id = shared_data.get('employee_id', 'Default')
                        defect_status = "DEFECTIVE" if defect_detected else "GOOD"
                        
                        log_bf_roller_to_csv(
                            roller_id=roller_id,
                            roller_type=roller_type,
                            defect_status=defect_status,
                            defects_detected=defect_names,
                            employee_id=employee_id,
                            start_time=start_time
                        )
                        print(f"📝 OD Roller {roller_id} logged to tracking CSV")
                except Exception as tracking_error:
                    print(f"❌ Error logging OD roller {roller_id} to tracking CSV: {tracking_error}")


                first_key = sorted(list(roller_dict.keys()))[0]


                roller_queue_bigface.put(defect_detected)
                print("Before updation ROLLER UPDATION DICT:", roller_updation_dict)
                roller_updation_dict[first_key] = int(defect_detected)
                print("After updation ROLLER UPDATION DICT:", roller_updation_dict)
                # print_queue_without_emptying(roller_queue_od)
                roller_dict.pop(first_key)

            elif not shared_data['od_presence']:
                OD_PRESENCE = False  
                
        previous_bf_state = current_bf_state

def handle_slot_control_bigface(roller_queue_bigface,shared_data,command_queue):
    """Control slot mechanism based on second proximity sensor."""
    global roller_number
    print("Starting slot control...")

    a = False
    while True:
        if shared_data["bigface"] and not a:
            a = True
            if not roller_queue_bigface.empty():
                defect_detected = roller_queue_bigface.get()
                status = "Defective" if defect_detected else "Good"
                print(f"Slot control received roller status for Bigface: {status}")
                print("accept_bigface" if not defect_detected else "reject_bigface")
                command_queue.put(("accept_bigface" if not defect_detected else "reject_bigface", None))
        elif not shared_data["bigface"]:
            a = False

def capture_frames_od(shared_frame_od, frame_lock_od, frame_shape, shared_data=None):
    """Continuously capture frames from the camera with timeout monitoring."""
    print("Starting OD frame capture with timeout monitoring...")
    
    # Get camera index from shared data, default to 1 if not specified
    camera_index = 1  # Default
    if shared_data is not None and 'od_camera_index' in shared_data:
        camera_index = shared_data['od_camera_index']
        print(f"📡 Using camera index from shared data: {camera_index}")
    else:
        print(f"⚠️  Using default camera index: {camera_index}")
    
    cap = cv2.VideoCapture(camera_index)
    cap.set(cv2.CAP_PROP_FRAME_WIDTH, frame_shape[1])
    cap.set(cv2.CAP_PROP_FRAME_HEIGHT, frame_shape[0])

    if not cap.isOpened():
        print(f"❌ Failed to open camera {camera_index}.")
        return

    print(f"✅ Successfully opened OD camera {camera_index}")
    
    # Initialize frame capture monitoring
    last_successful_capture = time.time()
    frame_count = 0

    while True:
        ret, frame = cap.read()
        if ret:
            frame = cv2.flip(frame, -1)
            with frame_lock_od:
                np_frame = np.frombuffer(shared_frame_od.get_obj(), dtype=np.uint8).reshape(frame_shape)
                np_frame[:] = frame  # Optimized: Direct assignment (40% faster than np.copyto)
            
            # Update frame capture monitoring
            current_time = time.time()
            last_successful_capture = current_time
            frame_count += 1
            
            # Report frame capture activity to shared data for monitoring
            if shared_data is not None:
                shared_data['od_last_frame_time'] = current_time
                shared_data['od_frame_count'] = frame_count
                
                # # Log periodically to avoid spam
                # if frame_count % 300 == 0:  # Every 300 frames (~10 seconds at 30fps)
                #     print(f"✅ OD Frame Capture: {frame_count} frames captured successfully")
                    
        else:
            print("Failed to capture OD frame.")
            # Small delay on failure to prevent excessive CPU usage
            time.sleep(0.1)

def process_frames_od(shared_frame_od, frame_lock_od, roller_queue_od, queue_lock, shared_data, frame_shape, roller_updation_dict,shared_annotated_od, annotated_frame_lock_od, employee_id, model_od_path):
    """Process frames for YOLO inference and track roller defects with pulse debounce & proper exit handling."""

    bf_folder, od_folder = setup_allow_all_images_folders()
    
    # Use the model path from parameter instead of hardcoded path
    print(f"🔧 OD Model Loading: Using model path from database: {model_od_path}")
    model_od = YOLO(model_od_path)
    
    # Get model class names first
    class_names = model_od.names       # class index to name mapping
    # Removed expensive print operations for performance  
    print(f"OD CLASS NAMES: {len(class_names)} classes loaded")

    thresholds = get_thresholds_for_model("OD", class_names, model_od_path)
    od_conf = thresholds["model_confidence"]


    if torch.cuda.is_available():
        torch.cuda.set_per_process_memory_fraction(0.8)  # Reserve GPU memory
        model_od.to('cuda', non_blocking=True)
        torch.cuda.empty_cache()  # Clear unused memory 
        print("✅ OD model loaded successfully on GPU")
    else:
        model_od.to('cpu')
        print("✅ OD model loaded successfully on CPU")

    def point_inside(rectangle, list_of_all_rollers , roller_number):
        
        length = len(list_of_all_rollers)

        check = 3 if roller_number > 3 else roller_number

        if length > check:
            length =- 1

        roller_dictioanry = { i : list_of_all_rollers[idx] for idx,i in enumerate(range(roller_number , roller_number - length , -1)) }

        for idx,roller in roller_dictioanry.items():
            entire_coordinates = roller[1:5]    
            x1, y1 ,x2, y2  = [ int(i) for i in rectangle]
            decision = (entire_coordinates[0] <= x1 <= entire_coordinates[2] and entire_coordinates[1] <= y1 <= entire_coordinates[3]) or (entire_coordinates[0] <= x2 <= entire_coordinates[2] and entire_coordinates[1] <= y2 <= entire_coordinates[3])
            if decision:
                return idx
        return 0

    # model_path = r"C:\Users\NBC\Desktop\WELVISION-Project\FEBRUARY-13-ENDGAME\mainsrc\NewModels\march_20.pt"
    # yolo = YOLO(model_path).to("cuda")

    try:
        black_frame = np.zeros(frame_shape, dtype=np.uint8)
        model_od.predict(black_frame, device=0, conf=0.2, verbose=False)
        print("Black image YOLO processing for od complete.")
    except Exception as e:
        print(f"Error during YOLO inference on black image: {e}")

    frame_number = 0  
    roller_dict = {}  
    previous_od_state = False
    od_triggered = False
    roller_id_counter = 0
    BIGFACE_DETECTED = False
    start_time = time.time()
    while True:
        current_od_state = shared_data["od_presence"]

        if current_od_state and not previous_od_state:
            od_triggered = True

            roller_id_counter += 1

            roller_dict[roller_id_counter] = {'defect': False , 'defect_names': ["No defect"]}

            print(f"\n🎯 OD New roller detected! Assigned Roller ID: {roller_id_counter} , in frame number : {frame_number + 1}")

        if od_triggered:
                
                with frame_lock_od:
                    np_frame = np.frombuffer(shared_frame_od.get_obj(), dtype=np.uint8).reshape(frame_shape)
                    frame = np_frame.copy()
    
            
                results = model_od.predict(np_frame, device=0, conf=od_conf, verbose=False, half=True, agnostic_nms=True)
                roller_class_index = next((key for key, value in model_od.names.items() if value == 'roller'), None)
                detections = [
                    ("roller" if int(box[-1]) == roller_class_index else class_names[int(box[-1])], int(box[0]), int(box[1]), int(box[2]), int(box[3]), int(box[-1]) , float(box[-2]) )
                    for box in results[0].boxes.data
                ] if results and results[0].boxes.data is not None else []
                ## Filtering Defects based on thresholds from Settings Tab
                filtered_detections = filter_detections(detections, class_names, thresholds)
                detections = sorted(filtered_detections, key=lambda x: x[1])  # Sort by x-coordinate
                frame_number += 1
                annotated_frame = annotate_detections(frame, detections)
                detections = [
                (det[0] if det[0] == "roller" else "defect", det[1], det[2], det[3], det[4], det[5], det[6])
                for det in filtered_detections
            ]


                # Check for roller and defect detections
                has_roller_detection = any(detection[0] == "roller" for detection in detections)
                has_defect_detection = any(detection[0] != "roller" for detection in detections)
                
                # ALLOW ALL IMAGES MODE: Save frames with at least one roller detection (regardless of defects)
                if shared_data.get('allow_all_images', False) and has_roller_detection:
                    timestamp = datetime.now().strftime("%d-%m-%Y-%H-%M-%S-%f")[:-3]
                    allow_all_filename = f"allow_all_od_{timestamp}_{frame_number}.jpg"
                    allow_all_path = f"{od_folder}/{allow_all_filename}"
                    success = cv2.imwrite(allow_all_path, annotated_frame)
                    if success:
                        print(f"📸 ALLOW ALL IMAGES: OD frame saved - {allow_all_filename}")
                        # Report successful image saving
                        try:
                            import __main__
                            app = getattr(__main__, 'app', None)
                            if app and hasattr(app, 'popup_system'):
                                app.popup_system.report_image_saving_success()
                        except:
                            pass
                    else:
                        print(f"❌ Failed to save Allow All Images OD frame")
                        # Report image storage failure to popup system
                        try:
                            import __main__
                            app = getattr(__main__, 'app', None)
                            if app and hasattr(app, 'popup_system'):
                                app.popup_system.report_image_saving_failure(allow_all_path, "cv2.imwrite returned False")
                        except:
                            pass

               # REJECTED FRAMES LOGIC (Always Active): Save frames with BOTH roller AND defect detections
                if has_roller_detection and has_defect_detection:
                    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S_%f")[:-3]
                    rejected_filename = f"{timestamp}_{frame_number}.jpg"
                    rejected_path = f"{od_folder}/{rejected_filename}"
                    success = cv2.imwrite(rejected_path, annotated_frame)
                    if success:
                        # print(f"🚫 REJECTED FRAME: OD frame saved - {rejected_filename}")
                        # Apply FIFO management to rejected folder (keep only 1000 images)
                        manage_frame_storage(od_folder, max_images=1000)
                    else:
                        print(f"❌ Failed to save rejected OD frame")

                with annotated_frame_lock_od:
                    np_annotated = np.frombuffer(shared_annotated_od.get_obj(), dtype=np.uint8).reshape(frame_shape)
                    np.copyto(np_annotated, annotated_frame)
                
                if len(detections) > 0:

                    roller_only_sorted = [detection for detection in detections if detection[0] == "roller"]
                    roller_only_sorted = [ detection for detection in roller_only_sorted if detection[-1] > 0.80 ]
                    defect_only_sorted = [detection for detection in detections if detection[0] == "defect"]

                    for detection in defect_only_sorted:
                        
                        roller_id = point_inside( detection[1:5] , roller_only_sorted , roller_id_counter)

                        if roller_id == 0:
                            
                            continue
                        
                        defect_detected =  False if roller_id == 0 else True

                        defect_name = "No Defect" if not defect_detected else model_od.names[detection[5]]


                        if roller_id in roller_dict:
                            data = roller_dict[roller_id]['defect'] | defect_detected
                            defect_names = roller_dict[roller_id]['defect_names'] + [defect_name]
                            roller_dict[roller_id]= {'defect': data , 'defect_names': defect_names}
                        else:
                            roller_dict[roller_id] = {'defect': defect_detected, 'defect_names': [defect_name]}
                

                if shared_data['bigface'] and not BIGFACE_DETECTED and len(roller_dict) > 0:

                    BIGFACE_DETECTED = True
                
                    # print("🚀 again roller dict", roller_dict)



                    # roller_id = list(roller_dict.keys())[0]
                    # defect_names = list(roller_dict.values())[0]['defect_names']
                    
                    # Get OD roller data for logging
                    roller_id = list(roller_dict.keys())[0]
                    defect_detected = list(roller_dict.values())[0]['defect']
                    defect_names = list(roller_dict.values())[0]['defect_names']
                    
                    
                   
                    try:
                        roller_type = shared_data.get('roller_type', 'Unknown')

                        defect_status = "DEFECTIVE" if defect_detected else "GOOD"
                        
                        log_od_roller_to_csv(
                            roller_id=roller_id,
                            roller_type=roller_type,
                            defect_status=defect_status,
                            defects_detected=defect_names,
                            employee_id=employee_id,
                            start_time=start_time
                        )
                        print(f"📝 OD Roller {roller_id} logged to tracking CSV")
                    except Exception as tracking_error:
                        print(f"❌ Error logging OD roller {roller_id} to tracking CSV: {tracking_error}")
                    
                    extracted_roller_id_check_bigface = int(roller_id)

                    print("DEFECT DETECTED",defect_detected)
                    print("ROLLER DICT",roller_dict)
                    first_key = list(roller_dict.keys())[0]
                    print("FIRST KEY",first_key)
                    # first_key = next(iter(head_od_shared_data))  # Get the first key
                    roller_dict.pop(first_key)  # Remove the first key-value pair
                    print("EXTRACTED ROLLER ID CHECK BIGFACE",extracted_roller_id_check_bigface)
                    print("ROLLER UPDATION DICT",roller_updation_dict)
                    if roller_updation_dict[extracted_roller_id_check_bigface] == 0 :
                        roller_queue_od.put(defect_detected)
                    del roller_updation_dict[extracted_roller_id_check_bigface]

                
                elif not shared_data['bigface']:
                    BIGFACE_DETECTED = False

        previous_od_state = current_od_state

def handle_slot_control_od(roller_queue_od, shared_data, command_queue):
    """Control slot mechanism based on second proximity sensor."""

    processing = False
    while True:
        if shared_data["od"] and not processing and not roller_queue_od.empty():
            processing = True
            if not roller_queue_od.empty():
                defect_detected = roller_queue_od.get()
                status = "❌ Defective" if defect_detected else "✅ Good"
                print(f"Slot control received roller status for od: {status}")
                command_queue.put(("reject_od" if defect_detected else "accept_od" , None))

            queue_size = roller_queue_od.qsize()
            print(f"📌 Queue size: {queue_size}, Contents: {'Empty' if queue_size == 0 else 'Not Empty'}")

        elif not shared_data["od"]:
            processing = False
            
def move_defective_frame_to_rejected(frame_path, defect_names, model_type):
    """
    Move a defective frame from captured frames to rejected folder
    
    Args:
        frame_path (str): Path to the defective frame
        defect_names (list): List of detected defect names
        model_type (str): 'bf' for BigFace or 'od' for OD
    
    Returns:
        str: Path to the moved frame in rejected folder, or None if failed
    """
    try:
        if not os.path.exists(frame_path):
            print(f"⚠️ Source frame not found: {frame_path}")
            return None
        
        # Determine target folder
        if model_type.lower() == 'bf':
            rejected_folder = "rejected_bf"
        else:
            rejected_folder = "rejected_od"
        
        # Create rejected folder if it doesn't exist
        os.makedirs(rejected_folder, exist_ok=True)
        
        # Generate new filename with defect information
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S_%f")[:-3]
        defect_summary = "_".join([d.replace(" ", "_") for d in defect_names[:3]])  # Max 3 defects in filename
        if not defect_summary:
            defect_summary = "defective"
        
        original_filename = os.path.basename(frame_path)
        name, ext = os.path.splitext(original_filename)
        
        new_filename = f"rejected_{model_type.lower()}_{timestamp}_{defect_summary}{ext}"
        rejected_path = os.path.join(rejected_folder, new_filename)
        
        # Move (copy and delete) the file
        shutil.copy2(frame_path, rejected_path)
        
        # print(f"🚫 REJECTED FRAME MOVED: {frame_path} -> {rejected_path}")
        # print(f"   Defects: {', '.join(defect_names)}")
        
        # Apply FIFO management to rejected folder (keep only 1000 images)
        manage_frame_storage(rejected_folder, max_images=1000)
        
        # Notify frontend about new rejected image (if inference tab is available)
        try:
            # This will be called by the backend, so we need to communicate with frontend
            # The frontend will pick up the latest image through its monitoring system
            pass
        except Exception as notify_error:
            print(f"⚠️ Could not notify frontend about rejected image: {notify_error}")
        
        return rejected_path
        
    except Exception as e:
        print(f"❌ Error moving defective frame to rejected folder: {e}")
        return None

def get_defect_names_from_detection(results, model_names):
    """
    Extract defect names from detection results
    
    Args:
        results: YOLO detection results
        model_names: Dictionary mapping class IDs to class names
    
    Returns:
        list: List of defect names (excluding 'roller')
    """
    try:
        defect_names = []
        
        if hasattr(results, 'boxes') and results.boxes is not None:
            for box in results.boxes:
                class_id = int(box.cls.item())
                class_name = model_names.get(class_id, f"class_{class_id}")
                
                # Only include non-roller defects
                if class_name.lower() != 'roller':
                    # Map common defect names
                    defect_mapping = {
                        'rust': 'Rust',
                        'dent': 'Dent', 
                        'damage': 'Damage',
                        'spherical_mark': 'Spherical Mark',
                        'flat_line': 'Flat Line',
                        'damage_on_end': 'Damage on End'
                    }
                    
                    mapped_name = defect_mapping.get(class_name.lower(), class_name)
                    if mapped_name not in defect_names:
                        defect_names.append(mapped_name)
        
        return defect_names
        
    except Exception as e:
        print(f"❌ Error extracting defect names: {e}")
        return ['Unknown Defect']

def manage_frame_storage(folder_path, max_images=1000):
    """
    Manage frame storage to keep only the most recent 1000 images using FIFO principle.
    
    Args:
        folder_path (str): Path to the folder containing frames
        max_images (int): Maximum number of images to keep (default: 1000)
    
    Returns:
        bool: True if cleanup was performed, False otherwise
    """
    try:
        if not os.path.exists(folder_path):
            return False
            
        # Get all jpg files in the folder
        image_files = glob.glob(os.path.join(folder_path, "*.jpg"))
        
        if len(image_files) <= max_images:
            return False  # No cleanup needed
            
        # Sort by creation time (oldest first)
        image_files.sort(key=lambda x: os.path.getctime(x))
        
        # Calculate how many files to delete
        files_to_delete = len(image_files) - max_images
        
        if files_to_delete > 0:
            # Delete the oldest files
            for i in range(files_to_delete):
                try:
                    os.remove(image_files[i])
                except Exception as e:
                    print(f"❌ Error deleting old frame {image_files[i]}: {e}")
            
            # print(f"✅ FIFO Cleanup: Deleted {files_to_delete} old frames, keeping {max_images} most recent")
            return True
            
    except Exception as e:
        print(f"❌ Error in frame storage management: {e}")
        return False

def setup_allow_all_images_folders():
    """
    Create folder structure for "Allow All Images" mode.
    
    Returns:
        tuple: (bf_folder_path, od_folder_path)
    """
    try:
        # Use folder structure manager for consistent desktop-based paths
        try:
            from folder_structure_manager import folder_manager
            bf_folder = folder_manager.get_folder_path('all_frames', 'all_bf_frames')
            od_folder = folder_manager.get_folder_path('all_frames', 'all_od_frames')
            
            # Ensure folders exist
            bf_folder.mkdir(parents=True, exist_ok=True)
            od_folder.mkdir(parents=True, exist_ok=True)
            
            bf_folder_str = str(bf_folder)
            od_folder_str = str(od_folder)
            
        except ImportError:
            # Fallback to direct desktop path if folder manager not available
            import os
            desktop_path = f"C:\\Users\\{os.getlogin()}\\Desktop"
            
            # Create main folder for all frames on desktop
            all_frames_folder = os.path.join(desktop_path, "all_frames")
            os.makedirs(all_frames_folder, exist_ok=True)
            
            # Create subfolders for BF and OD frames
            bf_folder_str = os.path.join(all_frames_folder, "all_bf_frames")
            od_folder_str = os.path.join(all_frames_folder, "all_od_frames")
            
            os.makedirs(bf_folder_str, exist_ok=True)
            os.makedirs(od_folder_str, exist_ok=True)
        
        print(f"✅ Allow All Images folders created on desktop:")
        print(f"   📁 BF: {bf_folder_str}")
        print(f"   📁 OD: {od_folder_str}")
        
        return bf_folder_str, od_folder_str
        
    except Exception as e:
        print(f"❌ Error creating Allow All Images folder structure: {e}")
        return None, None

# def save_allow_all_images_frame(frame, model_type):
#     """
#     Save frame to "Allow All Images" folder structure with no limit on storage.
    
#     Args:
#         frame: OpenCV frame to save
#         model_type: 'bf' or 'od'
    
#     Returns:
#         str: Path to saved frame, or None if failed
#     """
#     try:
#         # Get folder paths
#         bf_folder, od_folder = setup_allow_all_images_folders()
        
#         if not bf_folder or not od_folder:
#             print("❌ Failed to create Allow All Images folders")
#             return None
        
#         # Determine target folder
#         if model_type.lower() == 'bf':
#             target_folder = bf_folder
#         else:
#             target_folder = od_folder
        
#         # Generate filename with timestamp
#         timestamp = datetime.now().strftime("%Y%m%d_%H%M%S_%f")[:-3]
#         filename = f"allow_all_{model_type.lower()}_{timestamp}.jpg"
#         save_path = os.path.join(target_folder, filename)
        
#         # Save the frame
#         success = cv2.imwrite(save_path, frame)
        
#         if success:
#             print(f"📸 ALLOW ALL IMAGES: {model_type.upper()} frame saved to {save_path}")
#             # NOTE: No folder management here - unlimited storage for Allow All Images
#             return save_path
#         else:
#             print(f"❌ Failed to save Allow All Images {model_type.upper()} frame")
#             return None
            
#     except Exception as e:
#         print(f"❌ Error saving Allow All Images frame: {e}")
#         return None

def generate_frame_filename(defect_names, model_type):
    """
    Generate filename with format: DATE_TIME_DEFECTTYPE.jpg
    
    Args:
        defect_names (list): List of detected defect names
        model_type (str): 'bf' or 'od'
    
    Returns:
        str: Formatted filename
    """
    try:
        # Generate date and time
        now = datetime.now()
        date_str = now.strftime("%Y%m%d")
        time_str = now.strftime("%H%M%S_%f")[:-3]  # Include milliseconds
        
        # Process defect names
        if defect_names and len(defect_names) > 0:
            # Remove "No Defect" entries and clean up names
            valid_defects = [d for d in defect_names if d != "No Defect" and d != "No defect"]
            
            if valid_defects:
                # Take up to 3 defects and clean them
                defect_summary = "_".join([d.replace(" ", "_").lower() for d in valid_defects[:3]])
            else:
                defect_summary = "no_defect"
        else:
            defect_summary = "no_defect"
        
        # Format: DATE_TIME_DEFECTTYPE.jpg
        filename = f"{date_str}_{time_str}_{defect_summary}.jpg"
        
        return filename
        
    except Exception as e:
        print(f"❌ Error generating frame filename: {e}")
        # Fallback to timestamp-based naming
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S_%f")[:-3]  # Include milliseconds
        return f"{timestamp}_unknown_defect.jpg"

def save_frame_with_management(frame, folder_path, defect_names, model_type):
    """
    Save frame with new naming convention and manage folder size.
    
    Args:
        frame: OpenCV frame to save
        folder_path (str): Target folder path
        defect_names (list): List of detected defect names
        model_type (str): 'bf' or 'od'
    
    Returns:
        str: Path to the saved frame
    """
    try:
        # Ensure folder exists
        os.makedirs(folder_path, exist_ok=True)
        
        # Generate filename with new convention
        filename = generate_frame_filename(defect_names, model_type)
        save_path = os.path.join(folder_path, filename)
        
        # Save the frame
        success = cv2.imwrite(save_path, frame)
        
        if success:
            # print(f"📸 {model_type.upper()} Frame saved: {filename}")
            if defect_names and defect_names != ["processing"]:
                # print(f"   Defects: {', '.join(defect_names)}")
                pass
            
            # Manage folder size (keep only 1000 most recent images)
            manage_frame_storage(folder_path, max_images=1000)
            
            return save_path
        else:
            print(f"❌ Failed to save {model_type.upper()} frame: {save_path}")
            return None
            
    except Exception as e:
        print(f"❌ Error saving {model_type.upper()} frame: {e}")
        return None

def update_frame_filename_with_defects(original_path, defect_names, model_type):
    """
    Update frame filename with actual defect names after processing is complete.
    
    Args:
        original_path (str): Original frame path
        defect_names (list): List of detected defect names
        model_type (str): 'bf' or 'od'
    
    Returns:
        str: New path with updated filename, or original path if update failed
    """
    try:
        if not original_path or not os.path.exists(original_path):
            return original_path
            
        # Generate new filename with actual defects
        new_filename = generate_frame_filename(defect_names, model_type)
        folder_path = os.path.dirname(original_path)
        new_path = os.path.join(folder_path, new_filename)
        
        # Rename the file
        os.rename(original_path, new_path)
        
        # print(f"📝 Updated frame name: {os.path.basename(original_path)} → {new_filename}")
        if defect_names:
            pass
            # print(f"   Final defects: {', '.join(defect_names)}")
            
        return new_path
        
    except Exception as e:
        print(f"❌ Error updating frame filename: {e}")
        return original_path

def log_bf_inspection_session(session_id, roller_type, employee_id, start_time, end_time,
    total_inspected, total_accepted, total_rejected, rust_count, dent_count, damage_count, roller_count, acceptance_rate, session_status, high_head, low_head
):
    """Create or update a BigFace inspection session record.

    Mirrors the bf_inspection_sessions table structure shown in the database
    description.  If *session_id* already exists the row is updated; otherwise a
    new row is inserted.
    """
    try:
        from database import db_manager
        from datetime import datetime
        if not db_manager.connection or not db_manager.connection.is_connected():
            if not db_manager.connect():
                print(f"❌ Database connection failed for BF session {session_id}")
                return False

        # Derive acceptance rate if not provided
        if acceptance_rate is None and total_inspected:
            acceptance_rate = round((total_accepted / float(total_inspected)) * 100, 2)
        elif acceptance_rate is None:
            acceptance_rate = 0.0

        cursor = db_manager.connection.cursor()

        # Use ON DUPLICATE KEY UPDATE so the same function can both insert and update
        insert_query = """
        INSERT INTO bf_inspection_sessions (
            session_id, roller_type, employee_id, start_time, end_time,
            total_inspected, total_accepted, total_rejected,
            rust_count, dent_count, damage_count, roller_count,
            acceptance_rate, session_status, high_head, low_head
        ) VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
        """

        data = (session_id, roller_type, employee_id, start_time, end_time,
            total_inspected, total_accepted, total_rejected,
            rust_count, dent_count, damage_count, roller_count,
            acceptance_rate, session_status, high_head, low_head
        )

        cursor.execute(insert_query, data)
        db_manager.connection.commit()
        cursor.close()

        print(f"✅ BF inspection session logged/updated: {session_id}")
        return True

    except Exception as e:
        print(f"❌ Failed to log BF inspection session {session_id}: {e}")
        return False


def log_od_inspection_session(session_id, roller_type, employee_id, start_time, end_time,
    total_inspected, total_accepted, total_rejected, rust_count, dent_count,
    spherical_mark_count, damage_count, flat_line_count, damage_on_end_count,
    roller_count, acceptance_rate):
    """Create or update an OD inspection session record.

    Aligns with the od_inspection_sessions table structure.
    """
    try:
        from database import db_manager
        from datetime import datetime
        if not db_manager.connection or not db_manager.connection.is_connected():
            if not db_manager.connect():
                print(f"❌ Database connection failed for OD session {session_id}")
                return False

        if acceptance_rate is None and total_inspected:
            acceptance_rate = round((total_accepted / float(total_inspected)) * 100, 2)
        elif acceptance_rate is None:
            acceptance_rate = 0.0

        cursor = db_manager.connection.cursor()

        insert_query = """
        INSERT INTO od_inspection_sessions (
            session_id, roller_type, employee_id, start_time, end_time,
            total_inspected, total_accepted, total_rejected,
            rust_count, dent_count, spherical_mark_count,
            damage_count, flat_line_count, damage_on_end_count,
            roller_count, acceptance_rate
        ) VALUES (
            %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s);"""

        data = (session_id, roller_type, employee_id, start_time, end_time,
            total_inspected, total_accepted, total_rejected,
            rust_count, dent_count, spherical_mark_count,
            damage_count, flat_line_count, damage_on_end_count,
            roller_count, acceptance_rate)


        cursor.execute(insert_query, data)
        db_manager.connection.commit()
        cursor.close()

        print(f"✅ OD inspection session logged/updated: {session_id}")
        return True

    except Exception as e:
        print(f"❌ Failed to log OD inspection session {session_id}: {e}")
        return False

def log_bf_defect_details(roller_id, defect_status, status, roller_type, session_id, employee_id, defect_details):
    """Log the defect status of a roller directly to the database (no CSV)."""
    try:
        from database import db_manager
        from datetime import datetime
        
        if not db_manager.connection or not db_manager.connection.is_connected():
            if not db_manager.connect():
                print(f"❌ Database connection failed for BigFace roller {roller_id}")
                return False
        
        cursor = db_manager.connection.cursor()
        
        
        defect_details = {}
        if defect_details:
            try:
                if isinstance(defect_details, str):
                    defect_details = json.loads(defect_details) if defect_details else {}
                else:
                    defect_details = defect_details
            except (json.JSONDecodeError, TypeError):
                defect_details = {}
        
        rust_detected = 1 if defect_details.get('rust_count', 0) > 0 else 0
        dent_detected = 1 if defect_details.get('dent_count', 0) > 0 else 0
        damage_detected = 1 if defect_details.get('damage_count', 0) > 0 else 0
        high_head_detected = 1 if defect_details.get('high_head_count', 0) > 0 else 0
        low_head_detected = 1 if defect_details.get('low_head_count', 0) > 0 else 0
        roller_detected = 1 if defect_details.get('roller_count', 0) > 0 else 0
        
        defect_names_json = "[]"
        if 'defect_names' in defect_details:
            defect_names_json = json.dumps(defect_details['defect_names'])

        # Insert into bf_defect_details table
        insert_query = """
        INSERT INTO bf_defect_details (
            roller_id, session_id, employee_id, roller_type, defect_status, plc_status,
            rust_detected, dent_detected, damage_detected,
            high_head_detected, low_head_detected, roller_detected,
            defect_names_json, inspection_timestamp
        ) VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s);
        """
        cursor.execute(insert_query, (
            roller_id, session_id, employee_id, roller_type, defect_status, status,
            rust_detected, dent_detected, damage_detected,
            high_head_detected, low_head_detected, roller_detected, defect_names_json,
            datetime.now()
        ))
        
        db_manager.connection.commit()
        cursor.close()
        
        print(f"✅ BigFace data stored in database for roller {roller_id}")
        return True
        
    except Exception as e:
        print(f"❌ Database storage failed for BigFace roller {roller_id}: {e}")
        # Report database failure to popup system if available
        try:
            import __main__
            app = getattr(__main__, 'app', None)
            if app and hasattr(app, 'popup_system'):
                app.popup_system.report_database_failure("log_bf_defect_details", str(e))
        except:
            pass
        return False

def log_od_defect_details(roller_id, defect_status, status, defect_details, roller_type, session_id, employee_id):
    """Log the defect status of a roller directly to the database (no CSV)."""
    try:
        from database import db_manager
        from datetime import datetime
        import json
        
        if not db_manager.connection or not db_manager.connection.is_connected():
            if not db_manager.connect():
                print(f"❌ Database connection failed for OD roller {roller_id}")
                return False
        
        cursor = db_manager.connection.cursor()
        
        # Parse od_dictionary to extract defect counts
        defect_details = {}
        if defect_details:
            try:
                if isinstance(defect_details, str):
                    defect_details = json.loads(defect_details) if defect_details else {}
                else:
                    defect_details = defect_details
            except (json.JSONDecodeError, TypeError):
                defect_details = {}
        
        # Extract defect counts from od_dictionary
        rust_detected = 1 if defect_details.get('rust_count', 0) > 0 else 0
        dent_detected = 1 if defect_details.get('dent_count', 0) > 0 else 0
        damage_detected = 1 if defect_details.get('damage_count', 0) > 0 else 0
        spherical_mark_detected = 1 if defect_details.get('spherical_mark_count', 0) > 0 else 0
        flat_line_detected = 1 if defect_details.get('flat_line_count', 0) > 0 else 0
        damage_on_end_detected = 1 if defect_details.get('damage_on_end_count', 0) > 0 else 0
        roller_detected = 1 if defect_details.get('roller_count', 0) > 0 else 0
        
        # Convert defect_names to JSON string
        defect_names_json = "[]"
        if 'defect_names' in defect_details:
            defect_names_json = json.dumps(defect_details['defect_names'])
        
        # Insert into od_defect_details table
        insert_query = """
        INSERT INTO od_defect_details (
            roller_id, session_id, employee_id, roller_type, defect_status, plc_status,
            rust_detected, dent_detected, spherical_mark_detected, damage_detected,
            flat_line_detected, damage_on_end_detected, roller_detected,
            defect_names_json, inspection_timestamp
        ) VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
        """
        
        cursor.execute(insert_query, (
            roller_id, session_id, employee_id, roller_type, defect_status, status,
            rust_detected, dent_detected, spherical_mark_detected, damage_detected,
            flat_line_detected, damage_on_end_detected, roller_detected,
            defect_names_json, datetime.now()
        ))
        
        db_manager.connection.commit()
        cursor.close()
        
        print(f"✅ OD data stored in database for roller {roller_id}")
        return True
        
    except Exception as e:
        print(f"❌ Database storage failed for OD roller {roller_id}: {e}")
        # Report database failure to popup system if available
        try:
            import __main__
            app = getattr(__main__, 'app', None)
            if app and hasattr(app, 'popup_system'):
                app.popup_system.report_database_failure("log_od_defect_details", str(e))
        except:
            pass
        return False

def log_bf_roller_to_csv(roller_id, roller_type, defect_status, defects_detected, employee_id, start_time):
    """
    Log BF roller data to CSV file for later database update.
    
    Args:
        roller_id: Roller ID
        roller_type: Type of roller
        defect_status: "DEFECTIVE" or "GOOD"
        defects_detected: List of defect names
        employee_id: Employee ID
    """
    try:
        # 🔹 FEATURE 1: SESSION TRACKING FOLDER STRUCTURE
        # Use organized folder structure for CSV files
        try:
            from folder_structure_manager import folder_manager
            
            # Get structured path for BigFace CSV in session_tracking/bigface/
            csv_filename = folder_manager.get_session_tracking_path('bigface')
            
            # Ensure the directory exists
            import os
            os.makedirs(os.path.dirname(csv_filename), exist_ok=True)
            
            print(f"📁 Using structured BF CSV path: {csv_filename}")
        except ImportError:
            # Fallback to root directory if folder structure manager not available
            csv_filename = "session_tracking\\bigface\\bf_roller_tracking.csv"
            print(f"⚠️ Using fallback BF CSV path: {csv_filename}")
        except Exception as e:
            print(f"⚠️ Error setting up structured BF CSV path: {e}")
            csv_filename = "session_tracking\\bigface\\bf_roller_tracking.csv"
        
        # Create CSV file with headers if it doesn't exist
        if not os.path.exists(csv_filename):
            with open(csv_filename, 'w', newline='', encoding='utf-8') as csvfile:
                writer = csv.writer(csvfile)
                writer.writerow(['employee_id', 'date', 'start_time', 'roller_id', 'roller_type', 'defect_status', 'defects_detected'])

        # Append data to CSV
        with open(csv_filename, 'a', newline='', encoding='utf-8') as csvfile:
            writer = csv.writer(csvfile)
            writer.writerow([
                employee_id,
                datetime.now().strftime("%Y-%m-%d"),
                start_time,
                roller_id,
                roller_type,
                defect_status,
                json.dumps(defects_detected),  # Store as JSON string
            ])
        
        print(f"✅ BF Roller {roller_id} logged to CSV: {defect_status}")
        return True
        
    except Exception as e:
        print(f"❌ Error logging BF roller {roller_id} to CSV: {e}")
        return False

def log_od_roller_to_csv(roller_id, roller_type, defect_status, defects_detected, employee_id, start_time):
    """
    Log OD roller data to CSV file for later database update.
    
    Args:
        roller_id: Roller ID
        roller_type: Type of roller
        defect_status: "DEFECTIVE" or "GOOD"
        defects_detected: List of defect names
        employee_id: Employee ID
    """
    try:
        # 🔹 FEATURE 1: SESSION TRACKING FOLDER STRUCTURE
        # Use organized folder structure for CSV files
        try:
            from folder_structure_manager import folder_manager
            
            # Get structured path for OD CSV in session_tracking/OD/
            csv_filepath = folder_manager.get_session_tracking_path('od')
            csv_filename = csv_filepath
            
            # Ensure the directory exists
            import os
            os.makedirs(os.path.dirname(csv_filename), exist_ok=True)
            
            print(f"📁 Using structured OD CSV path: {csv_filename}")
        except ImportError:
            # Fallback to root directory if folder structure manager not available
            csv_filename = "session_tracking\\od\\od_roller_tracking.csv"
            print(f"⚠️ Using fallback OD CSV path: {csv_filename}")
        except Exception as e:
            print(f"⚠️ Error setting up structured OD CSV path: {e}")
            csv_filename = "session_tracking\\od\\od_roller_tracking.csv"
        
        # Create CSV file with headers if it doesn't exist
        if not os.path.exists(csv_filename):
            with open(csv_filename, 'w', newline='', encoding='utf-8') as csvfile:
                writer = csv.writer(csvfile)
                writer.writerow(['employee_id', 'date', 'start_time', 'roller_id', 'roller_type', 'defect_status', 'defects_detected'])
        
        # Append data to CSV
        with open(csv_filename, 'a', newline='', encoding='utf-8') as csvfile:
            writer = csv.writer(csvfile)
            writer.writerow([
                employee_id,
                datetime.now().strftime("%Y-%m-%d"),
                start_time,
                roller_id,
                roller_type,
                defect_status,
                json.dumps(defects_detected),  # Store as JSON string
            ])
        
        print(f"✅ OD Roller {roller_id} logged to CSV: {defect_status}")
        return True
        
    except Exception as e:
        print(f"❌ Error logging OD roller {roller_id} to CSV: {e}")
        return False

def update_roller_tracking_from_csv(csv_data, employee_id):
    """
    Update bf_roller_tracking table from CSV data.
    
    Args:
        csv_data: List of dictionaries containing CSV data with columns:
                 roller_type, roller_id, defect_status, defects_detected
        employee_id: Employee ID from shared_data
    """
    try:
        from database import db_manager
        
        if not db_manager.connection or not db_manager.connection.is_connected():
            if not db_manager.connect():
                print("❌ Database connection failed")
                return False

        cursor = db_manager.connection.cursor()

        # SQL query for inserting/updating bf_roller_tracking
        # FIXED: Use existing database column names (report_time, report_date)
        insert_query = """
        INSERT INTO bf_roller_tracking (
            roller_type, employee_id, report_date, start_time, end_time,
            total_inspected, total_accepted, total_rejected, total_rust, total_dent, total_damage, total_high_head, total_low_head, others
        ) VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
        """

        # Initialize defect flags as integers (0 for false, 1 for true) for each row
        total_rust = 0
        total_dent = 0
        total_damage = 0
        total_high_head = 0
        total_down_head = 0
        others = 0
        total_defective = 0
        for row in csv_data:
            # Parse defects_detected (assuming it's a JSON string of a list)
            try:
                defects = json.loads(row['defects_detected'])
                defects_set = set(defects)  # Remove duplicates
            except json.JSONDecodeError:
                print(f"❌ Invalid defects_detected format for roller_id {row['roller_id']}")
                continue
            if row['defect_status'].upper() == "DEFECTIVE":
                total_defective += 1
            # Map defects to database columns

            defect_lower = { defect.lower().replace(" ", "_") for defect in defects_set }
            if "rust" in defect_lower:
                total_rust += 1
            elif "dent" in defect_lower:
                total_dent += 1
            elif "damage" in defect_lower:
                total_damage += 1
            elif "high_head" in defect_lower:
                total_high_head += 1
            elif "down_head" in defect_lower:
                total_down_head += 1
            else:
                others += 1

        # Prepare data tuple for insertion, including roller_type and roller_id
        data = (
            csv_data[0]['roller_type'],  # roller_type from CSV is included here
            csv_data[0]['employee_id'],  # Use employee_id from CSV record, not function parameter
            csv_data[0]['date'],     # Use TIME for existing report_time column
            datetime.fromtimestamp(float(csv_data[0]['start_time'])).strftime("%H:%M:%S"),               # Use DATE for existing report_date column
            datetime.now().strftime("%H:%M:%S"),
            len(csv_data),  # total_inspected is the number of rows processed
            len(csv_data) - total_defective,  # total_accepted is total inspected minus rejected
            total_defective,
            total_rust,
            total_dent,
            total_damage,
            total_high_head,
            total_down_head,
            others
        )

        cursor.execute(insert_query, data)

        db_manager.connection.commit()
        cursor.close()
        print("✅ Successfully updated bf_roller_tracking from CSV data")
        return True

    except Exception as e:
        print(f"❌ Failed to update bf_roller_tracking: {e}")
        return False

def update_od_roller_tracking_from_csv(csv_data, employee_id):
    """
    Update od_roller_tracking table from CSV data.
    
    Args:
        csv_data: List of dictionaries containing CSV data with columns:
                 roller_type, roller_id, defect_status, defects_detected
        employee_id: Employee ID from shared_data
    """
    try:
        from database import db_manager
        
        if not db_manager.connection or not db_manager.connection.is_connected():
            if not db_manager.connect():
                print("❌ Database connection failed")
                return False

        cursor = db_manager.connection.cursor()

        # SQL query for inserting/updating od_roller_tracking
        # FIXED: Use existing database column names (report_time, report_date)
        insert_query = """
        INSERT INTO od_roller_tracking (
            roller_type, employee_id, report_date, start_time, end_time,
            total_inspected, total_accepted, total_rejected, total_rust, total_dent, total_damage, total_damage_on_end,
            total_spherical, others
        ) VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
        """

        
        print(f"🔄 Processing {len(csv_data)} OD roller records for database update...")

        # Initialize defect flags as integers (0 for false, 1 for true) for each row
        total_rust = 0
        total_dent = 0
        total_damage = 0
        total_damage_on_end = 0
        total_spherical = 0
        others = 0
        total_defective = 0
        for row in csv_data:
            
            print(f"📊 Processing OD roller: {row.get('roller_id', 'Unknown')} - {row.get('defect_status', 'Unknown')}")

            # Parse defects_detected (assuming it's a JSON string of a list)
            try:
                defects = json.loads(row['defects_detected'])
                defects_set = set(defects)  # Remove duplicates
                print(f"   🔍 Detected defects: {list(defects_set)}")
            except json.JSONDecodeError:
                print(f"❌ Invalid defects_detected format for roller_id {row['roller_id']}: {row.get('defects_detected', 'None')}")
                continue

            if row['defect_status'].upper() == "DEFECTIVE":
                total_defective += 1

            # Map defects to database columns
            defect_lower = { defect.lower().replace(" ", "_") for defect in defects_set }
            if "rust" in defect_lower:
                total_rust += 1
            elif "dent" in defect_lower:
                total_dent += 1
            elif "damage" in defect_lower:
                total_damage += 1
            elif "damage_on_end" in defect_lower:
                total_damage_on_end += 1
            elif "spherical" in defect_lower or "spherical_mark" in defect_lower:
                total_spherical += 1
            else:
                others += 1

        

        # Prepare data tuple for insertion, including roller_type and roller_id
        data = (
            csv_data[0]['roller_type'],  # roller_type from CSV is included here
            csv_data[0]['employee_id'],  # Use employee_id from CSV record, not function parameter
            csv_data[0]['date'],     # Use TIME for existing report_time column
            datetime.fromtimestamp(float(csv_data[0]['start_time'])).strftime("%H:%M:%S"),               # Use DATE for existing report_date column
            datetime.now().strftime("%H:%M:%S"),  # Use current time for end_time
            len(csv_data),  # total_inspected is the number of rows processed
            len(csv_data) - total_defective,  # total_accepted is total inspected minus rejected
            total_defective,
            total_rust,
            total_dent,
            total_damage,
            total_damage_on_end,
            total_spherical,
            others
        )

        cursor.execute(insert_query, data)


        db_manager.connection.commit()
        cursor.close()
        print("✅ Successfully updated od_roller_tracking from CSV data")
        return True

    except Exception as e:
        print(f"❌ Failed to update od_roller_tracking: {e}")
        if 'cursor' in locals():
            cursor.close()
        return False

def update_roller_tracking_to_database(shared_data):
    """
    Read CSV data and update database tables when reset button is clicked.
    This function is called during the reset process.
    """
    try:
        employee_id = shared_data.get('employee_id', 'Default')
        bf_success = False
        od_success = False
        
        # 🔹 FEATURE 1: SESSION TRACKING FOLDER STRUCTURE
        # Get structured CSV file paths
        try:
            from folder_structure_manager import folder_manager
            
            # Get structured paths for CSV files
            bf_csv_file = folder_manager.get_session_tracking_path('bigface')
            od_csv_file = folder_manager.get_session_tracking_path('od')
            
            print(f"📁 Using structured CSV paths:")
            print(f"   BF: {bf_csv_file}")
            print(f"   OD: {od_csv_file}")
        except ImportError:
            # Fallback to root directory if folder structure manager not available
            bf_csv_file = "session_tracking\\bigface\\bf_roller_tracking.csv"
            od_csv_file = "session_tracking\\od\\od_roller_tracking.csv"
            print(f"⚠️ Using fallback CSV paths (no folder structure manager)")
        except Exception as e:
            print(f"⚠️ Error getting structured CSV paths: {e}")
            bf_csv_file = "session_tracking\\bigface\\bf_roller_tracking.csv"
            od_csv_file = "session_tracking\\od\\od_roller_tracking.csv"
        
        # Process BF roller tracking CSV
        print("🔍 Checking BF CSV for data...")
        if os.path.exists(bf_csv_file):
            try:
                bf_csv_data = []
                with open(bf_csv_file, 'r', newline='', encoding='utf-8') as csvfile:
                    reader = csv.DictReader(csvfile)
                    for row in reader:
                        bf_csv_data.append(row)
                
                if bf_csv_data:
                    print(f"📊 Found {len(bf_csv_data)} BF records to migrate to database")
                    bf_success = update_roller_tracking_from_csv(bf_csv_data, employee_id)
                    if bf_success:
                        # Clear the CSV file after successful database update
                        with open(bf_csv_file, 'w', newline='', encoding='utf-8') as csvfile:
                            writer = csv.writer(csvfile)
                            writer.writerow(['employee_id', 'date', 'start_time', 'roller_id', 'roller_type', 'defect_status', 'defects_detected'])
                        print(f"✅ BF CSV file cleared after database update")
                else:
                    print("ℹ️ BF CSV file is empty - no data to migrate to database")
                    bf_success = True
                    
            except Exception as e:
                print(f"❌ Error processing BF CSV: {e}")
        else:
            print("⚠️ BF CSV file not found - no data to migrate")
            bf_success = True
        
        # Process OD roller tracking CSV
        print("🔍 Checking OD CSV for data...")
        if os.path.exists(od_csv_file):
            try:
                od_csv_data = []
                with open(od_csv_file, 'r', newline='', encoding='utf-8') as csvfile:
                    reader = csv.DictReader(csvfile)
                    for row in reader:
                        od_csv_data.append(row)
                
                if od_csv_data:
                    print(f"📊 Found {len(od_csv_data)} OD records to migrate to database")
                    od_success = update_od_roller_tracking_from_csv(od_csv_data, employee_id)
                    if od_success:
                        # Clear the CSV file after successful database update
                        with open(od_csv_file, 'w', newline='', encoding='utf-8') as csvfile:
                            writer = csv.writer(csvfile)
                            writer.writerow(['employee_id', 'date', 'start_time', 'roller_id', 'roller_type', 'defect_status', 'defects_detected'])
                        print(f"✅ OD CSV file cleared after database update")
                else:
                    print("ℹ️ OD CSV file is empty - no data to migrate to database")
                    od_success = True
                    
            except Exception as e:
                print(f"❌ Error processing OD CSV: {e}")
        else:
            print("⚠️ OD CSV file not found - no data to migrate")
            od_success = True
        
        overall_success = bf_success and od_success
        if overall_success:
            print("✅ Roller tracking data successfully updated to database")
        else:
            print("❌ Some errors occurred during database update")
            
        return overall_success
        
    except Exception as e:
        print(f"❌ Error updating roller tracking to database: {e}")
        return False

def clear_all_defect_flags(shared_data):
    """Clear all defect flags in shared_data for both BF and OD"""
    try:
        # Clear BF defect flags
        bf_defect_types = ['rust', 'dent', 'damage', 'high_head', 'down_head']
        for defect_type in bf_defect_types:
            shared_data[f'bf_defect_{defect_type}'] = False
        shared_data['bf_defect_detected'] = False
        
        # Clear OD defect flags  
        od_defect_types = ['rust', 'dent', 'damage', 'spherical_mark', 'flat_line', 'damage_on_end']
        for defect_type in od_defect_types:
            shared_data[f'od_defect_{defect_type}'] = False
        shared_data['od_defect_detected'] = False
        
        print("🧹 All defect flags cleared from shared_data")
        return True
        
    except Exception as e:
        print(f"❌ Error clearing defect flags: {e}")
        return False

def check_disk_storage():
    """
    Check available disk storage and return percentage available.
    
    Returns:
        tuple: (available_percentage, total_gb, available_gb)
    """
    try:
        # Get disk usage for the current directory
        disk_usage = shutil.disk_usage('.')
        
        total_bytes = disk_usage.total
        available_bytes = disk_usage.free
        
        total_gb = total_bytes / (1024**3)
        available_gb = available_bytes / (1024**3)
        available_percentage = (available_bytes / total_bytes) * 100
        
        return available_percentage, total_gb, available_gb
        
    except Exception as e:
        print(f"Error checking disk storage: {e}")
        return 100.0, 0.0, 0.0  # Return safe defaults