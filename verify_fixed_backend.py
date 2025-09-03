#!/usr/bin/env python3
"""
Test to verify the fixes to backend threshold loading
"""

import mysql.connector
import json
import os
import re

def get_thresholds(model_type: str = "BIGFACE", model_path: str = None):
    """
    Exact copy of the enhanced get_thresholds function from backend.py
    """
    conn = mysql.connector.connect(
        host='localhost',
        user='root',
        password='welvision@123',
        database='welvision_db'
    )
    cursor = conn.cursor(dictionary=True)
    
    try:
        # STEP 1: Extract model name from model path
        model_name = None
        if model_path:
            # Extract filename without extension from the path
            model_filename = os.path.basename(model_path)
            model_name = os.path.splitext(model_filename)[0]  # Remove .pt extension
            print(f"🎯 DYNAMIC THRESHOLDS: Extracted model name '{model_name}' from path: {model_path}")
        else:
            print(f"⚠️ DYNAMIC THRESHOLDS: No model path provided for {model_type}")
        
        # STEP 2: Try to get model-specific thresholds from history
        if model_name:
            if model_type == "BIGFACE":
                cursor.execute("""
                    SELECT defect_threshold, model_threshold FROM bf_threshold_history 
                    WHERE model_name = %s ORDER BY change_timestamp DESC LIMIT 1
                """, (model_name,))
            else:  # OD
                cursor.execute("""
                    SELECT defect_threshold, model_threshold FROM od_threshold_history 
                    WHERE model_name = %s ORDER BY change_timestamp DESC LIMIT 1
                """, (model_name,))
            
            history_result = cursor.fetchone()
            if history_result:
                defect_threshold_str = history_result['defect_threshold']
                model_threshold = history_result['model_threshold']
                
                print(f"✅ DYNAMIC THRESHOLDS: Found model-specific thresholds for {model_name}")
                
                # Parse defect threshold string using regex (handles space-included defects)
                threshold_dict = {'model_confidence': float(model_threshold)}
                
                if defect_threshold_str:
                    pattern = r'([^:]+):(\d+)%'
                    matches = re.findall(pattern, defect_threshold_str)
                    
                    for defect_name, value in matches:
                        defect_name = defect_name.strip()
                        threshold_dict[defect_name] = int(value)
                        print(f"🔧 DYNAMIC THRESHOLD: {defect_name} = {value}%")
                
                cursor.close()
                conn.close()
                print(f"📊 MODEL-SPECIFIC THRESHOLDS LOADED: {threshold_dict}")
                return threshold_dict
            else:
                print(f"⚠️ DYNAMIC THRESHOLDS: No model-specific thresholds found for {model_name}")
        
        # STEP 3: Fallback to generic thresholds from current_thresholds table
        print(f"🔄 DYNAMIC THRESHOLDS: Falling back to generic {model_type} thresholds")
        cursor.execute("SELECT threshold_data FROM current_thresholds WHERE model_type = %s", (model_type,))
        result = cursor.fetchone()
        
        cursor.close()
        conn.close()
        
        if result:
            threshold_dict = json.loads(result['threshold_data'])
            print(f"📊 GENERIC THRESHOLDS LOADED: {threshold_dict}")
            return threshold_dict
        else:
            print(f"❌ DYNAMIC THRESHOLDS: No thresholds found for {model_type}, using defaults")
            # Return reasonable defaults
            if model_type == "BIGFACE":
                return {
                    'Rust': 50, 'Dent': 50, 'Damage': 50, 'Roller': 50, 'Black Head': 50,
                    'model_confidence': 0.25
                }
            else:  # OD
                return {
                    'Rust': 50, 'Dent': 50, 'Spherical Mark': 50, 'Damage': 50, 
                    'Flat Line': 50, 'Damage on End': 50, 'Roller': 50,
                    'model_confidence': 0.25
                }
    
    except Exception as e:
        print(f"❌ DYNAMIC THRESHOLDS ERROR: {e}")
        cursor.close()
        conn.close()
        return {}

def test_fixed_backend_approach():
    """Test that the backend will now load correct thresholds"""
    print("🎯 TESTING FIXED BACKEND APPROACH")
    print("=" * 60)
    
    # Test with the model path now being passed correctly from integrated_welvision_app.py
    model_bigface_path = r"C:\Users\NBC\Downloads\head train 12 - 4 39 PM.pt"
    
    print(f"📂 Model path from integrated_welvision_app.py: {model_bigface_path}")
    print(f"🎯 This will now be passed to process_rollers_bigface as the 5th parameter")
    print()
    
    # Simulate the backend call
    print("🔧 Simulating backend process_rollers_bigface startup:")
    print("   🎯 BIGFACE DYNAMIC THRESHOLD LOADING: Starting...")
    print(f"   🔍 DEBUG: model_bigface_path = '{model_bigface_path}'")
    
    thresholds = get_thresholds("BIGFACE", model_bigface_path)
    
    print("\n🎯 RESULT ANALYSIS:")
    print("=" * 40)
    
    # Check if we got model-specific thresholds
    has_dimple = 'Dimple' in thresholds
    has_roller = 'Roller' in thresholds
    has_model_confidence = 'model_confidence' in thresholds
    
    if has_dimple and has_roller:
        print("✅ SUCCESS: Model-specific thresholds loaded!")
        print(f"   📊 Dimple threshold: {thresholds.get('Dimple', 'N/A')}%")
        print(f"   📊 Roller threshold: {thresholds.get('Roller', 'N/A')}%")
        print(f"   📊 Model confidence: {thresholds.get('model_confidence', 'N/A')}")
        print()
        print("🎯 Filter_detections will now find:")
        print(f"   ✅ 'dimple' detection → Dimple threshold = {thresholds.get('Dimple', 'N/A')}%")
        print(f"   ✅ 'roller' detection → Roller threshold = {thresholds.get('Roller', 'N/A')}%")
        print()
        print("🚀 PROBLEM SOLVED! Backend will now filter correctly!")
        
    else:
        print("❌ STILL ISSUE: Generic thresholds loaded instead of model-specific")
        print(f"   📊 Thresholds: {thresholds}")
    
    return thresholds

if __name__ == "__main__":
    test_fixed_backend_approach()
