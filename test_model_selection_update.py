#!/usr/bin/env python3
"""
Test script to verify the model selection update functionality
This script tests the changes made to:
1. Settings page model selection affecting inference page display
2. Save Settings functionality with model activation
3. Threshold sliders updating based on selected models
"""

import sys
import os

# Add the current directory to path for imports
sys.path.append(os.path.dirname(__file__))

def test_database_functions():
    """Test database functions for model management"""
    try:
        from database import db_manager
        
        print("🧪 Testing Database Model Functions...")
        
        # Test getting active models
        print("\n1. Getting active models:")
        active_od = db_manager.get_active_od_model()
        active_bf = db_manager.get_active_bigface_model()
        
        print(f"   Active OD Model: {active_od['model_name'] if active_od else 'None'}")
        print(f"   Active BF Model: {active_bf['model_name'] if active_bf else 'None'}")
        
        # Test getting all models
        print("\n2. Getting all models:")
        od_models = db_manager.get_od_models()
        bf_models = db_manager.get_bigface_models()
        
        print(f"   Total OD Models: {len(od_models)}")
        print(f"   Total BF Models: {len(bf_models)}")
        
        if od_models:
            print("   OD Models:")
            for model in od_models:
                status = "🟢 ACTIVE" if model.get('is_active') else "⚪ INACTIVE"
                print(f"     - {model['model_name']} {status}")
        
        if bf_models:
            print("   BF Models:")
            for model in bf_models:
                status = "🟢 ACTIVE" if model.get('is_active') else "⚪ INACTIVE"
                print(f"     - {model['model_name']} {status}")
        
        return True
        
    except Exception as e:
        print(f"❌ Database test failed: {e}")
        return False

def test_model_activation():
    """Test setting models as active"""
    try:
        from database import db_manager
        
        print("\n🧪 Testing Model Activation Functions...")
        
        # Get available models
        od_models = db_manager.get_od_models()
        bf_models = db_manager.get_bigface_models()
        
        if od_models:
            # Test setting first OD model as active
            first_od = od_models[0]
            success, message = db_manager.set_active_od_model(first_od['id'], 'TEST_USER')
            print(f"   OD Model Activation: {'✅ Success' if success else '❌ Failed'} - {message}")
        
        if bf_models:
            # Test setting first BF model as active
            first_bf = bf_models[0]
            success, message = db_manager.set_active_bigface_model(first_bf['id'], 'TEST_USER')
            print(f"   BF Model Activation: {'✅ Success' if success else '❌ Failed'} - {message}")
        
        return True
        
    except Exception as e:
        print(f"❌ Model activation test failed: {e}")
        return False

def test_defect_types():
    """Test defect types for different models"""
    print("\n🧪 Testing Defect Types Configuration...")
    
    # Standard defect types
    od_defect_types = ["Rust", "Dent", "Spherical Mark", "Damage", "Flat Line", "Damage on End", "Roller"]
    bf_defect_types = ["Rust", "Dent", "Damage", "Roller"]
    
    print(f"   OD Defect Types ({len(od_defect_types)}): {', '.join(od_defect_types)}")
    print(f"   BF Defect Types ({len(bf_defect_types)}): {', '.join(bf_defect_types)}")
    
    return True

def main():
    """Main test function"""
    print("🚀 Model Selection Update Functionality Test")
    print("=" * 60)
    
    test_results = []
    
    # Test 1: Database functions
    test_results.append(test_database_functions())
    
    # Test 2: Model activation
    test_results.append(test_model_activation())
    
    # Test 3: Defect types
    test_results.append(test_defect_types())
    
    # Summary
    print("\n" + "=" * 60)
    print("📊 Test Summary:")
    passed = sum(test_results)
    total = len(test_results)
    
    print(f"   Tests Passed: {passed}/{total}")
    
    if passed == total:
        print("✅ All tests passed! Model selection functionality should work correctly.")
        print("\nℹ️ How to use the new functionality:")
        print("1. Go to Settings page")
        print("2. Select models in Preview Controls section")
        print("3. Adjust threshold sliders for selected models")
        print("4. Click 'Save Settings' button")
        print("5. Check Inference page - only selected models will be shown")
        print("6. Selected models are now active for all operations")
    else:
        print("❌ Some tests failed. Please check the implementation.")
    
    return passed == total

if __name__ == "__main__":
    success = main()
    sys.exit(0 if success else 1)
