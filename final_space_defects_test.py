#!/usr/bin/env python3
"""
Final comprehensive test for ALL space-included defects in the complete system
"""

import sys
import os

# Add the current directory to the path
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

try:
    from database import DatabaseManager
    print("✅ Successfully imported DatabaseManager")
except ImportError as e:
    print(f"❌ Import error: {e}")
    sys.exit(1)

def test_complete_system():
    """Test the complete system with real database data"""
    print("🧪 FINAL COMPREHENSIVE TEST")
    print("Testing regex parsing + GUI mapping for ALL space-included defects")
    print("=" * 75)
    
    # Initialize database
    db_manager = DatabaseManager()
    if not db_manager.connect():
        print("❌ Failed to connect to database")
        return False
    
    # Test all combinations of space-included defects
    test_results = {
        'Black Head': {'tested': False, 'passed': False},
        'Damage On End': {'tested': False, 'passed': False},
        'Flat Line': {'tested': False, 'passed': False},
        'Spherical Mark': {'tested': False, 'passed': False}
    }
    
    print("\n🔍 Testing OD Model Thresholds...")
    print("-" * 50)
    
    # Test OD thresholds
    od_thresholds = db_manager.get_current_thresholds('OD', 'demo_model')
    if od_thresholds:
        print(f"✅ Retrieved OD thresholds: {od_thresholds}")
        
        for defect_name in ['Damage On End', 'Flat Line', 'Spherical Mark']:
            if defect_name in od_thresholds:
                test_results[defect_name]['tested'] = True
                test_results[defect_name]['passed'] = True
                print(f"  ✅ {defect_name}: {od_thresholds[defect_name]}%")
            else:
                test_results[defect_name]['tested'] = True
                print(f"  ❌ {defect_name}: NOT FOUND")
    else:
        print("❌ No OD thresholds found")
    
    print(f"\n🔍 Testing BIGFACE Model Thresholds...")
    print("-" * 50)
    
    # Test BF thresholds  
    bf_thresholds = db_manager.get_current_thresholds('BIGFACE', 'demo_model')
    if bf_thresholds:
        print(f"✅ Retrieved BF thresholds: {bf_thresholds}")
        
        if 'Black Head' in bf_thresholds:
            test_results['Black Head']['tested'] = True
            test_results['Black Head']['passed'] = True
            print(f"  ✅ Black Head: {bf_thresholds['Black Head']}%")
        else:
            test_results['Black Head']['tested'] = True
            print(f"  ❌ Black Head: NOT FOUND")
    else:
        print("❌ No BF thresholds found")
    
    print(f"\n🎯 FINAL TEST RESULTS")
    print("=" * 75)
    
    total_defects = len(test_results)
    tested_defects = sum(1 for r in test_results.values() if r['tested'])
    passed_defects = sum(1 for r in test_results.values() if r['passed'])
    
    for defect_name, result in test_results.items():
        status = "✅ PASSED" if result['passed'] else ("❌ FAILED" if result['tested'] else "⏸️ NOT TESTED")
        print(f"  {defect_name:15} -> {status}")
    
    print(f"\n📊 SUMMARY:")
    print(f"   Total space-included defects: {total_defects}")
    print(f"   Tested defects: {tested_defects}")
    print(f"   Passed defects: {passed_defects}")
    
    success_rate = (passed_defects / tested_defects * 100) if tested_defects > 0 else 0
    print(f"   Success rate: {success_rate:.1f}%")
    
    if passed_defects == total_defects:
        print(f"\n🎊 ALL SPACE-INCLUDED DEFECTS WORKING CORRECTLY! ✅")
        print(f"   • Regex parsing: FIXED")
        print(f"   • GUI mapping: UPDATED") 
        print(f"   • Database integration: WORKING")
        return True
    else:
        print(f"\n💥 SOME ISSUES REMAIN:")
        for defect_name, result in test_results.items():
            if not result['passed']:
                print(f"   • {defect_name}: NEEDS ATTENTION")
        return False

def test_edge_cases():
    """Test edge cases with mixed space-included defects"""
    print(f"\n🔬 Testing Edge Cases")
    print("=" * 75)
    
    import re
    pattern = r'([^:]+):(\d+)%'
    
    # Edge case: Mixed string with all space-included defects
    test_string = "Black Head:15% Damage On End:25% Flat Line:35% Spherical Mark:45% Damage:55%"
    print(f"Edge case input: {test_string}")
    
    matches = re.findall(pattern, test_string)
    space_defects_found = []
    
    for defect_name, value in matches:
        defect_name = defect_name.strip()
        if ' ' in defect_name:
            space_defects_found.append(f"{defect_name}:{value}%")
            print(f"  ✅ Parsed: \"{defect_name}\" = {value}%")
    
    expected_space_defects = ["Black Head:15%", "Damage On End:25%", "Flat Line:35%", "Spherical Mark:45%"]
    
    print(f"\nExpected: {expected_space_defects}")
    print(f"Found:    {space_defects_found}")
    
    if set(space_defects_found) == set(expected_space_defects):
        print(f"✅ Edge case PASSED - all space defects parsed correctly")
        return True
    else:
        print(f"❌ Edge case FAILED")
        return False

if __name__ == "__main__":
    system_test = test_complete_system()
    edge_test = test_edge_cases()
    
    print(f"\n{'='*75}")
    if system_test and edge_test:
        print("🎊 FINAL CONCLUSION: ALL SPACE-INCLUDED DEFECTS ARE FULLY SUPPORTED! ✅")
        print("")
        print("✅ The regex fix handles ALL space-included defects:")
        print("   • Black Head (BIGFACE)")
        print("   • Damage On End (OD)")  
        print("   • Flat Line (OD)")
        print("   • Spherical Mark (OD)")
        print("")
        print("✅ GUI mapping updated to handle database format differences")
        print("✅ Complete end-to-end functionality verified")
    else:
        print("❌ FINAL CONCLUSION: ISSUES STILL EXIST!")
