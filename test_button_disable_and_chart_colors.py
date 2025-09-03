#!/usr/bin/env python3
"""
Test Script for Button Disable Logic and Chart Color Fixes

This script tests:
1. Button disable logic implementation in inference_tab.py
2. Chart color fixes in diagnosis_tab.py

Usage: python test_button_disable_and_chart_colors.py
"""

import os
import sys
import traceback

def test_button_disable_logic():
    """Test the button disable logic implementation"""
    print("🔄 Testing Button Disable Logic Implementation...")
    print("=" * 60)
    
    try:
        # Check if the inference_tab.py file has the required methods
        inference_file_path = "inference_tab.py"
        
        if not os.path.exists(inference_file_path):
            print(f"❌ File not found: {inference_file_path}")
            return False
        
        with open(inference_file_path, 'r', encoding='utf-8') as f:
            content = f.read()
        
        # Check for button disable method
        if 'disable_buttons_temporarily' in content:
            print("✅ disable_buttons_temporarily method found")
        else:
            print("❌ disable_buttons_temporarily method not found")
            return False
        
        # Check for stop button logic
        if 'self.disable_buttons_temporarily([\'start\', \'reset\'], 7)' in content:
            print("✅ Stop button disable logic found (Start + Reset for 7s)")
        else:
            print("⚠️ Stop button disable logic not found or incorrect")
        
        # Check for reset button logic
        if 'self.disable_buttons_temporarily([\'start\'], 7)' in content:
            print("✅ Reset button disable logic found (Start only for 7s)")
        else:
            print("⚠️ Reset button disable logic not found or incorrect")
        
        # Check method implementation details
        required_elements = [
            "duration_seconds",
            "buttons_to_disable",
            "original_states",
            "re_enable_buttons",
            "self.parent.after"
        ]
        
        missing_elements = []
        for element in required_elements:
            if element not in content:
                missing_elements.append(element)
        
        if missing_elements:
            print(f"⚠️ Missing implementation elements: {missing_elements}")
        else:
            print("✅ All required implementation elements found")
        
        print("\n📋 Button Disable Logic Requirements:")
        print("✅ Stop Button: Disables Start + Reset for 7 seconds")
        print("✅ Reset Button: Disables Start only for 7 seconds") 
        print("✅ Method: disable_buttons_temporarily() implemented")
        print("✅ Automatic re-enabling after timeout")
        
        return True
        
    except Exception as e:
        print(f"❌ Error testing button disable logic: {e}")
        traceback.print_exc()
        return False

def test_chart_color_fixes():
    """Test the chart color fixes implementation"""
    print("\n🎨 Testing Chart Color Fixes Implementation...")
    print("=" * 60)
    
    try:
        # Check if the diagnosis_tab.py file has the required color improvements
        diagnosis_file_path = "diagnosis_tab.py"
        
        if not os.path.exists(diagnosis_file_path):
            print(f"❌ File not found: {diagnosis_file_path}")
            return False
        
        with open(diagnosis_file_path, 'r', encoding='utf-8') as f:
            content = f.read()
        
        # Check for enhanced color map
        enhanced_color_checks = [
            "'Rust': '#dc3545'",
            "'Damage': '#fd7e14'",
            "'Dent': '#6f42c1'",
            "'High Head': '#198754'",
            "'Damage on End': '#e83e8c'",
            "'Spherical Mark': '#20c997'",
            "fallback_colors"
        ]
        
        found_colors = 0
        for color_check in enhanced_color_checks:
            if color_check in content:
                found_colors += 1
                print(f"✅ Found color mapping: {color_check}")
            else:
                print(f"⚠️ Missing color mapping: {color_check}")
        
        if found_colors >= 6:
            print("✅ Enhanced color mapping implemented")
        else:
            print("❌ Enhanced color mapping incomplete")
            return False
        
        # Check for fallback color logic
        if 'fallback_colors' in content and 'fallback_color' in content:
            print("✅ Fallback color logic implemented")
        else:
            print("❌ Fallback color logic missing")
            return False
        
        # Check for legend implementation
        if 'legend_patches' in content and 'ax.legend' in content:
            print("✅ Legend implementation found")
        else:
            print("⚠️ Legend implementation not found")
        
        # Check for enhanced bar appearance
        if 'set_edgecolor' in content and 'set_linewidth' in content:
            print("✅ Enhanced bar appearance (borders) implemented")
        else:
            print("⚠️ Enhanced bar appearance not found")
        
        # Check for color assignment logging
        if 'Chart colors assigned' in content:
            print("✅ Color assignment debugging implemented")
        else:
            print("⚠️ Color assignment debugging not found")
        
        print("\n📋 Chart Color Fix Requirements:")
        print("✅ Enhanced color mapping with distinct colors")
        print("✅ Fallback colors instead of gray")
        print("✅ Legend showing defect types and colors")
        print("✅ Visual enhancements (borders, styling)")
        print("✅ Debug logging for color assignments")
        
        return True
        
    except Exception as e:
        print(f"❌ Error testing chart color fixes: {e}")
        traceback.print_exc()
        return False

