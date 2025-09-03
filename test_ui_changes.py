#!/usr/bin/env python3
"""
UI Changes Verification Script
============================

This script verifies that the requested UI changes have been implemented:
1. Black box at bottom removed
2. High Head and Down Head fields added to Roller Info section
"""

import os
import re

def test_bottom_frame_removal():
    """Test if the bottom frame (black box) has been removed"""
    print("🧹 Testing Bottom Frame Removal...")
    
    try:
        with open("inference_tab.py", 'r', encoding='utf-8') as f:
            content = f.read()
        
        # Check for bottom frame creation
        if "bottom_frame = tk.Frame(" in content:
            print("⚠️ Bottom frame creation code still exists")
            return False
        
        # Check for Welvision frame 
        if "welvision_frame = tk.LabelFrame(" in content:
            print("⚠️ Welvision frame creation code still exists")
            return False
        
        # Check for Welvision label
        if "Welvision\\nInnovations" in content:
            print("⚠️ Welvision label still exists")
            return False
        
        print("✅ Bottom frame (black box) has been removed")
        return True
        
    except Exception as e:
        print(f"❌ Error checking bottom frame removal: {e}")
        return False

def test_high_head_down_head_addition():
    """Test if High Head and Down Head fields have been added"""
    print("\\n➕ Testing High Head and Down Head Addition...")
    
    try:
        with open("inference_tab.py", 'r', encoding='utf-8') as f:
            content = f.read()
        
        # Check for variable creation
        if "self.app.high_head_var = tk.StringVar(" not in content:
            print("❌ high_head_var variable not found")
            return False
        
        if "self.app.down_head_var = tk.StringVar(" not in content:
            print("❌ down_head_var variable not found")
            return False
        
        # Check for label creation
        if "High Head (pixels)" not in content:
            print("❌ High Head (pixels) label not found")
            return False
        
        if "Down Head (pixels)" not in content:
            print("❌ Down Head (pixels) label not found")
            return False
        
        # Check for variable setting in initialize_roller_info
        if "self.app.high_head_var.set" not in content:
            print("❌ high_head_var.set not found in initialize method")
            return False
        
        if "self.app.down_head_var.set" not in content:
            print("❌ down_head_var.set not found in initialize method")
            return False
        
        print("✅ High Head and Down Head fields have been added")
        return True
        
    except Exception as e:
        print(f"❌ Error checking High Head/Down Head addition: {e}")
        return False

def test_roller_info_frame_height():
    """Test if roller info frame height has been increased"""
    print("\\n📏 Testing Roller Info Frame Height...")
    
    try:
        with open("inference_tab.py", 'r', encoding='utf-8') as f:
            content = f.read()
        
        # Look for roller_info_frame height
        height_match = re.search(r'roller_info_frame.*height=(\d+)', content)
        if height_match:
            height = int(height_match.group(1))
            if height >= 220:  # Should be increased from 180 to accommodate new fields
                print(f"✅ Roller Info frame height increased to {height}px")
                return True
            else:
                print(f"⚠️ Roller Info frame height is {height}px (may be too small for 6 fields)")
                return False
        else:
            print("❌ Could not find roller_info_frame height setting")
            return False
        
    except Exception as e:
        print(f"❌ Error checking frame height: {e}")
        return False

def test_label_creation_order():
    """Test if the labels are created in correct order"""
    print("\\n📋 Testing Label Creation Order...")
    
    try:
        with open("inference_tab.py", 'r', encoding='utf-8') as f:
            content = f.read()
        
        # Find all create_compact_stat_label calls in order
        labels = re.findall(r'self\\.create_compact_stat_label\\([^,]+,\\s*"([^"]+)"', content)
        
        expected_order = [
            "Outer Diameter :",
            "Dimple Diameter:",
            "Small Diameter :",
            "Roller Length :",
            "High Head (pixels):",
            "Down Head (pixels):"
        ]
        
        if len(labels) >= 6:
            # Check if our new labels are in the expected positions
            actual_order = labels[:6]  # Take first 6 labels
            
            if actual_order == expected_order:
                print("✅ Labels are created in correct order")
                for i, label in enumerate(actual_order):
                    print(f"   {i}: {label}")
                return True
            else:
                print("⚠️ Labels found but order may not be as expected:")
                for i, label in enumerate(actual_order):
                    print(f"   {i}: {label}")
                return False
        else:
            print(f"❌ Expected 6 labels, found {len(labels)}")
            return False
        
    except Exception as e:
        print(f"❌ Error checking label order: {e}")
        return False

def main():
    """Main verification function"""
    print("🎯 UI CHANGES VERIFICATION")
    print("=" * 50)
    
    tests_passed = 0
    total_tests = 4
    
    # Test 1: Bottom frame removal
    if test_bottom_frame_removal():
        tests_passed += 1
    
    # Test 2: High Head/Down Head addition
    if test_high_head_down_head_addition():
        tests_passed += 1
    
    # Test 3: Frame height adjustment
    if test_roller_info_frame_height():
        tests_passed += 1
    
    # Test 4: Label creation order
    if test_label_creation_order():
        tests_passed += 1
    
    # Final assessment
    print("\\n🎉 FINAL ASSESSMENT")
    print("=" * 35)
    print(f"Tests passed: {tests_passed}/{total_tests}")
    
    if tests_passed == total_tests:
        print("✅ ALL CHANGES IMPLEMENTED SUCCESSFULLY!")
        print("\\n🎯 EXPECTED UI BEHAVIOR:")
        print("✅ No black box at bottom of inference screen")
        print("✅ Roller Info section now shows 6 fields:")
        print("   • Outer Diameter")
        print("   • Dimple Diameter") 
        print("   • Small Diameter")
        print("   • Roller Length")
        print("   • High Head (pixels)")
        print("   • Down Head (pixels)")
        print("\\n📌 STATUS: UI CHANGES COMPLETE ✅")
    else:
        print("❌ SOME CHANGES NOT FULLY IMPLEMENTED")
        print("🔧 Review the failed tests above")
        print("\\n📌 STATUS: NEEDS ATTENTION ⚠️")

if __name__ == "__main__":
    main()
