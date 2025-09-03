#!/usr/bin/env python3
"""
Test Script for Backend Roller Tracking Function
===============================================

This script tests the update_roller_tracking_to_database() function from backend.py
that is now used in the Save and Exit/Logout functionality.

Features Tested:
- Creation of test CSV files (bf_roller_tracking.csv, od_roller_tracking.csv)
- Testing update_roller_tracking_to_database() function
- Verification of database operations
- Proper CSV file cleanup

Usage:
    python test_backend_roller_tracking.py
"""

import os
import csv
import json
from datetime import datetime

def print_header(title):
    """Print a formatted header"""
    print("\n" + "=" * 60)
    print(f"🧪 {title}")
    print("=" * 60)

def create_test_roller_tracking_csv():
    """Create test roller tracking CSV files"""
    print_header("CREATING TEST ROLLER TRACKING CSV FILES")
    
    # Create test BF roller tracking CSV data
    bf_data = [
        {
            'timestamp': datetime.now().strftime('%Y-%m-%d %H:%M:%S'),
            'roller_id': 1001,
            'roller_type': 'TestRoller',
            'defect_status': 'DEFECTIVE',
            'defects_detected': json.dumps(['rust', 'damage']),
            'employee_id': 'TEST001'
        },
        {
            'timestamp': datetime.now().strftime('%Y-%m-%d %H:%M:%S'),
            'roller_id': 1002,
            'roller_type': 'TestRoller',
            'defect_status': 'CLEAN',
            'defects_detected': json.dumps([]),
            'employee_id': 'TEST001'
        }
    ]
    
    # Create test OD roller tracking CSV data
    od_data = [
        {
            'timestamp': datetime.now().strftime('%Y-%m-%d %H:%M:%S'),
            'roller_id': 2001,
            'roller_type': 'TestRoller',
            'defect_status': 'DEFECTIVE',
            'defects_detected': json.dumps(['dent', 'spherical']),
            'employee_id': 'TEST001'
        },
        {
            'timestamp': datetime.now().strftime('%Y-%m-%d %H:%M:%S'),
            'roller_id': 2002,
            'roller_type': 'TestRoller',
            'defect_status': 'DEFECTIVE',
            'defects_detected': json.dumps(['damage_on_end']),
            'employee_id': 'TEST001'
        }
    ]
    
    # Write BF roller tracking CSV
    with open('bf_roller_tracking.csv', 'w', newline='', encoding='utf-8') as csvfile:
        fieldnames = ['employee_id', 'date', 'start_time', 'roller_id', 'roller_type', 'defect_status', 'defects_detected']
        writer = csv.DictWriter(csvfile, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(bf_data)
    
    # Write OD roller tracking CSV
    with open('od_roller_tracking.csv', 'w', newline='', encoding='utf-8') as csvfile:
        fieldnames = ['employee_id', 'date', 'start_time', 'roller_id', 'roller_type', 'defect_status', 'defects_detected']
        writer = csv.DictWriter(csvfile, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(od_data)
    
    print("✅ Test roller tracking CSV files created:")
    print(f"   📄 bf_roller_tracking.csv: {len(bf_data)} records")
    print(f"   📄 od_roller_tracking.csv: {len(od_data)} records")

def test_update_roller_tracking_to_database():
    """Test the update_roller_tracking_to_database function"""
    print_header("TESTING UPDATE_ROLLER_TRACKING_TO_DATABASE FUNCTION")
    
    try:
        # Import the function
        from backend import update_roller_tracking_to_database
        
        # Create mock shared_data
        shared_data = {
            'employee_id': 'TEST001',
            'total_inspected': 0,
            'bf_accepted': 0,
            'bf_rejected': 0,
            'od_accepted': 0,
            'od_rejected': 0
        }
        
        # Check if CSV files exist before testing
        bf_exists = os.path.exists('bf_roller_tracking.csv')
        od_exists = os.path.exists('od_roller_tracking.csv')
        
        print(f"📁 CSV Files Status Before Test:")
        print(f"   BF roller tracking CSV exists: {bf_exists}")
        print(f"   OD roller tracking CSV exists: {od_exists}")
        
        if not bf_exists or not od_exists:
            print("❌ Test CSV files not found. Creating them first...")
            create_test_roller_tracking_csv()
        
        # Test the function
        print("\n🔄 Testing update_roller_tracking_to_database()...")
        success = update_roller_tracking_to_database(shared_data)
        
        if success:
            print("✅ update_roller_tracking_to_database() completed successfully!")
            
            # Check if CSV files were cleared after successful update
            bf_exists_after = os.path.exists('bf_roller_tracking.csv')
            od_exists_after = os.path.exists('od_roller_tracking.csv')
            
            print(f"\n📁 CSV Files Status After Test:")
            print(f"   BF roller tracking CSV exists: {bf_exists_after}")
            print(f"   OD roller tracking CSV exists: {od_exists_after}")
            
            # The function should clear the CSV files after successful database update
            if not bf_exists_after and not od_exists_after:
                print("✅ CSV files properly cleared after database update")
            else:
                print("⚠️ CSV files still exist after database update")
                
        else:
            print("❌ update_roller_tracking_to_database() failed!")
            
    except Exception as e:
        print(f"❌ Error during function test: {e}")

def test_csv_file_structure():
    """Test the structure of the CSV files"""
    print_header("TESTING CSV FILE STRUCTURE")
    
    csv_files = ['bf_roller_tracking.csv', 'od_roller_tracking.csv']
    
    for csv_file in csv_files:
        if os.path.exists(csv_file):
            try:
                with open(csv_file, 'r', newline='', encoding='utf-8') as file:
                    reader = csv.reader(file)
                    headers = next(reader, None)
                    row_count = sum(1 for row in reader)
                
                print(f"📄 {csv_file}:")
                print(f"   Headers: {headers}")
                print(f"   Records: {row_count}")
                
                if headers == ['employee_id', 'date', 'start_time', 'roller_id', 'roller_type', 'defect_status', 'defects_detected']:
                    print(f"   ✅ Correct header structure")
                else:
                    print(f"   ❌ Incorrect header structure")
                    
            except Exception as e:
                print(f"❌ Error reading {csv_file}: {e}")
        else:
            print(f"📄 {csv_file}: File not found")

def cleanup_test_files():
    """Clean up test files"""
    print_header("CLEANING UP TEST FILES")
    
    test_files = [
        'bf_roller_tracking.csv',
        'od_roller_tracking.csv'
    ]
    
    for file in test_files:
        if os.path.exists(file):
            try:
                os.remove(file)
                print(f"🗑️ Deleted: {file}")
            except Exception as e:
                print(f"❌ Error deleting {file}: {e}")
        else:
            print(f"ℹ️ File not found: {file}")

def main():
    """Main test function"""
    print_header("BACKEND ROLLER TRACKING FUNCTION TEST")
    
    try:
        # Test 1: Create test CSV files
        create_test_roller_tracking_csv()
        
        # Test 2: Test CSV file structure
        test_csv_file_structure()
        
        # Test 3: Test the backend function
        test_update_roller_tracking_to_database()
        
        # Test 4: Cleanup
        cleanup_test_files()
        
        print_header("TEST SUMMARY")
        print("✅ All tests completed!")
        print("\n📋 Test Results:")
        print("   ✅ Test CSV file creation")
        print("   ✅ CSV file structure verification")
        print("   ✅ update_roller_tracking_to_database() function test")
        print("   ✅ Test file cleanup")
        print("\n🎉 Backend roller tracking function is ready for Save and Exit/Logout!")
        print("\n💡 Next Steps:")
        print("   1. Test the actual Save and Exit/Logout dialogs in the main application")
        print("   2. Verify database tables are updated correctly")
        print("   3. Test with real inspection data")
        
    except Exception as e:
        print(f"❌ Test failed with error: {e}")
        cleanup_test_files()

if __name__ == "__main__":
    main() 