#!/usr/bin/env python3
"""
MODEL PREVIEW FILTERING FIX

This script addresses the filtering issues in the model preview page by:

1. ✅ Getting Live Thresholds from Sliders - WORKING
2. ✅ Threshold Dictionary Updates - WORKING  
3. ❌ ISSUE: Matching Thresholds with Class Names - NEEDS FIX
4. ✅ Filtering Detections Logic - WORKING
5. ✅ Displaying Filtered Annotated Frames - WORKING

IDENTIFIED PROBLEM:
The issue is in step 3 - the model detection labels and threshold dictionary keys don't match exactly.

MODEL DETECTION LABELS: Use model.names format (lowercase with underscores)
THRESHOLD DICTIONARY KEYS: Use slider display format (Title Case with spaces)

SOLUTION:
Create a robust name alignment function in the model preview tab that ensures
detection labels are converted to match threshold dictionary keys BEFORE
passing to filter_detections().
"""

import os
import sys

def analyze_current_code():
    """Analyze the current filtering implementation"""
    print("🔍 CURRENT FILTERING ANALYSIS:")
    print("="*60)
    
    print("1. THRESHOLD RETRIEVAL (✅ WORKING):")
    print("   - Live thresholds are retrieved from app.od_defect_thresholds")
    print("   - Shared data is used for real-time updates")
    print("   - Values are validated (0-100 range)")
    
    print("\n2. DETECTION EXTRACTION (✅ WORKING):")
    print("   - Model inference produces detections with labels from model.names")
    print("   - Labels are extracted as: label = class_names.get(class_id, f'Class{class_id}')")
    print("   - Detection format: (label, x1, y1, x2, y2, class_id, confidence)")
    
    print("\n3. NAME MATCHING (❌ ISSUE IDENTIFIED):")
    print("   - Model labels: 'damage_on_end', 'black_head', 'flat_line'")
    print("   - Threshold keys: 'Damage On End', 'Black Head', 'Flat Line'")
    print("   - No conversion happening before filter_detections() call")
    
    print("\n4. FILTERING LOGIC (✅ WORKING):")
    print("   - filter_detections() uses direct key lookup")
    print("   - Falls back to 50% default if key not found")
    print("   - Logic: conf >= threshold (decimal)")
    
    print("\n5. ANNOTATION (✅ WORKING):")
    print("   - annotate_detections() processes filtered results")
    print("   - Draws bounding boxes and labels correctly")

def create_alignment_function():
    """Create the detection label alignment function"""
    print("\n🔧 PROPOSED SOLUTION:")
    print("="*60)
    
    print("Create align_detection_labels_with_thresholds() function that:")
    print("1. Takes raw detections and threshold dictionary")
    print("2. Converts detection labels to match threshold keys")
    print("3. Returns aligned detections for filter_detections()")
    
    function_code = '''
def align_detection_labels_with_thresholds(detections, thresholds):
    """
    Align detection labels with threshold dictionary keys to ensure proper filtering.
    
    Args:
        detections: List of detection tuples (label, x1, y1, x2, y2, class_id, confidence)
        thresholds: Dictionary with threshold keys in display format
        
    Returns:
        List of detection tuples with aligned labels
    """
    aligned_detections = []
    
    print(f"🔗 ALIGNING LABELS: {len(detections)} detections with {len(thresholds)} thresholds")
    
    # Create mapping of possible label formats to threshold keys
    label_mapping = {}
    
    for threshold_key in thresholds.keys():
        # Create variations of threshold key that might match model labels
        variations = [
            threshold_key.lower().replace(' ', '_'),    # "Damage On End" -> "damage_on_end"
            threshold_key.lower().replace(' ', ''),     # "Damage On End" -> "damageonend"
            threshold_key.lower(),                      # "Damage On End" -> "damage on end"
            threshold_key,                              # "Damage On End"
        ]
        
        for variation in variations:
            label_mapping[variation] = threshold_key
    
    print(f"📝 Created label mapping: {label_mapping}")
    
    # Align each detection
    for det in detections:
        label, x1, y1, x2, y2, class_id, confidence = det
        
        # Try to find matching threshold key
        aligned_label = label
        
        if label in label_mapping:
            aligned_label = label_mapping[label]
            print(f"   🔄 '{label}' -> '{aligned_label}'")
        else:
            # Try converting the label to different formats
            converted_formats = [
                label.replace('_', ' ').title(),        # "damage_on_end" -> "Damage On End"
                label.title(),                          # "damage" -> "Damage"
                label.capitalize(),                     # "damage" -> "Damage"
                label.upper(),                          # "damage" -> "DAMAGE"
            ]
            
            for converted in converted_formats:
                if converted in thresholds:
                    aligned_label = converted
                    print(f"   🔄 '{label}' -> '{aligned_label}' (converted)")
                    break
            else:
                print(f"   ⚠️ '{label}' - no threshold match found, keeping original")
        
        # Create aligned detection tuple
        aligned_detection = (aligned_label, x1, y1, x2, y2, class_id, confidence)
        aligned_detections.append(aligned_detection)
    
    print(f"✅ Alignment complete: {len(aligned_detections)} detections aligned")
    return aligned_detections
'''
    
    print("FUNCTION CODE:")
    print(function_code)

def show_integration_points():
    """Show where to integrate the fix"""
    print("\n🎯 INTEGRATION POINTS:")
    print("="*60)
    
    print("1. ADD FUNCTION to model_preview_tab.py:")
    print("   - Place align_detection_labels_with_thresholds() function")
    print("   - Add after line ~4300 (near other filtering logic)")
    
    print("\n2. MODIFY BF FILTERING (around line 4420):")
    print("   BEFORE: filtered_detections = filter_detections(detections, class_names, defect_thresholds)")
    print("   AFTER:  ")
    print("   aligned_detections = align_detection_labels_with_thresholds(detections, defect_thresholds)")
    print("   filtered_detections = filter_detections(aligned_detections, class_names, defect_thresholds)")
    
    print("\n3. MODIFY OD FILTERING (around line 4600):")
    print("   BEFORE: filtered_detections = filter_detections(detections, class_names, defect_thresholds)")
    print("   AFTER:  ")
    print("   aligned_detections = align_detection_labels_with_thresholds(detections, defect_thresholds)")
    print("   filtered_detections = filter_detections(aligned_detections, class_names, defect_thresholds)")

def main():
    print("MODEL PREVIEW FILTERING FIX ANALYSIS")
    print("="*80)
    
    analyze_current_code()
    create_alignment_function()
    show_integration_points()
    
    print("\n🚀 NEXT STEPS:")
    print("="*60)
    print("1. Add the align_detection_labels_with_thresholds() function")
    print("2. Update both BF and OD filtering sections")
    print("3. Test with live model preview")
    print("4. Verify threshold changes take effect immediately")

if __name__ == "__main__":
    main()
