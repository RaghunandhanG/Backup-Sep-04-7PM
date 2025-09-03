#!/usr/bin/env python3
"""
Simple test for backend filter_detections function
"""

# Test imports first
print("Testing imports...")
try:
    import sys
    import os
    sys.path.append(os.path.dirname(os.path.abspath(__file__)))
    
    print("Importing backend...")
    from backend import filter_detections
    print("✅ Successfully imported filter_detections")
    
    # Simple test
    test_detections = [
        ("scratch", 100, 100, 200, 200, 0, 0.85),  # 85% confidence
        ("dent", 150, 150, 250, 250, 1, 0.45),     # 45% confidence  
    ]
    
    test_thresholds = {
        "scratch": 50,  # Should pass (85% > 50%)
        "dent": 60      # Should fail (45% < 60%)
    }
    
    print(f"\nTesting with {len(test_detections)} detections...")
    print(f"Thresholds: {test_thresholds}")
    
    filtered = filter_detections(test_detections, {}, test_thresholds)
    print(f"✅ Filtering successful!")
    print(f"Input: {len(test_detections)} detections")
    print(f"Output: {len(filtered)} detections")
    
    for det in filtered:
        print(f"PASSED: {det[0]} - {det[6]*100:.1f}%")
    
except ImportError as e:
    print(f"❌ Import error: {e}")
except Exception as e:
    print(f"❌ Error: {e}")
    import traceback
    traceback.print_exc()

print("Test completed.")
