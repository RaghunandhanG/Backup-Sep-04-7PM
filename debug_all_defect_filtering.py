#!/usr/bin/env python3
"""
COMPREHENSIVE DEFECT FILTERING DEBUG

This script helps debug why filtering only works for Roller and not other defects.
It will test:
1. What class names the YOLO models actually return
2. How these map to threshold slider names
3. The exact filtering logic for each defect type
"""

def simulate_common_detection_scenarios():
    """Simulate detection scenarios for all defect types"""
    print("🧪 SIMULATING COMMON DETECTION SCENARIOS")
    print("=" * 60)
    
    # Possible YOLO class name variations we might encounter
    detection_scenarios = [
        # Rust variations
        ("rust", 0.85),
        ("Rust", 0.90),
        ("RUST", 0.88),
        
        # Dent variations  
        ("dent", 0.75),
        ("Dent", 0.82),
        ("DENT", 0.78),
        
        # Damage variations
        ("damage", 0.80),
        ("Damage", 0.87),
        ("DAMAGE", 0.83),
        
        # Roller variations
        ("roller", 0.90),
        ("Roller", 0.95),
        ("ROLLER", 0.92),
        
        # OD-specific defects with space/underscore variations
        ("spherical_mark", 0.86),
        ("Spherical Mark", 0.89),
        ("spherical mark", 0.84),
        
        ("flat_line", 0.77),
        ("Flat Line", 0.81),
        ("flat line", 0.79),
        
        ("damage_on_end", 0.93),
        ("Damage on End", 0.88),
        ("damage on end", 0.91),
    ]
    
    # Threshold settings from GUI (exact names from sliders)
    od_thresholds = {
        "Rust": 85,
        "Dent": 80, 
        "Spherical Mark": 90,
        "Damage": 85,
        "Flat Line": 80,
        "Damage on End": 90,
        "Roller": 95
    }
    
    bf_thresholds = {
        "Rust": 80,
        "Dent": 75,
        "Damage": 85, 
        "Roller": 90
    }
    
    print(f"📊 OD Threshold settings: {od_thresholds}")
    print(f"📊 BF Threshold settings: {bf_thresholds}")
    print()
    
    # Test each detection scenario
    for label, conf in detection_scenarios:
        print(f"🔍 TESTING: '{label}' with {conf:.2f} confidence ({conf*100:.0f}%)")
        
        # Test against OD thresholds
        od_result = test_filtering_match(label, conf, od_thresholds, "OD")
        
        # Test against BF thresholds (for applicable defects)
        if label.lower() in ['rust', 'dent', 'damage', 'roller']:
            bf_result = test_filtering_match(label, conf, bf_thresholds, "BF")
        else:
            print(f"   🔷 BF: N/A (not a BF defect type)")
        
        print()


def test_filtering_match(detection_label, confidence, thresholds, model_type):
    """Test how a detection matches against thresholds"""
    
    # Step 1: Try exact match
    threshold_value = thresholds.get(detection_label, None)
    
    if threshold_value is not None:
        match_type = "EXACT"
        matched_key = detection_label
    else:
        # Step 2: Try case-insensitive match
        threshold_value = None
        matched_key = None
        
        for thresh_key, thresh_val in thresholds.items():
            if thresh_key.lower() == detection_label.lower():
                threshold_value = thresh_val
                matched_key = thresh_key
                match_type = "CASE-INSENSITIVE"
                break
        
        if threshold_value is None:
            # Step 3: No match - use default
            threshold_value = 0
            matched_key = "NO_MATCH"
            match_type = "DEFAULT"
    
    # Calculate filtering result
    threshold_decimal = threshold_value / 100.0
    passes_filter = confidence >= threshold_decimal
    
    # Print result
    if match_type == "EXACT":
        print(f"   ✅ {model_type}: EXACT MATCH '{detection_label}' → '{matched_key}' ({threshold_value}%) → {'PASS' if passes_filter else 'FILTER'}")
    elif match_type == "CASE-INSENSITIVE":
        print(f"   🔄 {model_type}: CASE MATCH '{detection_label}' → '{matched_key}' ({threshold_value}%) → {'PASS' if passes_filter else 'FILTER'}")
    else:
        print(f"   ❌ {model_type}: NO MATCH '{detection_label}' → DEFAULT ({threshold_value}%) → {'PASS' if passes_filter else 'FILTER'}")
    
    return passes_filter


