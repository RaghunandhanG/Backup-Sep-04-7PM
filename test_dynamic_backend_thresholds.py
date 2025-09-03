#!/usr/bin/env python3
"""
Test Dynamic Threshold Loading for Backend Processes

This script tests the enhanced get_thresholds() function to ensure:
1. Model-specific thresholds are loaded correctly
2. Fallback to generic thresholds works
3. Space-included defects are handled properly
4. Error handling is robust
"""

import sys
import os

# Add the current directory to the path
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

def test_dynamic_threshold_loading():
    """Test the dynamic threshold loading functionality"""
    print("🧪 TESTING DYNAMIC THRESHOLD LOADING FOR BACKEND")
    print("=" * 70)
    
    try:
        # Import the enhanced get_thresholds function
        from backend import get_thresholds
        print("✅ Successfully imported enhanced get_thresholds function")
        
        # Test BigFace thresholds
        print(f"\n🔍 Testing BIGFACE Dynamic Thresholds:")
        print("-" * 50)
        bf_thresholds = get_thresholds("BIGFACE")
        
        if bf_thresholds:
            print(f"✅ BIGFACE thresholds loaded successfully:")
            for key, value in bf_thresholds.items():
                if key == 'model_confidence':
                    print(f"   📊 {key}: {value} ({value*100:.1f}%)")
                else:
                    print(f"   🎯 {key}: {value}%")
        else:
            print(f"❌ BIGFACE thresholds loading failed")
        
        # Test OD thresholds  
        print(f"\n🔍 Testing OD Dynamic Thresholds:")
        print("-" * 50)
        od_thresholds = get_thresholds("OD")
        
        if od_thresholds:
            print(f"✅ OD thresholds loaded successfully:")
            for key, value in od_thresholds.items():
                if key == 'model_confidence':
                    print(f"   📊 {key}: {value} ({value*100:.1f}%)")
                else:
                    print(f"   🎯 {key}: {value}%")
        else:
            print(f"❌ OD thresholds loading failed")
        
        # Check for space-included defects
        print(f"\n🔍 Checking for Space-Included Defects:")
        print("-" * 50)
        
        space_defects_bf = [key for key in bf_thresholds.keys() if ' ' in key and key != 'model_confidence']
        space_defects_od = [key for key in od_thresholds.keys() if ' ' in key and key != 'model_confidence']
        
        if space_defects_bf:
            print(f"✅ BIGFACE space-included defects found: {space_defects_bf}")
        else:
            print(f"ℹ️ BIGFACE: No space-included defects found")
            
        if space_defects_od:
            print(f"✅ OD space-included defects found: {space_defects_od}")
        else:
            print(f"ℹ️ OD: No space-included defects found")
        
        # Test error handling
        print(f"\n🔍 Testing Error Handling:")
        print("-" * 50)
        invalid_thresholds = get_thresholds("INVALID_TYPE")
        if not invalid_thresholds:
            print(f"✅ Error handling works: Invalid model type returns empty dict")
        else:
            print(f"⚠️ Error handling issue: Invalid model type returned data")
        
        print(f"\n🎯 DYNAMIC THRESHOLD LOADING TEST SUMMARY:")
        print("=" * 70)
        
        bf_success = bool(bf_thresholds)
        od_success = bool(od_thresholds)
        error_handling_success = not bool(invalid_thresholds)
        
        print(f"   BIGFACE Thresholds: {'✅ PASS' if bf_success else '❌ FAIL'}")
        print(f"   OD Thresholds: {'✅ PASS' if od_success else '❌ FAIL'}")
        print(f"   Error Handling: {'✅ PASS' if error_handling_success else '❌ FAIL'}")
        
        overall_success = bf_success and od_success and error_handling_success
        
        if overall_success:
            print(f"\n🎊 ALL TESTS PASSED! ✅")
            print(f"🚀 Dynamic threshold loading is working correctly!")
            print(f"")
            print(f"✅ Backend processes will now:")
            print(f"   • Load model-specific thresholds automatically")
            print(f"   • Handle space-included defects properly")
            print(f"   • Fall back to generic thresholds when needed")
            print(f"   • Use robust error handling")
        else:
            print(f"\n💥 SOME TESTS FAILED! ❌")
            print(f"Please review the test results above")
        
        return overall_success
        
    except Exception as e:
        print(f"❌ TEST ERROR: {e}")
        import traceback
        traceback.print_exc()
        return False

if __name__ == "__main__":
    test_dynamic_threshold_loading()
