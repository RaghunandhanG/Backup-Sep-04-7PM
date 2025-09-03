#!/usr/bin/env python3
"""
Simple test for roller tracking database migration
"""

import os
import csv
import sys

# Create test data
def create_simple_test():
    print("Creating test CSV files...")
    
    # Create directories
    os.makedirs("session_tracking/bigface", exist_ok=True)
    os.makedirs("session_tracking/od", exist_ok=True)
    
    # BF test data
    bf_data = [
        ['employee_id', 'date', 'start_time', 'roller_id', 'roller_type', 'defect_status', 'defects_detected'],
        ['2025-07-23 10:00:00', '1', 'TestRoller', 'DEFECTIVE', '["rust"]', 'TEST001']
    ]
    
    # OD test data  
    od_data = [
        ['employee_id', 'date', 'start_time', 'roller_id', 'roller_type', 'defect_status', 'defects_detected'],
        ['2025-07-23 10:00:00', '1', 'TestRoller', 'DEFECTIVE', '["spherical"]', 'TEST001']
    ]
    
    # Write files
    with open("session_tracking/bigface/bf_roller_tracking.csv", 'w', newline='') as f:
        writer = csv.writer(f)
        writer.writerows(bf_data)
    print("✅ Created BF CSV")
    
    with open("session_tracking/od/od_roller_tracking.csv", 'w', newline='') as f:
        writer = csv.writer(f)
        writer.writerows(od_data)
    print("✅ Created OD CSV")

def test_import():
    print("Testing import...")
    try:
        sys.path.append('.')
        from backend import update_roller_tracking_to_database
        print("✅ Import successful")
        return update_roller_tracking_to_database
    except Exception as e:
        print(f"❌ Import failed: {e}")
        return None

def main():
    print("🧪 SIMPLE ROLLER TRACKING TEST")
    print("=" * 40)
    
    create_simple_test()
    
    func = test_import()
    if func:
        print("Testing database migration...")
        try:
            shared_data = {'employee_id': 'TEST001'}
            result = func(shared_data)
            print(f"Migration result: {result}")
        except Exception as e:
            print(f"❌ Migration failed: {e}")

if __name__ == "__main__":
    main()
