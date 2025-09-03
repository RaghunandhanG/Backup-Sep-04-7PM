#!/usr/bin/env python3
"""
Debug Script for Reset Button Migration Issue
============================================

This script will help diagnose why both BF and OD data are not migrating
to the database when the reset button is clicked.

We'll check:
1. If CSV files exist and have data
2. If the migration function is being called correctly
3. If there are any errors in the migration process
4. Database connectivity
5. File paths and permissions

Usage:
    python debug_reset_migration_issue.py
"""

import os
import csv
import json
from datetime import datetime

def print_header(title):
    """Print a formatted header"""
    print("\n" + "=" * 70)
    print(f"🔍 {title}")
    print("=" * 70)

def check_csv_files_exist():
    """Check if CSV files exist and contain data"""
    print_header("CHECKING CSV FILES")
    
    # Check all possible CSV file locations
    possible_paths = [
        "session_tracking\\bigface\\bf_roller_tracking.csv",
        "session_tracking\\od\\od_roller_tracking.csv",
        "bf_roller_tracking.csv",
        "od_roller_tracking.csv"
    ]
    
    files_found = []
    files_with_data = []
    
    for path in possible_paths:
        if os.path.exists(path):
            files_found.append(path)
            print(f"✅ Found file: {path}")
            
            try:
                with open(path, 'r', encoding='utf-8') as f:
                    lines = f.readlines()
                    if len(lines) > 1:  # More than just header
                        files_with_data.append((path, len(lines) - 1))
                        print(f"   📊 Contains {len(lines) - 1} data rows")
                    else:
                        print(f"   📭 Empty (header only)")
            except Exception as e:
                print(f"   ❌ Error reading file: {e}")
        else:
            print(f"❌ Not found: {path}")
    
    print(f"\n📋 Summary:")
    print(f"   Files found: {len(files_found)}")
    print(f"   Files with data: {len(files_with_data)}")
    
    return files_with_data

def test_folder_structure_manager():
    """Test the folder structure manager"""
    print_header("TESTING FOLDER STRUCTURE MANAGER")
    
    try:
        from folder_structure_manager import FolderStructureManager
        folder_manager = FolderStructureManager()
        
        # Test BF path
        bf_path = folder_manager.get_session_tracking_path('bigface')
        print(f"✅ BF path from folder manager: {bf_path}")
        
        # Test OD path  
        od_path = folder_manager.get_session_tracking_path('od')
        print(f"✅ OD path from folder manager: {od_path}")
        
        # Check if these paths exist
        print(f"   BF file exists: {os.path.exists(bf_path)}")
        print(f"   OD file exists: {os.path.exists(od_path)}")
        
        return True, bf_path, od_path
        
    except Exception as e:
        print(f"❌ Error with folder structure manager: {e}")
        return False, None, None

def test_database_connection():
    """Test database connectivity"""
    print_header("TESTING DATABASE CONNECTION")
    
    try:
        from database import db_manager
        
        if db_manager.connection and db_manager.connection.is_connected():
            print("✅ Database connection is active")
        else:
            print("⚠️ Database connection not active, attempting to connect...")
            if db_manager.connect():
                print("✅ Database connection established")
            else:
                print("❌ Failed to connect to database")
                return False
        
        # Test if we can query the tables
        cursor = db_manager.connection.cursor()
        
        # Check BF table
        try:
            cursor.execute("SELECT COUNT(*) FROM bf_roller_tracking")
            bf_count = cursor.fetchone()[0]
            print(f"✅ BF table accessible, current records: {bf_count}")
        except Exception as e:
            print(f"❌ Error accessing BF table: {e}")
        
        # Check OD table
        try:
            cursor.execute("SELECT COUNT(*) FROM od_roller_tracking")
            od_count = cursor.fetchone()[0]
            print(f"✅ OD table accessible, current records: {od_count}")
        except Exception as e:
            print(f"❌ Error accessing OD table: {e}")
        
        cursor.close()
        return True
        
    except Exception as e:
        print(f"❌ Database connection error: {e}")
        return False

