#!/usr/bin/env python3
"""
Debug script to check YOLO model class names vs threshold slider names

This script helps identify mismatches between:
1. YOLO model class names (what the model returns)
2. Threshold slider names (what we use in the GUI)
3. How they're matched in filter_detections()
"""

import os
import sys

def check_model_class_names():
    """Check the actual class names in the YOLO models"""
    print("🔍 CHECKING YOLO MODEL CLASS NAMES")
    print("=" * 60)
    
    try:
        from ultralytics import YOLO
        
        # Try to load the models and check their class names
        model_paths = []
        
        # Look for common model files
        current_dir = os.getcwd()
        for file in os.listdir(current_dir):
            if file.endswith('.pt'):
                model_paths.append(file)
        
        if not model_paths:
            print("❌ No .pt model files found in current directory")
            return
        
        print(f"📁 Found model files: {model_paths}")
        
        for model_path in model_paths[:2]:  # Check first 2 models to avoid loading too many
            try:
                print(f"\n🔬 LOADING MODEL: {model_path}")
                model = YOLO(model_path)
                
                if hasattr(model, 'names'):
                    class_names = model.names
                    print(f"   📝 Class names: {class_names}")
                    print(f"   📊 Number of classes: {len(class_names)}")
                    
                    # Check if it's likely OD or BF model based on class names
                    if any('roller' in str(name).lower() for name in class_names.values()):
                        print(f"   🎯 Likely type: OD model (contains 'roller')")
                    else:
                        print(f"   🎯 Likely type: BF model")
                    
                    # List all class names with IDs
                    for class_id, class_name in class_names.items():
                        print(f"      {class_id}: '{class_name}'")
                else:
                    print(f"   ❌ Model has no 'names' attribute")
                    
            except Exception as e:
                print(f"   ❌ Error loading {model_path}: {e}")
        
    except ImportError:
        print("❌ Cannot import ultralytics YOLO")
    except Exception as e:
        print(f"❌ Error: {e}")


def check_threshold_slider_names():
    """Check the threshold slider names used in the GUI"""
    print("\n🎛️ CHECKING THRESHOLD SLIDER NAMES")
    print("=" * 60)
    
    # From model_preview_tab.py
    bf_defect_types = ["Rust", "Dent", "Damage", "Roller"]
    od_defect_types = ["Rust", "Dent", "Spherical Mark", "Damage", "Flat Line", "Damage on End", "Roller"]
    
    print("📊 BigFace (BF) threshold slider names:")
    for i, defect in enumerate(bf_defect_types):
        print(f"   {i}: '{defect}'")
    
    print("\n📊 Object Detection (OD) threshold slider names:")
    for i, defect in enumerate(od_defect_types):
        print(f"   {i}: '{defect}'")


def simulate_class_name_matching():
    """Simulate how class names are matched in filter_detections"""
    print("\n🔄 SIMULATING CLASS NAME MATCHING")
    print("=" * 60)
    
    # Common YOLO class names we might encounter
    possible_yolo_names = [
        "roller", "Roller", "ROLLER",
        "rust", "Rust", "RUST", 
        "dent", "Dent", "DENT",
        "damage", "Damage", "DAMAGE",
        "spherical_mark", "Spherical Mark", "spherical mark",
        "flat_line", "Flat Line", "flat line",
        "damage_on_end", "Damage on End", "damage on end"
    ]
    
    # Threshold names from sliders
    threshold_names = ["Rust", "Dent", "Spherical Mark", "Damage", "Flat Line", "Damage on End", "Roller"]
    
    print("🧪 Testing matching logic for each possible YOLO name:")
    
    for yolo_name in possible_yolo_names:
        print(f"\n🔍 YOLO name: '{yolo_name}'")
        
        # Simulate filter_detections matching logic
        matched_threshold = None
        
        # 1. Try exact match
        for thresh_name in threshold_names:
            if thresh_name == yolo_name:
                matched_threshold = thresh_name
                print(f"   ✅ EXACT MATCH: '{yolo_name}' → '{thresh_name}'")
                break
        
        # 2. Try case-insensitive match
        if matched_threshold is None:
            for thresh_name in threshold_names:
                if thresh_name.lower() == yolo_name.lower():
                    matched_threshold = thresh_name
                    print(f"   ✅ CASE-INSENSITIVE MATCH: '{yolo_name}' → '{thresh_name}'")
                    break
        
        # 3. No match found
        if matched_threshold is None:
            print(f"   ❌ NO MATCH: '{yolo_name}' → using default threshold")


def test_filtering_with_different_names():
    """Test filtering with different defect name variations"""
    print("\n🧪 TESTING FILTERING WITH DIFFERENT DEFECT NAMES")
    print("=" * 60)
    
    # Simulate detection with various naming conventions
    test_detections = [
        ("Rust", 100, 100, 200, 200, 0, 0.85),      # Exact match
        ("rust", 100, 100, 200, 200, 1, 0.90),      # Case mismatch
        ("ROLLER", 100, 100, 200, 200, 2, 0.95),    # Case mismatch
        ("damage", 100, 100, 200, 200, 3, 0.80),    # Case mismatch
        ("flat_line", 100, 100, 200, 200, 4, 0.88), # Underscore vs space
        ("unknown_defect", 100, 100, 200, 200, 5, 0.92), # No match
    ]
    
    # Threshold settings
    thresholds = {
        "Rust": 80,
        "Dent": 70, 
        "Damage": 85,
        "Roller": 90,
        "Flat Line": 75
    }
    
    print(f"📊 Test thresholds: {thresholds}")
    print(f"📊 Test detections: {len(test_detections)}")
    
    # Simulate filtering
    filtered = []
    for det in test_detections:
        label = det[0]
        conf = det[6]
        
        # Find threshold (exact match first)
        threshold_value = thresholds.get(label, None)
        
        # Case-insensitive match
        if threshold_value is None:
            for thresh_key, thresh_val in thresholds.items():
                if thresh_key.lower() == label.lower():
                    threshold_value = thresh_val
                    print(f"   🔄 Case-insensitive match: '{label}' → '{thresh_key}' ({thresh_val}%)")
                    break
        
        # Default if no match
        if threshold_value is None:
            threshold_value = 0
            print(f"   ⚠️ No threshold found for '{label}', using 0%")
        
        threshold = threshold_value / 100.0
        
        print(f"🔍 {label}: confidence={conf:.3f} ({conf*100:.1f}%), threshold={threshold:.3f} ({threshold_value}%)")
        
        if conf >= threshold:
            filtered.append(det)
            print(f"   ✅ PASSED: {conf:.3f} >= {threshold:.3f}")
        else:
            print(f"   ❌ FILTERED: {conf:.3f} < {threshold:.3f}")
    
    print(f"\n📋 RESULT: {len(filtered)}/{len(test_detections)} detections passed filtering")


if __name__ == "__main__":
    print("🚀 YOLO CLASS NAMES VS THRESHOLD SLIDER NAMES DEBUG")
    print("🔍 Investigating defect name matching issues")
    print()
    
    check_model_class_names()
    check_threshold_slider_names()
    simulate_class_name_matching()
    test_filtering_with_different_names()
    
    print("\n" + "=" * 60)
    print("🎯 POTENTIAL ISSUES TO CHECK:")
    print("1. YOLO model class names might use different cases (rust vs Rust)")
    print("2. YOLO model class names might use underscores (flat_line vs Flat Line)")
    print("3. Missing threshold entries for some YOLO classes")
    print("4. Check if all threshold sliders are properly connected to callbacks")
    print("5. Verify threshold updates are synchronized for all defect types")
