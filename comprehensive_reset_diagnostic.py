#!/usr/bin/env python3
"""
🔍 COMPREHENSIVE RESET BUTTON DIAGNOSTIC
========================================

This script will test every component of the Reset button functionality
to identify exactly what's not working.

Tests:
1. CSV file creation and reading
2. Database connection
3. Migration function execution
4. Schema validation
5. Function call sequence
"""

import os
import csv
import sys
import traceback
from datetime import datetime

def test_csv_creation():
    """Test 1: Create and verify CSV test data"""
    print("🧪 TEST 1: CSV FILE CREATION")
    print("=" * 50)
    
    # Ensure directories exist
    bf_dir = "session_tracking/bigface"
    od_dir = "session_tracking/od"
    
    os.makedirs(bf_dir, exist_ok=True)
    os.makedirs(od_dir, exist_ok=True)
    
    bf_csv_file = f"{bf_dir}/bf_roller_tracking.csv"
    od_csv_file = f"{od_dir}/od_roller_tracking.csv"
    
    # Create test data
    bf_data = [{
        'timestamp': '2025-01-24 16:00:00',
        'roller_id': '7001',
        'roller_type': 'BF',
        'defect_status': 'DEFECTIVE',
        'defects_detected': '["rust"]',
        'employee_id': 'DIAGNOSTIC_TEST'
    }]
    
    od_data = [{
        'timestamp': '2025-01-24 16:01:00',
        'roller_id': '8001',
        'roller_type': 'OD',
        'defect_status': 'GOOD',
        'defects_detected': '[]',
        'employee_id': 'DIAGNOSTIC_TEST'
    }]
    
    try:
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
        
        print("✅ CSV files created successfully")
        
        # Verify files exist and have content
        for name, file_path in [("BF", bf_csv_file), ("OD", od_csv_file)]:
            if os.path.exists(file_path):
                with open(file_path, 'r', encoding='utf-8') as f:
                    lines = f.readlines()
                    print(f"   {name} CSV: {len(lines)} lines (1 header + {len(lines)-1} data)")
            else:
                print(f"   ❌ {name} CSV: File not found")
        
        return True, bf_csv_file, od_csv_file
        
    except Exception as e:
        print(f"❌ Error creating CSV files: {e}")
        return False, None, None

def test_database_connection():
    """Test 2: Database connection"""
    print("\n🔗 TEST 2: DATABASE CONNECTION")
    print("=" * 50)
    
    try:
        sys.path.append('.')
        from database import db_manager
        
        if not db_manager.connection or not db_manager.connection.is_connected():
            print("🔄 Attempting to connect to database...")
            if db_manager.connect():
                print("✅ Database connection successful")
                return True
            else:
                print("❌ Database connection failed")
                return False
        else:
            print("✅ Database already connected")
            return True
            
    except ImportError as e:
        print(f"❌ Import error: {e}")
        return False
    except Exception as e:
        print(f"❌ Database connection error: {e}")
        return False

def test_schema_validation():
    """Test 3: Database schema validation"""
    print("\n📋 TEST 3: DATABASE SCHEMA VALIDATION")
    print("=" * 50)
    
    try:
        from database import db_manager
        
        if not db_manager.connection or not db_manager.connection.is_connected():
            print("❌ No database connection")
            return False
        
        cursor = db_manager.connection.cursor()
        
        # Check BF table schema
        cursor.execute("DESCRIBE bf_roller_tracking")
        bf_columns = [row[0] for row in cursor.fetchall()]
        print(f"📊 BF table columns: {bf_columns}")
        
        # Check OD table schema
        cursor.execute("DESCRIBE od_roller_tracking")
        od_columns = [row[0] for row in cursor.fetchall()]
        print(f"📊 OD table columns: {od_columns}")
        
        # Validate required columns exist
        required_columns = ['start_time', 'stop_time', 'date', 'employee_id', 'roller_type', 'roller_id']
        
        bf_valid = all(col in bf_columns for col in required_columns)
        od_valid = all(col in od_columns for col in required_columns)
        
        print(f"✅ BF schema valid: {bf_valid}")
        print(f"✅ OD schema valid: {od_valid}")
        
        cursor.close()
        return bf_valid and od_valid
        
    except Exception as e:
        print(f"❌ Schema validation error: {e}")
        return False

