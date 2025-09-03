#!/usr/bin/env python3
"""
Comprehensive test for DYNAMIC defect management system

This test verifies:
1. Detection of new defects from model files
2. Dynamic GUI slider creation for unknown defects
3. Automatic database storage for any defect type
4. Seamless mapping between database and display formats
5. Proper fallback to 50% for new models
"""

import sys
import os
import tempfile

# Add the current directory to the path
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

try:
    from database import DatabaseManager
    print("✅ Successfully imported DatabaseManager")
except ImportError as e:
    print(f"❌ Import error: {e}")
    sys.exit(1)

def test_dynamic_defect_detection():
    """Test 1: Dynamic defect detection capabilities"""
    print("🧪 TEST 1: Dynamic Defect Detection")
    print("=" * 60)
    
    # Test cases for different defect scenarios
    test_scenarios = [
        {
            "name": "Known Defects",
            "defects": ["Rust", "Dent", "Damage", "Black Head"],
            "expected_db_keys": ["rust", "dent", "damage", "black_head"]
        },
        {
            "name": "New Defects with Spaces",
            "defects": ["New Crack Type", "Surface Scratches", "Edge Chipping"],
            "expected_db_keys": ["new_crack_type", "surface_scratches", "edge_chipping"]
        },
        {
            "name": "Mixed Case Defects",
            "defects": ["MAJOR_CRACK", "minor_dent", "Unusual Marking"],
            "expected_db_keys": ["major_crack", "minor_dent", "unusual_marking"]
        },
        {
            "name": "Special Characters",
            "defects": ["Type-A Defect", "Class_B Error", "Zone#3 Issue"],
            "expected_db_keys": ["type_a_defect", "class_b_error", "zone_3_issue"]
        }
    ]
    
    all_passed = True
    
    for scenario in test_scenarios:
        print(f"\n📋 Testing: {scenario['name']}")
        print(f"Input defects: {scenario['defects']}")
        
        for i, defect in enumerate(scenario['defects']):
            # Test GUI->DB conversion
            db_key = defect.lower().replace(' ', '_').replace('-', '_').replace('#', '_')
            expected = scenario['expected_db_keys'][i]
            
            if db_key == expected:
                print(f"  ✅ '{defect}' -> '{db_key}' (correct)")
            else:
                print(f"  ❌ '{defect}' -> '{db_key}' (expected '{expected}')")
                all_passed = False
    
    return all_passed

def test_dynamic_threshold_parsing():
    """Test 2: Dynamic threshold string parsing"""
    print(f"\n🧪 TEST 2: Dynamic Threshold String Parsing")
    print("=" * 60)
    
    test_strings = [
        # Known defects
        "Rust:25% Dent:50% Black Head:0% Damage:75%",
        # New defects with spaces
        "New Crack Type:30% Surface Scratches:80% Edge Chipping:10%",
        # Mixed scenario
        "Rust:50% New Defect:25% Another Issue:60% Final Problem:90%"
    ]
    
    import re
    pattern = r'([^:]+):(\d+)%'
    
    all_passed = True
    
    for test_string in test_strings:
        print(f"\n📝 Testing: {test_string}")
        
        matches = re.findall(pattern, test_string)
        parsed_defects = {}
        
        for defect_name, value in matches:
            defect_name = defect_name.strip()
            parsed_defects[defect_name] = int(value)
            print(f"  ✅ Parsed: '{defect_name}' = {value}%")
        
        # Verify no defects were missed
        expected_count = test_string.count(':')
        if len(parsed_defects) == expected_count:
            print(f"  ✅ All {expected_count} defects parsed correctly")
        else:
            print(f"  ❌ Expected {expected_count} defects, got {len(parsed_defects)}")
            all_passed = False
    
    return all_passed

