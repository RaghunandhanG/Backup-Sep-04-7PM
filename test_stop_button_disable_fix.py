#!/usr/bin/env python3
"""
Test script to verify Stop button disable logic fix

This script verifies that when the Stop button is clicked, both Start and Reset buttons
are properly disabled for 7 seconds without being overridden.
"""

import os
import re

def test_stop_button_disable_logic():
    """Test that Stop button properly disables Start and Reset buttons"""
    print("🔄 Testing Stop Button Disable Logic Fix...")
    print("=" * 60)
    
    try:
        with open('inference_tab.py', 'r', encoding='utf-8') as f:
            content = f.read()
        
        # Find the stop_inspection_with_confirmation method
        stop_method_pattern = r'def stop_inspection_with_confirmation\(self\):(.*?)(?=def|\Z)'
        stop_method_match = re.search(stop_method_pattern, content, re.DOTALL)
        
        if not stop_method_match:
            print("❌ stop_inspection_with_confirmation method not found")
            return False
        
        stop_method_content = stop_method_match.group(1)
        
        # Check that disable_buttons_temporarily is called AFTER stop_inspection_process
        lines = stop_method_content.split('\n')
        
        stop_process_line = -1
        disable_buttons_line = -1
        
        for i, line in enumerate(lines):
            if 'self.stop_inspection_process()' in line:
                stop_process_line = i
            if 'self.disable_buttons_temporarily' in line and 'start' in line and 'reset' in line:
                disable_buttons_line = i
        
        if stop_process_line == -1:
            print("❌ stop_inspection_process() call not found")
            return False
        
        if disable_buttons_line == -1:
            print("❌ disable_buttons_temporarily call not found")
            return False
        
        if disable_buttons_line > stop_process_line:
            print("✅ disable_buttons_temporarily is called AFTER stop_inspection_process")
            print(f"   stop_inspection_process at line: {stop_process_line + 1}")
            print(f"   disable_buttons_temporarily at line: {disable_buttons_line + 1}")
        else:
            print("❌ disable_buttons_temporarily is called BEFORE stop_inspection_process")
            print(f"   stop_inspection_process at line: {stop_process_line + 1}")
            print(f"   disable_buttons_temporarily at line: {disable_buttons_line + 1}")
            print("   This will cause the disable logic to be overridden!")
            return False
        
        # Check that the correct buttons are being disabled
        if "['start', 'reset']" in stop_method_content:
            print("✅ Stop button disables both Start and Reset buttons")
        else:
            print("❌ Stop button disable logic incorrect")
            return False
        
        # Check for 7 second duration
        if ", 7)" in stop_method_content:
            print("✅ Buttons disabled for 7 seconds")
        else:
            print("❌ Incorrect disable duration")
            return False
        
        # Check for explanatory comment
        if "prevent override" in stop_method_content.lower():
            print("✅ Comment explains fix for override issue")
        else:
            print("⚠️ No comment explaining the fix")
        
        return True
        
    except Exception as e:
        print(f"❌ Error testing stop button logic: {e}")
        return False

def test_reset_button_logic():
    """Verify Reset button logic is still correct"""
    print("\n🔄 Verifying Reset Button Logic...")
    print("=" * 60)
    
    try:
        with open('inference_tab.py', 'r', encoding='utf-8') as f:
            content = f.read()
        
        # Find the reset_with_confirmation method
        reset_method_pattern = r'def reset_with_confirmation\(self\):(.*?)(?=def|\Z)'
        reset_method_match = re.search(reset_method_pattern, content, re.DOTALL)
        
        if not reset_method_match:
            print("❌ reset_with_confirmation method not found")
            return False
        
        reset_method_content = reset_method_match.group(1)
        
        # Check that disable_buttons_temporarily is called with only 'start'
        if "['start'], 7)" in reset_method_content:
            print("✅ Reset button disables only Start button for 7 seconds")
        else:
            print("❌ Reset button disable logic incorrect")
            return False
        
        return True
        
    except Exception as e:
        print(f"❌ Error testing reset button logic: {e}")
        return False

def main():
    """Main test function"""
    print("🧪 STOP BUTTON DISABLE LOGIC FIX TEST")
    print("=" * 80)
    print("Testing the fix for Stop button disable logic:")
    print("❌ Issue: Stop button didn't disable Start/Reset buttons")
    print("✅ Fix: Move disable_buttons_temporarily AFTER stop_inspection_process")
    print("=" * 80)
    
    # Run tests
    test_results = []
    
    # Test 1: Stop Button Logic
    result1 = test_stop_button_disable_logic()
    test_results.append(("Stop Button Disable Logic", result1))
    
    # Test 2: Reset Button Logic (verify still works)
    result2 = test_reset_button_logic()
    test_results.append(("Reset Button Logic", result2))
    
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
        print("✅ Stop button now properly disables Start + Reset for 7 seconds")
        print("✅ Reset button still properly disables Start only for 7 seconds")
        print("✅ Fix prevents override by update_button_states()")
    else:
        print("❌ SOME TESTS FAILED!")
        print("Please review the failed tests and fix the implementation")
    
    print("=" * 80)
    
    # Expected behavior
    print("\n📋 EXPECTED BEHAVIOR:")
    print("1. 🔘 Stop Button Clicked:")
    print("   → Disables Start button for 7 seconds")
    print("   → Disables Reset button for 7 seconds")
    print("   → Buttons re-enable automatically after 7 seconds")
    
    print("\n2. 🔁 Reset Button Clicked:")
    print("   → Disables Start button for 7 seconds")
    print("   → Reset button remains enabled")
    print("   → Start button re-enables automatically after 7 seconds")
    
    print("\n🔧 TECHNICAL FIX:")
    print("• Moved disable_buttons_temporarily() AFTER stop_inspection_process()")
    print("• This prevents update_button_states() from overriding the disable logic")
    print("• Added explanatory comment about the override prevention")
    
    return all_passed

if __name__ == "__main__":
    main()
