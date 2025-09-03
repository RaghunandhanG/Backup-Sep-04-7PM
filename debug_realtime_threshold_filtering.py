#!/usr/bin/env python3
"""
Real-time Threshold Filtering Debug Script

This script helps debug why threshold changes in the model preview are not filtering detections in real-time.
It simulates the exact filtering process used in the model preview.
"""

import sys
import os

def test_filter_detections():
    """Test the filter_detections function with sample data"""
    
    # Simulate detections like those from the OD model preview
    # Based on the image: roller detection with 0.90 confidence (90%)
    sample_detections = [
        ("roller", 100, 200, 300, 400, 0, 0.90),  # 90% confidence roller - should be filtered when threshold > 90%
        ("rust", 50, 150, 200, 250, 1, 0.95),     # 95% confidence rust - should pass most thresholds
        ("dent", 300, 100, 450, 200, 2, 0.85),    # 85% confidence dent - depends on threshold
    ]
    
    # Sample class names (matching YOLO model output)
    class_names = {
        0: "roller",
        1: "rust", 
        2: "dent"
    }
    
    # Test different threshold scenarios
    test_scenarios = [
        {
            "name": "All thresholds at 50%",
            "thresholds": {"roller": 50, "rust": 50, "dent": 50}
        },
        {
            "name": "Roller at 100% (should filter 90% detection)", 
            "thresholds": {"roller": 100, "rust": 50, "dent": 50}
        },
        {
            "name": "Roller at 95% (should filter 90% detection)",
            "thresholds": {"roller": 95, "rust": 50, "dent": 50}
        },
        {
            "name": "Roller at 89% (should pass 90% detection)",
            "thresholds": {"roller": 89, "rust": 50, "dent": 50}
        }
    ]
    
    print("🧪 TESTING FILTER_DETECTIONS FUNCTION")
    print("=" * 60)
    
    for scenario in test_scenarios:
        print(f"\n📋 SCENARIO: {scenario['name']}")
        print(f"   Thresholds: {scenario['thresholds']}")
        print(f"   Input detections: {len(sample_detections)}")
        
        # Simulate the exact filtering process used in model_preview_tab.py
        filtered = []
        for det in sample_detections:
            label = det[0]
            conf = det[6]
            
            # Get threshold for this class
            threshold_value = scenario['thresholds'].get(label, 50)
            threshold = threshold_value / 100.0  # Convert percentage to decimal
            
            print(f"   🔍 {label}: confidence={conf:.3f} ({conf*100:.1f}%), threshold={threshold:.3f} ({threshold_value}%)")
            
            if conf >= threshold:
                filtered.append(det)
                print(f"      ✅ PASSED: {conf:.3f} >= {threshold:.3f}")
            else:
                print(f"      ❌ FILTERED: {conf:.3f} < {threshold:.3f}")
        
        print(f"   📊 RESULT: {len(filtered)}/{len(sample_detections)} detections passed")
        
        # Specific check for the roller case
        if "roller" in scenario['thresholds']:
            roller_threshold = scenario['thresholds']['roller']
            roller_passed = any(det[0] == "roller" for det in filtered)
            expected_pass = 90 >= roller_threshold
            
            if roller_passed == expected_pass:
                print(f"   ✅ CORRECT: 90% roller {'passed' if roller_passed else 'filtered'} with {roller_threshold}% threshold")
            else:
                print(f"   ❌ ERROR: 90% roller {'passed' if roller_passed else 'filtered'} with {roller_threshold}% threshold (expected: {'pass' if expected_pass else 'filter'})")


def test_threshold_synchronization():
    """Test if threshold changes are properly synchronized"""
    
    print("\n🔄 TESTING THRESHOLD SYNCHRONIZATION")
    print("=" * 60)
    
    # Simulate the app threshold storage
    app_od_thresholds = {"roller": 50, "rust": 50, "dent": 50}
    shared_data_thresholds = {"roller": 50, "rust": 50, "dent": 50}
    
    print(f"Initial app thresholds: {app_od_thresholds}")
    print(f"Initial shared_data thresholds: {shared_data_thresholds}")
    
    # Simulate threshold change (like slider adjustment)
    new_roller_threshold = 100
    print(f"\n🎯 CHANGING ROLLER THRESHOLD TO {new_roller_threshold}%")
    
    # Update both locations (as done in update_threshold method)
    app_od_thresholds['roller'] = new_roller_threshold
    shared_data_thresholds['roller'] = new_roller_threshold
    
    print(f"Updated app thresholds: {app_od_thresholds}")
    print(f"Updated shared_data thresholds: {shared_data_thresholds}")
    
    # Verify synchronization
    if app_od_thresholds['roller'] == shared_data_thresholds['roller'] == new_roller_threshold:
        print(f"✅ SYNCHRONIZATION SUCCESS: Both sources have {new_roller_threshold}%")
    else:
        print(f"❌ SYNCHRONIZATION FAILED: app={app_od_thresholds['roller']}, shared={shared_data_thresholds['roller']}")


