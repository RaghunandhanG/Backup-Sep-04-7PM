#!/usr/bin/env python3
"""
Debug Script for Threshold Filter Issues

This script helps debug why threshold slider changes are not reflected in the GUI filtering.
"""

import sys
import os

# Add current directory to path
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

def test_filter_detections():
    """Test the filter_detections function directly"""
    print("🧪 Testing filter_detections function...")
    print("=" * 60)
    
    try:
        from backend import filter_detections
        
        # Create test detections
        test_detections = [
            ("scratch", 100, 100, 200, 200, 0, 0.85),     # 85% confidence
            ("dent", 150, 150, 250, 250, 1, 0.65),        # 65% confidence  
            ("crack", 200, 200, 300, 300, 2, 0.45),       # 45% confidence
            ("hole", 250, 250, 350, 350, 3, 0.25),        # 25% confidence
        ]
        
        # Test with different threshold scenarios
        
        # Test Case 1: Low thresholds (should pass most)
        print("\n🔍 Test Case 1: Low thresholds (30%)")
        low_thresholds = {
            "scratch": 30,
            "dent": 30, 
            "crack": 30,
            "hole": 30
        }
        
        filtered = filter_detections(test_detections, {}, low_thresholds)
        print(f"   Input: {len(test_detections)} detections")
        print(f"   Output: {len(filtered)} detections")
        for det in filtered:
            print(f"   ✅ PASSED: {det[0]} - {det[6]*100:.1f}%")
        
        # Test Case 2: High thresholds (should filter most)
        print("\n🔍 Test Case 2: High thresholds (70%)")
        high_thresholds = {
            "scratch": 70,
            "dent": 70,
            "crack": 70, 
            "hole": 70
        }
        
        filtered = filter_detections(test_detections, {}, high_thresholds)
        print(f"   Input: {len(test_detections)} detections")
        print(f"   Output: {len(filtered)} detections")
        for det in filtered:
            print(f"   ✅ PASSED: {det[0]} - {det[6]*100:.1f}%")
        
        # Test Case 3: Mixed thresholds
        print("\n🔍 Test Case 3: Mixed thresholds")
        mixed_thresholds = {
            "scratch": 80,  # Should pass (85% > 80%)
            "dent": 60,     # Should pass (65% > 60%)
            "crack": 50,    # Should fail (45% < 50%)
            "hole": 20      # Should pass (25% > 20%)
        }
        
        filtered = filter_detections(test_detections, {}, mixed_thresholds)
        print(f"   Input: {len(test_detections)} detections")
        print(f"   Output: {len(filtered)} detections")
        for det in filtered:
            print(f"   ✅ PASSED: {det[0]} - {det[6]*100:.1f}%")
        
        print("\n" + "=" * 60)
        print("✅ filter_detections function test completed!")
        
    except Exception as e:
        print(f"❌ Error testing filter_detections: {e}")
        import traceback
        traceback.print_exc()

def simulate_threshold_change():
    """Simulate what happens when threshold sliders change"""
    print("\n🎛️ Simulating threshold slider changes...")
    print("=" * 60)
    
    # Simulate app structure
    class MockApp:
        def __init__(self):
            self.od_defect_thresholds = {
                "scratch": 50,
                "dent": 40,
                "crack": 60,
                "hole": 30
            }
            self.bf_defect_thresholds = {
                "scratch": 45,
                "dent": 35,
                "crack": 55,
                "hole": 25
            }
            self.shared_data = {
                'od_defect_thresholds': self.od_defect_thresholds.copy(),
                'bf_defect_thresholds': self.bf_defect_thresholds.copy()
            }
    
    app = MockApp()
    print(f"📊 Initial OD thresholds: {app.od_defect_thresholds}")
    print(f"📊 Initial BF thresholds: {app.bf_defect_thresholds}")
    
    # Simulate threshold change (what should happen when slider moves)
    print(f"\n🔄 Simulating: User changes 'scratch' threshold from 50% to 80%")
    
    # Step 1: Update app threshold (what should happen immediately)
    app.od_defect_thresholds["scratch"] = 80
    print(f"✅ Updated app.od_defect_thresholds: {app.od_defect_thresholds}")
    
    # Step 2: Update shared_data (for running processes)
    shared_od = dict(app.shared_data['od_defect_thresholds'])
    shared_od["scratch"] = 80
    app.shared_data['od_defect_thresholds'] = shared_od
    print(f"✅ Updated shared_data: {dict(app.shared_data['od_defect_thresholds'])}")
    
    # Step 3: Test filtering with new threshold
    test_detections = [
        ("scratch", 100, 100, 200, 200, 0, 0.75),     # 75% confidence - should fail with 80% threshold
        ("scratch", 150, 150, 250, 250, 0, 0.85),     # 85% confidence - should pass with 80% threshold
    ]
    
    print(f"\n🧪 Testing filter_detections with new threshold...")
    try:
        from backend import filter_detections
        filtered = filter_detections(test_detections, {}, app.od_defect_thresholds)
        print(f"   Input: {len(test_detections)} detections")
        print(f"   Output: {len(filtered)} detections")
        for det in filtered:
            print(f"   ✅ PASSED: {det[0]} - {det[6]*100:.1f}% >= 80%")
        
        if len(filtered) == 1:
            print("✅ Threshold change working correctly!")
        else:
            print("❌ Threshold change not working as expected!")
    
    except Exception as e:
        print(f"❌ Error testing filter with new threshold: {e}")

if __name__ == "__main__":
    test_filter_detections()
    simulate_threshold_change()
