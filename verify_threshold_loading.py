#!/usr/bin/env python3
"""
Test script to verify that model-specific threshold loading functionality is working correctly.
This will check:
1. When a model is selected, it loads model-specific thresholds from database
2. When a model is not found, it sets thresholds to 50%
"""

import sys
import os
from datetime import datetime

# Add the current directory to the path
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

try:
    from database import DatabaseManager
    print("✅ Successfully imported DatabaseManager")
except ImportError as e:
    print(f"❌ Import error: {e}")
    sys.exit(1)

def test_threshold_loading_workflow():
    """Test the complete threshold loading workflow"""
    print("🔧 Testing Model Selection -> Threshold Loading Workflow")
    print("=" * 70)
    
    # Initialize database
    db_manager = DatabaseManager()
    if not db_manager.connect():
        print("❌ Failed to connect to database")
        return False
    
    print("✅ Database connection established")
    
    # Test models
    test_models = {
        'OD': 'test_od_model_v1.pt',
        'BIGFACE': 'test_bf_model_v1.pt'
    }
    
    employee_id = "TEST_WORKFLOW"
    
    print("\n🔧 Step 1: Creating test models with specific thresholds")
    print("-" * 50)
    
    # Create test data for OD model
    od_thresholds = {
        'rust': 65,
        'dent': 75,
        'spherical_mark': 85,
        'damage': 95,
        'flat_line': 45,
        'damage_on_end': 55,
        'roller': 35,
        'model_confidence': 0.30
    }
    
    # Create test data for BIGFACE model
    bf_thresholds = {
        'rust': 70,
        'dent': 80,
        'damage': 90,
        'roller': 60,
        'model_confidence': 0.40
    }
    
    # Save OD thresholds
    success_od, msg_od = db_manager.save_od_thresholds(
        employee_id, od_thresholds, model_name=test_models['OD']
    )
    
    # Save BIGFACE thresholds
    success_bf, msg_bf = db_manager.save_bigface_thresholds(
        employee_id, bf_thresholds, model_name=test_models['BIGFACE']
    )
    
    if success_od and success_bf:
        print(f"✅ Test thresholds saved successfully")
        print(f"   OD Model: {test_models['OD']} -> {od_thresholds}")
        print(f"   BF Model: {test_models['BIGFACE']} -> {bf_thresholds}")
    else:
        print(f"❌ Failed to save test thresholds")
        print(f"   OD: {msg_od}")
        print(f"   BF: {msg_bf}")
        return False
    
    print("\n🔧 Step 2: Testing model selection -> threshold loading")
    print("-" * 50)
    
    # Test loading OD model thresholds
    print(f"📋 Loading thresholds for OD model: {test_models['OD']}")
    loaded_od = db_manager.get_current_thresholds('OD', test_models['OD'])
    
    if loaded_od:
        print(f"✅ OD thresholds loaded: {loaded_od}")
        
        # Verify critical values
        if (loaded_od.get('rust') == 65 and 
            loaded_od.get('damage') == 95 and 
            abs(loaded_od.get('model_confidence', 0) - 0.30) < 0.01):
            print("✅ OD threshold values are correct")
        else:
            print("❌ OD threshold values don't match")
            return False
    else:
        print("❌ Failed to load OD model thresholds")
        return False
    
    # Test loading BIGFACE model thresholds
    print(f"📋 Loading thresholds for BIGFACE model: {test_models['BIGFACE']}")
    loaded_bf = db_manager.get_current_thresholds('BIGFACE', test_models['BIGFACE'])
    
    if loaded_bf:
        print(f"✅ BIGFACE thresholds loaded: {loaded_bf}")
        
        # Verify critical values
        if (loaded_bf.get('rust') == 70 and 
            loaded_bf.get('damage') == 90 and 
            abs(loaded_bf.get('model_confidence', 0) - 0.40) < 0.01):
            print("✅ BIGFACE threshold values are correct")
        else:
            print("❌ BIGFACE threshold values don't match")
            return False
    else:
        print("❌ Failed to load BIGFACE model thresholds")
        return False
    
    print("\n🔧 Step 3: Testing non-existent model (should return None)")
    print("-" * 50)
    
    # Test loading thresholds for models that don't exist
    non_existent_od = db_manager.get_current_thresholds('OD', 'non_existent_od_model.pt')
    non_existent_bf = db_manager.get_current_thresholds('BIGFACE', 'non_existent_bf_model.pt')
    
    if non_existent_od is None:
        print("✅ Non-existent OD model correctly returns None (UI will set to 50%)")
    else:
        print(f"❌ Non-existent OD model should return None, got: {non_existent_od}")
        return False
    
    if non_existent_bf is None:
        print("✅ Non-existent BIGFACE model correctly returns None (UI will set to 50%)")
    else:
        print(f"❌ Non-existent BIGFACE model should return None, got: {non_existent_bf}")
        return False
    
    print("\n🔧 Step 4: Testing order by timestamp (latest first)")
    print("-" * 50)
    
    # Create multiple threshold entries for the same model to test timestamp ordering
    import time
    time.sleep(1)  # Ensure different timestamp
    
    # Save newer thresholds for the same model
    newer_od_thresholds = {
        'rust': 99,  # Changed value
        'dent': 88,  # Changed value
        'spherical_mark': 77,
        'damage': 66,
        'flat_line': 55,
        'damage_on_end': 44,
        'roller': 33,
        'model_confidence': 0.25  # Changed value
    }
    
    success_new, msg_new = db_manager.save_od_thresholds(
        employee_id, newer_od_thresholds, model_name=test_models['OD']
    )
    
    if success_new:
        print(f"✅ Newer thresholds saved: {newer_od_thresholds}")
        
        # Load again and verify we get the newer values
        latest_od = db_manager.get_current_thresholds('OD', test_models['OD'])
        
        if latest_od:
            if (latest_od.get('rust') == 99 and 
                latest_od.get('dent') == 88 and 
                abs(latest_od.get('model_confidence', 0) - 0.25) < 0.01):
                print("✅ Latest thresholds loaded correctly (timestamp ordering works)")
            else:
                print(f"❌ Latest thresholds not loaded correctly: {latest_od}")
                return False
        else:
            print("❌ Failed to load latest thresholds")
            return False
    else:
        print(f"❌ Failed to save newer thresholds: {msg_new}")
        return False
    
    print("\n🎯 WORKFLOW VERIFICATION COMPLETE")
    print("=" * 70)
    print("✅ Model selection triggers threshold loading")
    print("✅ Model-specific thresholds loaded from database")
    print("✅ Latest thresholds used (timestamp DESC)")
    print("✅ Non-existent models return None (for 50% reset)")
    print("✅ Both OD and BIGFACE models supported")
    
    return True

if __name__ == "__main__":
    success = test_threshold_loading_workflow()
    if success:
        print("\n🎉 FUNCTIONALITY VERIFICATION PASSED!")
        print("The model selection -> threshold loading functionality is working correctly.")
    else:
        print("\n❌ FUNCTIONALITY VERIFICATION FAILED!")
        print("There are issues with the implementation.")
    sys.exit(0 if success else 1)