def test_migration_functions():
    """Test 4: Individual migration functions"""
    print("\n🔄 TEST 4: MIGRATION FUNCTIONS")
    print("=" * 50)
    
    try:
        from backend import update_roller_tracking_from_csv, update_od_roller_tracking_from_csv
        
        # Test data
        bf_test_data = [{
            'timestamp': '2025-01-24 16:10:00',
            'roller_id': '9001',
            'roller_type': 'BF',
            'defect_status': 'DEFECTIVE',
            'defects_detected': '["rust"]',
            'employee_id': 'FUNC_TEST'
        }]
        
        od_test_data = [{
            'timestamp': '2025-01-24 16:11:00',
            'roller_id': '9002',
            'roller_type': 'OD',
            'defect_status': 'GOOD',
            'defects_detected': '[]',
            'employee_id': 'FUNC_TEST'
        }]
        
        print("🔄 Testing BF migration function...")
        bf_result = update_roller_tracking_from_csv(bf_test_data, 'FUNC_TEST')
        print(f"   BF function result: {bf_result}")
        
        print("🔄 Testing OD migration function...")
        od_result = update_od_roller_tracking_from_csv(od_test_data, 'FUNC_TEST')
        print(f"   OD function result: {od_result}")
        
        return bf_result and od_result
        
    except Exception as e:
        print(f"❌ Migration function error: {e}")
        print(f"   Traceback: {traceback.format_exc()}")
        return False

def test_main_migration_function():
    """Test 5: Main migration function with CSV files"""
    print("\n📊 TEST 5: MAIN MIGRATION FUNCTION")
    print("=" * 50)
    
    try:
        from backend import update_roller_tracking_to_database
        
        # Mock shared_data
        shared_data = {
            'employee_id': 'MAIN_TEST',
            'total_inspected': 5,
            'bf_accepted': 3,
            'bf_rejected': 1,
            'od_accepted': 1,
            'od_rejected': 0
        }
        
        print("🔄 Testing main migration function...")
        result = update_roller_tracking_to_database(shared_data)
        print(f"   Main function result: {result}")
        
        return result
        
    except Exception as e:
        print(f"❌ Main migration function error: {e}")
        print(f"   Traceback: {traceback.format_exc()}")
        return False

def check_csv_after_test():
    """Check CSV files after migration"""
    print("\n📄 CSV FILES AFTER MIGRATION")
    print("=" * 50)
    
    bf_csv = "session_tracking/bigface/bf_roller_tracking.csv"
    od_csv = "session_tracking/od/od_roller_tracking.csv"
    
    for name, csv_file in [("BF", bf_csv), ("OD", od_csv)]:
        if os.path.exists(csv_file):
            with open(csv_file, 'r', encoding='utf-8') as f:
                content = f.read().strip()
                lines = content.split('\n') if content else []
                if len(lines) <= 1:
                    print(f"✅ {name} CSV: Properly cleared (header only)")
                else:
                    print(f"⚠️ {name} CSV: Still contains {len(lines)-1} data rows")
                    for i, line in enumerate(lines[:3]):
                        print(f"      {i+1}: {line}")
        else:
            print(f"❌ {name} CSV: File not found")

def main():
    """Main diagnostic function"""
    print("🔍 COMPREHENSIVE RESET BUTTON DIAGNOSTIC")
    print("=" * 60)
    print(f"Started at: {datetime.now()}")
    print()
    
    results = []
    
    # Test 1: CSV Creation
    csv_success, bf_file, od_file = test_csv_creation()
    results.append(("CSV Creation", csv_success))
    
    if not csv_success:
        print("\n❌ STOPPING: Cannot proceed without CSV test data")
        return
    
    # Test 2: Database Connection
    db_success = test_database_connection()
    results.append(("Database Connection", db_success))
    
    if not db_success:
        print("\n❌ STOPPING: Cannot proceed without database connection")
        return
    
    # Test 3: Schema Validation
    schema_success = test_schema_validation()
    results.append(("Schema Validation", schema_success))
    
    # Test 4: Migration Functions
    func_success = test_migration_functions()
    results.append(("Migration Functions", func_success))
    
    # Test 5: Main Migration Function
    main_success = test_main_migration_function()
    results.append(("Main Migration", main_success))
    
    # Check CSV after migration
    check_csv_after_test()
    
    # Summary
    print("\n📋 DIAGNOSTIC SUMMARY")
    print("=" * 60)
    for test_name, success in results:
        status = "✅ PASS" if success else "❌ FAIL"
        print(f"   {test_name:<20}: {status}")
    
    overall_success = all(result[1] for result in results)
    print(f"\n🎯 OVERALL RESULT: {'✅ ALL TESTS PASSED' if overall_success else '❌ SOME TESTS FAILED'}")
    
    if not overall_success:
        print("\n💡 NEXT STEPS:")
        print("   1. Fix failed tests above")
        print("   2. Check error messages for specific issues")
        print("   3. Verify database credentials and table structure")
        print("   4. Test Reset button in application")

if __name__ == "__main__":
    main()
