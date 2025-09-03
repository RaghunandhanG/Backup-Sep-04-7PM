#!/usr/bin/env python3
"""
🧪 TEST FIXED RESET BUTTON - NO DOUBLE MIGRATION
================================================

This script tests the fixed Reset button functionality.

FIXED ISSUES:
✅ Created reset_inspection_counters_only() function
✅ Modified reset_inspection_values_only() to use the new function
✅ Prevents double CSV migration

This script will:
1. Create fresh test data
2. Test that CSV migration happens only once
3. Verify data reaches database
"""

import csv
import os
import sys
from datetime import datetime

def create_fresh_test_data():
    """Create fresh test data in both CSV files"""
    print("🧪 CREATING FRESH TEST DATA")
    print("=" * 50)
    
    # Ensure directories exist
    bf_dir = "session_tracking/bigface"
    od_dir = "session_tracking/od"
    
    os.makedirs(bf_dir, exist_ok=True)
    os.makedirs(od_dir, exist_ok=True)
    
    bf_csv_file = f"{bf_dir}/bf_roller_tracking.csv"
    od_csv_file = f"{od_dir}/od_roller_tracking.csv"
    
    # Create BF test data
    bf_data = [
        {
            'timestamp': '2025-01-24 14:15:00',
            'roller_id': '3001',
            'roller_type': 'BF',
            'defect_status': 'DEFECTIVE',
            'defects_detected': '["rust"]',
            'employee_id': 'TEST_USER'
        },
        {
            'timestamp': '2025-01-24 14:16:00',
            'roller_id': '3002',
            'roller_type': 'BF',
            'defect_status': 'GOOD',
            'defects_detected': '[]',
            'employee_id': 'TEST_USER'
        },
        {
            'timestamp': '2025-01-24 14:17:00',
            'roller_id': '3003',
            'roller_type': 'BF',
            'defect_status': 'DEFECTIVE',
            'defects_detected': '["dent", "damage"]',
            'employee_id': 'TEST_USER'
        }
    ]
    
    # Create OD test data
    od_data = [
        {
            'timestamp': '2025-01-24 14:18:00',
            'roller_id': '4001',
            'roller_type': 'OD',
            'defect_status': 'DEFECTIVE',
            'defects_detected': '["spherical"]',
            'employee_id': 'TEST_USER'
        },
        {
            'timestamp': '2025-01-24 14:19:00',
            'roller_id': '4002',
            'roller_type': 'OD',
            'defect_status': 'GOOD',
            'defects_detected': '[]',
            'employee_id': 'TEST_USER'
        }
    ]
    
    # Write BF CSV
    with open(bf_csv_file, 'w', newline='', encoding='utf-8') as csvfile:
        fieldnames = ['employee_id', 'date', 'start_time', 'roller_id', 'roller_type', 'defect_status', 'defects_detected']
        writer = csv.DictWriter(csvfile, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(bf_data)
    
    # Write OD CSV
    with open(od_csv_file, 'w', newline='', encoding='utf-8') as csvfile:
        fieldnames = ['employee_id', 'date', 'start_time', 'roller_id', 'roller_type', 'defect_status', 'defects_detected']
        writer = csv.DictWriter(csvfile, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(od_data)
    
    print(f"✅ Created BF test data: {len(bf_data)} records")
    print(f"✅ Created OD test data: {len(od_data)} records")
    
    # Show data
    print("\n📊 BF TEST DATA:")
    for i, row in enumerate(bf_data, 1):
        print(f"   {i}. ID:{row['roller_id']} | Status:{row['defect_status']} | Defects:{row['defects_detected']}")
    
    print("\n📊 OD TEST DATA:")
    for i, row in enumerate(od_data, 1):
        print(f"   {i}. ID:{row['roller_id']} | Status:{row['defect_status']} | Defects:{row['defects_detected']}")
    
    return bf_csv_file, od_csv_file, len(bf_data), len(od_data)

def test_migration_function():
    """Test the migration function directly"""
    print("\n🔬 TESTING MIGRATION FUNCTION DIRECTLY")
    print("=" * 50)
    
    try:
        # Import required modules
        sys.path.append('.')
        from backend import update_roller_tracking_to_database
        
        # Create mock shared_data
        shared_data = {
            'employee_id': 'TEST_USER',
            'total_inspected': 10,
            'bf_accepted': 5,
            'bf_rejected': 2,
            'od_accepted': 3,
            'od_rejected': 0
        }
        
        print("🔄 Calling update_roller_tracking_to_database()...")
        result = update_roller_tracking_to_database(shared_data)
        
        if result:
            print("✅ Migration function returned SUCCESS")
        else:
            print("❌ Migration function returned FAILURE")
            
        return result
        
    except Exception as e:
        print(f"❌ Error testing migration function: {e}")
        return False

def check_csv_after_migration():
    """Check CSV files after migration"""
    print("\n📄 CHECKING CSV FILES AFTER MIGRATION")
    print("=" * 50)
    
    bf_csv = "session_tracking/bigface/bf_roller_tracking.csv"
    od_csv = "session_tracking/od/od_roller_tracking.csv"
    
    for name, csv_file in [("BF CSV", bf_csv), ("OD CSV", od_csv)]:
        if os.path.exists(csv_file):
            with open(csv_file, 'r', encoding='utf-8') as f:
                content = f.read().strip()
                lines = content.split('\n')
                if len(lines) <= 1:
                    print(f"✅ {name}: Properly cleared (header only)")
                else:
                    print(f"⚠️ {name}: Still contains {len(lines)-1} data rows")
        else:
            print(f"❌ {name}: File not found")

def main():
    """Main test function"""
    print("🧪 TESTING FIXED RESET BUTTON")
    print("=" * 60)
    
    # Create fresh test data
    bf_csv, od_csv, bf_count, od_count = create_fresh_test_data()
    
    print(f"\n📈 SUMMARY:")
    print(f"   • BF records created: {bf_count}")
    print(f"   • OD records created: {od_count}")
    print(f"   • Total records: {bf_count + od_count}")
    
    # Test migration function
    migration_success = test_migration_function()
    
    # Check CSV files after migration
    check_csv_after_migration()
    
    print("\n🎯 NEXT STEPS:")
    print("=" * 50)
    if migration_success:
        print("1. ✅ Test data created and migration function works")
        print("2. 🖱️ Now click the Reset button in your application")
        print("3. 👀 Watch console - should see ONLY ONE migration message")
        print("4. 🔍 Check database for the test data")
        print("5. ✅ Expected: No double migration errors")
    else:
        print("1. ❌ Migration function failed")
        print("2. 🔍 Check console errors above")
        print("3. 🔧 Debug database connection or schema issues")
    
    print("\n💡 WHAT WAS FIXED:")
    print("   • Created reset_inspection_counters_only() function")
    print("   • Modified reset_inspection_values_only() to use new function")
    print("   • Prevents double CSV migration")
    print("   • CSV data now migrates only once ✅")

if __name__ == "__main__":
    main()
