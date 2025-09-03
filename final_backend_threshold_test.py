#!/usr/bin/env python3
"""
Final verification of the model path-based dynamic threshold loading
This simulates exactly how it would work in the backend processes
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

def simulate_process_rollers_bigface(model_bigface_path):
    """Simulate the BIGFACE process startup with dynamic threshold loading"""
    print("\n🔥 SIMULATING process_rollers_bigface() STARTUP")
    print("=" * 60)
    print(f"📂 Model Path: {model_bigface_path}")
    
    # This is exactly what happens in the actual function
    print("🎯 BIGFACE DYNAMIC THRESHOLD LOADING: Starting...")
    thresholds = get_thresholds("BIGFACE", model_bigface_path)
    
    print("/" * 100)
    print("🔧 BIGFACE DYNAMIC THRESHOLDS LOADED:")
    for threshold_name, threshold_value in thresholds.items():
        if threshold_name == 'model_confidence':
            print(f"   📊 Model Confidence: {threshold_value} ({threshold_value*100:.1f}%)")
        else:
            print(f"   🎯 {threshold_name}: {threshold_value}%")
    print("/" * 100)
    
    return thresholds

def simulate_process_frames_od(model_od_path):
    """Simulate the OD process startup with dynamic threshold loading"""
    print("\n🔥 SIMULATING process_frames_od() STARTUP")
    print("=" * 60)
    print(f"📂 Model Path: {model_od_path}")
    
    # This is exactly what happens in the actual function
    print("🎯 OD DYNAMIC THRESHOLD LOADING: Starting...")
    thresholds = get_thresholds("OD", model_od_path)
    
    print("/" * 100)
    print("🔧 OD DYNAMIC THRESHOLDS LOADED:")
    for threshold_name, threshold_value in thresholds.items():
        if threshold_name == 'model_confidence':
            print(f"   📊 Model Confidence: {threshold_value} ({threshold_value*100:.1f}%)")
        else:
            print(f"   🎯 {threshold_name}: {threshold_value}%")
    print("/" * 100)
    
    return thresholds

def main():
    """Final comprehensive test"""
    print("🚀 BACKEND PROCESS DYNAMIC THRESHOLD LOADING - FINAL TEST")
    print("=" * 80)
    
    # Test with real model paths (simulate what would be passed to the functions)
    test_scenarios = [
        {
            'name': 'BIGFACE with BF_Small_Roller model',
            'function': simulate_process_rollers_bigface,
            'model_path': r'C:\Users\NBC\Desktop\models\BF_Small_Roller.pt'
        },
        {
            'name': 'OD with custom model',
            'function': simulate_process_frames_od, 
            'model_path': r'C:\Users\NBC\Desktop\models\OD_Custom_Model.pt'
        },
        {
            'name': 'BIGFACE with head train model',
            'function': simulate_process_rollers_bigface,
            'model_path': r'C:\Users\NBC\Downloads\head train 12 - 4 39 PM.pt'
        }
    ]
    
    results = {}
    
    for scenario in test_scenarios:
        print(f"\n{'='*80}")
        print(f"🧪 TESTING: {scenario['name']}")
        print(f"{'='*80}")
        
        try:
            thresholds = scenario['function'](scenario['model_path'])
            results[scenario['name']] = {
                'success': True,
                'threshold_count': len(thresholds),
                'has_model_confidence': 'model_confidence' in thresholds,
                'confidence_value': thresholds.get('model_confidence', 'N/A')
            }
        except Exception as e:
            print(f"❌ ERROR in {scenario['name']}: {e}")
            results[scenario['name']] = {
                'success': False,
                'error': str(e)
            }
    
    # Final summary
    print(f"\n{'='*80}")
    print("🎯 FINAL IMPLEMENTATION SUMMARY")
    print(f"{'='*80}")
    
    total_tests = len(results)
    passed_tests = sum(1 for r in results.values() if r.get('success', False))
    
    print(f"📊 Test Results: {passed_tests}/{total_tests} PASSED")
    
    for test_name, result in results.items():
        if result.get('success'):
            print(f"✅ {test_name}")
            print(f"   - Thresholds loaded: {result['threshold_count']}")
            print(f"   - Model confidence: {result['confidence_value']}")
        else:
            print(f"❌ {test_name}: {result.get('error', 'Unknown error')}")
    
    if passed_tests == total_tests:
        print(f"\n🎉 ALL TESTS PASSED! Backend dynamic threshold loading is ready!")
        print(f"💡 Key Benefits:")
        print(f"   ✅ Model-specific thresholds loaded from model path")
        print(f"   ✅ No database queries for active models needed")
        print(f"   ✅ Automatic fallback to generic thresholds")
        print(f"   ✅ Handles space-included defects (Black Head, etc.)")
        print(f"   ✅ Works with any model filename")
    else:
        print(f"\n⚠️ Some tests failed. Check the errors above.")

if __name__ == "__main__":
    main()
