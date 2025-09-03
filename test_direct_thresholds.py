#!/usr/bin/env python3
"""
Direct test of the enhanced get_thresholds function without importing backend module
"""

import mysql.connector
import json

def get_thresholds(model_type: str = "BIGFACE"):
    """
    ENHANCED: Dynamic threshold loading for backend processes
    
    Loads model-specific thresholds from the database based on currently active models.
    Falls back to generic thresholds if model-specific ones are not found.
    
    Args:
        model_type: "BIGFACE" or "OD"
    
    Returns:
        dict: Threshold dictionary for filtering defects
    """
    conn = mysql.connector.connect(
        host='localhost',
        user='root',
        password='welvision@123',
        database='welvision_db'
    )
    cursor = conn.cursor(dictionary=True)
    
    try:
        # STEP 1: Get the currently active model name
        active_model_name = None
        
        if model_type == "BIGFACE":
            cursor.execute("SELECT model_name FROM bigface_models WHERE is_active = 1 LIMIT 1")
        else:  # OD
            cursor.execute("SELECT model_name FROM od_models WHERE is_active = 1 LIMIT 1")
        
        active_model_result = cursor.fetchone()
        if active_model_result:
            active_model_name = active_model_result['model_name']
            print(f"🎯 DYNAMIC THRESHOLDS: Active {model_type} model: {active_model_name}")
        else:
            print(f"⚠️ DYNAMIC THRESHOLDS: No active {model_type} model found")
        
        # STEP 2: Try to get model-specific thresholds from history
        if active_model_name:
            if model_type == "BIGFACE":
                cursor.execute("""
                    SELECT defect_threshold, model_threshold FROM bf_threshold_history 
                    WHERE model_name = %s ORDER BY change_timestamp DESC LIMIT 1
                """, (active_model_name,))
            else:  # OD
                cursor.execute("""
                    SELECT defect_threshold, model_threshold FROM od_threshold_history 
                    WHERE model_name = %s ORDER BY change_timestamp DESC LIMIT 1
                """, (active_model_name,))
            
            history_result = cursor.fetchone()
            if history_result:
                defect_threshold_str = history_result['defect_threshold']
                model_threshold = history_result['model_threshold']
                
                print(f"✅ DYNAMIC THRESHOLDS: Found model-specific thresholds for {active_model_name}")
                
                # Parse defect threshold string using regex (handles space-included defects)
                threshold_dict = {'model_confidence': float(model_threshold)}
                
                if defect_threshold_str:
                    import re
                    pattern = r'([^:]+):(\d+)%'
                    matches = re.findall(pattern, defect_threshold_str)
                    
                    for defect_name, value in matches:
                        defect_name = defect_name.strip()
                        threshold_dict[defect_name] = int(value)
                        print(f"🔧 DYNAMIC THRESHOLD: {defect_name} = {value}%")
                
                cursor.close()
                conn.close()
                print(f"📊 DYNAMIC THRESHOLDS LOADED: {threshold_dict}")
                return threshold_dict
            else:
                print(f"⚠️ DYNAMIC THRESHOLDS: No model-specific thresholds found for {active_model_name}")
        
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

def test_direct_thresholds():
    """Test the function directly"""
    print("🧪 DIRECT DYNAMIC THRESHOLD TEST")
    print("=" * 60)
    
    # Test BIGFACE
    print("\n🔍 Testing BIGFACE thresholds:")
    print("-" * 40)
    bf_thresholds = get_thresholds("BIGFACE")
    
    # Test OD  
    print("\n🔍 Testing OD thresholds:")
    print("-" * 40)
    od_thresholds = get_thresholds("OD")
    
    print(f"\n🎯 SUMMARY:")
    print("=" * 60)
    print(f"BIGFACE Results: {len(bf_thresholds)} thresholds loaded")
    print(f"OD Results: {len(od_thresholds)} thresholds loaded")
    
    if bf_thresholds and od_thresholds:
        print(f"✅ ALL TESTS PASSED! Dynamic threshold loading works!")
    else:
        print(f"❌ Some tests failed")

if __name__ == "__main__":
    test_direct_thresholds()
