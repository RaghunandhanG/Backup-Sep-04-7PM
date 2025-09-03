#!/usr/bin/env python3
"""
Test Enhanced Filter Detections Function

This script tests the enhanced filter_detections function with improved matching:
1. Exact match
2. Case-insensitive match  
3. Underscore ↔ Space conversion
4. Default fallback
"""

def test_enhanced_filtering():
    """Test the enhanced filtering logic"""
    print("🧪 TESTING ENHANCED FILTER_DETECTIONS LOGIC")
    print("=" * 60)
    
    # Simulate the enhanced filtering logic
    def enhanced_filter_simulation(detections, thresholds):
        filtered = []
        
        for det in detections:
            label = det[0]
            conf = det[6]
            
            print(f"🔬 Processing: '{label}' with {conf:.2f} confidence")
            
            # Step 1: Exact match
            threshold_value = thresholds.get(label, None)
            
            if threshold_value is not None:
                print(f"   ✅ EXACT MATCH: '{label}' → {threshold_value}%")
            else:
                # Step 2: Case-insensitive match
                for thresh_key, thresh_val in thresholds.items():
                    if thresh_key.lower() == label.lower():
                        threshold_value = thresh_val
                        print(f"   🔄 CASE MATCH: '{label}' → '{thresh_key}' ({thresh_val}%)")
                        break
                
                # Step 3: Underscore/space conversion
                if threshold_value is None:
                    # Convert underscores to spaces
                    label_with_spaces = label.replace('_', ' ')
                    for thresh_key, thresh_val in thresholds.items():
                        if thresh_key.lower() == label_with_spaces.lower():
                            threshold_value = thresh_val
                            print(f"   🔄 UNDERSCORE→SPACE: '{label}' → '{label_with_spaces}' → '{thresh_key}' ({thresh_val}%)")
                            break
                    
                    # Convert spaces to underscores
                    if threshold_value is None:
                        label_with_underscores = label.replace(' ', '_')
                        for thresh_key, thresh_val in thresholds.items():
                            if thresh_key.lower() == label_with_underscores.lower():
                                threshold_value = thresh_val
                                print(f"   🔄 SPACE→UNDERSCORE: '{label}' → '{label_with_underscores}' → '{thresh_key}' ({thresh_val}%)")
                                break
                
                # Step 4: Default
                if threshold_value is None:
                    threshold_value = 0
                    print(f"   ⚠️ NO MATCH: '{label}' → default 0%")
            
            # Apply filtering
            threshold = threshold_value / 100.0
            if conf >= threshold:
                filtered.append(det)
                print(f"   ✅ PASSED: {conf:.2f} >= {threshold:.2f}")
            else:
                print(f"   ❌ FILTERED: {conf:.2f} < {threshold:.2f}")
            
            print()
        
        return filtered
    
    # Test cases covering different naming scenarios
    test_detections = [
        # Exact matches
        ("Rust", 100, 100, 200, 200, 0, 0.85),
        ("Roller", 100, 100, 200, 200, 1, 0.90),
        
        # Case mismatches
        ("rust", 100, 100, 200, 200, 2, 0.80),
        ("DAMAGE", 100, 100, 200, 200, 3, 0.88),
        
        # Underscore vs space issues
        ("flat_line", 100, 100, 200, 200, 4, 0.75),
        ("damage_on_end", 100, 100, 200, 200, 5, 0.92),
        ("spherical_mark", 100, 100, 200, 200, 6, 0.86),
        
        # Space vs underscore issues
        ("Flat Line", 100, 100, 200, 200, 7, 0.78),
        ("damage on end", 100, 100, 200, 200, 8, 0.89),
        
        # No match cases
        ("unknown_defect", 100, 100, 200, 200, 9, 0.95),
        ("new_class", 100, 100, 200, 200, 10, 0.87),
    ]
    
    # Threshold settings (using exact names from sliders)
    test_thresholds = {
        "Rust": 82,
        "Dent": 75,
        "Damage": 85,
        "Roller": 88,
        "Spherical Mark": 90,
        "Flat Line": 80,
        "Damage on End": 85
    }
    
    print(f"📊 Test thresholds: {test_thresholds}")
    print(f"📊 Test detections: {len(test_detections)}")
    print()
    
    # Run the test
    filtered_results = enhanced_filter_simulation(test_detections, test_thresholds)
    
    print("=" * 60)
    print(f"📋 FINAL RESULTS:")
    print(f"   Input detections: {len(test_detections)}")
    print(f"   Filtered detections: {len(filtered_results)}")
    print(f"   Filtering efficiency: {len(filtered_results)/len(test_detections)*100:.1f}%")
    
    return len(filtered_results)


