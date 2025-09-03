#!/usr/bin/env python3
"""
Simple test to create CSV data and test migration
"""

import os
import csv
from datetime import datetime

def main():
    print("Creating test CSV files...")
    
    # Create directories
    os.makedirs('session_tracking\\bigface', exist_ok=True)
    os.makedirs('session_tracking\\od', exist_ok=True)
    
    # Create BF test data
    bf_path = 'session_tracking\\bigface\\bf_roller_tracking.csv'
    with open(bf_path, 'w', newline='', encoding='utf-8') as f:
        writer = csv.DictWriter(f, fieldnames=['employee_id', 'date', 'start_time', 'roller_id', 'roller_type', 'defect_status', 'defects_detected'])
        writer.writeheader()
        writer.writerow({
            'timestamp': datetime.now().strftime('%Y-%m-%d %H:%M:%S'),
            'roller_id': 'TEST_BF_001',
            'roller_type': 'TestBFType',
            'defect_status': 'DEFECTIVE',
            'defects_detected': '["rust", "dent"]',
            'employee_id': 'TEST_USER'
        })
    
    print(f"✅ Created BF test file: {bf_path}")
    
    # Create OD test data
    od_path = 'session_tracking\\od\\od_roller_tracking.csv'
    with open(od_path, 'w', newline='', encoding='utf-8') as f:
        writer = csv.DictWriter(f, fieldnames=['employee_id', 'date', 'start_time', 'roller_id', 'roller_type', 'defect_status', 'defects_detected'])
        writer.writeheader()
        writer.writerow({
            'timestamp': datetime.now().strftime('%Y-%m-%d %H:%M:%S'),
            'roller_id': 'TEST_OD_001',
            'roller_type': 'TestODType',
            'defect_status': 'DEFECTIVE',
            'defects_detected': '["spherical", "damage_on_end"]',
            'employee_id': 'TEST_USER'
        })
    
    print(f"✅ Created OD test file: {od_path}")
    
    # Test migration
    print("🔄 Testing migration function...")
    try:
        from backend import update_roller_tracking_to_database
        
        shared_data = {
            'employee_id': 'TEST_USER',
            'total_inspected': 0,
            'bf_accepted': 0,
            'bf_rejected': 0,
            'od_accepted': 0,
            'od_rejected': 0
        }
        
        success = update_roller_tracking_to_database(shared_data)
        print(f"📊 Migration result: {success}")
        
        if success:
            print("✅ Migration completed successfully")
            
            # Check database
            from database import db_manager
            cursor = db_manager.connection.cursor()
            
            cursor.execute("SELECT COUNT(*) FROM bf_roller_tracking WHERE roller_id LIKE 'TEST_%'")
            bf_count = cursor.fetchone()[0]
            print(f"📊 BF records in database: {bf_count}")
            
            cursor.execute("SELECT COUNT(*) FROM od_roller_tracking WHERE roller_id LIKE 'TEST_%'")
            od_count = cursor.fetchone()[0]
            print(f"📊 OD records in database: {od_count}")
            
            cursor.close()
            
            if bf_count > 0 and od_count > 0:
                print("🎉 SUCCESS: Both BF and OD data migrated!")
            else:
                print("❌ ISSUE: Data not found in database")
        else:
            print("❌ Migration failed")
            
    except Exception as e:
        print(f"❌ Error during migration test: {e}")

if __name__ == "__main__":
    main()
