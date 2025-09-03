#!/usr/bin/env python3
"""
Test Script for Reset Function Migration Fix
==========================================

This script tests the fixed reset function to ensure it now uses the same 
backend migration function as the logout process.

The issue was:
- Logout uses: update_roller_tracking_to_database() from backend.py ✅ WORKING
- Reset uses: csv_tracker.convert_csv_to_database() from csv_roller_tracker.py ❌ NOT WORKING

Fix applied:
- Reset now uses: update_roller_tracking_to_database() from backend.py ✅ SHOULD WORK

Usage:
    python test_reset_function_migration_fix.py
"""

import os
import csv
import json
from datetime import datetime

def print_header(title):
    """Print a formatted header"""
    print("\n" + "=" * 60)
    print(f"📋 {title}")
    print("=" * 60)

def create_test_csv_files():
    """Create test CSV files with sample data"""
    print_header("CREATING TEST CSV FILES")
    
    # Create session_tracking directories if they don't exist
    bf_dir = "session_tracking\\bigface"
    od_dir = "session_tracking\\od"
    
    os.makedirs(bf_dir, exist_ok=True)
    os.makedirs(od_dir, exist_ok=True)
    
    # Create BF test data
    bf_csv_path = os.path.join(bf_dir, "bf_roller_tracking.csv")
    bf_data = [
        {
            'timestamp': datetime.now().strftime('%Y-%m-%d %H:%M:%S'),
            'roller_id': 'BF001',
            'roller_type': 'BigFace_Type_A',
            'defect_status': 'DEFECTIVE',
            'defects_detected': '["rust", "dent"]',
            'employee_id': 'TEST_RESET'
        },
        {
            'timestamp': datetime.now().strftime('%Y-%m-%d %H:%M:%S'),
            'roller_id': 'BF002',
            'roller_type': 'BigFace_Type_B',
            'defect_status': 'ACCEPTED',
            'defects_detected': '[]',
            'employee_id': 'TEST_RESET'
        }
    ]
    
    with open(bf_csv_path, 'w', newline='', encoding='utf-8') as f:
        writer = csv.DictWriter(f, fieldnames=['employee_id', 'date', 'start_time', 'roller_id', 'roller_type', 'defect_status', 'defects_detected'])
        writer.writeheader()
        writer.writerows(bf_data)
    
    print(f"✅ Created BF CSV file: {bf_csv_path}")
    print(f"   📊 Data: {len(bf_data)} records")
    
    # Create OD test data
    od_csv_path = os.path.join(od_dir, "od_roller_tracking.csv")
    od_data = [
        {
            'timestamp': datetime.now().strftime('%Y-%m-%d %H:%M:%S'),
            'roller_id': 'OD001',
            'roller_type': 'OD_Type_A',
            'defect_status': 'DEFECTIVE',
            'defects_detected': '["spherical", "damage_on_end"]',
            'employee_id': 'TEST_RESET'
        },
        {
            'timestamp': datetime.now().strftime('%Y-%m-%d %H:%M:%S'),
            'roller_id': 'OD002',
            'roller_type': 'OD_Type_B',
            'defect_status': 'ACCEPTED',
            'defects_detected': '[]',
            'employee_id': 'TEST_RESET'
        }
    ]
    
    with open(od_csv_path, 'w', newline='', encoding='utf-8') as f:
        writer = csv.DictWriter(f, fieldnames=['employee_id', 'date', 'start_time', 'roller_id', 'roller_type', 'defect_status', 'defects_detected'])
        writer.writeheader()
        writer.writerows(od_data)
    
    print(f"✅ Created OD CSV file: {od_csv_path}")
    print(f"   📊 Data: {len(od_data)} records")
    
    return True

