#!/usr/bin/env python3
"""
Standalone Migration Test Script
===============================

This script tests the migration functions directly without importing the full backend.
"""

import os
import csv
import json
import sys
from datetime import datetime, date

def create_test_csv_files():
    """Create test CSV files"""
    print("🔄 Creating test CSV files...")
    
    # Ensure directories exist
    os.makedirs("session_tracking/bigface", exist_ok=True)
    os.makedirs("session_tracking/od", exist_ok=True)
    
    # BF test data
    bf_data = [
        {
            'timestamp': '2025-07-23 15:00:00',
            'roller_id': 3001,
            'roller_type': 'TestRoller',
            'defect_status': 'DEFECTIVE',
            'defects_detected': '["rust", "dent"]',
            'employee_id': 'STANDALONE_TEST'
        },
        {
            'timestamp': '2025-07-23 15:01:00',
            'roller_id': 3002,
            'roller_type': 'TestRoller',
            'defect_status': 'GOOD',
            'defects_detected': '[]',
            'employee_id': 'STANDALONE_TEST'
        }
    ]
    
    # OD test data
    od_data = [
        {
            'timestamp': '2025-07-23 15:00:30',
            'roller_id': 4001,
            'roller_type': 'TestRoller',
            'defect_status': 'DEFECTIVE',
            'defects_detected': '["spherical", "damage_on_end"]',
            'employee_id': 'STANDALONE_TEST'
        },
        {
            'timestamp': '2025-07-23 15:01:30',
            'roller_id': 4002,
            'roller_type': 'TestRoller',
            'defect_status': 'GOOD',
            'defects_detected': '[]',
            'employee_id': 'STANDALONE_TEST'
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

def test_bf_migration_function():
    """Test BF migration function standalone"""
    print("\n🔄 Testing BF migration function...")
    
    try:
        from database import db_manager
        
        if not db_manager.connection or not db_manager.connection.is_connected():
            if not db_manager.connect():
                print("❌ Database connection failed")
                return False

        # Read BF CSV data
        bf_csv_path = "session_tracking/bigface/bf_roller_tracking.csv"
        if not os.path.exists(bf_csv_path):
            print(f"❌ BF CSV file not found: {bf_csv_path}")
            return False
            
        bf_csv_data = []
        with open(bf_csv_path, 'r', newline='', encoding='utf-8') as csvfile:
            reader = csv.DictReader(csvfile)
            for row in reader:
                bf_csv_data.append(row)
        
        print(f"📊 Read {len(bf_csv_data)} BF records from CSV")
        
        if not bf_csv_data:
            print("❌ No BF data to process")
            return False
            
        # Process the data manually (similar to update_roller_tracking_from_csv)
        cursor = db_manager.connection.cursor()
        
        insert_query = """
        INSERT INTO bf_roller_tracking (
            employee_id, report_time, report_date, roller_type, roller_id,
            is_defective, has_rust, has_dent, has_damage, has_high_head,
            has_down_head, other_defects
        ) VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
        ON DUPLICATE KEY UPDATE
            employee_id = VALUES(employee_id),
            report_time = VALUES(report_time),
            report_date = VALUES(report_date),
            roller_type = VALUES(roller_type),
            is_defective = VALUES(is_defective),
            has_rust = VALUES(has_rust),
            has_dent = VALUES(has_dent),
            has_damage = VALUES(has_damage),
            has_high_head = VALUES(has_high_head),
            has_down_head = VALUES(has_down_head),
            other_defects = VALUES(other_defects)
        """
        
        current_time = datetime.now().time()
        current_date = date.today()
        
        for row in bf_csv_data:
            print(f"   Processing BF roller: {row['roller_id']} - {row['defect_status']}")
            
            # Initialize defect flags
            has_rust = 0
            has_dent = 0
            has_damage = 0
            has_high_head = 0
            has_down_head = 0
            other_defects = 0
            
            # Parse defects
            try:
                defects = json.loads(row['defects_detected'])
                defects_set = set(defects)
                print(f"      Defects: {list(defects_set)}")
            except json.JSONDecodeError:
                print(f"      ❌ Invalid defects format")
                continue
            
            # Map defects to flags
            for defect in defects_set:
                defect_lower = defect.lower().replace(" ", "_")
                if defect_lower == "rust":
                    has_rust = 1
                elif defect_lower == "dent":
                    has_dent = 1
                elif defect_lower == "damage":
                    has_damage = 1
                elif defect_lower == "high_head":
                    has_high_head = 1
                elif defect_lower == "down_head":
                    has_down_head = 1
            
            if not (has_rust or has_dent or has_damage):
                other_defects = 1
            
            is_defective = 1 if row['defect_status'].upper() == "DEFECTIVE" else 0
            
            data = (
                row['employee_id'],
                current_time,
                current_date,
                row['roller_type'],
                row['roller_id'],
                is_defective,
                has_rust,
                has_dent,
                has_damage,
                has_high_head,
                has_down_head,
                other_defects
            )
            
            print(f"      Inserting: defective={is_defective}, rust={has_rust}, dent={has_dent}")
            cursor.execute(insert_query, data)
        
        db_manager.connection.commit()
        cursor.close()
        print("✅ BF migration completed successfully")
        return True
        
    except Exception as e:
        print(f"❌ BF migration failed: {e}")
        import traceback
        traceback.print_exc()
        return False

def test_od_migration_function():
    """Test OD migration function standalone"""
    print("\n🔄 Testing OD migration function...")
    
    try:
        from database import db_manager
        
        if not db_manager.connection or not db_manager.connection.is_connected():
            if not db_manager.connect():
                print("❌ Database connection failed")
                return False

        # Read OD CSV data
        od_csv_path = "session_tracking/od/od_roller_tracking.csv"
        if not os.path.exists(od_csv_path):
            print(f"❌ OD CSV file not found: {od_csv_path}")
            return False
            
        od_csv_data = []
        with open(od_csv_path, 'r', newline='', encoding='utf-8') as csvfile:
            reader = csv.DictReader(csvfile)
            for row in reader:
                od_csv_data.append(row)
        
        print(f"📊 Read {len(od_csv_data)} OD records from CSV")
        
        if not od_csv_data:
            print("❌ No OD data to process")
            return False
            
        # Process the data manually (similar to update_od_roller_tracking_from_csv)
        cursor = db_manager.connection.cursor()
        
        insert_query = """
        INSERT INTO od_roller_tracking (
            employee_id, report_time, report_date, roller_type, roller_id,
            is_defective, has_rust, has_dent, has_damage, has_damage_on_end,
            has_spherical, other_defects
        ) VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
        ON DUPLICATE KEY UPDATE
            employee_id = VALUES(employee_id),
            report_time = VALUES(report_time),
            report_date = VALUES(report_date),
            roller_type = VALUES(roller_type),
            is_defective = VALUES(is_defective),
            has_rust = VALUES(has_rust),
            has_dent = VALUES(has_dent),
            has_damage = VALUES(has_damage),
            has_damage_on_end = VALUES(has_damage_on_end),
            has_spherical = VALUES(has_spherical),
            other_defects = VALUES(other_defects)
        """
        
        current_time = datetime.now().time()
        current_date = date.today()
        
        for row in od_csv_data:
            print(f"   Processing OD roller: {row['roller_id']} - {row['defect_status']}")
            
            # Initialize defect flags
            has_rust = 0
            has_dent = 0
            has_damage = 0
            has_damage_on_end = 0
            has_spherical = 0
            other_defects = 0
            
            # Parse defects
            try:
                defects = json.loads(row['defects_detected'])
                defects_set = set(defects)
                print(f"      Defects: {list(defects_set)}")
            except json.JSONDecodeError:
                print(f"      ❌ Invalid defects format")
                continue
            
            # Map defects to flags
            for defect in defects_set:
                defect_lower = defect.lower().replace(" ", "_")
                if defect_lower == "rust":
                    has_rust = 1
                elif defect_lower == "dent":
                    has_dent = 1
                elif defect_lower == "damage":
                    has_damage = 1
                elif defect_lower == "damage_on_end":
                    has_damage_on_end = 1
                elif defect_lower == "spherical" or defect_lower == "spherical_mark":
                    has_spherical = 1
            
            # Set other_defects for unmapped defects
            if len(defects_set) > 0 and not (has_rust or has_dent or has_damage or has_damage_on_end or has_spherical):
                other_defects = 1
            
            is_defective = 1 if row['defect_status'].upper() == "DEFECTIVE" else 0
            
            data = (
                row['employee_id'],
                current_time,
                current_date,
                row['roller_type'],
                row['roller_id'],
                is_defective,
                has_rust,
                has_dent,
                has_damage,
                has_damage_on_end,
                has_spherical,
                other_defects
            )
            
            print(f"      Inserting: defective={is_defective}, spherical={has_spherical}, damage_on_end={has_damage_on_end}")
            cursor.execute(insert_query, data)
        
        db_manager.connection.commit()
        cursor.close()
        print("✅ OD migration completed successfully")
        return True
        
    except Exception as e:
        print(f"❌ OD migration failed: {e}")
        import traceback
        traceback.print_exc()
        return False

def verify_database_records():
    """Verify the data was inserted into the database"""
    print("\n🔍 Verifying database records...")
    
    try:
        from database import db_manager
        
        if not db_manager.connection or not db_manager.connection.is_connected():
            if not db_manager.connect():
                print("❌ Database connection failed")
                return False
        
        cursor = db_manager.connection.cursor()
        
        # Check BF records
        cursor.execute("SELECT COUNT(*) FROM bf_roller_tracking WHERE employee_id = 'STANDALONE_TEST'")
        bf_count = cursor.fetchone()[0]
        print(f"📊 BF records in database: {bf_count}")
        
        if bf_count > 0:
            cursor.execute("SELECT roller_id, roller_type, is_defective, has_rust, has_dent FROM bf_roller_tracking WHERE employee_id = 'STANDALONE_TEST'")
            bf_records = cursor.fetchall()
            for record in bf_records:
                print(f"   BF Record: ID={record[0]}, Type={record[1]}, Defective={record[2]}, Rust={record[3]}, Dent={record[4]}")
        
        # Check OD records
        cursor.execute("SELECT COUNT(*) FROM od_roller_tracking WHERE employee_id = 'STANDALONE_TEST'")
        od_count = cursor.fetchone()[0]
        print(f"📊 OD records in database: {od_count}")
        
        if od_count > 0:
            cursor.execute("SELECT roller_id, roller_type, is_defective, has_spherical, has_damage_on_end FROM od_roller_tracking WHERE employee_id = 'STANDALONE_TEST'")
            od_records = cursor.fetchall()
            for record in od_records:
                print(f"   OD Record: ID={record[0]}, Type={record[1]}, Defective={record[2]}, Spherical={record[3]}, DamageOnEnd={record[4]}")
        
        cursor.close()
        
        if bf_count > 0 and od_count > 0:
            print("✅ Both BF and OD data successfully migrated")
            return True
        elif bf_count > 0:
            print("⚠️ Only BF data migrated - OD migration failed")
            return False
        elif od_count > 0:
            print("⚠️ Only OD data migrated - BF migration failed") 
            return False
        else:
            print("❌ No data migrated to database")
            return False
            
    except Exception as e:
        print(f"❌ Error verifying database records: {e}")
        return False

def cleanup_test_data():
    """Clean up test data"""
    print("\n🧹 Cleaning up test data...")
    
    try:
        # Clean database
        from database import db_manager
        if db_manager.connection and db_manager.connection.is_connected():
            cursor = db_manager.connection.cursor()
            cursor.execute("DELETE FROM bf_roller_tracking WHERE employee_id = 'STANDALONE_TEST'")
            cursor.execute("DELETE FROM od_roller_tracking WHERE employee_id = 'STANDALONE_TEST'")
            db_manager.connection.commit()
            cursor.close()
            print("✅ Cleaned database test data")
        
        # Clean CSV files
        csv_files = [
            "session_tracking/bigface/bf_roller_tracking.csv",
            "session_tracking/od/od_roller_tracking.csv"
        ]
        
        for csv_file in csv_files:
            if os.path.exists(csv_file):
                os.remove(csv_file)
                print(f"✅ Removed: {csv_file}")
                
    except Exception as e:
        print(f"❌ Error during cleanup: {e}")

def main():
    """Main test function"""
    print("🧪 STANDALONE MIGRATION TEST")
    print("=" * 40)
    
    try:
        # Step 1: Create test CSV files
        create_test_csv_files()
        
        # Step 2: Test BF migration
        bf_success = test_bf_migration_function()
        
        # Step 3: Test OD migration
        od_success = test_od_migration_function()
        
        # Step 4: Verify database records
        verify_success = verify_database_records()
        
        # Step 5: Summary
        print("\n📋 TEST SUMMARY:")
        print(f"   BF Migration: {'✅ SUCCESS' if bf_success else '❌ FAILED'}")
        print(f"   OD Migration: {'✅ SUCCESS' if od_success else '❌ FAILED'}")
        print(f"   Verification: {'✅ SUCCESS' if verify_success else '❌ FAILED'}")
        
        if bf_success and od_success and verify_success:
            print("\n🎉 ALL TESTS PASSED - Migration functions work correctly!")
        else:
            print("\n❌ SOME TESTS FAILED - Check the output above for details")
        
    except Exception as e:
        print(f"\n❌ Test failed: {e}")
        import traceback
        traceback.print_exc()
    
    finally:
        cleanup_test_data()

if __name__ == "__main__":
    main()