def create_test_csv_data():
    """Create test CSV data to debug with"""
    print_header("CREATING TEST CSV DATA")
    
    # Create directories
    os.makedirs("session_tracking\\bigface", exist_ok=True)
    os.makedirs("session_tracking\\od", exist_ok=True)
    
    # Create BF test data
    bf_path = "session_tracking\\bigface\\bf_roller_tracking.csv"
    bf_data = [
        {
            'timestamp': datetime.now().strftime('%Y-%m-%d %H:%M:%S'),
            'roller_id': 'DEBUG_BF001',
            'roller_type': 'Test_BF_Type',
            'defect_status': 'DEFECTIVE',
            'defects_detected': '["rust", "dent"]',
            'employee_id': 'DEBUG_USER'
        }
    ]
    
    with open(bf_path, 'w', newline='', encoding='utf-8') as f:
        writer = csv.DictWriter(f, fieldnames=['employee_id', 'date', 'start_time', 'roller_id', 'roller_type', 'defect_status', 'defects_detected'])
        writer.writeheader()
        writer.writerows(bf_data)
    
    print(f"✅ Created BF test file: {bf_path}")
    
    # Create OD test data
    od_path = "session_tracking\\od\\od_roller_tracking.csv"
    od_data = [
        {
            'timestamp': datetime.now().strftime('%Y-%m-%d %H:%M:%S'),
            'roller_id': 'DEBUG_OD001',
            'roller_type': 'Test_OD_Type',
            'defect_status': 'DEFECTIVE',
            'defects_detected': '["spherical", "damage_on_end"]',
            'employee_id': 'DEBUG_USER'
        }
    ]
    
    with open(od_path, 'w', newline='', encoding='utf-8') as f:
        writer = csv.DictWriter(f, fieldnames=['employee_id', 'date', 'start_time', 'roller_id', 'roller_type', 'defect_status', 'defects_detected'])
        writer.writeheader()
        writer.writerows(od_data)
    
    print(f"✅ Created OD test file: {od_path}")
    
    return bf_path, od_path

def test_migration_function_directly():
    """Test the migration function directly"""
    print_header("TESTING MIGRATION FUNCTION DIRECTLY")
    
    try:
        from backend import update_roller_tracking_to_database
        
        # Create mock shared_data
        shared_data = {
            'employee_id': 'DEBUG_USER',
            'total_inspected': 0,
            'bf_accepted': 0,
            'bf_rejected': 0,
            'od_accepted': 0,
            'od_rejected': 0
        }
        
        print("🔄 Calling update_roller_tracking_to_database()...")
        success = update_roller_tracking_to_database(shared_data)
        
        print(f"📊 Migration result: {success}")
        
        if success:
            print("✅ Migration function returned success")
        else:
            print("❌ Migration function returned failure")
        
        return success
        
    except Exception as e:
        print(f"❌ Error testing migration function: {e}")
        return False

def check_database_after_migration():
    """Check database tables after migration"""
    print_header("CHECKING DATABASE AFTER MIGRATION")
    
    try:
        from database import db_manager
        cursor = db_manager.connection.cursor()
        
        # Check BF table for our test data
        cursor.execute("SELECT * FROM bf_roller_tracking WHERE roller_id LIKE 'DEBUG_%' ORDER BY report_date DESC, report_time DESC LIMIT 5")
        bf_results = cursor.fetchall()
        print(f"📊 BF table - found {len(bf_results)} debug records")
        for row in bf_results:
            print(f"   {row}")
        
        # Check OD table for our test data
        cursor.execute("SELECT * FROM od_roller_tracking WHERE roller_id LIKE 'DEBUG_%' ORDER BY report_date DESC, report_time DESC LIMIT 5")
        od_results = cursor.fetchall()
        print(f"📊 OD table - found {len(od_results)} debug records")
        for row in od_results:
            print(f"   {row}")
        
        cursor.close()
        
        return len(bf_results) > 0, len(od_results) > 0
        
    except Exception as e:
        print(f"❌ Error checking database: {e}")
        return False, False