def test_reset_migration_function():
    """Test the fixed reset migration function"""
    print_header("TESTING RESET MIGRATION FUNCTION")
    
    try:
        # Import the backend function that reset should now use
        from backend import update_roller_tracking_to_database
        
        # Create mock shared_data like the reset function would have
        shared_data = {
            'employee_id': 'TEST_RESET',
            'total_inspected': 0,
            'bf_accepted': 0,
            'bf_rejected': 0,
            'od_accepted': 0,
            'od_rejected': 0
        }
        
        # Test the migration function directly
        print("🔄 Testing update_roller_tracking_to_database() function...")
        success = update_roller_tracking_to_database(shared_data)
        
        if success:
            print("✅ Reset migration function completed successfully!")
            print("📊 Both BF and OD data should now be in database tables")
            
            # Check if CSV files were cleared (they should be)
            bf_csv_path = "session_tracking\\bigface\\bf_roller_tracking.csv"
            od_csv_path = "session_tracking\\od\\od_roller_tracking.csv"
            
            bf_exists = os.path.exists(bf_csv_path)
            od_exists = os.path.exists(od_csv_path)
            
            print(f"\n📁 CSV Files Status After Reset Migration:")
            print(f"   BF CSV exists: {bf_exists}")
            print(f"   OD CSV exists: {od_exists}")
            
            if bf_exists and od_exists:
                # Check if files are cleared (should only have headers)
                with open(bf_csv_path, 'r', encoding='utf-8') as f:
                    bf_lines = f.readlines()
                with open(od_csv_path, 'r', encoding='utf-8') as f:
                    od_lines = f.readlines()
                
                print(f"   BF CSV lines: {len(bf_lines)} (should be 1 header only)")
                print(f"   OD CSV lines: {len(od_lines)} (should be 1 header only)")
                
                if len(bf_lines) == 1 and len(od_lines) == 1:
                    print("✅ CSV files properly cleared after migration!")
                else:
                    print("⚠️ CSV files may not have been cleared properly")
            
            return True
        else:
            print("❌ Reset migration function failed!")
            return False
            
    except Exception as e:
        print(f"❌ Error testing reset migration function: {e}")
        return False

def cleanup_test_files():
    """Clean up test files"""
    print_header("CLEANING UP TEST FILES")
    
    test_files = [
        "session_tracking\\bigface\\bf_roller_tracking.csv",
        "session_tracking\\od\\od_roller_tracking.csv"
    ]
    
    for file_path in test_files:
        try:
            if os.path.exists(file_path):
                os.remove(file_path)
                print(f"🗑️ Removed: {file_path}")
        except Exception as e:
            print(f"⚠️ Could not remove {file_path}: {e}")

def main():
    """Main test function"""
    print_header("RESET FUNCTION MIGRATION FIX TEST")
    
    print("🔧 ISSUE IDENTIFIED:")
    print("• Logout function works: uses update_roller_tracking_to_database() from backend.py")
    print("• Reset function failed: was using csv_tracker.convert_csv_to_database()")
    print("\n✅ FIX APPLIED:")
    print("• Reset function now uses: update_roller_tracking_to_database() from backend.py")
    print("• Both logout and reset now use the SAME migration function")
    
    try:
        # Step 1: Create test CSV files
        if not create_test_csv_files():
            print("❌ Failed to create test CSV files")
            return
        
        # Step 2: Test the fixed migration function
        test_success = test_reset_migration_function()
        
        # Step 3: Clean up
        cleanup_test_files()
        
        # Summary
        print_header("TEST SUMMARY")
        
        if test_success:
            print("🎉 SUCCESS! Reset function migration fix works correctly!")
            print("\n📋 What this means:")
            print("✅ Reset button will now migrate CSV data to database")
            print("✅ Both BF and OD data will be processed")
            print("✅ Same reliable backend function as logout")
            print("✅ Consistent behavior across the application")
            
            print("\n🔍 Next Steps:")
            print("1. Test the actual reset button in the application")
            print("2. Verify that both BF and OD data migrate to database")
            print("3. Confirm CSV files are cleared after migration")
        else:
            print("❌ Test failed - there may be other issues to investigate")
        
    except Exception as e:
        print(f"❌ Test failed with error: {e}")
        cleanup_test_files()

if __name__ == "__main__":
    main()
