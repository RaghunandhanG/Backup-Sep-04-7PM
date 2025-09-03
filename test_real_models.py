#!/usr/bin/env python3
"""
Test with actual model names from database
"""

import sys
import os

# Add the current directory to the path
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

try:
    from database import DatabaseManager
    print("✅ Successfully imported DatabaseManager")
except ImportError as e:
    print(f"❌ Import error: {e}")
    sys.exit(1)

def find_real_models():
    """Find actual model names in database"""
    print("🔍 Finding Real Model Names in Database")
    print("=" * 60)
    
    # Initialize database
    db_manager = DatabaseManager()
    if not db_manager.connect():
        print("❌ Failed to connect to database")
        return None, None
    
    cursor = db_manager.connection.cursor(dictionary=True)
    
    print("\n📋 Checking OD models...")
    cursor.execute("""
        SELECT DISTINCT model_name FROM od_threshold_history 
        WHERE model_name IS NOT NULL 
        LIMIT 10
    """)
    od_models = cursor.fetchall()
    print(f"OD models found: {[m['model_name'] for m in od_models]}")
    
    print(f"\n📋 Checking BIGFACE models...")
    cursor.execute("""
        SELECT DISTINCT model_name FROM bf_threshold_history 
        WHERE model_name IS NOT NULL 
        LIMIT 10
    """)
    bf_models = cursor.fetchall()
    print(f"BF models found: {[m['model_name'] for m in bf_models]}")
    
    cursor.close()
    
    od_model = od_models[0]['model_name'] if od_models else None
    bf_model = bf_models[0]['model_name'] if bf_models else None
    
    return od_model, bf_model

def test_with_real_models():
    """Test with real model names"""
    od_model, bf_model = find_real_models()
    
    if not od_model and not bf_model:
        print("❌ No real models found in database")
        return False
    
    print(f"\n🧪 Testing with Real Models:")
    print(f"   OD Model: {od_model}")
    print(f"   BF Model: {bf_model}")
    print("=" * 60)
    
    # Initialize database
    db_manager = DatabaseManager()
    if not db_manager.connect():
        print("❌ Failed to connect to database")
        return False
    
    success = True
    
    if od_model:
        print(f"\n🔍 Testing OD thresholds for model: {od_model}")
        od_thresholds = db_manager.get_current_thresholds('OD', od_model)
        if od_thresholds:
            print(f"✅ Retrieved: {od_thresholds}")
            
            space_defects = ['Damage On End', 'Flat Line', 'Spherical Mark']
            for defect in space_defects:
                if defect in od_thresholds:
                    print(f"  ✅ {defect}: {od_thresholds[defect]}%")
                else:
                    print(f"  ⚠️ {defect}: Not found (may not be in this model)")
        else:
            print(f"❌ No thresholds found for OD model: {od_model}")
            success = False
    
    if bf_model:
        print(f"\n🔍 Testing BF thresholds for model: {bf_model}")
        bf_thresholds = db_manager.get_current_thresholds('BIGFACE', bf_model)
        if bf_thresholds:
            print(f"✅ Retrieved: {bf_thresholds}")
            
            if 'Black Head' in bf_thresholds:
                print(f"  ✅ Black Head: {bf_thresholds['Black Head']}%")
            else:
                print(f"  ⚠️ Black Head: Not found (may not be in this model)")
        else:
            print(f"❌ No thresholds found for BF model: {bf_model}")
            success = False
    
    return success

if __name__ == "__main__":
    test_with_real_models()
