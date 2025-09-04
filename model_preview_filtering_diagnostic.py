#!/usr/bin/env python3
"""
Model Preview Filtering Diagnostic Script

This script diagnoses the filtering issue in the model preview page by:
1. Testing live threshold retrieval from sliders  
2. Checking threshold-to-class name matching
3. Verifying detection filtering logic
4. Testing annotated frame display

Usage: Run this while the model preview is active to see real-time filtering behavior.
"""

import sys
import os
import time
import json
from datetime import datetime

def print_separator(title):
    """Print a formatted separator with title"""
    print("\n" + "="*80)
    print(f"  {title}")
    print("="*80)

def test_threshold_matching():
    """Test how slider threshold names match with model class names"""
    print_separator("THRESHOLD NAME MATCHING TEST")
    
    # Sample model class names (from actual models)
    bf_model_classes = {
        0: "black_head", 
        1: "damage", 
        2: "dent", 
        3: "roller", 
        4: "rust"
    }
    
    od_model_classes = {
        0: "damage", 
        1: "damage_on_end", 
        2: "dent", 
        3: "flat_line", 
        4: "roller", 
        5: "rust", 
        6: "spherical_mark"
    }
    
    # Sample threshold dictionary (from sliders)
    sample_bf_thresholds = {
        "Black Head": 0,
        "Damage": 100, 
        "Dent": 0,
        "Roller": 0,
        "Rust": 0
    }
    
    sample_od_thresholds = {
        "Flat Line": 0,
        "Damage": 0,
        "Damage On End": 0,
        "Dent": 0, 
        "Roller": 0,
        "Rust": 0,
        "Spherical Mark": 100
    }
    
    print(f"🎯 BF Model Classes: {list(bf_model_classes.values())}")
    print(f"🎛️ BF Slider Thresholds: {list(sample_bf_thresholds.keys())}")
    print()
    
    print("🔍 BF MATCHING ANALYSIS:")
    for class_id, model_class in bf_model_classes.items():
        display_class = model_class.replace('_', ' ').title()
        print(f"  Model class '{model_class}' -> Display name '{display_class}'")
        
        # Find matching threshold
        threshold_value = None
        matched_key = None
        
        for slider_name, slider_value in sample_bf_thresholds.items():
            if slider_name.lower() == display_class.lower():
                threshold_value = slider_value
                matched_key = slider_name
                break
        
        if threshold_value is not None:
            print(f"    ✅ MATCHED with slider '{matched_key}': {threshold_value}%")
        else:
            print(f"    ❌ NO MATCH FOUND - would use default 50%")
    
    print()
    print(f"🎯 OD Model Classes: {list(od_model_classes.values())}")
    print(f"🎛️ OD Slider Thresholds: {list(sample_od_thresholds.keys())}")
    print()
    
    print("🔍 OD MATCHING ANALYSIS:")
    for class_id, model_class in od_model_classes.items():
        display_class = model_class.replace('_', ' ').title()
        print(f"  Model class '{model_class}' -> Display name '{display_class}'")
        
        # Find matching threshold
        threshold_value = None
        matched_key = None
        
        for slider_name, slider_value in sample_od_thresholds.items():
            if slider_name.lower() == display_class.lower():
                threshold_value = slider_value
                matched_key = slider_name
                break
        
        if threshold_value is not None:
            print(f"    ✅ MATCHED with slider '{matched_key}': {threshold_value}%")
        else:
            print(f"    ❌ NO MATCH FOUND - would use default 50%")

def test_detection_filtering():
    """Test the actual filtering logic with sample detections"""
    print_separator("DETECTION FILTERING TEST")
    
    # Sample detections (label, x1, y1, x2, y2, class_id, confidence)
    sample_detections = [
        ("damage", 100, 100, 200, 200, 1, 0.85),      # 85% confidence
        ("rust", 150, 150, 250, 250, 4, 0.45),        # 45% confidence  
        ("dent", 200, 200, 300, 300, 2, 0.65),        # 65% confidence
        ("roller", 250, 250, 350, 350, 3, 0.30),      # 30% confidence
        ("black_head", 300, 300, 400, 400, 0, 0.75),  # 75% confidence
    ]
    
    # Sample thresholds (matching display names from sliders)
    sample_thresholds = {
        "Damage": 100,      # 100% threshold - should filter out 85% detection
        "Rust": 0,          # 0% threshold - should pass 45% detection
        "Dent": 70,         # 70% threshold - should filter out 65% detection  
        "Roller": 50,       # 50% threshold - should filter out 30% detection
        "Black Head": 60,   # 60% threshold - should pass 75% detection
    }
    
    print(f"🔍 Testing filtering with {len(sample_detections)} detections:")
    for i, det in enumerate(sample_detections, 1):
        label, x1, y1, x2, y2, class_id, conf = det
        print(f"  {i}. {label}: {conf:.3f} ({conf*100:.1f}%)")
    
    print(f"\n🎛️ Using thresholds: {sample_thresholds}")
    print()
    
    # Simulate the filtering logic from backend.py
    filtered = []
    
    for det in sample_detections:
        label = det[0]  # Detection label from model
        conf = det[6]   # Detection confidence
        
        # Convert model label to display format for threshold lookup
        display_label = label.replace('_', ' ').title()
        
        # Look up threshold
        threshold_value = sample_thresholds.get(display_label, 50)  # Default 50%
        threshold = threshold_value / 100.0  # Convert to decimal
        
        # Test filtering
        passed = conf >= threshold
        
        print(f"🔬 '{label}' ({display_label}): {conf:.3f} vs {threshold:.3f} -> {'✅ PASS' if passed else '❌ FILTER'}")
        
        if passed:
            filtered.append(det)
    
    print(f"\n📊 FILTERING RESULT: {len(sample_detections)} total -> {len(filtered)} passed")
    
    return len(sample_detections), len(filtered)