def test_real_threshold_values():
    """Test with the actual threshold values from the user's image"""
    print("🎯 TESTING WITH ACTUAL THRESHOLD VALUES FROM IMAGE")
    print("=" * 60)
    
    # From the user's image, the OD thresholds are:
    actual_od_thresholds = {
        "Rust": 0,           # 0%
        "Dent": 0,           # 0%  
        "Spherical Mark": 0, # 0%
        "Damage": 11,        # 11%
        "Flat Line": 0,      # 0%
        "Damage on End": 79, # 79%
        "Roller": 97         # 97%
    }
    
    # BF thresholds (all 50% from image)
    actual_bf_thresholds = {
        "Rust": 50,
        "Dent": 50,
        "Damage": 50,
        "Roller": 50
    }
    
    print(f"📊 ACTUAL OD THRESHOLDS: {actual_od_thresholds}")
    print(f"📊 ACTUAL BF THRESHOLDS: {actual_bf_thresholds}")
    print()
    
    # Test scenarios with these actual thresholds
    test_cases = [
        ("Rust", 0.45),      # 45% - should pass OD (0%) but not BF (50%)
        ("Dent", 0.30),      # 30% - should pass OD (0%) but not BF (50%)  
        ("Damage", 0.20),    # 20% - should pass OD (11%) but not BF (50%)
        ("Roller", 0.90),    # 90% - should not pass OD (97%) but should pass BF (50%)
        ("Damage on End", 0.85), # 85% - should pass OD (79%)
    ]
    
    print("🧪 TESTING WITH ACTUAL THRESHOLD VALUES:")
    for label, conf in test_cases:
        print(f"\n🔍 CASE: '{label}' with {conf:.2f} confidence ({conf*100:.0f}%)")
        
        # Test OD filtering
        od_passes = test_filtering_match(label, conf, actual_od_thresholds, "OD")
        
        # Test BF filtering (if applicable)
        if label in actual_bf_thresholds:
            bf_passes = test_filtering_match(label, conf, actual_bf_thresholds, "BF")
        
        # Summary
        if label == "Roller" and conf == 0.90:
            if not od_passes:
                print(f"   ✅ CORRECT: 90% roller filtered by 97% OD threshold")
            else:
                print(f"   ❌ ERROR: 90% roller should be filtered by 97% OD threshold")


def identify_potential_issues():
    """Identify potential issues with the filtering system"""
    print("\n🔧 POTENTIAL ISSUES TO CHECK")
    print("=" * 60)
    
    issues = [
        "1. YOLO model returns 'roller' but threshold slider is 'Roller' (case mismatch)",
        "2. YOLO model returns 'flat_line' but threshold slider is 'Flat Line' (underscore vs space)",
        "3. Some threshold sliders not properly connected to callback system",
        "4. Shared_data not being updated for all defect types",
        "5. App threshold dictionaries missing some defect types",
        "6. Threshold callbacks only registered for certain defects",
        "7. Model class names different from expected slider names"
    ]
    
    for issue in issues:
        print(f"   ❗ {issue}")
    
    print("\n🎯 DEBUGGING STEPS:")
    print("   1. Run model preview and watch console for all detection types")
    print("   2. Adjust each threshold slider and verify callback is triggered")
    print("   3. Check 'ALL CURRENT OD/BF THRESHOLDS' debug output")
    print("   4. Verify YOLO class names match threshold slider names")
    print("   5. Test filtering with non-roller detections")


if __name__ == "__main__":
    print("🚀 COMPREHENSIVE DEFECT FILTERING DEBUG")
    print("🔍 Why filtering works for Roller but not other defects")
    print()
    
    simulate_common_detection_scenarios()
    test_real_threshold_values() 
    identify_potential_issues()
    
    print("\n" + "=" * 60)
    print("🎯 NEXT STEPS:")
    print("1. Run WelVision model preview")
    print("2. Generate detections for different defect types (not just roller)")
    print("3. Adjust threshold sliders for different defects") 
    print("4. Watch console output for threshold updates and filtering decisions")
    print("5. Check if YOLO class names exactly match threshold slider names")