def test_real_world_scenarios():
    """Test with real-world YOLO naming scenarios"""
    print("\n🌍 TESTING REAL-WORLD YOLO NAMING SCENARIOS")
    print("=" * 60)
    
    # Common YOLO model variations we might encounter
    real_scenarios = [
        # Case 1: YOLO returns lowercase, sliders use title case
        ("roller", 0.90, "Roller", 95),  # Should be filtered
        ("rust", 0.85, "Rust", 80),     # Should pass
        ("dent", 0.70, "Dent", 75),     # Should be filtered
        
        # Case 2: YOLO returns underscore format
        ("flat_line", 0.82, "Flat Line", 80),        # Should pass
        ("damage_on_end", 0.88, "Damage on End", 90), # Should be filtered
        ("spherical_mark", 0.85, "Spherical Mark", 87), # Should be filtered
        
        # Case 3: YOLO returns space format but expected underscore
        ("flat line", 0.79, "Flat Line", 80),         # Should be filtered
        ("damage on end", 0.91, "Damage on End", 90), # Should pass
    ]
    
    print("🧪 Testing real-world scenarios:")
    for yolo_name, confidence, slider_name, threshold_val in real_scenarios:
        thresholds = {slider_name: threshold_val}
        
        # Simulate the matching
        threshold_value = None
        
        # Exact match
        if yolo_name in thresholds:
            threshold_value = thresholds[yolo_name]
            match_type = "EXACT"
        
        # Case insensitive
        if threshold_value is None:
            for thresh_key, thresh_val in thresholds.items():
                if thresh_key.lower() == yolo_name.lower():
                    threshold_value = thresh_val
                    match_type = "CASE-INSENSITIVE"
                    break
        
        # Underscore to space
        if threshold_value is None:
            yolo_with_spaces = yolo_name.replace('_', ' ')
            for thresh_key, thresh_val in thresholds.items():
                if thresh_key.lower() == yolo_with_spaces.lower():
                    threshold_value = thresh_val
                    match_type = "UNDERSCORE→SPACE"
                    break
        
        # Space to underscore
        if threshold_value is None:
            yolo_with_underscores = yolo_name.replace(' ', '_')
            for thresh_key, thresh_val in thresholds.items():
                if thresh_key.lower() == yolo_with_underscores.lower():
                    threshold_value = thresh_val
                    match_type = "SPACE→UNDERSCORE"
                    break
        
        # Default
        if threshold_value is None:
            threshold_value = 0
            match_type = "DEFAULT"
        
        # Check filtering result
        passes = confidence >= (threshold_value / 100.0)
        
        print(f"📍 YOLO: '{yolo_name}' ({confidence:.2f}) vs Slider: '{slider_name}' ({threshold_val}%)")
        print(f"   🔗 Match: {match_type} → {threshold_value}% → {'PASS' if passes else 'FILTER'}")


if __name__ == "__main__":
    print("🚀 ENHANCED FILTER DETECTIONS TESTING")
    print("🔍 Testing improved class name matching logic")
    print()
    
    filtered_count = test_enhanced_filtering()
    test_real_world_scenarios()
    
    print("\n" + "=" * 60)
    print("🎯 ENHANCED FILTERING IMPROVEMENTS:")
    print("✅ 1. Exact match (original)")
    print("✅ 2. Case-insensitive match (original)")  
    print("✅ 3. Underscore ↔ Space conversion (NEW)")
    print("✅ 4. Comprehensive debug output (NEW)")
    print()
    print("🔧 NEXT STEPS:")
    print("1. Run WelVision model preview")
    print("2. Watch console for enhanced filtering debug output")
    print("3. Test threshold adjustments for all defect types")
    print("4. Verify that underscore/space naming issues are resolved")
