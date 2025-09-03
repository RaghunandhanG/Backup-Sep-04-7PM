#!/usr/bin/env python3
"""
Comprehensive test for ALL space-included defect parsing
"""

import sys
import os
import re

# Add the current directory to the path
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

def test_regex_parsing():
    """Test regex parsing for ALL space-included defects found in database"""
    print("🧪 Testing Regex Parsing for ALL Space-Included Defects")
    print("=" * 65)
    
    # Test cases based on actual database content
    test_cases = [
        # OD defects with spaces
        {
            "input": "Damage:50% Damage On End:50% Dent:50% Flat Line:50% Roller:50% Rust:50% Spherical Mark:50%",
            "expected_space_defects": {
                "Damage On End": "50",
                "Flat Line": "50", 
                "Spherical Mark": "50"
            }
        },
        # BF defects with spaces
        {
            "input": "Black Head:0% Damage:0% Dent:0% Roller:0% Rust:0%",
            "expected_space_defects": {
                "Black Head": "0"
            }
        },
        # Mixed case with different values
        {
            "input": "Damage On End:75% Black Head:25% Flat Line:10% Spherical Mark:80% Damage:50%",
            "expected_space_defects": {
                "Damage On End": "75",
                "Black Head": "25",
                "Flat Line": "10",
                "Spherical Mark": "80"
            }
        }
    ]
    
    # The regex pattern from our fix
    pattern = r'([^:]+):(\d+)%'
    
    all_tests_passed = True
    
    for i, test_case in enumerate(test_cases, 1):
        print(f"\n📝 Test Case {i}:")
        print(f"Input: {test_case['input']}")
        print("-" * 50)
        
        # Parse using regex
        matches = re.findall(pattern, test_case['input'])
        parsed_defects = {}
        
        for defect_name, value in matches:
            defect_name = defect_name.strip()
            parsed_defects[defect_name] = value
            
            if ' ' in defect_name:
                print(f"✅ Parsed space-included: \"{defect_name}\" = {value}%")
        
        # Verify all expected space defects were found
        expected = test_case['expected_space_defects']
        test_passed = True
        
        for expected_defect, expected_value in expected.items():
            if expected_defect in parsed_defects:
                if parsed_defects[expected_defect] == expected_value:
                    print(f"✅ CORRECT: \"{expected_defect}\" = {expected_value}%")
                else:
                    print(f"❌ WRONG VALUE: \"{expected_defect}\" = {parsed_defects[expected_defect]}% (expected {expected_value}%)")
                    test_passed = False
            else:
                print(f"❌ MISSING: \"{expected_defect}\" not found in parsed results")
                test_passed = False
        
        if test_passed:
            print(f"🎉 Test Case {i}: PASSED")
        else:
            print(f"💥 Test Case {i}: FAILED")
            all_tests_passed = False
    
    print(f"\n🎯 FINAL RESULT")
    print("=" * 65)
    if all_tests_passed:
        print("🎊 ALL TESTS PASSED! ✅")
        print("The regex fix correctly handles ALL space-included defects:")
        print("   • Black Head")
        print("   • Damage On End") 
        print("   • Flat Line")
        print("   • Spherical Mark")
    else:
        print("❌ SOME TESTS FAILED!")
    
    return all_tests_passed

def test_old_vs_new_parsing():
    """Compare old space-split method vs new regex method"""
    print("\n🔄 Old vs New Parsing Comparison")
    print("=" * 65)
    
    test_string = "Black Head:0% Damage On End:75% Flat Line:50% Spherical Mark:25%"
    print(f"Test string: {test_string}")
    
    print(f"\n❌ OLD METHOD (space split - BROKEN):")
    old_parts = test_string.split()
    old_results = {}
    for part in old_parts:
        if ':' in part and part.endswith('%'):
            name_value = part.split(':')
            if len(name_value) == 2:
                name = name_value[0].strip()
                value = name_value[1].replace('%', '').strip()
                old_results[name] = value
                print(f"   Parsed: \"{name}\" = {value}%")
    
    print(f"\n✅ NEW METHOD (regex - FIXED):")
    pattern = r'([^:]+):(\d+)%'
    matches = re.findall(pattern, test_string)
    new_results = {}
    for defect_name, value in matches:
        defect_name = defect_name.strip()
        new_results[defect_name] = value
        print(f"   Parsed: \"{defect_name}\" = {value}%")
    
    print(f"\n🔍 COMPARISON:")
    print(f"Old method found {len(old_results)} defects")
    print(f"New method found {len(new_results)} defects")
    
    space_defects_old = {k: v for k, v in old_results.items() if ' ' in k}
    space_defects_new = {k: v for k, v in new_results.items() if ' ' in k}
    
    print(f"Old method space defects: {len(space_defects_old)} -> {list(space_defects_old.keys())}")
    print(f"New method space defects: {len(space_defects_new)} -> {list(space_defects_new.keys())}")

if __name__ == "__main__":
    success = test_regex_parsing()
    test_old_vs_new_parsing()
    
    print(f"\n{'='*65}")
    if success:
        print("🎊 CONCLUSION: The regex fix handles ALL space-included defects correctly!")
    else:
        print("❌ CONCLUSION: There are still issues with the parsing!")
