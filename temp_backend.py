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
from datetime import datetime
import glob
from multiprocessing import Array, Lock, Queue, Value, Process
from snap7.client import Client
import json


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
    """Reset all inspection counters in shared data"""
    try:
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
            print(f"📊 BigFace temp counter incremented: {shared_data['bf_temp_count']}")
            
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
            
            print(f"📊 {counter_type} incremented: {shared_data[counter_type]}, Total inspected: {shared_data['total_inspected']}")
        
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
        stats['total_accepted'] = stats['bf_accepted'] + stats['od_accepted']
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
            
        total_display = stats['bf_total_display'] + stats['od_total_display']
        if total_display > 0:
            stats['overall_acceptance_rate'] = (stats['total_accepted'] / total_display) * 100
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
    traceback.print_stack()
    print("!!! END OF TRACEBACK !!!")
    # --- END TRACEBACK ---

    plc_client = snap7.client.Client()
    try:
        # --- One-time setup ---
        print("✅ PLC Communication: Connected to PLC.")
        print("*"*100)
        print("PLC COMMUNICATION STARTED")
        print("*"*100)
        plc_client.connect(plc_ip, rack, slot)
        
        
        # Turn on Lights & Application Ready signal
        data = plc_client.db_read(db_number, 0, 3)
        set_bool(data, byte_index=1, bool_index=6, value=True)  # App Ready
        set_bool(data, byte_index=1, bool_index=7, value=True)  # Lights ON
        plc_client.db_write(db_number, 0, data)
        
        # 🎯 SYSTEM READY: Send acknowledgment and trigger UI popup
        # Set flag in shared_data to notify UI that system is ready
        try:
            import time
            # Set flag for UI to show "System Ready" popup
            shared_data['show_system_ready_popup'] = True
            shared_data['system_ready_timestamp'] = time.time()
            print("📢 SYSTEM READY: App Ready signal sent to PLC from temp_backend, UI notification triggered")
            
            # Send acknowledgment log
            print("✅ ACKNOWLEDGMENT: System Ready acknowledged from temp_backend - App is operational")
        except Exception as ack_error:
            print(f"⚠️ Error setting system ready notification from temp_backend: {ack_error}")
        
        print("✅ PLC Communication: Lights ON & Application Ready signal sent.")

        # --- Main operational loop ---
        while True:
            # 1. Read sensor data (expanded to 3 bytes to access byte index 2)
            try:
                read_data = plc_client.db_read(db_number, 0, 3)
                shared_data['bigface_presence'] = get_bool(read_data, 0, 0)
                shared_data['bigface'] = get_bool(read_data, 0, 1)
                shared_data['od'] = get_bool(read_data, 0, 2)
                shared_data['od_presence'] = get_bool(read_data, 1, 4)
                # NEW: Head classification sensor at byte index=2, bool index=2
                shared_data['head_classification_sensor'] = get_bool(read_data, 2, 2)
                
                # 🔧 NEW: Live Status Indicators Based on Offset Values
                # 1. Teeth Status Indicator (byte index=1, bool index=5)
                shared_data['teeth_status'] = get_bool(read_data, 1, 5)
                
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
                
                if plc_communication.debug_counter % 100 == 0:
                    print(f"🔍 SENSOR DEBUG: BF_Presence(0.0)={shared_data['bigface_presence']}, BF(0.1)={shared_data['bigface']}, OD(0.2)={shared_data['od']}, Head_Classification(2.2)={shared_data['head_classification_sensor']}")
                    print(f"🔧 LIVE STATUS DEBUG:")
                    print(f"   Teeth (1.5): {shared_data['teeth_status']} ({'🔴 RED' if shared_data['teeth_status'] else '🟢 GREEN'})")
                    print(f"   Mode (2.0): {shared_data['system_mode']} ({'Auto' if shared_data['system_mode'] else 'Manual'})")
                    print(f"   Ready (1.6): {shared_data['system_ready']} ({'READY' if shared_data['system_ready'] else 'NOT READY'})")
                    print(f"   Raw Inspecting (2.1): {shared_data['system_inspecting_raw']}")
                    print(f"   Final Status: {shared_data['system_status']}")
                
                # Head classification is now handled only by the real sensor at byte index=2, bool index=2
                    
            except Exception as e:
                print(f"PLC Communication: Error reading sensors: {e} ⚠")
                time.sleep(1) # Avoid rapid-fire errors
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
            
            time.sleep(0.05)  # 50ms cycle time

    except Exception as e:
        print(f"PLC Communication: A critical error occurred: {e} ⚠")
        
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
        print("PLC Action: ACCEPT slot triggered.")




        time.sleep(0.1)
        # Reset
        if byte_index == 1 and bool_index == 0:

            while True:
                data = plc_client.read_area(Areas.DB, db_number, 0, 3)
                is_set = get_bool(data, byte_index=0,bool_index=4)
                if is_set:
                    print("PLC ACK RECEIVED FOR ACCEPT BF SLOT")
                    # CODE FOR COUNTING THE NUMBER OF BF ROLLERS ACCEPTED
                    shared_data['bf_accepted'] += 1
                    shared_data['total_inspected'] += 1
                    print(f"📊 BF Accepted: {shared_data['bf_accepted']}, Total Inspected: {shared_data['total_inspected']}")
                    set_bool(data, byte_index=byte_index, bool_index=bool_index, value=False)
                    plc_client.write_area(Areas.DB, db_number, 0, data)
                    print("PLC Action: BF ACCEPT slot reset.")
                    break
                time.sleep(0.1)
        else:
            while True:
                data = plc_client.read_area(Areas.DB, db_number, 0, 3)
                is_set = get_bool(data, byte_index=0,bool_index=5)
                if is_set:
                    print("PLC ACK RECEIVED FOR ACCEPT OD SLOT")
                    # CODE FOR COUNTING THE NUMBER OF OD ROLLERS ACCEPTED
                    shared_data['od_accepted'] += 1
                    print(f"📊 OD Accepted: {shared_data['od_accepted']}, Total Inspected: {shared_data['total_inspected']}")
                    set_bool(data, byte_index=byte_index, bool_index=bool_index, value=False)
                    plc_client.write_area(Areas.DB, db_number, 0, data)
                    print("PLC Action: OD ACCEPT slot reset.")
                    break
                time.sleep(0.1)
        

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

        
        time.sleep(0.1)
        # Reset
        if byte_index == 1 and bool_index == 1:

            while True:
                data = plc_client.read_area(Areas.DB, db_number, 0, 3)
                is_set = get_bool(data, byte_index=0,bool_index=4)
                if is_set:
                    print("PLC Action: bf REJECT slot triggered.")
                    print("PLC ACK RECEIVED FOR REJECT BF SLOT")
                    # CODE FOR COUNTING THE NUMBER OF BF ROLLERS REJECTED
                    shared_data['bf_rejected'] += 1
                    print(f"📊 BF Rejected: {shared_data['bf_rejected']}")
                    shared_data['total_inspected'] += 1
                    print(f"📊 Total Inspected: {shared_data['total_inspected']}")
                    print(f"📊 BF Rejected: {shared_data['bf_rejected']}, Total Inspected: {shared_data['total_inspected']}")
                    set_bool(data, byte_index=byte_index, bool_index=bool_index, value=False)
                    plc_client.write_area(Areas.DB, db_number, 0, data)
                    print("PLC Action: BF REJCT slot reset.")
                    break
                time.sleep(0.1)
        else:
            while True:
                data = plc_client.read_area(Areas.DB, db_number, 0, 3)
                is_set = get_bool(data, byte_index=0,bool_index=5)
                if is_set:
                    print("PLC ACK RECEIVED FOR REJECT OD SLOT")
                    print("PLC Action: OD REJECT slot triggered.")
                    # CODE FOR COUNTING THE NUMBER OF OD ROLLERS REJECTED
                    shared_data['od_rejected'] += 1
                    print(f"📊 OD Rejected: {shared_data['od_rejected']}, Total Inspected: {shared_data['total_inspected']}")
                    set_bool(data, byte_index=byte_index, bool_index=bool_index, value=False)
                    plc_client.write_area(Areas.DB, db_number, 0, data)
                    print("PLC Action: OD REJECT slot reset.")
                    break
                time.sleep(0.1)
        

        # Reset

    except Exception as e:
        print(f"PLC Action: Error triggering REJECT slot: {e} ⚠️")

