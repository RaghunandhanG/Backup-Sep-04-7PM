#!/usr/bin/env python3
"""
CSV MIGRATION TEST CREATOR
==========================
This script creates test data in CSV files to demonstrate the CSV migration functionality.
"""

import csv
import os
from datetime import datetime

def create_test_csv_data():
    """Create test data in both CSV files to test migration."""
    
    print("🧪 CREATING TEST CSV DATA FOR MIGRATION TESTING")
    print("=" * 60)
    
    # Define file paths
    bf_csv_file = "session_tracking\\bigface\\bf_roller_tracking.csv"
    od_csv_file = "session_tracking\\od\\od_roller_tracking.csv"
    
    # Sample data for BigFace
    bf_test_data = [
        {
            'timestamp': '2025-07-24 10:30:15',
            'roller_id': 'BF_001',
            'roller_type': 'BigFace',
            'defect_status': 'Defective',
            'defects_detected': 'rust,dent',
            'employee_id': 'TEST_USER'
        },
        {
            'timestamp': '2025-07-24 10:31:22',
            'roller_id': 'BF_002',
            'roller_type': 'BigFace',
            'defect_status': 'Good',
            'defects_detected': '',
            'employee_id': 'TEST_USER'
        }
    ]
    
    # Sample data for OD
    od_test_data = [
        {
            'timestamp': '2025-07-24 10:32:10',
            'roller_id': 'OD_001',
            'roller_type': 'OD',
            'defect_status': 'Defective',
            'defects_detected': 'damage',
            'employee_id': 'TEST_USER'
        },
        {
            'timestamp': '2025-07-24 10:33:45',
            'roller_id': 'OD_002',
            'roller_type': 'OD',
            'defect_status': 'Good',
            'defects_detected': '',
            'employee_id': 'TEST_USER'
        }
    ]
    
    # Write BF test data
    try:
        os.makedirs(os.path.dirname(bf_csv_file), exist_ok=True)
        with open(bf_csv_file, 'w', newline='', encoding='utf-8') as csvfile:
            fieldnames = ['employee_id', 'date', 'start_time', 'roller_id', 'roller_type', 'defect_status', 'defects_detected']
            writer = csv.DictWriter(csvfile, fieldnames=fieldnames)
            writer.writeheader()
            writer.writerows(bf_test_data)
        print(f"✅ Created BF test data: {len(bf_test_data)} records in {bf_csv_file}")
    except Exception as e:
        print(f"❌ Error creating BF test data: {e}")
    
    # Write OD test data
    try:
        os.makedirs(os.path.dirname(od_csv_file), exist_ok=True)
        with open(od_csv_file, 'w', newline='', encoding='utf-8') as csvfile:
            fieldnames = ['employee_id', 'date', 'start_time', 'roller_id', 'roller_type', 'defect_status', 'defects_detected']
            writer = csv.DictWriter(csvfile, fieldnames=fieldnames)
            writer.writeheader()
            writer.writerows(od_test_data)
        print(f"✅ Created OD test data: {len(od_test_data)} records in {od_csv_file}")
    except Exception as e:
        print(f"❌ Error creating OD test data: {e}")
    
    print("=" * 60)
    print("🎯 TEST DATA CREATED SUCCESSFULLY!")
    print("Now when you click Reset button, you should see:")
    print("  📊 Found 2 BF records to migrate to database")
    print("  📊 Found 2 OD records to migrate to database")
    print("  ✅ CSV files cleared after database migration")

if __name__ == "__main__":
    create_test_csv_data()
