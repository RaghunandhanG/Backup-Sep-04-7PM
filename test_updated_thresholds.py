#!/usr/bin/env python3
"""
Test the updated get_thresholds_for_model function
"""

from backend import get_thresholds_for_model

print("🔧 Testing Updated get_thresholds_for_model Function")
print("=" * 60)

# Test with actual active BigFace model
print("\n1️⃣ Testing BigFace Model:")
print("Path: C:\\Users\\NBC\\Desktop\\models\\bigface\\BF_BIG_ROLLER_BF_br.pt")

try:
    mock_bf_classes = {0: 'Rust', 1: 'Dent', 2: 'Damage', 3: 'Roller'}
    result = get_thresholds_for_model(
        "BIGFACE", 
        mock_bf_classes, 
        "C:\\Users\\NBC\\Desktop\\models\\bigface\\BF_BIG_ROLLER_BF_br.pt"
    )
    print(f"\n✅ Result: {result}")
    
    # Check if model-specific thresholds were loaded
    if result:
        print(f"\n📊 Analysis:")
        print(f"   Model Confidence: {result.get('model_confidence', 'Not found')}")
        defect_thresholds = {k: v for k, v in result.items() if k != 'model_confidence'}
        print(f"   Defect Thresholds: {defect_thresholds}")
        
        if any(v != 50 for v in defect_thresholds.values()):
            print("   ✅ Model-specific thresholds loaded successfully!")
        else:
            print("   ⚠️ Default thresholds loaded (all 50%)")
    
except Exception as e:
    print(f"❌ Error: {e}")
    import traceback
    traceback.print_exc()

print("\n" + "=" * 60)
print("Test completed!")