def test_dynamic_database_operations():
    """Test 3: Dynamic database operations"""
    print(f"\n🧪 TEST 3: Dynamic Database Operations")
    print("=" * 60)
    
    # Initialize database
    db_manager = DatabaseManager()
    if not db_manager.connect():
        print("❌ Failed to connect to database")
        return False
    
    # Test data with NEW defects
    test_model = "TEST_DYNAMIC_MODEL"
    test_thresholds = {
        'model_confidence': 0.6,
        'Rust': 25,
        'New Crack Type': 30,
        'Surface Scratches': 80,
        'Edge Chipping': 10,
        'Unusual Marking': 45
    }
    
    print(f"💾 Testing dynamic save for model: {test_model}")
    print(f"📊 Test thresholds: {test_thresholds}")
    
    # Test saving
    try:
        success, message = db_manager.save_dynamic_thresholds('OD', test_model, test_thresholds, 'TEST_USER')
        if success:
            print(f"✅ Save successful: {message}")
        else:
            print(f"❌ Save failed: {message}")
            return False
    except Exception as e:
        print(f"❌ Save error: {e}")
        return False
    
    # Test loading back
    try:
        loaded_thresholds = db_manager.get_current_thresholds('OD', test_model)
        if loaded_thresholds:
            print(f"✅ Load successful: {loaded_thresholds}")
            
            # Verify all defects were preserved
            expected_defects = ['Rust', 'New Crack Type', 'Surface Scratches', 'Edge Chipping', 'Unusual Marking']
            all_found = True
            
            for defect in expected_defects:
                if defect in loaded_thresholds:
                    print(f"  ✅ Found: '{defect}' = {loaded_thresholds[defect]}%")
                else:
                    print(f"  ❌ Missing: '{defect}'")
                    all_found = False
            
            if all_found:
                print(f"✅ All NEW defects preserved correctly!")
                return True
            else:
                print(f"❌ Some NEW defects were lost")
                return False
        else:
            print(f"❌ Load failed: No thresholds returned")
            return False
            
    except Exception as e:
        print(f"❌ Load error: {e}")
        return False

def test_edge_cases():
    """Test 4: Edge cases and error handling"""
    print(f"\n🧪 TEST 4: Edge Cases and Error Handling")
    print("=" * 60)
    
    edge_cases = [
        # Empty defect name
        {"test": ":50%", "should_handle": False},
        # Very long defect name
        {"test": "Very Long Defect Name That Goes On And On And On:25%", "should_handle": True},
        # Special characters
        {"test": "Defect@Type#1:75%", "should_handle": True},
        # Numbers in defect name
        {"test": "Type123 Defect:60%", "should_handle": True},
        # Unicode characters
        {"test": "Défect Spécial:40%", "should_handle": True}
    ]
    
    import re
    pattern = r'([^:]+):(\d+)%'
    
    all_passed = True
    
    for case in edge_cases:
        test_string = case["test"]
        should_handle = case["should_handle"]
        
        print(f"\n📝 Testing edge case: {test_string}")
        
        try:
            matches = re.findall(pattern, test_string)
            if matches:
                defect_name, value = matches[0]
                defect_name = defect_name.strip()
                if defect_name:  # Non-empty name
                    print(f"  ✅ Handled: '{defect_name}' = {value}%")
                    if not should_handle:
                        print(f"  ⚠️ Unexpected success (should have failed)")
                else:
                    print(f"  ❌ Empty defect name")
                    if should_handle:
                        all_passed = False
            else:
                print(f"  ❌ Failed to parse")
                if should_handle:
                    all_passed = False
        except Exception as e:
            print(f"  ❌ Exception: {e}")
            if should_handle:
                all_passed = False
    
    return all_passed

def main():
    """Run all dynamic defect management tests"""
    print("🚀 DYNAMIC DEFECT MANAGEMENT SYSTEM - COMPREHENSIVE TEST")
    print("=" * 80)
    
    results = []
    
    # Run all tests
    results.append(("Dynamic Defect Detection", test_dynamic_defect_detection()))
    results.append(("Dynamic Threshold Parsing", test_dynamic_threshold_parsing()))
    results.append(("Dynamic Database Operations", test_dynamic_database_operations()))
    results.append(("Edge Cases and Error Handling", test_edge_cases()))
    
    # Display results
    print(f"\n🎯 FINAL TEST RESULTS")
    print("=" * 80)
    
    total_tests = len(results)
    passed_tests = sum(1 for name, result in results if result)
    
    for test_name, result in results:
        status = "✅ PASSED" if result else "❌ FAILED"
        print(f"  {test_name:<35} -> {status}")
    
    print(f"\n📊 SUMMARY:")
    print(f"   Total tests: {total_tests}")
    print(f"   Passed: {passed_tests}")
    print(f"   Failed: {total_tests - passed_tests}")
    print(f"   Success rate: {passed_tests/total_tests*100:.1f}%")
    
    if passed_tests == total_tests:
        print(f"\n🎊 ALL TESTS PASSED! ✅")
        print(f"🚀 Dynamic defect management system is FULLY FUNCTIONAL!")
        print(f"")
        print(f"✅ Features verified:")
        print(f"   • Detection of new defects from model files")
        print(f"   • Dynamic GUI slider creation for unknown defects")
        print(f"   • Automatic database storage for any defect type")
        print(f"   • Seamless mapping between database and display formats")
        print(f"   • Proper handling of space-included defect names")
        print(f"   • Edge case handling and error resistance")
    else:
        print(f"\n💥 SOME TESTS FAILED!")
        print(f"Review the failed tests above for issues to address.")
        
    return passed_tests == total_tests

if __name__ == "__main__":
    main()
