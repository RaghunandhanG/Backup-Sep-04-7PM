#!/usr/bin/env python3
"""
Test Script for Roller Tracking CSV to Database Migration Fix
============================================================

This script tests the fix for the issue where OD roller tracking data
was not being migrated from CSV to database during reset.

Tests:
1. Creates test CSV files in the correct structured paths
2. Tests the update_roller_tracking_to_database function
3. Verifies both BF and OD data is migrated correctly
"""

import os
import csv
import json
import sys
from datetime import datetime

# Add current directory to path for imports
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

def create_test_csv_files():
    """Create test CSV files in the correct structured paths"""
    print("🔄 Creating test CSV files...")
    
    # Create directories if they don't exist
    os.makedirs("session_tracking/bigface", exist_ok=True)
    os.makedirs("session_tracking/od", exist_ok=True)
    
    # Test data for BF roller tracking
    bf_data = [
        {
            'timestamp': '2025-07-23 10:00:00',
            'roller_id': 1,
            'roller_type': 'TestRoller',
            'defect_status': 'DEFECTIVE',
            'defects_detected': '["rust", "dent"]',
            'employee_id': 'TEST001'
        },
        {
            'timestamp': '2025-07-23 10:01:00',
            'roller_id': 2,
            'roller_type': 'TestRoller',
            'defect_status': 'GOOD',
            'defects_detected': '[]',
            'employee_id': 'TEST001'
        },
        {
            'timestamp': '2025-07-23 10:02:00',
            'roller_id': 3,
            'roller_type': 'TestRoller',
            'defect_status': 'DEFECTIVE',
            'defects_detected': '["damage", "high head"]',
            'employee_id': 'TEST001'
        }
    ]
    
    # Test data for OD roller tracking
    od_data = [
        {
            'timestamp': '2025-07-23 10:00:30',
            'roller_id': 1,
            'roller_type': 'TestRoller',
            'defect_status': 'DEFECTIVE',
            'defects_detected': '["spherical", "damage on end"]',
            'employee_id': 'TEST001'
        },
        {
            'timestamp': '2025-07-23 10:01:30',
            'roller_id': 2,
            'roller_type': 'TestRoller',
            'defect_status': 'GOOD',
            'defects_detected': '[]',
            'employee_id': 'TEST001'
        },
        {
            'timestamp': '2025-07-23 10:02:30',
            'roller_id': 3,
            'roller_type': 'TestRoller',
            'defect_status': 'DEFECTIVE',
            'defects_detected': '["rust", "flat line"]',
            'employee_id': 'TEST001'
        }
    ]
    
    # Write BF CSV file
    bf_csv_path = "session_tracking/bigface/bf_roller_tracking.csv"
    with open(bf_csv_path, 'w', newline='', encoding='utf-8') as csvfile:
        fieldnames = ['employee_id', 'date', 'start_time', 'roller_id', 'roller_type', 'defect_status', 'defects_detected']
        writer = csv.DictWriter(csvfile, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(bf_data)
    
    print(f"✅ Created BF CSV: {bf_csv_path} with {len(bf_data)} records")
    
    # Write OD CSV file
    od_csv_path = "session_tracking/od/od_roller_tracking.csv"
    with open(od_csv_path, 'w', newline='', encoding='utf-8') as csvfile:
        fieldnames = ['employee_id', 'date', 'start_time', 'roller_id', 'roller_type', 'defect_status', 'defects_detected']
        writer = csv.DictWriter(csvfile, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(od_data)
    
    print(f"✅ Created OD CSV: {od_csv_path} with {len(od_data)} records")
    
    return bf_csv_path, od_csv_path

def test_folder_structure_manager():
    """Test the folder structure manager paths"""
    print("\n🔍 Testing Folder Structure Manager...")
    
    try:
        from folder_structure_manager import FolderStructureManager
        fm = FolderStructureManager()
        
        bf_path = fm.get_session_tracking_path('bigface')
        od_path = fm.get_session_tracking_path('od')
        
        print(f"✅ BF path: {bf_path}")
        print(f"✅ OD path: {od_path}")
        
        # Verify the paths are correct
        expected_bf = "session_tracking\\bigface\\bf_roller_tracking.csv"
        expected_od = "session_tracking\\od\\od_roller_tracking.csv"
        
        if expected_bf in bf_path:
            print("✅ BF path is correct")
        else:
            print(f"❌ BF path mismatch. Expected: {expected_bf}, Got: {bf_path}")
            
        if expected_od in od_path:
            print("✅ OD path is correct")
        else:
            print(f"❌ OD path mismatch. Expected: {expected_od}, Got: {od_path}")
            
    except Exception as e:
        print(f"❌ Error testing folder structure manager: {e}")

def test_database_migration():
    """Test the database migration function"""
    print("\n🔄 Testing Database Migration...")
    
    try:
        from backend import update_roller_tracking_to_database
        
        # Create test shared_data
        shared_data = {
            'employee_id': 'TEST001'
        }
        
        # Call the migration function
        success = update_roller_tracking_to_database(shared_data)
        
        if success:
            print("✅ Database migration completed successfully")
            
            # Check if CSV files were cleared (should only have headers)
            bf_csv_path = "session_tracking/bigface/bf_roller_tracking.csv"
            od_csv_path = "session_tracking/od/od_roller_tracking.csv"
            
            if os.path.exists(bf_csv_path):
                with open(bf_csv_path, 'r', encoding='utf-8') as f:
                    lines = f.readlines()
                    if len(lines) == 1:  # Only header line
                        print("✅ BF CSV file properly cleared after migration")
                    else:
                        print(f"⚠️ BF CSV file still has {len(lines)-1} data rows")
            
            if os.path.exists(od_csv_path):
                with open(od_csv_path, 'r', encoding='utf-8') as f:
                    lines = f.readlines()
                    if len(lines) == 1:  # Only header line
                        print("✅ OD CSV file properly cleared after migration")
                    else:
                        print(f"⚠️ OD CSV file still has {len(lines)-1} data rows")
        else:
            print("❌ Database migration failed")
            
    except Exception as e:
        print(f"❌ Error testing database migration: {e}")

def test_csv_logging():
    """Test CSV logging functions"""
    print("\n📝 Testing CSV Logging Functions...")
    
    try:
        from backend import log_bf_roller_to_csv, log_od_roller_to_csv
        
        # Test BF logging
        print("Testing BF roller logging...")
        result = log_bf_roller_to_csv(
            roller_id=99,
            roller_type="TestRoller",
            defect_status="DEFECTIVE",
            defects_detected=["test_defect"],
            employee_id="TEST001"
        )
        
        if result:
            print("✅ BF roller logging test passed")
        else:
            print("❌ BF roller logging test failed")
        
        # Test OD logging
        print("Testing OD roller logging...")
        result = log_od_roller_to_csv(
            roller_id=99,
            roller_type="TestRoller",
            defect_status="DEFECTIVE",
            defects_detected=["test_defect"],
            employee_id="TEST001"
        )
        
        if result:
            print("✅ OD roller logging test passed")
        else:
            print("❌ OD roller logging test failed")
            
    except Exception as e:
        print(f"❌ Error testing CSV logging: {e}")

def verify_database_data():
    """Verify data was inserted into database tables"""
    print("\n🔍 Verifying Database Data...")
    
    try:
        from database import db_manager
        
        if not db_manager.connection or not db_manager.connection.is_connected():
            if not db_manager.connect():
                print("❌ Database connection failed")
                return
        
        cursor = db_manager.connection.cursor()
        
        # Check BF table
        cursor.execute("SELECT COUNT(*) FROM bf_roller_tracking WHERE employee_id = 'TEST001'")
        bf_count = cursor.fetchone()[0]
        print(f"📊 BF roller tracking records in database: {bf_count}")
        
        # Check OD table
        cursor.execute("SELECT COUNT(*) FROM od_roller_tracking WHERE employee_id = 'TEST001'")
        od_count = cursor.fetchone()[0]
        print(f"📊 OD roller tracking records in database: {od_count}")
        
        if bf_count > 0 and od_count > 0:
            print("✅ Both BF and OD data successfully migrated to database")
        elif bf_count > 0:
            print("⚠️ Only BF data found in database - OD migration may have failed")
        elif od_count > 0:
            print("⚠️ Only OD data found in database - BF migration may have failed")
        else:
            print("❌ No test data found in database tables")
        
        cursor.close()
        
    except Exception as e:
        print(f"❌ Error verifying database data: {e}")

def cleanup_test_data():
    """Clean up test data"""
    print("\n🧹 Cleaning up test data...")
    
    try:
        from database import db_manager
        
        if not db_manager.connection or not db_manager.connection.is_connected():
            if not db_manager.connect():
                print("❌ Database connection failed")
                return
        
        cursor = db_manager.connection.cursor()
        
        # Delete test data from database
        cursor.execute("DELETE FROM bf_roller_tracking WHERE employee_id = 'TEST001'")
        cursor.execute("DELETE FROM od_roller_tracking WHERE employee_id = 'TEST001'")
        db_manager.connection.commit()
        
        print("✅ Test data cleaned from database")
        
        cursor.close()
        
        # Remove test CSV files if they exist
        test_files = [
            "session_tracking/bigface/bf_roller_tracking.csv",
            "session_tracking/od/od_roller_tracking.csv"
        ]
        
        for file_path in test_files:
            if os.path.exists(file_path):
                os.remove(file_path)
                print(f"✅ Removed test file: {file_path}")
        
    except Exception as e:
        print(f"❌ Error during cleanup: {e}")

def main():
    """Main test function"""
    print("🧪 ROLLER TRACKING CSV TO DATABASE MIGRATION FIX TEST")
    print("=" * 60)
    
    try:
        # Step 1: Test folder structure manager
        test_folder_structure_manager()
        
        # Step 2: Create test CSV files
        bf_csv, od_csv = create_test_csv_files()
        
        # Step 3: Test CSV logging functions
        test_csv_logging()
        
        # Step 4: Test database migration
        test_database_migration()
        
        # Step 5: Verify database data
        verify_database_data()
        
        print("\n✅ All tests completed!")
        
    except Exception as e:
        print(f"\n❌ Test failed with error: {e}")
    
    finally:
        # Step 6: Cleanup
        cleanup_test_data()

if __name__ == "__main__":
    main()