def cleanup_debug_data():
    """Clean up debug data"""
    print_header("CLEANING UP DEBUG DATA")
    
    try:
        from database import db_manager
        cursor = db_manager.connection.cursor()
        
        # Clean up test data from database
        cursor.execute("DELETE FROM bf_roller_tracking WHERE roller_id LIKE 'DEBUG_%'")
        bf_deleted = cursor.rowcount
        
        cursor.execute("DELETE FROM od_roller_tracking WHERE roller_id LIKE 'DEBUG_%'")
        od_deleted = cursor.rowcount
        
        db_manager.connection.commit()
        cursor.close()
        
        print(f"🗑️ Cleaned up {bf_deleted} BF records and {od_deleted} OD records from database")
        
        # Clean up CSV files
        test_files = [
            "session_tracking\\bigface\\bf_roller_tracking.csv",
            "session_tracking\\od\\od_roller_tracking.csv"
        ]
        
        for file_path in test_files:
            if os.path.exists(file_path):
                os.remove(file_path)
                print(f"🗑️ Removed test file: {file_path}")
        
    except Exception as e:
        print(f"❌ Error cleaning up: {e}")

def main():
    """Main debug function"""
    print_header("RESET BUTTON MIGRATION DEBUG")
    
    print("🎯 Goal: Diagnose why BF and OD data are not migrating to database")
    print("📋 This script will run comprehensive diagnostics")
    
    try:
        # Step 1: Check current CSV files
        existing_files = check_csv_files_exist()
        
        # Step 2: Test folder structure manager
        folder_manager_ok, bf_path, od_path = test_folder_structure_manager()
        
        # Step 3: Test database connection
        db_ok = test_database_connection()
        
        if not db_ok:
            print("❌ Cannot proceed - database connection failed")
            return
        
        # Step 4: Create test data if no existing data
        if not existing_files:
            print("📝 No existing CSV data found, creating test data...")
            bf_test_path, od_test_path = create_test_csv_data()
        
        # Step 5: Test migration function
        migration_success = test_migration_function_directly()
        
        # Step 6: Check database results
        bf_migrated, od_migrated = check_database_after_migration()
        
        # Step 7: Results analysis
        print_header("DIAGNOSTIC RESULTS")
        
        print(f"📊 Folder Structure Manager: {'✅ Working' if folder_manager_ok else '❌ Failed'}")
        print(f"📊 Database Connection: {'✅ Working' if db_ok else '❌ Failed'}")
        print(f"📊 Migration Function: {'✅ Success' if migration_success else '❌ Failed'}")
        print(f"📊 BF Data Migrated: {'✅ Yes' if bf_migrated else '❌ No'}")
        print(f"📊 OD Data Migrated: {'✅ Yes' if od_migrated else '❌ No'}")
        
        if migration_success and bf_migrated and od_migrated:
            print("\n🎉 SUCCESS: Migration function is working correctly!")
            print("🔍 If reset button still doesn't work, the issue may be:")
            print("   1. Reset button not calling the migration function")
            print("   2. Reset button using different shared_data")
            print("   3. Reset button encountering an exception")
            print("   4. CSV files not being created during inspection")
        else:
            print("\n❌ ISSUE FOUND: Migration is not working properly")
            print("🔧 Areas to investigate:")
            if not folder_manager_ok:
                print("   - Folder structure manager has issues")
            if not migration_success:
                print("   - Migration function has errors")
            if not bf_migrated:
                print("   - BF data not reaching database")
            if not od_migrated:
                print("   - OD data not reaching database")
        
        # Step 8: Clean up
        cleanup_debug_data()
        
    except Exception as e:
        print(f"❌ Debug script failed: {e}")
        cleanup_debug_data()

if __name__ == "__main__":
    main()