def capture_frames_bigface(shared_frame_bigface, frame_lock_bigface,frame_shape):
    """Continuously capture frames from the camera."""
    print("Starting frame capture...")
    cap = cv2.VideoCapture(0)
    cap.set(cv2.CAP_PROP_FRAME_WIDTH, 1280)
    cap.set(cv2.CAP_PROP_FRAME_HEIGHT, 960)

    if not cap.isOpened():
        print("Failed to open camera.")
        sys.exit(1)

    while True:
        ret, frame = cap.read()
        if ret:
            with frame_lock_bigface:
                np_frame = np.frombuffer(shared_frame_bigface.get_obj(), dtype=np.uint8).reshape(frame_shape)
                np.copyto(np_frame, frame)
        else:
            print("Failed to capture frame.")
            time.sleep(0.1)


        
def process_rollers_head_classification(shared_frame_bigface, frame_lock_bigface, shared_data, frame_shape, shared_annotated_bigface, annotated_frame_lock_bigface):
    """
    Head classification processing triggered by sensor at byte index=2, bool index=2
    This function processes frames specifically for head classification when the head classification sensor is triggered.
    Captures ONE frame per roller and saves to captured_head_frames folder.
    """
    
    # Create head classification frames folder
    head_frames_folder = "captured_head_frames"
    os.makedirs(head_frames_folder, exist_ok=True)
    print(f"📁 HEAD CLASSIFICATION: Created folder {head_frames_folder}")
    
    # Initialize head classification system
    head_classifier = None
    try:
        from head_classification import HeadClassifier
        head_classifier = HeadClassifier()
        print("🎯 HEAD CLASSIFICATION PROCESSOR: Initialized for sensor byte index=2, bool index=2")
        print("🎯 HEAD CLASSIFICATION PROCESSOR: Will save ONE frame per roller to captured_head_frames folder")
    except Exception as e:
        print(f"⚠️ HEAD CLASSIFICATION PROCESSOR: Failed to initialize - {e}")
        return
    
    # State tracking
    previous_head_sensor_state = False
    head_classification_results = {}  # Store results by roller ID
    roller_id_counter = 0
    
    while True:
        current_head_sensor_state = shared_data.get("head_classification_sensor", False)
        
        # Use only the real sensor at byte index=2, bool index=2
        head_sensor_triggered = current_head_sensor_state
        
        # Debug: Show sensor states periodically
        if not hasattr(process_rollers_head_classification, 'debug_counter'):
            process_rollers_head_classification.debug_counter = 0
        process_rollers_head_classification.debug_counter += 1
        
        if process_rollers_head_classification.debug_counter % 200 == 0:
            print(f"🎯 HEAD CLASSIFICATION DEBUG: Sensor(2.2)={current_head_sensor_state}, Triggered={head_sensor_triggered}")
        
        # Check if head classification sensor is triggered (byte index=2, bool index=2)
        if head_sensor_triggered and not previous_head_sensor_state:
            print(f"🎯 HEAD CLASSIFICATION SENSOR (2.2): TRIGGERED! Full BF view detected...")
            print(f"🎯 HEAD CLASSIFICATION: Sensor guarantees full BF - capturing ONE frame for head classification")
            print(f"🎯 HEAD CLASSIFICATION: Frame will be saved to captured_head_frames folder")
            
            # New head classification trigger detected
            roller_id_counter += 1
            print(f"🎯 HEAD CLASSIFICATION: Assigned Roller ID {roller_id_counter} for head classification processing")
            time.sleep(0.05)
            # Process the current frame for head classification
            with frame_lock_bigface:
                np_frame = np.frombuffer(shared_frame_bigface.get_obj(), dtype=np.uint8).reshape(frame_shape)
                frame_copy = np_frame.copy()
                
            if frame_copy is not None and frame_copy.size > 0:
                print(f"🎯 HEAD CLASSIFICATION: Processing frame for roller {roller_id_counter}")
                
                # Process frame directly - no need to check confidence since sensor 2.2 guarantees full BF view
                print(f"🎯 HEAD CLASSIFICATION: Sensor offset 2.2 detected full BF view - processing existing frame")
                print(f"🎯 HEAD CLASSIFICATION: Using frame already captured by sensor 0.0 - no additional file storage needed")
                
                # Detect circles and calculate distance directly on the existing frame
                circles_detected, roller_center_x, roller_center_y, x_outer, y_outer, r_outer, x_inner, y_inner, r_inner = head_classifier.detect_circles(frame_copy)
                
                if circles_detected:
                    print(f"🎯 HEAD CLASSIFICATION: Circles detected for roller {roller_id_counter}")
                    print(f"🎯 HEAD CLASSIFICATION: Roller center at ({roller_center_x}, {roller_center_y})")
                    
                    # Calculate distance
                    distance_mm = head_classifier.calculate_distance_between_circles(
                        x_outer, y_outer, r_outer, x_inner, y_inner, r_inner
                    )
                    
                    # ------------------------------------------------------------------
                    # Retrieve the latest distance thresholds from the database and make
                    # sure our HeadClassifier instance is using up-to-date values before
                    # performing the classification. This guarantees that each frame is
                    # classified against the correct min/max bounds configured in
                    # roller_informations.
                    # ------------------------------------------------------------------
                    try:
                        latest_min, latest_max = get_roller_distance_parameters()
                        head_classifier.update_thresholds(latest_min, latest_max)
                    except Exception as db_sync_err:
                        print(f"⚠️ Head-classification threshold sync failed: {db_sync_err}")
                    
                    # Classify head type
                    head_type = head_classifier.classify_head_type(distance_mm)
                    head_type_defective = head_type in ["High Head", "Down Head"]
                    
                    print(f"🎯 HEAD CLASSIFICATION: Roller {roller_id_counter} - Distance: {distance_mm:.2f}mm, Head Type: {head_type}, Defective: {head_type_defective}")
                    
                    # Store head classification results with enhanced information
                    head_classification_results[roller_id_counter] = {
                        'head_type': head_type,
                        'distance_mm': distance_mm,
                        'defective': head_type_defective,
                        'circles_detected': True,
                        'roller_id': roller_id_counter,
                        'roller_center': (roller_center_x, roller_center_y),
                        'circle_params': {
                            'roller_center_x': roller_center_x,
                            'roller_center_y': roller_center_y,
                            'x_outer': x_outer,
                            'y_outer': y_outer,
                            'r_outer': r_outer,
                            'x_inner': x_inner,
                            'y_inner': y_inner,
                            'r_inner': r_inner
                        }
                    }
                    
                    # Add sensor 2.2 trigger indicator for enhanced display
                    head_classification_results[roller_id_counter]['sensor_2_2_triggered'] = True
                    head_classification_results[roller_id_counter]['timestamp'] = datetime.now().strftime("%Y%m%d_%H%M%S_%f")[:-3]  # Include milliseconds
                    
                    # Create annotated frame for head classification
                    annotated_frame = frame_copy.copy()
                    
                    # Draw circles on the annotated frame using ROLLER CENTER as common origin
                    cv2.circle(annotated_frame, (roller_center_x, roller_center_y), r_outer, (0, 255, 0), 4)  # Green outer circle from roller center
                    cv2.circle(annotated_frame, (roller_center_x, roller_center_y), r_inner, (0, 0, 255), 4)  # Red inner circle from roller center
                    
                    # Add roller center point for better visibility (yellow)
                    cv2.circle(annotated_frame, (roller_center_x, roller_center_y), 8, (0, 255, 255), -1)  # Yellow roller center point
                    cv2.circle(annotated_frame, (roller_center_x, roller_center_y), 8, (0, 0, 0), 2)  # Black border
                    
                    # Draw measurement lines from roller center to show both radii
                    cv2.line(annotated_frame, (roller_center_x, roller_center_y), (roller_center_x + r_outer, roller_center_y), (0, 255, 0), 2)  # Green radius line
                    cv2.line(annotated_frame, (roller_center_x, roller_center_y), (roller_center_x + r_inner, roller_center_y), (0, 0, 255), 2)  # Red radius line
                    
                    # Add clean display format as requested - bottom-right corner only
                    font = cv2.FONT_HERSHEY_SIMPLEX
                    font_scale = 0.8
                    font_thickness = 2
                    line_spacing = 30
                    
                    # Bottom-right corner: All metadata in specified format and colors
                    # Calculate text sizes for proper positioning
                    roller_id_text = f"ROLLER ID: {roller_id_counter}"
                    distance_text = f"Distance: {distance_mm:.2f} mm"
                    head_type_text = f"Head Type: {head_type}"
                    
                    # Get maximum text width to align all text properly
                    roller_id_size = cv2.getTextSize(roller_id_text, font, font_scale, font_thickness)[0]
                    distance_size = cv2.getTextSize(distance_text, font, font_scale, font_thickness)[0]
                    head_type_size = cv2.getTextSize(head_type_text, font, font_scale, font_thickness)[0]
                    
                    max_width = max(roller_id_size[0], distance_size[0], head_type_size[0])
                    text_height = roller_id_size[1]
                    
                    # Calculate position for right alignment
                    right_x = annotated_frame.shape[1] - max_width - 20
                    right_y_start = annotated_frame.shape[0] - 100
                    
                    # Draw background rectangle for all three lines
                    cv2.rectangle(annotated_frame, 
                                (right_x - 10, right_y_start - 20),
                                (right_x + max_width + 10, right_y_start + 75),
                                (0, 0, 0), -1)
                    
                    # ROLLER ID line - Yellow color
                    cv2.putText(annotated_frame, roller_id_text, (right_x, right_y_start), 
                               font, font_scale, (0, 255, 255), font_thickness)  # Yellow (BGR: 0, 255, 255)
                    
                    # Distance line - Green color
                    cv2.putText(annotated_frame, distance_text, (right_x, right_y_start + line_spacing), 
                               font, font_scale, (0, 255, 0), font_thickness)  # Green (BGR: 0, 255, 0)
                    
                    # Head Type line - Red color
                    cv2.putText(annotated_frame, head_type_text, (right_x, right_y_start + 2 * line_spacing), 
                               font, font_scale, (0, 0, 255), font_thickness)  # Red (BGR: 0, 0, 255)
                    
                    # Head classification results are stored separately and don't update the BigFace display
                    # BigFace display shows only AI model defect detection results
                    
                    # Store results in shared data for coordination with defect detection
                    shared_data[f'head_classification_result_{roller_id_counter}'] = head_classification_results[roller_id_counter]
                    
                    # Save frame to captured_head_frames folder
                    try:
                        # Ensure folder exists
                        if not os.path.exists(head_frames_folder):
                            os.makedirs(head_frames_folder, exist_ok=True)
                            print(f"📁 HEAD CLASSIFICATION: Created missing folder {head_frames_folder}")
                        
                        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S_%f")[:-3]  # Include milliseconds
                        head_frame_filename = f"head_classification_{timestamp}_roller_{roller_id_counter}_{head_type.lower().replace(' ', '_')}.jpg"
                        head_frame_path = os.path.join(head_frames_folder, head_frame_filename)
                        
                        print(f"🔍 HEAD CLASSIFICATION DEBUG: Attempting to save frame...")
                        print(f"   - Folder: {head_frames_folder}")
                        print(f"   - Filename: {head_frame_filename}")
                        print(f"   - Full path: {head_frame_path}")
                        print(f"   - Frame shape: {annotated_frame.shape}")
                        print(f"   - Frame type: {type(annotated_frame)}")
                        
                        # Save the frame
                        success = cv2.imwrite(head_frame_path, annotated_frame)
                        
                        if success:
                            print(f"✅ HEAD CLASSIFICATION: Frame saved successfully to {head_frame_path}")
                            
                            # Verify file was actually created
                            if os.path.exists(head_frame_path):
                                file_size = os.path.getsize(head_frame_path)
                                print(f"✅ HEAD CLASSIFICATION: File verified, size: {file_size} bytes")
                            else:
                                print(f"❌ HEAD CLASSIFICATION: File not found after save!")
                                
                            # Apply frame management to head classification folder
                            manage_frame_storage(head_frames_folder, max_images=1000)
                        else:
                            print(f"❌ HEAD CLASSIFICATION: cv2.imwrite returned False for {head_frame_path}")
                        
                    except Exception as save_error:
                        print(f"❌ HEAD CLASSIFICATION: Error saving frame - {save_error}")
                        import traceback
                        print(f"❌ HEAD CLASSIFICATION: Full traceback: {traceback.format_exc()}")
                    
                    print(f"🎯 HEAD CLASSIFICATION RESULT: Roller {roller_id_counter} - {head_type} (Distance: {distance_mm:.2f}mm)")
                    print(f"🎯 HEAD CLASSIFICATION: {'DEFECTIVE' if head_type_defective else 'ACCEPTABLE'} - Based on sensor 2.2 detection")
                    print(f"🎯 HEAD CLASSIFICATION: Frame saved to captured_head_frames folder")
                    
                else:
                    print(f"🎯 HEAD CLASSIFICATION: No circles detected for roller {roller_id_counter}")
                    # Store negative result and save frame for analysis
                    head_classification_results[roller_id_counter] = {
                        'head_type': 'Unknown',
                        'distance_mm': 0.0,
                        'defective': False,
                        'circles_detected': False,
                        'sensor_2_2_triggered': True,
                        'timestamp': datetime.now().strftime("%Y%m%d_%H%M%S_%f")[:-3]  # Include milliseconds
                    }
                    shared_data[f'head_classification_result_{roller_id_counter}'] = head_classification_results[roller_id_counter]
                    
                    # Save frame even when no circles detected for analysis
                    try:
                        # Ensure folder exists
                        if not os.path.exists(head_frames_folder):
                            os.makedirs(head_frames_folder, exist_ok=True)
                            print(f"📁 HEAD CLASSIFICATION: Created missing folder {head_frames_folder}")
                        
                        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S_%f")[:-3]  # Include milliseconds
                        head_frame_filename = f"head_classification_{timestamp}_roller_{roller_id_counter}_no_circles.jpg"
                        head_frame_path = os.path.join(head_frames_folder, head_frame_filename)
                        
                        print(f"🔍 HEAD CLASSIFICATION DEBUG (No Circles): Attempting to save frame...")
                        print(f"   - Folder: {head_frames_folder}")
                        print(f"   - Filename: {head_frame_filename}")
                        print(f"   - Full path: {head_frame_path}")
                        print(f"   - Frame shape: {frame_copy.shape}")
                        print(f"   - Frame type: {type(frame_copy)}")
                        
                        # Save the frame
                        success = cv2.imwrite(head_frame_path, frame_copy)
                        
                        if success:
                            print(f"✅ HEAD CLASSIFICATION: No circles frame saved successfully to {head_frame_path}")
                            
                            # Verify file was actually created
                            if os.path.exists(head_frame_path):
                                file_size = os.path.getsize(head_frame_path)
                                print(f"✅ HEAD CLASSIFICATION: File verified, size: {file_size} bytes")
                            else:
                                print(f"❌ HEAD CLASSIFICATION: File not found after save!")
                                
                            # Apply frame management to head classification folder
                            manage_frame_storage(head_frames_folder, max_images=1000)
                        else:
                            print(f"❌ HEAD CLASSIFICATION: cv2.imwrite returned False for {head_frame_path}")
                        
                    except Exception as save_error:
                        print(f"❌ HEAD CLASSIFICATION: Error saving no circles frame - {save_error}")
                        import traceback
                        print(f"❌ HEAD CLASSIFICATION: Full traceback: {traceback.format_exc()}")
                    
            else:
                print(f"🎯 HEAD CLASSIFICATION: Invalid frame for roller {roller_id_counter} - skipping processing")
                # Store error result and log the issue
                head_classification_results[roller_id_counter] = {
                    'head_type': 'Error',
                    'distance_mm': 0.0,
                    'defective': False,
                    'circles_detected': False,
                    'sensor_2_2_triggered': True,
                    'timestamp': datetime.now().strftime("%Y%m%d_%H%M%S_%f")[:-3]  # Include milliseconds
                }
                shared_data[f'head_classification_result_{roller_id_counter}'] = head_classification_results[roller_id_counter]
                
                # Log error in head classification folder
                try:
                    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S_%f")[:-3]  # Include milliseconds
                    error_log_path = os.path.join(head_frames_folder, f"head_classification_error_{timestamp}_roller_{roller_id_counter}.txt")
                    with open(error_log_path, 'w') as f:
                        f.write(f"Head Classification Error\n")
                        f.write(f"Timestamp: {timestamp}\n")
                        f.write(f"Roller ID: {roller_id_counter}\n")
                        f.write(f"Error: Invalid frame for processing\n")
                        f.write(f"Sensor 2.2 triggered: True\n")
                    print(f"📝 HEAD CLASSIFICATION: Error logged to {error_log_path}")
                except Exception as log_error:
                    print(f"❌ HEAD CLASSIFICATION: Error logging failed - {log_error}")
        
        # Update state
        previous_head_sensor_state = head_sensor_triggered
        
        # Small delay to prevent excessive CPU usage
        time.sleep(0.01)