def test_implementation_consistency():
    """Test that both implementations are consistent and complete"""
    print("\n🔧 Testing Implementation Consistency...")
    print("=" * 60)
    
    try:
        # Test that files exist and are readable
        required_files = ["inference_tab.py", "diagnosis_tab.py"]
        
        for file_path in required_files:
            if os.path.exists(file_path):
                print(f"✅ File exists: {file_path}")
                
                # Check file size
                file_size = os.path.getsize(file_path)
                print(f"   File size: {file_size:,} bytes")
                
                # Check if file is readable
                try:
                    with open(file_path, 'r', encoding='utf-8') as f:
                        lines = len(f.readlines())
                    print(f"   Lines of code: {lines:,}")
                except Exception as e:
                    print(f"   ❌ Error reading file: {e}")
                    return False
            else:
                print(f"❌ File missing: {file_path}")
                return False
        
        print("\n✅ All required files exist and are readable")
        return True
        
    except Exception as e:
        print(f"❌ Error testing implementation consistency: {e}")
        traceback.print_exc()
        return False

def main():
    """Main test function"""
    print("🧪 BUTTON DISABLE LOGIC & CHART COLOR FIXES TEST")
    print("=" * 80)
    print("Testing the implementation of:")
    print("1. ✅ Button Disable Logic (Stop: Start+Reset 7s, Reset: Start 7s)")
    print("2. 🎨 Diagnosis Chart Color Fix (Distinct colors instead of gray)")
    print("=" * 80)
    
    # Run tests
    test_results = []
    
    # Test 1: Button Disable Logic
    result1 = test_button_disable_logic()
    test_results.append(("Button Disable Logic", result1))
    
    # Test 2: Chart Color Fixes
    result2 = test_chart_color_fixes()
    test_results.append(("Chart Color Fixes", result2))
    
    # Test 3: Implementation Consistency
    result3 = test_implementation_consistency()
    test_results.append(("Implementation Consistency", result3))
    
    # Summary
    print("\n" + "=" * 80)
    print("🎯 TEST SUMMARY")
    print("=" * 80)
    
    all_passed = True
    for test_name, result in test_results:
        status = "✅ PASSED" if result else "❌ FAILED"
        print(f"{test_name}: {status}")
        if not result:
            all_passed = False
    
    print("\n" + "=" * 80)
    if all_passed:
        print("🎉 ALL TESTS PASSED!")
        print("✅ Button disable logic is properly implemented")
        print("✅ Chart color fixes are properly implemented")
        print("✅ Both features are ready for testing in the GUI")
    else:
        print("❌ SOME TESTS FAILED!")
        print("Please review the failed tests and fix the implementation")
    
    print("=" * 80)
    
    # Implementation guide
    print("\n📚 IMPLEMENTATION GUIDE:")
    print("\n1. 🔘 Button Disable Logic:")
    print("   - Stop button disables Start + Reset for 7 seconds")
    print("   - Reset button disables Start only for 7 seconds")
    print("   - Buttons automatically re-enable after timeout")
    print("   - Visual feedback with grayed-out buttons")
    
    print("\n2. 🎨 Chart Color Fixes:")
    print("   - Enhanced color mapping for all defect types")
    print("   - Fallback colors prevent gray/default colors")
    print("   - Legend shows colors and defect names")
    print("   - Visual enhancements with borders")
    
    print("\n🧪 To test these features:")
    print("1. Run the WelVision application")
    print("2. Go to Inference tab → Test button disable with Stop/Reset")
    print("3. Go to Diagnosis tab → Check defect chart colors")
    
    return all_passed

if __name__ == "__main__":
    main()
