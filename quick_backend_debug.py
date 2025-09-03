#!/usr/bin/env python3
"""
Quick diagnostic to check what's happening with threshold loading
"""

import mysql.connector
import json
import os
import re

def debug_get_thresholds_call():
    """Test what happens when we call get_thresholds with the exact parameters"""
    
    # This is the path that should be passed from integrated_welvision_app.py
    model_bigface_path = r"C:\Users\NBC\Downloads\head train 12 - 4 39 PM.pt"
    
    print("🔍 DEBUGGING BACKEND get_thresholds CALL")
    print("=" * 60)
    print(f"Expected model path: {model_bigface_path}")
    
    # Test the function call with detailed logging
    conn = mysql.connector.connect(
        host='localhost',
        user='root',
        password='welvision@123',
        database='welvision_db'
    )
    cursor = conn.cursor(dictionary=True)
    
    try:
        # Extract model name
        if model_bigface_path:
            model_filename = os.path.basename(model_bigface_path)
            model_name = os.path.splitext(model_filename)[0]
            print(f"✅ Model name extracted: '{model_name}'")
            
            # Check if this model exists in database
            cursor.execute("""
                SELECT defect_threshold, model_threshold FROM bf_threshold_history 
                WHERE model_name = %s ORDER BY change_timestamp DESC LIMIT 1
            """, (model_name,))
            
            result = cursor.fetchone()
            if result:
                print(f"✅ Database query SUCCESS!")
                print(f"   📊 defect_threshold: '{result['defect_threshold']}'")
                print(f"   🎯 model_threshold: {result['model_threshold']}")
                
                # Parse the thresholds
                threshold_dict = {'model_confidence': float(result['model_threshold'])}
                
                if result['defect_threshold']:
                    pattern = r'([^:]+):(\d+)%'
                    matches = re.findall(pattern, result['defect_threshold'])
                    
                    for defect_name, value in matches:
                        defect_name = defect_name.strip()
                        threshold_dict[defect_name] = int(value)
                
                print(f"🎯 SHOULD GET: {threshold_dict}")
                
            else:
                print(f"❌ Database query FAILED - no results found")
                
        else:
            print(f"❌ No model path provided")
            
        # Check fallback
        print(f"\n🔄 Checking fallback thresholds...")
        cursor.execute("SELECT threshold_data FROM current_thresholds WHERE model_type = 'BIGFACE'")
        fallback_result = cursor.fetchone()
        if fallback_result:
            fallback_thresholds = json.loads(fallback_result['threshold_data'])
            print(f"📊 FALLBACK THRESHOLDS: {fallback_thresholds}")
        
    except Exception as e:
        print(f"❌ ERROR: {e}")
    finally:
        cursor.close()
        conn.close()

def analyze_backend_log():
    """Analyze what the backend log is showing"""
    print(f"\n🔍 ANALYZING BACKEND LOG OUTPUT:")
    print("=" * 60)
    
    log_output = """🎯 Available thresholds: {'threshold': 0.2335, 'model_name': 'head train 12 - 4 39 PM'}"""
    
    print(f"❌ PROBLEM: Backend is getting fallback thresholds:")
    print(f"   {log_output}")
    print()
    print(f"✅ SHOULD BE: Model-specific thresholds like:")
    print(f"   🎯 Available thresholds: {{'model_confidence': 0.2335, 'Dimple': 100, 'Roller': 100}}")
    print()
    print(f"🚨 ROOT CAUSE: The backend is NOT receiving the correct model path!")
    print(f"   Either:")
    print(f"   1. integrated_welvision_app.py changes not applied")
    print(f"   2. Application not restarted with new configuration")
    print(f"   3. get_thresholds() called with None or wrong model_path")

if __name__ == "__main__":
    debug_get_thresholds_call()
    analyze_backend_log()