def process_rollers_bigface(shared_frame_bigface, frame_lock_bigface, roller_queue_bigface, model_bigface, proximity_count_bigface, roller_updation_dict, queue_lock, shared_data, frame_shape, shared_annotated_bigface, annotated_frame_lock_bigface):
    """Process frames for YOLO inference with integrated classification logic."""
    detected_folder = "captured_bigface_frames" 
    os.makedirs(detected_folder, exist_ok=True)
    model = YOLO(r"C:\Users\NBC\Desktop\WELVISION-Project\FEBRUARY-13-ENDGAME\mainsrc\NewModels\BF_br.pt").to("cuda")
    
    # Initialize classification system
    from roller_classification_logic import classification_engine
    from head_classification import HeadClassifier
    
    # Initialize head classifier for distance measurement
    head_classifier = HeadClassifier()
    print("🎯 INTEGRATED BF PROCESSING: Classification system initialized")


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
        
        results = model.predict(black_frame, device=0, conf=0.5, verbose=False)
        print("Black image YOLO processing for bigface complete.")
    except Exception as e:
        print(f"Error during YOLO inference on black image: {e}")

    # BigFace processing - AI model defect detection only
    # Head classification is handled separately by dedicated processor using sensor 2.2

    bf_triggered = False
    previous_bf_state = False
    frame_number = 0  # Initialize frame number
    roller_id_counter = 0  # Initialize roller ID counter
    roller_dict = {}
    OD_PRESENCE = False
    
    while True:
        current_bf_state = shared_data["bigface_presence"]

        if current_bf_state and not previous_bf_state:

            bf_triggered = True
            roller_id_counter += 1
            
            roller_dict[roller_id_counter] = {
                'defect': False , 
                'defect_names': [],
                'rust_count': 0,
                'dent_count': 0,
                'damage_count': 0,
                'high_head_count': 0,
                'low_head_count': 0,
                'roller_count': 0,
            }

            print(f"\n🎯 BF New roller detected! Assigned Roller ID: {roller_id_counter} , in frame number : {frame_number + 1}")

            
        if bf_triggered:

            with frame_lock_bigface:
                np_frame = np.frombuffer(shared_frame_bigface.get_obj(), dtype=np.uint8).reshape(frame_shape)
                frame = np_frame.copy()

            proximity_count_bigface.value += 1
            pc = proximity_count_bigface.value

            # defect_class_index = next((key for key, value in model_bigface.names.items() if value == 'damage'), None)
            # if defect_class_index is None:
            #     print("Defect class 'damage' not found in model.")
            #     continue
            # Get dynamic confidence threshold from shared_data (set by model preview tab)
            bf_conf = shared_data.get('bf_conf_threshold', 0.25)
            # Only print confidence change when it's different from default or first run
            if not hasattr(process_rollers_bigface, '_last_bf_conf') or process_rollers_bigface._last_bf_conf != bf_conf:
                print(f"🎯 BF using dynamic confidence: {bf_conf:.3f} ({bf_conf*100:.1f}%)")
                process_rollers_bigface._last_bf_conf = bf_conf
            
            roller_class_index = next((key for key, value in model_bigface.names.items() if value == 'roller'), None)

            results = model.predict(frame, device=0, conf=bf_conf)

            boxes = results[0].boxes
                    

            if roller_class_index is None:
                print("Roller class not found in model.")
                return
            

            detections = [
                    ("roller" if int(box[-1]) == roller_class_index else "defect", int(box[0]), int(box[1]), int(box[2]), int(box[3]), int(box[-1]) , float(box[-2]) )
                    for box in results[0].boxes.data
                ] if results and results[0].boxes.data is not None else []

            detections = sorted(detections, key=lambda x: x[1])  # Sort by x-coordinate

            # Check if we should save frames for "Allow All Images" mode
            should_save_frame = len(detections) > 0 or shared_data.get('allow_all_images', False)
            
            if should_save_frame:
                    
                    frame_number += 1
                    annotated_frame = results[0].plot()
                    
                    # BigFace processing - AI model defect detection only
                    # Head classification is handled separately by sensor 2.2
                    
                    # Check if "Allow All Images" mode is enabled
                    if shared_data.get('allow_all_images', False):
                        print(f"🔄 ALLOW ALL IMAGES: Saving BF frame (detections: {len(detections)})")
                        # Save ALL frames to dedicated Allow All Images folder with no limit
                        save_path = save_allow_all_images_frame(annotated_frame, 'bf')
                    else:
                        # Save frame with temporary name first (will be updated after processing)
                        save_path = save_frame_with_management(annotated_frame, detected_folder, ["processing"], 'bf')
                    
                    if not save_path:
                        print("❌ Failed to save BigFace frame with new system, falling back to old method")
                        save_path = f"{detected_folder}/frame{frame_number}.jpg"
                        cv2.imwrite(save_path, annotated_frame)

                    with annotated_frame_lock_bigface:
                        np_annotated = np.frombuffer(shared_annotated_bigface.get_obj(), dtype=np.uint8).reshape(frame_shape)
                        np.copyto(np_annotated, annotated_frame)    

                    roller_only_sorted = [detection for detection in detections if detection[0] == "roller"]
                    # Remove high confidence filtering - use all detected rollers
                    defect_only_sorted = [detection for detection in detections if detection[0] == "defect"]

                    # Track if this frame has defects for rejected frames system
                    frame_has_defects = False
                    frame_defect_names = []

                    # 🔧 FIX: Reset BF defect flags only when actually processing detections
                    # Don't reset every frame to prevent blinking
                    frame_has_bf_defects = False
                    
                    # Process all detected rollers without confidence filtering
                    if roller_only_sorted:
                        print(f"🎯 BF: Processing {len(roller_only_sorted)} detected rollers...")
                        
                        for detection in defect_only_sorted:
                            roller_id = point_inside(detection[1:5] , roller_only_sorted , roller_id_counter)

                            if roller_id == 0:
                                continue

                            defect_detected =  False if roller_id == 0 else True

                            defect_name = "No Defect" if not defect_detected else model.names[detection[5]]

                            # Track defects for rejected frames system
                            if defect_detected:
                                frame_has_defects = True
                                if defect_name not in frame_defect_names:
                                    frame_defect_names.append(defect_name)

                            if roller_id in roller_dict:
                                if defect_detected:
                                    roller_dict[roller_id]['defect'] |= defect_detected  # OR logic
                                    roller_dict[roller_id]['defect_names'].append(defect_name)
                                    if 'rust' in roller_dict[roller_id]['defect_names']:
                                        roller_dict[roller_id]['rust_count'] += 1
                                    if 'dent' in roller_dict[roller_id]['defect_names']:
                                        roller_dict[roller_id]['dent_count'] += 1   
                                    if 'damage' in roller_dict[roller_id]['defect_names']:
                                        roller_dict[roller_id]['damage_count'] += 1
                                    roller_dict[roller_id]['roller_count'] += 1
                            else:
                                roller_dict[roller_id] = {
                                    'defect': defect_detected, 
                                    'defect_names': [defect_name],
                                    'rust_count': 0,
                                    'dent_count': 0,
                                    'damage_count': 0,
                                    'roller_count': 0
                                }
                            
                            # 🔧 FIX: Track defects for this frame (will update shared_data at end)
                            if defect_detected:
                                frame_has_bf_defects = True
                                shared_data[f'bf_defect_{defect_name.lower()}'] = True
                                print(f"🔴 BF DEFECT TRACKED: {defect_name} = TRUE")
                    else:
                        print(f"🎯 BF: No high confidence rollers (>0.90) found, skipping distance calculation...")
                    
                    # Collect all final defects for filename update
                    final_defects = []
                    
                    # Handle "Allow All Images" mode
                    if shared_data.get('allow_all_images', False):
                        final_defects = ["allow_all_images"]
                        print("🔄 ALLOW ALL IMAGES: BF frame marked as allow_all_images")
                        # Skip filename update for Allow All Images mode (already saved with proper name)
                    else:
                        # Add regular defects
                        if frame_defect_names:
                            final_defects.extend(frame_defect_names)
                        
                        # If no defects found, mark as no_defect
                        if not final_defects:
                            final_defects = ["no_defect"]
                        
                        # Update filename with actual defects (only for normal processing)
                        save_path = update_frame_filename_with_defects(save_path, final_defects, 'bf')
                    
                    # Move defective frames to rejected folder (but not for allow_all_images mode)
                    if frame_has_defects and frame_defect_names and not shared_data.get('allow_all_images', False):
                        try:
                            rejected_path = move_defective_frame_to_rejected(save_path, frame_defect_names, 'bf')
                            if rejected_path:
                                print(f"🚫 BF DEFECTIVE FRAME MOVED TO REJECTED: {rejected_path}")
                                print(f"   Frame defects: {', '.join(frame_defect_names)}")
                        except Exception as e:
                            print(f"❌ Error moving BF defective frame to rejected folder: {e}")
                    
                    # 🔧 FIX: Update shared_data with final BF defect status (prevents blinking)
                    shared_data['bf_defect_detected'] = frame_has_bf_defects
                    if frame_has_bf_defects:
                        print(f"🔴 BF FINAL STATUS: Defects detected in frame")
                    else:
                        print(f"🟢 BF FINAL STATUS: No defects detected in frame")
                        # Clear individual defect flags when no defects detected
                        defect_keys_to_clear = [key for key in shared_data.keys() if key.startswith('bf_defect_') and key != 'bf_defect_detected']
                        for key in defect_keys_to_clear:
                            shared_data[key] = False
                    
            if shared_data['od_presence'] and not OD_PRESENCE and len(roller_dict) > 0:
                
                print("OD PRESENCE DETECTED")
                OD_PRESENCE = True
                print()
                print("🚀 again roller dict BF", roller_dict)

                # Get the first roller's data
                first_roller_data = list(roller_dict.values())[0]
                roller_id = list(roller_dict.keys())[0]
                
                # Prepare detection data for classification
                detections = []
                for defect_name in first_roller_data['defect_names']:
                    if defect_name != "No defect":
                        detections.append({
                            'class_name': defect_name,
                            'confidence': 0.8  # Default confidence for detected defects
                        })
                
                # Get head classification data if available
                head_classification_key = f'head_classification_result_{roller_id}'
                head_classification = shared_data.get(head_classification_key, {})
                distance_mm = head_classification.get('distance_mm', 0.0)
                
                # If no head classification data available, perform head classification
                if distance_mm == 0.0:
                    print("🎯 INTEGRATED CLASSIFICATION: No head classification data, performing measurement...")
                    # Use the current frame to measure distance
                    with frame_lock_bigface:
                        np_frame = np.frombuffer(shared_frame_bigface.get_obj(), dtype=np.uint8).reshape(frame_shape)
                        current_frame = np_frame.copy()
                    
                    # Detect circles and calculate distance
                    circles_detected, roller_center_x, roller_center_y, x_outer, y_outer, r_outer, x_inner, y_inner, r_inner = head_classifier.detect_circles(current_frame)
                    
                    if circles_detected:
                        distance_mm = head_classifier.calculate_distance_between_circles(
                            x_outer, y_outer, r_outer, x_inner, y_inner, r_inner
                        )
                        print(f"🎯 INTEGRATED CLASSIFICATION: Measured distance: {distance_mm:.2f}mm")
                    else:
                        print("⚠️ INTEGRATED CLASSIFICATION: No circles detected, using default distance")
                        distance_mm = 45.0  # Default distance within normal range
                
                # Get Min/Max Distance from roller data for classification
                min_distance, max_distance = get_roller_distance_parameters()
                
                # Classify head type based on distance
                if distance_mm < min_distance:
                    head_type = "High Head"
                    has_head_defect = True
                elif distance_mm > max_distance:
                    head_type = "Down Head"
                    has_head_defect = True
                else:
                    head_type = "Normal"
                    has_head_defect = False
                
                # Determine if surface defects are present
                has_surface_defects = len(detections) > 0
                if has_head_defect:
                    if head_type == "High Head":
                        roller_dict[roller_id]['high_head_count'] = 1
                    elif head_type == "Down Head":
                        roller_dict[roller_id]['low_head_count'] = 1
                
                # Apply decision logic table
                if has_head_defect and not has_surface_defects:
                    # High/Down Head + No Defect = REJECT
                    final_decision = "REJECT"
                    decision_reason = f"Head defect detected: {head_type}"
                elif has_head_defect and has_surface_defects:
                    # High/Down Head + Defect = REJECT
                    final_decision = "REJECT"
                    decision_reason = f"Head defect ({head_type}) and surface defects detected"
                elif not has_head_defect and not has_surface_defects:
                    # Normal + No Defect = ACCEPT
                    final_decision = "ACCEPT"
                    decision_reason = "No defects detected"
                else:
                    # Normal + Defect = REJECT
                    final_decision = "REJECT"
                    decision_reason = "Surface defects detected"
                
                
                # Log the comprehensive decision
                print(f"🎯 INTEGRATED CLASSIFICATION DECISION:")
                print(f"   Roller ID: {roller_id}")
                print(f"   Distance: {distance_mm:.2f}mm (Min: {min_distance}, Max: {max_distance})")
                print(f"   Head Type: {head_type}")
                print(f"   Surface Defects: {[d['class_name'] for d in detections]}")
                print(f"   Head Defective: {has_head_defect}")
                print(f"   Surface Defective: {has_surface_defects}")
                print(f"   Final Decision: {final_decision}")
                print(f"   Reason: {decision_reason}")
                
                # Store classification result in shared data for UI updates
                shared_data['bf_accept_reject_decision'] = final_decision
                shared_data['bf_decision_reason'] = decision_reason
                
                try:
                    roller_queue_bigface.put(final_decision)
                    print(f"🔄 BF Decision queued: {'REJECT' if defect_detected else 'ACCEPT'}")
                    print(f"📊 BF Queue size after put: {roller_queue_bigface.qsize()}")
                except Exception as e:
                    print(f"❌ Error putting BF decision in queue: {e}")

                session_id = shared_data.get('session_id', 'Default')
                log_bf_defect_details(session_id=session_id,
                                   roller_id=list(roller_dict.keys())[0],
                                   employee_id=shared_data.get('employee_id', 'Default'),
                                   defect_status="Defective" if defect_detected else "No Defect",
                                   status="Rejected" if defect_detected else "Accepted",
                                   roller_type=shared_data['roller_type'],
                                   defect_details=list(roller_dict.values())[0])



                first_key = next(iter(roller_dict))  # Get the first key
                print("Before updation ROLLER UPDATION DICT:", roller_updation_dict)
                roller_updation_dict[list(roller_dict.keys())[0]] = int(defect_detected)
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

