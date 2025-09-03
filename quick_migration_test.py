#!/usr/bin/env python3
"""
🔍 QUICK MIGRATION TEST - CORRECT SCHEMA
========================================

Test migration functions with the actual database schema
(report_time, report_date columns)
"""

import os
import csv
import sys
from datetime import datetime

def create_test_data():
    """Create quick test data"""
    print("🧪 CREATING TEST DATA")
    print("=" * 40)
    
    # Ensure directories exist
    os.makedirs("session_tracking/bigface", exist_ok=True)
    os.makedirs("session_tracking/od", exist_ok=True)
    
    bf_csv_file = "session_tracking/bigface/bf_roller_tracking.csv"
    od_csv_file = "session_tracking/od/od_roller_tracking.csv"
    
    # Create simple test data
    bf_data = [{
        'timestamp': '2025-01-24 17:00:00',
        'roller_id': '1001',
        'roller_type': 'BF',
        'defect_status': 'DEFECTIVE',
        'defects_detected': '["rust"]',
        'employee_id': 'SCHEMA_TEST'
    }]
    
    od_data = [{
        'timestamp': '2025-01-24 17:01:00',
        'roller_id': '2001',
        'roller_type': 'OD',
        'defect_status': 'GOOD',
        'defects_detected': '[]',
        'employee_id': 'SCHEMA_TEST'
    }]
    
    # Write CSV files
    for data, csv_file, name in [(bf_data, bf_csv_file, "BF"), (od_data, od_csv_file, "OD")]:
        with open(csv_file, 'w', newline='', encoding='utf-8') as csvfile:
            fieldnames = ['employee_id', 'date', 'start_time', 'roller_id', 'roller_type', 'defect_status', 'defects_detected']
            writer = csv.DictWriter(csvfile, fieldnames=fieldnames)
            writer.writeheader()
            writer.writerows(data)
        print(f"✅ Created {name} test data: {len(data)} record(s)")
    
    return bf_csv_file, od_csv_file

def test_individual_functions():
    """Test individual migration functions"""
    print("\n🔄 TESTING INDIVIDUAL MIGRATION FUNCTIONS")
    print("=" * 50)
    
    try:
        sys.path.append('.')
        from backend import update_roller_tracking_from_csv, update_od_roller_tracking_from_csv
        
        # Test BF function
        bf_test_data = [{
            'timestamp': '2025-01-24 17:10:00',
            'roller_id': '1002',
            'roller_type': 'BF',
            'defect_status': 'DEFECTIVE',
            'defects_detected': '["dent"]',
            'employee_id': 'INDIVIDUAL_TEST'
        }]
        
        print("🔄 Testing BF migration function...")
        bf_result = update_roller_tracking_from_csv(bf_test_data, 'INDIVIDUAL_TEST')
        print(f"   BF result: {bf_result}")
        
        # Test OD function  
        od_test_data = [{
            'timestamp': '2025-01-24 17:11:00',
            'roller_id': '2002',
            'roller_type': 'OD',
            'defect_status': 'DEFECTIVE',
            'defects_detected': '["spherical"]',
            'employee_id': 'INDIVIDUAL_TEST'
        }]
        
        print("🔄 Testing OD migration function...")
        od_result = update_od_roller_tracking_from_csv(od_test_data, 'INDIVIDUAL_TEST')
        print(f"   OD result: {od_result}")
        
        return bf_result and od_result
        
    except Exception as e:
        print(f"❌ Error in individual function test: {e}")
        import traceback
        print(f"   Traceback: {traceback.format_exc()}")
        return False

def test_main_function():
    """Test main migration function"""
    print("\n📊 TESTING MAIN MIGRATION FUNCTION")
    print("=" * 50)
    
    try:
        from backend import update_roller_tracking_to_database
        
        shared_data = {
            'employee_id': 'MAIN_FUNC_TEST',
            'total_inspected': 2,
            'bf_accepted': 1,
            'bf_rejected': 0,
            'od_accepted': 1,
            'od_rejected': 0
        }
        
        print("🔄 Testing main migration function...")
        result = update_roller_tracking_to_database(shared_data)
        print(f"   Main function result: {result}")
        
        return result
        
    except Exception as e:
        print(f"❌ Error in main function test: {e}")
        import traceback
        print(f"   Traceback: {traceback.format_exc()}")
        return False

def check_database_for_data():
    """Check if data was actually inserted into database"""
    print("\n🔍 CHECKING DATABASE FOR TEST DATA")
    print("=" * 50)
    
    try:
        from database import db_manager
        
        if not db_manager.connection or not db_manager.connection.is_connected():
            print("❌ No database connection")
            return False
        
        cursor = db_manager.connection.cursor()
        
        # Check BF table
        cursor.execute("SELECT COUNT(*) FROM bf_roller_tracking WHERE employee_id LIKE '%TEST%'")
        bf_count = cursor.fetchone()[0]
        print(f"📊 BF test records in database: {bf_count}")
        
        # Check OD table
        cursor.execute("SELECT COUNT(*) FROM od_roller_tracking WHERE employee_id LIKE '%TEST%'")
        od_count = cursor.fetchone()[0]
        print(f"📊 OD test records in database: {od_count}")
        
        # Show recent records
        if bf_count > 0:
            cursor.execute("SELECT roller_id, roller_type, is_defective, employee_id FROM bf_roller_tracking WHERE employee_id LIKE '%TEST%' ORDER BY id DESC LIMIT 3")
            bf_records = cursor.fetchall()
            print(f"   Recent BF records: {bf_records}")
        
        if od_count > 0:
            cursor.execute("SELECT roller_id, roller_type, is_defective, employee_id FROM od_roller_tracking WHERE employee_id LIKE '%TEST%' ORDER BY id DESC LIMIT 3")
            od_records = cursor.fetchall()
            print(f"   Recent OD records: {od_records}")
        
        cursor.close()
        return bf_count > 0 or od_count > 0
        
    except Exception as e:
        print(f"❌ Error checking database: {e}")
        return False

def main():
    """Main test function"""
    print("🔍 QUICK MIGRATION TEST - CORRECT SCHEMA")
    print("=" * 60)
    
    # Create test data
    bf_file, od_file = create_test_data()
    
    # Test individual functions
    individual_success = test_individual_functions()
    
    # Test main function
    main_success = test_main_function()
    
    # Check database
    db_has_data = check_database_for_data()
    
    print("\n📋 TEST RESULTS")
    print("=" * 40)
    print(f"Individual Functions: {'✅ PASS' if individual_success else '❌ FAIL'}")
    print(f"Main Function:        {'✅ PASS' if main_success else '❌ FAIL'}")
    print(f"Data in Database:     {'✅ YES' if db_has_data else '❌ NO'}")
    
    if individual_success and main_success and db_has_data:
        print("\n🎉 ALL TESTS PASSED! Reset button should work now.")
        print("\n🎯 NEXT STEPS:")
        print("1. ✅ Migration functions are working")
        print("2. 🖱️ Test Reset button in your application")
        print("3. 👀 Should see successful migration messages")
    else:
        print("\n❌ Some tests failed. Check error messages above.")

if __name__ == "__main__":
    main()
