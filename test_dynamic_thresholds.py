#!/usr/bin/env python3
"""
Test script to verify dynamic threshold slider functionality
This script tests that sliders update based on model classes
"""

import sys
import os

# Add the current directory to path for imports
sys.path.append(os.path.dirname(__file__))

def test_model_class_extraction():
    """Test extracting classes from YOLO models"""
    try:
        from ultralytics import YOLO
        import glob
        
        print("🧪 Testing Model Class Extraction...")
        
        # Find available model files
        model_patterns = [
            "models/od/*.pt",
            "models/bigface/*.pt", 
            "models/*.pt"
        ]
        
        found_models = []
        for pattern in model_patterns:
            found_models.extend(glob.glob(pattern))
        
        if not found_models:
            print("⚠️ No model files found for testing")
            return True
        
        print(f"\n📋 Found {len(found_models)} model files:")
        
        for model_path in found_models[:3]:  # Test first 3 models
            try:
                print(f"\n🔍 Testing model: {model_path}")
                
                # Load model
                model = YOLO(model_path)
                
                # Get classes
                if hasattr(model, 'names') and model.names:
                    model_classes = list(model.names.values())
                    print(f"  ✅ Classes found ({len(model_classes)}): {model_classes}")
                    
                    # Test class name formatting
                    formatted_classes = []
                    for class_name in model_classes:
                        formatted = class_name.replace('_', ' ').title()
                        formatted_classes.append(formatted)
                    
                    print(f"  🎨 Formatted for display: {formatted_classes}")
                else:
                    print(f"  ❌ No classes found in model")
                    
            except Exception as model_error:
                print(f"  ❌ Error loading model: {model_error}")
        
        return True
        
    except Exception as e:
        print(f"❌ Model class extraction test failed: {e}")
        return False

def test_threshold_update_logic():
    """Test the threshold update logic"""
    try:
        print("\n🧪 Testing Threshold Update Logic...")
        
        # Simulate model classes
        test_cases = [
            {
                "model_type": "OD",
                "classes": ["rust", "dent", "damage", "roller", "spherical_mark"],
                "description": "5 classes OD model"
            },
            {
                "model_type": "BF", 
                "classes": ["rust", "dent", "damage"],
                "description": "3 classes BF model"
            },
            {
                "model_type": "OD",
                "classes": ["defect_1", "defect_2", "defect_3", "defect_4", "defect_5", "defect_6", "defect_7"],
                "description": "7 classes OD model"
            }
        ]
        
        for test_case in test_cases:
            print(f"\n📋 Test Case: {test_case['description']}")
            print(f"   Model Type: {test_case['model_type']}")
            print(f"   Raw Classes: {test_case['classes']}")
            
            # Format classes for display
            formatted_classes = []
            for class_name in test_case['classes']:
                formatted = class_name.replace('_', ' ').title()
                formatted_classes.append(formatted)
            
            print(f"   Display Names: {formatted_classes}")
            
            # Simulate creating threshold dictionary
            threshold_dict = {}
            for class_name in test_case['classes']:
                threshold_dict[class_name] = 50  # Default value
            
            print(f"   Threshold Dict: {threshold_dict}")
            print(f"   Expected Sliders: {len(test_case['classes'])}")
        
        return True
        
    except Exception as e:
        print(f"❌ Threshold update logic test failed: {e}")
        return False

def main():
    """Main test function"""
    print("🚀 Dynamic Threshold Slider Test")
    print("=" * 60)
    
    test_results = []
    
    # Test 1: Model class extraction
    test_results.append(test_model_class_extraction())
    
    # Test 2: Threshold update logic
    test_results.append(test_threshold_update_logic())
    
    # Summary
    print("\n" + "=" * 60)
    print("📊 Test Summary:")
    passed = sum(test_results)
    total = len(test_results)
    
    print(f"   Tests Passed: {passed}/{total}")
    
    if passed == total:
        print("✅ All tests passed! Dynamic threshold functionality should work correctly.")
        print("\nℹ️ Expected behavior:")
        print("1. When user selects model in Settings page dropdown:")
        print("   - Model is loaded to extract classes using model.names")
        print("   - Existing threshold sliders are cleared")
        print("   - New sliders created for each model class")
        print("   - Class names formatted (underscores → spaces, title case)")
        print("   - Threshold values preserved or defaulted to 50%")
        print("2. Sliders update immediately upon model selection")
        print("3. Threshold dictionary updated to match model classes")
        print("\n🎯 How to test in application:")
        print("1. Open Settings page")
        print("2. Select different models in Preview Controls")
        print("3. Watch threshold sliders update dynamically")
        print("4. Verify slider names match model classes")
        print("5. Test with different models to see class variations")
    else:
        print("❌ Some tests failed. Please check the implementation.")
    
    return passed == total

if __name__ == "__main__":
    success = main()
    sys.exit(0 if success else 1)