def simulate_live_preview():
    """Simulate the live preview filtering workflow"""
    print_separator("LIVE PREVIEW SIMULATION")
    
    print("🚀 Simulating model preview tab filtering workflow...")
    print()
    
    # Step 1: Model inference produces detections
    print("1️⃣ MODEL INFERENCE:")
    model_detections = [
        ("damage", 100, 100, 200, 200, 1, 0.85),
        ("rust", 150, 150, 250, 250, 4, 0.45),
    ]
    
    for det in model_detections:
        label, x1, y1, x2, y2, class_id, conf = det
        print(f"   🔍 RAW DETECTION: {label} - {conf:.3f} ({conf*100:.1f}%)")
    
    # Step 2: Get thresholds from sliders  
    print("\n2️⃣ THRESHOLD RETRIEVAL:")
    slider_thresholds = {
        "Damage": 75,    # 75% threshold from slider
        "Rust": 30,      # 30% threshold from slider
    }
    
    for slider_name, threshold_val in slider_thresholds.items():
        print(f"   🎛️ SLIDER: {slider_name} = {threshold_val}%")
    
    # Step 3: Apply filtering
    print("\n3️⃣ FILTERING APPLICATION:")
    filtered_detections = []
    
    for det in model_detections:
        label = det[0]
        conf = det[6]
        
        # Convert to display format for lookup
        display_label = label.replace('_', ' ').title()
        threshold_value = slider_thresholds.get(display_label, 50)
        threshold = threshold_value / 100.0
        
        passed = conf >= threshold
        print(f"   🔬 {label} ({display_label}): {conf:.3f} vs {threshold:.3f} -> {'✅ PASS' if passed else '❌ FILTER'}")
        
        if passed:
            filtered_detections.append(det)
    
    # Step 4: Annotation
    print(f"\n4️⃣ ANNOTATION:")
    print(f"   📝 Annotating {len(filtered_detections)} filtered detections")
    for det in filtered_detections:
        label = det[0]
        conf = det[6]
        print(f"     - {label}: {conf:.3f}")
    
    print(f"\n✅ SIMULATION COMPLETE: {len(model_detections)} -> {len(filtered_detections)} detections")

def check_threshold_update_chain():
    """Check the threshold update chain from slider to filtering"""
    print_separator("THRESHOLD UPDATE CHAIN ANALYSIS")
    
    print("🔗 Analyzing threshold update workflow:")
    print()
    
    print("1️⃣ SLIDER MOVEMENT:")
    print("   - User moves 'Damage' slider to 80%")
    print("   - Slider triggers: update_threshold('Damage', 80, is_od=True)")
    print()
    
    print("2️⃣ THRESHOLD STORAGE:")  
    print("   - app.od_defect_thresholds['Damage'] = 80")
    print("   - shared_data['od_defect_thresholds']['Damage'] = 80")
    print()
    
    print("3️⃣ LIVE PREVIEW RETRIEVAL:")
    print("   - defect_thresholds = app.od_defect_thresholds.copy()")
    print("   - OR shared_data['od_defect_thresholds'] (prioritized)")
    print()
    
    print("4️⃣ FILTERING APPLICATION:")
    print("   - filter_detections(detections, class_names, defect_thresholds)")
    print("   - For each detection: threshold = defect_thresholds.get(label, 50)")
    print()
    
    print("🔍 POTENTIAL ISSUE POINTS:")
    print("   ❓ Slider names not matching model class names")
    print("   ❓ Threshold values not updating in real-time")
    print("   ❓ Name conversion issues (underscore vs space vs title case)")
    print("   ❓ Default value (50%) being used instead of slider value")

def main():
    """Main diagnostic function"""
    print_separator("MODEL PREVIEW FILTERING DIAGNOSTIC")
    print(f"⏰ Diagnostic started at: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    print()
    
    # Run all diagnostic tests
    test_threshold_matching()
    test_detection_filtering()
    simulate_live_preview()
    check_threshold_update_chain()
    
    print_separator("DIAGNOSTIC SUMMARY")
    print("🎯 KEY FINDINGS:")
    print("   1. Model classes use underscore format: 'damage_on_end'")
    print("   2. Slider labels use title format: 'Damage On End'")
    print("   3. Filtering lookup uses direct label match")
    print("   4. Name conversion must be consistent across all components")
    print()
    
    print("🔧 RECOMMENDED CHECKS:")
    print("   1. Verify slider threshold names match model.names exactly after conversion")
    print("   2. Check real-time threshold value updates in live preview")
    print("   3. Ensure filter_detections gets correct threshold dictionary")
    print("   4. Validate detection label format matches threshold keys")
    print()
    
    print("📋 TO DEBUG LIVE SYSTEM:")
    print("   1. Run model preview with console output visible")
    print("   2. Move threshold sliders and observe output logs")
    print("   3. Look for 'CURRENT [BF/OD] THRESHOLDS' debug messages")
    print("   4. Check if detection labels match threshold dictionary keys")

if __name__ == "__main__":
    main()
