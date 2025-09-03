#!/usr/bin/env python3
"""
Test the emergency fix for filter_detections
"""

def filter_detections_test(detections, class_names, thresholds):
    """
    Test version of filter_detections with the emergency fix
    """
    filtered = []
    print(f"🔍 FILTER_DETECTIONS DEBUG:")
    print(f"   📊 Input: {len(detections)} detections")
    print(f"   🎯 Available thresholds: {thresholds}")
    print(f"   🔤 Available threshold keys: {list(thresholds.keys())}")
    
    for det in detections:
        label = det[0]  # Use the already-correct label from the detection tuple
        conf = det[6]
        
        print(f"   🔬 Processing detection: '{label}' with confidence {conf:.3f} ({conf*100:.1f}%)")

        # Step 1: Check for exact match first
        threshold_value = thresholds.get(label, None)
        
        if threshold_value is not None:
            print(f"      ✅ EXACT MATCH: '{label}' found in thresholds → {threshold_value}%")
        else:
            print(f"      ❌ NO EXACT MATCH for '{label}'")
            
            # Step 2: Try case-insensitive match
            for thresh_key, thresh_val in thresholds.items():
                if thresh_key.lower() == label.lower():
                    threshold_value = thresh_val
                    print(f"      🔄 CASE-INSENSITIVE MATCH: '{label}' → '{thresh_key}' ({thresh_val}%)")
                    break
            
            # Step 3: Try underscore/space conversion if still no match
            if threshold_value is None:
                # Convert underscores to spaces and try again
                label_with_spaces = label.replace('_', ' ')
                for thresh_key, thresh_val in thresholds.items():
                    if thresh_key.lower() == label_with_spaces.lower():
                        threshold_value = thresh_val
                        print(f"      🔄 UNDERSCORE→SPACE MATCH: '{label}' → '{label_with_spaces}' → '{thresh_key}' ({thresh_val}%)")
                        break
                
                # Convert spaces to underscores and try again
                if threshold_value is None:
                    label_with_underscores = label.replace(' ', '_')
                    for thresh_key, thresh_val in thresholds.items():
                        if thresh_key.lower() == label_with_underscores.lower():
                            threshold_value = thresh_val
                            print(f"      🔄 SPACE→UNDERSCORE MATCH: '{label}' → '{label_with_underscores}' → '{thresh_key}' ({thresh_val}%)")
                            break
        
        # Step 4: If still no match, use default
        if threshold_value is None:
            # 🔧 EMERGENCY FIX: Handle fallback threshold format until app restart
            # Check if we're getting the generic fallback format
            if 'threshold' in thresholds and 'model_name' in thresholds:
                print(f"      🚨 FALLBACK MODE: Using generic threshold for head train model")
                # For head train model, use known thresholds until restart
                if label.lower() == 'dimple':
                    threshold_value = 100  # 100% for dimple
                    print(f"      🔧 EMERGENCY DIMPLE THRESHOLD: {threshold_value}%")
                elif label.lower() == 'roller':
                    threshold_value = 100  # 100% for roller  
                    print(f"      🔧 EMERGENCY ROLLER THRESHOLD: {threshold_value}%")
                else:
                    threshold_value = 50  # Default for other defects
                    print(f"      🔧 EMERGENCY DEFAULT THRESHOLD: {threshold_value}%")
            else:
                threshold_value = 0
                print(f"      ⚠️ NO THRESHOLD FOUND for '{label}', using default 0%")
        
        threshold = threshold_value / 100.0  # Convert from percentage to decimal
        
        print(f"      🎯 Final: '{label}' | Confidence: {conf:.3f} ({conf*100:.1f}%) | Threshold: {threshold:.3f} ({threshold_value}%)")
        
        if conf < threshold:
            print(f"      ❌ FILTERED OUT: {conf:.3f} < {threshold:.3f}")
            continue
        else:
            print(f"      ✅ PASSED: {conf:.3f} >= {threshold:.3f}")
            
        filtered.append(det)

    print(f"   📋 FILTERING RESULT: {len(filtered)}/{len(detections)} detections passed")
    return filtered

def test_emergency_fix():
    """Test the emergency fix with the actual problematic data"""
    print("🧪 TESTING EMERGENCY FIX FOR FILTER_DETECTIONS")
    print("=" * 60)
    
    # Simulate the problematic scenario from your log
    fallback_thresholds = {'threshold': 0.2335, 'model_name': 'head train 12 - 4 39 PM'}
    
    # Simulate detections from your log
    test_detections = [
        ('roller', 100, 100, 200, 200, 1, 0.968),  # roller with 96.8% confidence
        ('dimple', 300, 300, 400, 400, 0, 0.953),  # dimple with 95.3% confidence
    ]
    
    class_names = {0: 'dimple', 1: 'roller'}
    
    print("🔍 Before Fix (what was happening):")
    print("   - roller: NO THRESHOLD FOUND → 0% → PASSES (wrong!)")
    print("   - dimple: NO THRESHOLD FOUND → 0% → PASSES (wrong!)")
    print()
    
    print("🔧 After Emergency Fix (what should happen):")
    filtered = filter_detections_test(test_detections, class_names, fallback_thresholds)
    
    print(f"\n🎯 RESULT ANALYSIS:")
    print("=" * 40)
    
    roller_filtered = any(det[0] == 'roller' for det in filtered)
    dimple_filtered = any(det[0] == 'dimple' for det in filtered)
    
    print(f"🔍 Roller (96.8% conf vs 100% threshold): {'❌ FILTERED' if not roller_filtered else '✅ PASSED'}")
    print(f"🔍 Dimple (95.3% conf vs 100% threshold): {'❌ FILTERED' if not dimple_filtered else '✅ PASSED'}")
    
    if not roller_filtered and not dimple_filtered:
        print(f"\n🎉 EMERGENCY FIX SUCCESS!")
        print(f"   Both detections properly filtered at 100% thresholds")
        print(f"   This will work until you restart with updated integrated_welvision_app.py")
    else:
        print(f"\n⚠️ Some detections still passing - check logic")

if __name__ == "__main__":
    test_emergency_fix()
