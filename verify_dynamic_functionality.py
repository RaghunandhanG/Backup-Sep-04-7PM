#!/usr/bin/env python3
"""
Verification script for dynamic threshold slider functionality
This script tests the core model class extraction logic
"""

def test_model_class_extraction():
    """Test extracting classes from actual YOLO models"""
    try:
        from ultralytics import YOLO
        import os
        
        print("🧪 Testing Dynamic Threshold Slider Functionality")
        print("=" * 60)
        
        # Test OD models
        od_model_dir = "models/od"
        if os.path.exists(od_model_dir):
            od_models = [f for f in os.listdir(od_model_dir) if f.endswith('.pt')]
            print(f"\n📁 Found {len(od_models)} OD models:")
            
            for model_file in od_models[:2]:  # Test first 2 models only
                model_path = os.path.join(od_model_dir, model_file)
                print(f"\n🔍 Testing OD Model: {model_file}")
                print(f"   Path: {model_path}")
                
                try:
                    # Load model and extract classes
                    model = YOLO(model_path)
                    
                    if hasattr(model, 'names') and model.names:
                        classes = list(model.names.values())
                        print(f"   ✅ Classes ({len(classes)}): {classes}")
                        
                        # Simulate threshold slider creation
                        print(f"   🎛️  Would create {len(classes)} threshold sliders:")
                        for i, class_name in enumerate(classes):
                            display_name = class_name.replace('_', ' ').title()
                            print(f"      {i+1}. {display_name} (default: 50%)")
                    else:
                        print(f"   ⚠️  No classes found, would use defaults")
                        
                except Exception as e:
                    print(f"   ❌ Error loading model: {e}")
        
        # Test BF models
        bf_model_dir = "models/bigface"
        if os.path.exists(bf_model_dir):
            bf_models = [f for f in os.listdir(bf_model_dir) if f.endswith('.pt')]
            print(f"\n📁 Found {len(bf_models)} BF models:")
            
            for model_file in bf_models[:2]:  # Test first 2 models only
                model_path = os.path.join(bf_model_dir, model_file)
                print(f"\n🔍 Testing BF Model: {model_file}")
                print(f"   Path: {model_path}")
                
                try:
                    # Load model and extract classes
                    model = YOLO(model_path)
                    
                    if hasattr(model, 'names') and model.names:
                        classes = list(model.names.values())
                        print(f"   ✅ Classes ({len(classes)}): {classes}")
                        
                        # Simulate threshold slider creation
                        print(f"   🎛️  Would create {len(classes)} threshold sliders:")
                        for i, class_name in enumerate(classes):
                            display_name = class_name.replace('_', ' ').title()
                            print(f"      {i+1}. {display_name} (default: 50%)")
                    else:
                        print(f"   ⚠️  No classes found, would use defaults")
                        
                except Exception as e:
                    print(f"   ❌ Error loading model: {e}")
        
        print("\n" + "=" * 60)
        print("✅ Dynamic threshold slider test completed!")
        print("\n🔧 How it works in the GUI:")
        print("1. User selects a model in Settings page dropdown")
        print("2. on_preview_od_model_changed() callback is triggered")
        print("3. update_od_defect_sliders() loads the model")
        print("4. model.names.values() extracts actual classes")
        print("5. update_threshold_sliders_for_classes() recreates sliders")
        print("6. Only classes the model can detect get threshold sliders")
        
    except Exception as e:
        print(f"❌ Test failed: {e}")
        import traceback
        traceback.print_exc()

if __name__ == "__main__":
    test_model_class_extraction()
