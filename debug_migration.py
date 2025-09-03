#!/usr/bin/env python3
"""
Simple Test Script for Roller Tracking Migration
=================================================

This script creates test CSV files and tests the migration function
to identify why data is not migrating to the database.
"""

import os
import csv
import json
from datetime import datetime

def create_test_data():
    """Create test CSV files with sample data"""
    print("🔄 Creating test CSV files...")
    
    # Ensure directories exist
    os.makedirs("session_tracking/bigface", exist_ok=True)
    os.makedirs("session_tracking/od", exist_ok=True)
    
    # BF test data
    bf_data = [
        {
            'timestamp': '2025-07-23 14:00:00',
            'roller_id': 1001,
            'roller_type': 'TestRoller',
            'defect_status': 'DEFECTIVE',
            'defects_detected': '["rust", "dent"]',
            'employee_id': 'TEST123'
        },
        {
            'timestamp': '2025-07-23 14:01:00',
            'roller_id': 1002,
            'roller_type': 'TestRoller',
            'defect_status': 'GOOD',
            'defects_detected': '[]',
            'employee_id': 'TEST123'
        }
    ]
    
    # OD test data
    od_data = [
        {
            'timestamp': '2025-07-23 14:00:30',
            'roller_id': 2001,
            'roller_type': 'TestRoller',
            'defect_status': 'DEFECTIVE',
            'defects_detected': '["spherical", "damage_on_end"]',
            'employee_id': 'TEST123'
        },
        {
            'timestamp': '2025-07-23 14:01:30',
            'roller_id': 2002,
            'roller_type': 'TestRoller',
            'defect_status': 'GOOD',
            'defects_detected': '[]',
            'employee_id': 'TEST123'
        }
    ]
    
    # Write BF CSV
    bf_csv_path = "session_tracking/bigface/bf_roller_tracking.csv"
    with open(bf_csv_path, 'w', newline='', encoding='utf-8') as csvfile:
        fieldnames = ['employee_id', 'date', 'start_time', 'roller_id', 'roller_type', 'defect_status', 'defects_detected']
        writer = csv.DictWriter(csvfile, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(bf_data)
    
    print(f"✅ Created BF CSV: {bf_csv_path} with {len(bf_data)} records")
    
    # Write OD CSV
    od_csv_path = "session_tracking/od/od_roller_tracking.csv"
    with open(od_csv_path, 'w', newline='', encoding='utf-8') as csvfile:
        fieldnames = ['employee_id', 'date', 'start_time', 'roller_id', 'roller_type', 'defect_status', 'defects_detected']
        writer = csv.DictWriter(csvfile, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(od_data)
    
    print(f"✅ Created OD CSV: {od_csv_path} with {len(od_data)} records")
    
    return bf_csv_path, od_csv_path

def test_csv_reading():
    """Test if CSV files can be read properly"""
    print("\n📖 Testing CSV file reading...")
    
    bf_csv_path = "session_tracking/bigface/bf_roller_tracking.csv"
    od_csv_path = "session_tracking/od/od_roller_tracking.csv"
    
    # Test BF CSV reading
    if os.path.exists(bf_csv_path):
        try:
            with open(bf_csv_path, 'r', newline='', encoding='utf-8') as csvfile:
                reader = csv.DictReader(csvfile)
                bf_data = list(reader)
                print(f"✅ BF CSV read successfully: {len(bf_data)} records")
                for i, row in enumerate(bf_data):
                    print(f"   Row {i+1}: ID={row.get('roller_id', 'N/A')}, Status={row.get('defect_status', 'N/A')}")
        except Exception as e:
            print(f"❌ Error reading BF CSV: {e}")
    else:
        print(f"❌ BF CSV file not found: {bf_csv_path}")
    
    # Test OD CSV reading
    if os.path.exists(od_csv_path):
        try:
            with open(od_csv_path, 'r', newline='', encoding='utf-8') as csvfile:
                reader = csv.DictReader(csvfile)
                od_data = list(reader)
                print(f"✅ OD CSV read successfully: {len(od_data)} records")
                for i, row in enumerate(od_data):
                    print(f"   Row {i+1}: ID={row.get('roller_id', 'N/A')}, Status={row.get('defect_status', 'N/A')}")
        except Exception as e:
            print(f"❌ Error reading OD CSV: {e}")
    else:
        print(f"❌ OD CSV file not found: {od_csv_path}")

def test_migration_function():
    """Test the migration function"""
    print("\n🔄 Testing migration function...")
    
    try:
        # Import the function (this might be where the hang occurs)
        print("   Importing update_roller_tracking_to_database...")
        
        # Create a minimal test to check what's happening
        import sys
        import importlib.util
        
        # Load backend module in a safe way
        spec = importlib.util.spec_from_file_location("backend_module", "backend.py")
        backend_module = importlib.util.module_from_spec(spec)
        
        print("   Backend module loaded, executing...")
        spec.loader.exec_module(backend_module)
        
        print("   Getting function...")
        update_function = backend_module.update_roller_tracking_to_database
        
        print("   Function imported successfully!")
        
        # Test the function
        shared_data = {'employee_id': 'TEST123'}
        
        print("   Calling migration function...")
        result = update_function(shared_data)
        
        if result:
            print("✅ Migration function completed successfully")
        else:
            print("❌ Migration function returned False")
            
    except Exception as e:
        print(f"❌ Error testing migration function: {e}")
        import traceback
        traceback.print_exc()

def check_database_connection():
    """Test database connection"""
    print("\n🔌 Testing database connection...")
    
    try:
        # Try to import database module
        from database import db_manager
        
        if not db_manager.connection or not db_manager.connection.is_connected():
            print("   Database not connected, attempting to connect...")
            if db_manager.connect():
                print("✅ Database connection successful")
            else:
                print("❌ Database connection failed")
                return False
        else:
            print("✅ Database already connected")
        
        # Test a simple query
        cursor = db_manager.connection.cursor()
        cursor.execute("SELECT 1")
        result = cursor.fetchone()
        cursor.close()
        
        if result:
            print("✅ Database query test successful")
            return True
        else:
            print("❌ Database query test failed")
            return False
            
    except Exception as e:
        print(f"❌ Database connection error: {e}")
        return False

def cleanup_test_data():
    """Clean up test data"""
    print("\n🧹 Cleaning up test data...")
    
    try:
        # Remove CSV files
        csv_files = [
            "session_tracking/bigface/bf_roller_tracking.csv",
            "session_tracking/od/od_roller_tracking.csv"
        ]
        
        for csv_file in csv_files:
            if os.path.exists(csv_file):
                os.remove(csv_file)
                print(f"✅ Removed: {csv_file}")
        
        # Clean database test data
        try:
            from database import db_manager
            if db_manager.connection and db_manager.connection.is_connected():
                cursor = db_manager.connection.cursor()
                cursor.execute("DELETE FROM bf_roller_tracking WHERE employee_id = 'TEST123'")
                cursor.execute("DELETE FROM od_roller_tracking WHERE employee_id = 'TEST123'")
                db_manager.connection.commit()
                cursor.close()
                print("✅ Cleaned test data from database")
        except Exception as e:
            print(f"⚠️ Could not clean database test data: {e}")
            
    except Exception as e:
        print(f"❌ Error during cleanup: {e}")

def main():
    """Main test function"""
    print("🧪 ROLLER TRACKING MIGRATION DEBUG TEST")
    print("=" * 50)
    
    try:
        # Step 1: Check database connection first
        db_ok = check_database_connection()
        
        # Step 2: Create test CSV files
        bf_csv, od_csv = create_test_data()
        
        # Step 3: Test CSV reading
        test_csv_reading()
        
        # Step 4: Test migration function (if database is OK)
        if db_ok:
            test_migration_function()
        else:
            print("⚠️ Skipping migration test due to database connection issues")
        
        print("\n📋 Test Summary:")
        print("   - CSV files created and readable")
        print("   - Check console output above for specific issues")
        
    except Exception as e:
        print(f"\n❌ Test failed: {e}")
        import traceback
        traceback.print_exc()
    
    finally:
        # Always cleanup
        cleanup_test_data()

if __name__ == "__main__":
    main()
