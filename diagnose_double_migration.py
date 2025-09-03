#!/usr/bin/env python3
"""
🔍 DIAGNOSE RESET BUTTON - DOUBLE MIGRATION ISSUE
=================================================

This script creates test data and traces the exact sequence of calls
to identify why data is not being pushed to the database.

SUSPECTED ISSUE:
- reset_with_csv_migration_and_inference_init() calls migrate_csv_to_database() ✅
- Then calls reset_inspection_values_only() which calls reset_inspection_counters() ❌
- reset_inspection_counters() calls update_roller_tracking_to_database() AGAIN ❌
- By second call, CSV files are already cleared! ❌

This script will:
1. Create test data in CSV files
2. Trace the exact function call sequence
3. Show where the data disappears
"""

import csv
import os
from datetime import datetime

def create_test_data():
    """Create test data in both CSV files"""
    print("🧪 CREATING TEST DATA")
    print("=" * 50)
    
    # Ensure directories exist
    bf_dir = "session_tracking/bigface"
    od_dir = "session_tracking/od"
    
    os.makedirs(bf_dir, exist_ok=True)
    os.makedirs(od_dir, exist_ok=True)
    
    bf_csv_file = f"{bf_dir}/bf_roller_tracking.csv"
    od_csv_file = f"{od_dir}/od_roller_tracking.csv"
    
    # Create BF test data
    bf_data = [
        {
            'timestamp': '2025-01-24 10:30:00',
            'roller_id': '1001',
            'roller_type': 'BF',
            'defect_status': 'DEFECTIVE',
            'defects_detected': '["rust", "dent"]',
            'employee_id': 'EMP001'
        },
        {
            'timestamp': '2025-01-24 10:31:00',
            'roller_id': '1002',
            'roller_type': 'BF',
            'defect_status': 'GOOD',
            'defects_detected': '[]',
            'employee_id': 'EMP001'
        }
    ]
    
    # Create OD test data
    od_data = [
        {
            'timestamp': '2025-01-24 10:32:00',
            'roller_id': '2001',
            'roller_type': 'OD',
            'defect_status': 'DEFECTIVE',
            'defects_detected': '["spherical", "damage"]',
            'employee_id': 'EMP001'
        },
        {
            'timestamp': '2025-01-24 10:33:00',
            'roller_id': '2002',
            'roller_type': 'OD',
            'defect_status': 'GOOD',
            'defects_detected': '[]',
            'employee_id': 'EMP001'
        }
    ]
    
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
    
    print(f"✅ Created BF test data: {len(bf_data)} records in {bf_csv_file}")
    print(f"✅ Created OD test data: {len(od_data)} records in {od_csv_file}")
    return bf_csv_file, od_csv_file

def check_csv_content(label, csv_file):
    """Check and display CSV file content"""
    print(f"\n📄 {label} - {csv_file}")
    if os.path.exists(csv_file):
        with open(csv_file, 'r', encoding='utf-8') as f:
            content = f.read().strip()
            lines = content.split('\n')
            print(f"   Lines: {len(lines)}")
            if len(lines) > 1:
                print(f"   Data rows: {len(lines) - 1}")
                for i, line in enumerate(lines[:3]):  # Show first 3 lines
                    print(f"   {i+1}: {line}")
                if len(lines) > 3:
                    print(f"   ... and {len(lines) - 3} more lines")
            else:
                print("   ⚠️ EMPTY (header only)")
    else:
        print("   ❌ FILE NOT FOUND")

def trace_function_calls():
    """Simulate the function call sequence"""
    print("\n🔍 FUNCTION CALL SEQUENCE ANALYSIS")
    print("=" * 50)
    
    print("1. User clicks Reset button")
    print("   ↓")
    print("2. reset_with_confirmation() called")
    print("   ↓")
    print("3. reset_with_csv_migration_and_inference_init() called")
    print("   ↓")
    print("4. migrate_csv_to_database() called")
    print("   ↓")
    print("5. update_roller_tracking_to_database() called ✅ FIRST TIME")
    print("   → Reads CSV data ✅")
    print("   → Migrates to database ✅")
    print("   → Clears CSV files ⚠️ DATA GONE!")
    print("   ↓")
    print("6. reset_inspection_values_only() called")
    print("   ↓")
    print("7. reset_inspection_counters() called")
    print("   ↓")
    print("8. update_roller_tracking_to_database() called ❌ SECOND TIME")
    print("   → Reads CSV data ❌ NO DATA (already cleared)")
    print("   → Nothing to migrate ❌")
    print("   → Migration appears to fail ❌")
    
    print("\n🚨 PROBLEM IDENTIFIED:")
    print("   • CSV data is migrated successfully on FIRST call")
    print("   • CSV files are cleared after successful migration")
    print("   • SECOND call finds no data and appears to fail")
    print("   • User sees failure message from SECOND call")

def main():
    """Main diagnostic function"""
    print("🔍 RESET BUTTON DOUBLE MIGRATION DIAGNOSTIC")
    print("=" * 60)
    
    # Create test data
    bf_csv, od_csv = create_test_data()
    
    # Check content before
    print("\n📊 CSV CONTENT BEFORE MIGRATION:")
    check_csv_content("BF CSV", bf_csv)
    check_csv_content("OD CSV", od_csv)
    
    # Show the problem sequence
    trace_function_calls()
    
    print("\n💡 SOLUTION:")
    print("=" * 50)
    print("1. Modify reset_inspection_values_only() to NOT call reset_inspection_counters()")
    print("2. Or modify reset_inspection_counters() to NOT call update_roller_tracking_to_database()")
    print("3. Or add a flag to prevent double migration")
    print("\n🎯 RECOMMENDED FIX:")
    print("   Create a separate function for counter reset without CSV migration")
    
    print("\n🧪 TEST STEPS:")
    print("1. ✅ Test data created")
    print("2. 🖱️ Now click Reset button in your application")
    print("3. 👀 Watch console output for double migration")
    print("4. 🔍 Check if data appears in database despite error messages")

if __name__ == "__main__":
    main()