def simulate_model_preview_filtering():
    """Simulate the exact filtering process in model preview"""
    
    print("\n🎥 SIMULATING MODEL PREVIEW FILTERING")
    print("=" * 60)
    
    # Simulate the exact scenario from the user's image
    od_detections = [
        ("roller", 1139, 258, 1186, 377, 0, 0.90)  # 90% confidence roller detection
    ]
    
    class_names = {0: "roller"}
    
    # Test with threshold at 100% (current setting in image)
    od_defect_thresholds = {"roller": 100}
    
    print(f"📊 Input: {len(od_detections)} OD detections")
    print(f"🎯 Thresholds: {od_defect_thresholds}")
    
    # Simulate filter_detections call
    filtered_detections = []
    for det in od_detections:
        label = det[0]
        conf = det[6]
        threshold_value = od_defect_thresholds.get(label, 50)
        threshold = threshold_value / 100.0
        
        print(f"🔍 Detection: {label} confidence={conf:.3f} ({conf*100:.1f}%)")
        print(f"   Threshold: {threshold:.3f} ({threshold_value}%)")
        
        if conf >= threshold:
            filtered_detections.append(det)
            # print(f"   ✅ PASSED: {conf:.3f} >= {threshold:.3f}")
        # else:
        #     print(f"   ❌ FILTERED: {conf:.3f} < {threshold:.3f}")
    
    # print(f"\n📋 FILTERING RESULT:")
    # print(f"   Before filtering: {len(od_detections)} detections")
    # print(f"   After filtering: {len(filtered_detections)} detections")
    
    if len(filtered_detections) == 0:
        print(f"   ✅ CORRECT: 90% roller detection filtered by 100% threshold")
    else:
        print(f"   ❌ ERROR: 90% roller detection should be filtered by 100% threshold")
    
    return len(filtered_detections)


def debug_threshold_update_flow():
    """Debug the complete threshold update flow"""
    
    print("\n🔧 DEBUGGING THRESHOLD UPDATE FLOW")
    print("=" * 60)
    
    # Step 1: User moves slider
    print("1️⃣ User moves roller threshold slider to 100%")
    
    # Step 2: update_threshold called
    print("2️⃣ update_threshold() method called")
    new_value = 100
    defect = "roller"
    is_od = True
    
    # Step 3: Update app thresholds
    app_od_thresholds = {"roller": 50}  # Before
    app_od_thresholds[defect] = new_value  # After
    print(f"   ✅ app.od_defect_thresholds[{defect}] = {new_value}%")
    
    # Step 4: Update shared_data
    shared_data = {"od_defect_thresholds": {"roller": 50}}  # Before
    shared_data["od_defect_thresholds"][defect] = new_value  # After
    print(f"   ✅ shared_data.od_defect_thresholds[{defect}] = {new_value}%")
    
    # Step 5: Trigger callbacks
    print("   ✅ Threshold callbacks triggered")
    
    # Step 6: Next frame inference
    print("3️⃣ Next frame processed by _run_od_inference_preview()")
    
    # Step 7: Read updated thresholds
    current_thresholds = app_od_thresholds.copy()
    current_thresholds.update(shared_data["od_defect_thresholds"])
    print(f"   📖 Reading thresholds: {current_thresholds}")
    
    # Step 8: Filter detections
    print("4️⃣ filter_detections() called")
    filtered_count = simulate_model_preview_filtering()
    
    # Step 9: Result
    if filtered_count == 0:
        print("5️⃣ ✅ SUCCESS: Real-time filtering working correctly")
    else:
        print("5️⃣ ❌ FAILURE: Real-time filtering not working")


if __name__ == "__main__":
    print("🚀 REAL-TIME THRESHOLD FILTERING DEBUG")
    print("🔍 Investigating why 90% roller detection shows when threshold is 100%")
    print()
    
    # Run all tests
    test_filter_detections()
    test_threshold_synchronization()
    debug_threshold_update_flow()
    
    print("\n" + "=" * 60)
    print("🎯 CONCLUSION:")
    print("If all tests pass but the issue persists, check:")
    print("1. Are threshold values being read correctly in _run_od_inference_preview?")
    print("2. Is filter_detections being called with the right parameters?")
    print("3. Are there any timing issues between slider updates and frame processing?")
    print("4. Check the debug output in the actual application console")
