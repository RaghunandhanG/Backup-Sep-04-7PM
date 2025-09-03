#!/usr/bin/env python3
"""
Test the model path-based dynamic threshold loading approach
"""

import mysql.connector
import json
import os
import re

def get_thresholds_from_path(model_type: str = "BIGFACE", model_path: str = None):
    """
    Test version of the enhanced get_thresholds function using model path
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

def test_model_path_approach():
    """Test the new model path-based approach"""
    print("🧪 MODEL PATH-BASED DYNAMIC THRESHOLD TEST")
    print("=" * 70)
    
    # Test cases with different model paths
    test_cases = [
        {
            'name': 'BF_Small_Roller model',
            'model_type': 'BIGFACE',
            'model_path': r'C:\models\BF_Small_Roller.pt'
        },
        {
            'name': 'BF_Large_Roller model', 
            'model_type': 'BIGFACE',
            'model_path': r'C:\models\BF_Large_Roller.pt'
        },
        {
            'name': 'OD_Model_v2 model',
            'model_type': 'OD',
            'model_path': r'C:\models\OD_Model_v2.pt'
        },
        {
            'name': 'Generic BIGFACE (no path)',
            'model_type': 'BIGFACE',
            'model_path': None
        },
        {
            'name': 'Generic OD (no path)',
            'model_type': 'OD', 
            'model_path': None
        }
    ]
    
    results = {}
    
    for test_case in test_cases:
        print(f"\n🔍 Testing: {test_case['name']}")
        print("-" * 50)
        
        thresholds = get_thresholds_from_path(
            model_type=test_case['model_type'],
            model_path=test_case['model_path']
        )
        
        results[test_case['name']] = {
            'success': len(thresholds) > 0,
            'threshold_count': len(thresholds),
            'has_model_confidence': 'model_confidence' in thresholds,
            'sample_thresholds': dict(list(thresholds.items())[:3])  # First 3 items
        }
    
    # Summary
    print(f"\n🎯 SUMMARY:")
    print("=" * 70)
    for test_name, result in results.items():
        status = "✅ PASS" if result['success'] else "❌ FAIL"
        print(f"{status} {test_name}: {result['threshold_count']} thresholds")
        if result['sample_thresholds']:
            print(f"     Sample: {result['sample_thresholds']}")
    
    return results

if __name__ == "__main__":
    test_model_path_approach()