def capture_frames_od(shared_frame_od, frame_lock_od,frame_shape):
    """Continuously captureframes from the camera."""
    cap = cv2.VideoCapture(1)
    cap.set(cv2.CAP_PROP_FRAME_WIDTH, frame_shape[1])
    cap.set(cv2.CAP_PROP_FRAME_HEIGHT, frame_shape[0])

    if not cap.isOpened():
        print("Failed to open camera.")
        return

    while True:
        ret, frame = cap.read()
        if ret:
            frame = cv2.flip(frame, -1)
            with frame_lock_od:
                np_frame = np.frombuffer(shared_frame_od.get_obj(), dtype=np.uint8).reshape(frame_shape)
                np.copyto(np_frame, frame)
        else:
            print("Failed to capture frame.")
            time.sleep(0.01)

def process_frames_od(shared_frame_od, frame_lock_od, roller_queue_od, queue_lock, shared_data, frame_shape, roller_updation_dict,shared_annotated_od, annotated_frame_lock_od):
    """Process frames for YOLO inference and track roller defects with pulse debounce & proper exit handling."""

    detected_folder = "captured_od_frames"
    os.makedirs(detected_folder, exist_ok=True)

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

    model_path = r"C:\Users\NBC\Desktop\WELVISION-Project\FEBRUARY-13-ENDGAME\mainsrc\NewModels\march_20.pt"
    od_conf = shared_data.get('od_conf_threshold', 0.25)
    print(f"OD Confidence Threshold: {od_conf}")
    yolo = YOLO(model_path).to("cuda")

    try:
        black_frame = np.zeros(frame_shape, dtype=np.uint8)
        yolo.predict(black_frame, device=0, conf=0.2, verbose=False)
        print("Black image YOLO processing for od complete.")
    except Exception as e:
        print(f"Error during YOLO inference on black image: {e}")

    frame_number = 0  
    roller_dict = {}  
    previous_od_state = False
    od_triggered = False
    roller_id_counter = 0
    BIGFACE_DETECTED = False

    while True:
        current_od_state = shared_data["od_presence"]

        if current_od_state and not previous_od_state:
            od_triggered = True

            roller_id_counter += 1
            
            roller_dict[roller_id_counter] = {
                'defect': False, 
                'defect_names': ["No defect"],
                'rust_count': 0,
                'dent_count': 0,
                'damage_count': 0,
                'spherical_mark_count': 0,
                'flat_line_count': 0,
                'damage_on_end_count': 0,
                'roller_count': 0
            }

            print(f"\n🎯 New roller detected! Assigned Roller ID: {roller_id_counter} , in frame number : {frame_number + 1}")

        if od_triggered:
                
                with frame_lock_od:
                    np_frame = np.frombuffer(shared_frame_od.get_obj(), dtype=np.uint8).reshape(frame_shape)
    
                # Get dynamic confidence threshold from shared_data (set by model preview tab)
                od_conf = shared_data.get('od_conf_threshold', 0.25)
                # Only print confidence change when it's different from previous value
                if not hasattr(process_frames_od, '_last_od_conf') or process_frames_od._last_od_conf != od_conf:
                    print(f"🎯 OD using dynamic confidence: {od_conf:.3f} ({od_conf*100:.1f}%)")
                    process_frames_od._last_od_conf = od_conf
                results = yolo.predict(np_frame, device=0, conf=od_conf, verbose=False)
                detections = [
                    ("roller" if int(box[-1]) == 5 else "defect", int(box[0]), int(box[1]), int(box[2]), int(box[3]), int(box[-1]) , float(box[-2]) )
                    for box in results[0].boxes.data
                ] if results and results[0].boxes.data is not None else []
                
                detections = sorted(detections, key=lambda x: x[1])  # Sort by x-coordinate

                # Check if we should save frames for "Allow All Images" mode
                should_save_frame = len(detections) > 0 or shared_data.get('allow_all_images', False)
                
                if should_save_frame:
                    
                    frame_number += 1
                    annotated_frame = results[0].plot()
                    
                    # Check if "Allow All Images" mode is enabled
                    if shared_data.get('allow_all_images', False):
                        print(f"🔄 ALLOW ALL IMAGES: Saving OD frame (detections: {len(detections)})")
                        # Save ALL frames to dedicated Allow All Images folder with no limit
                        save_path = save_allow_all_images_frame(annotated_frame, 'od')
                    else:
                        # Save frame with temporary name first (will be updated after processing)
                        save_path = save_frame_with_management(annotated_frame, detected_folder, ["processing"], 'od')
                    
                    if not save_path:
                        print("❌ Failed to save OD frame with new system, falling back to old method")
                        save_path = f"{detected_folder}/frame{frame_number}.jpg"
                        cv2.imwrite(save_path, annotated_frame)

                    with annotated_frame_lock_od:
                        np_annotated = np.frombuffer(shared_annotated_od.get_obj(), dtype=np.uint8).reshape(frame_shape)
                        np.copyto(np_annotated, annotated_frame)

                    roller_only_sorted = [detection for detection in detections if detection[0] == "roller"]
                    # Remove high confidence filtering - use all detected rollers
                    defect_only_sorted = [detection for detection in detections if detection[0] == "defect"]

                    # Track if this frame has defects for rejected frames system
                    frame_has_defects = False
                    frame_defect_names = []

                    # 🔧 FIX: Reset OD defect flags only when actually processing detections
                    # Don't reset every frame to prevent blinking
                    frame_has_od_defects = False
                    
                    # Process all detected rollers without confidence filtering
                    if roller_only_sorted:
                        print(f"🎯 OD: Processing {len(roller_only_sorted)} detected rollers...")
                        
                        for detection in defect_only_sorted:
                            roller_id = point_inside( detection[1:5] , roller_only_sorted , roller_id_counter)

                            if roller_id == 0:
                                continue
                            
                            defect_detected =  False if roller_id == 0 else True

                            defect_name = "No Defect" if not defect_detected else yolo.names[detection[5]]

                            # Track defects for rejected frames system
                            if defect_detected:
                                frame_has_defects = True
                                if defect_name not in frame_defect_names:
                                    frame_defect_names.append(defect_name)

                            # print(" found roller_id has defect " , roller_id , " with defect name " , defect_name)

                            if roller_id in roller_dict:
                                roller_dict[roller_id]['defect'] |= defect_detected  # OR logic
                                roller_dict[roller_id]['defect_names'].append(defect_name)
                            else:
                                roller_dict[roller_id] = {'defect': defect_detected, 'defect_names': [defect_name]}
                            
                            # 🔧 FIX: Track defects for this frame (will update shared_data at end)
                            if defect_detected:
                                frame_has_od_defects = True
                                shared_data[f'od_defect_{defect_name.lower()}'] = True
                                print(f"🔴 OD DEFECT TRACKED: {defect_name} = TRUE")
                    else:
                        print(f"🎯 OD: No high confidence rollers (>0.90) found, skipping distance calculation...")
                    
                    # Collect all final defects for filename update
                    final_defects = []
                    
                    # Handle "Allow All Images" mode
                    if shared_data.get('allow_all_images', False):
                        final_defects = ["allow_all_images"]
                        print("🔄 ALLOW ALL IMAGES: OD frame marked as allow_all_images")
                        # Skip filename update for Allow All Images mode (already saved with proper name)
                    else:
                        # Add regular defects
                        if frame_defect_names:
                            final_defects.extend(frame_defect_names)
                        
                        # If no defects found, mark as no_defect
                        if not final_defects:
                            final_defects = ["no_defect"]
                        
                        # Update filename with actual defects (only for normal processing)
                        save_path = update_frame_filename_with_defects(save_path, final_defects, 'od')
                    
                    # Move defective frames to rejected folder (but not for allow_all_images mode)
                    if frame_has_defects and frame_defect_names and not shared_data.get('allow_all_images', False):
                        try:
                            rejected_path = move_defective_frame_to_rejected(save_path, frame_defect_names, 'od')
                            if rejected_path:
                                print(f"🚫 OD DEFECTIVE FRAME MOVED TO REJECTED: {rejected_path}")
                                print(f"   Frame defects: {', '.join(frame_defect_names)}")
                        except Exception as e:
                            print(f"❌ Error moving OD defective frame to rejected folder: {e}")
                    
                    # 🔧 FIX: Update shared_data with final OD defect status (prevents blinking)
                    shared_data['od_defect_detected'] = frame_has_od_defects
                    if frame_has_od_defects:
                        print(f"🔴 OD FINAL STATUS: Defects detected in frame")
                    else:
                        print(f"🟢 OD FINAL STATUS: No defects detected in frame")
                        # Clear individual defect flags when no defects detected
                        defect_keys_to_clear = [key for key in shared_data.keys() if key.startswith('od_defect_') and key != 'od_defect_detected']
                        for key in defect_keys_to_clear:
                            shared_data[key] = False

                if shared_data['bigface'] and not BIGFACE_DETECTED and len(roller_dict) > 0:

                    BIGFACE_DETECTED = True
                
                    print("🚀 again roller dict", roller_dict)


                    defect_detected = list(roller_dict.values())[0]['defect']
                    session_id = shared_data.get('session_id', 'Default')
                    log_od_defect_details(session_id=session_id,
                                  roller_id=list(roller_dict.keys())[0],
                                  employee_id=shared_data.get('employee_id', 'Default'),
                                  defect_status="Defective" if defect_detected else "No Defect",
                                  status="Rejected" if defect_detected else "Accepted",
                                  roller_type=shared_data['roller_type'],
                                  defect_details=list(roller_dict.values())[0])

                    extracted_roller_id_check_bigface = int(list(roller_dict.keys())[0])


                    first_key = next(iter(roller_dict))  # Get the first key
                    roller_dict.pop(first_key)  # Remove the first key-value pair

                    # And always populate the queue:
                    roller_queue_od.put(defect_detected)
                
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
        
        print(f"🚫 REJECTED FRAME MOVED: {frame_path} -> {rejected_path}")
        print(f"   Defects: {', '.join(defect_names)}")
        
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
                    print(f"🗑️ FIFO: Deleted old frame {os.path.basename(image_files[i])}")
                except Exception as e:
                    print(f"❌ Error deleting old frame {image_files[i]}: {e}")
            
            print(f"✅ FIFO Cleanup: Deleted {files_to_delete} old frames, keeping {max_images} most recent")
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
        # Create main folder for all frames
        all_frames_folder = "all_frames"
        os.makedirs(all_frames_folder, exist_ok=True)
        
        # Create subfolders for BF and OD frames
        bf_all_frames_folder = os.path.join(all_frames_folder, "bf_frames")
        od_all_frames_folder = os.path.join(all_frames_folder, "od_frames")
        
        os.makedirs(bf_all_frames_folder, exist_ok=True)
        os.makedirs(od_all_frames_folder, exist_ok=True)
        
        print(f"✅ Created Allow All Images folder structure:")
        print(f"   Main folder: {all_frames_folder}")
        print(f"   BF subfolder: {bf_all_frames_folder}")
        print(f"   OD subfolder: {od_all_frames_folder}")
        
        return bf_all_frames_folder, od_all_frames_folder
        
    except Exception as e:
        print(f"❌ Error creating Allow All Images folder structure: {e}")
        return None, None

def save_allow_all_images_frame(frame, model_type):
    """
    Save frame to "Allow All Images" folder structure with no limit on storage.
    
    Args:
        frame: OpenCV frame to save
        model_type: 'bf' or 'od'
    
    Returns:
        str: Path to saved frame, or None if failed
    """
    try:
        # Get folder paths
        bf_folder, od_folder = setup_allow_all_images_folders()
        
        if not bf_folder or not od_folder:
            print("❌ Failed to create Allow All Images folders")
            return None
        
        # Determine target folder
        if model_type.lower() == 'bf':
            target_folder = bf_folder
        else:
            target_folder = od_folder
        
        # Generate filename with timestamp
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S_%f")[:-3]
        filename = f"allow_all_{model_type.lower()}_{timestamp}.jpg"
        save_path = os.path.join(target_folder, filename)
        
        # Save the frame
        success = cv2.imwrite(save_path, frame)
        
        if success:
            print(f"📸 ALLOW ALL IMAGES: {model_type.upper()} frame saved to {save_path}")
            # NOTE: No folder management here - unlimited storage for Allow All Images
            return save_path
        else:
            print(f"❌ Failed to save Allow All Images {model_type.upper()} frame")
            return None
            
    except Exception as e:
        print(f"❌ Error saving Allow All Images frame: {e}")
        return None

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
            print(f"📸 {model_type.upper()} Frame saved: {filename}")
            if defect_names and defect_names != ["processing"]:
                print(f"   Defects: {', '.join(defect_names)}")
            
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
        
        print(f"📝 Updated frame name: {os.path.basename(original_path)} → {new_filename}")
        if defect_names:
            print(f"   Final defects: {', '.join(defect_names)}")
            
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
        return False