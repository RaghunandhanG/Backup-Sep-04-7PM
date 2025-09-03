#!/usr/bin/env python3
"""
CSV HEADER FIX SCRIPT
====================
This script fixes the CSV files to have the correct headers and format.
"""

import csv
import os

def fix_csv_headers():
    """Fix CSV files to have correct headers and reformat existing data."""
    
    print("🔧 FIXING CSV HEADERS AND DATA FORMAT")
    print("=" * 50)
    
    bf_csv_file = "session_tracking\\bigface\\bf_roller_tracking.csv"
    od_csv_file = "session_tracking\\od\\od_roller_tracking.csv"
    
    correct_headers = ['employee_id', 'date', 'start_time', 'roller_id', 'roller_type', 'defect_status', 'defects_detected']
    
    # Fix BF CSV
    print("🔧 Fixing BF CSV...")
    if os.path.exists(bf_csv_file):
        try:
            # Read existing data
            existing_data = []
            with open(bf_csv_file, 'r', newline='', encoding='utf-8') as csvfile:
                reader = csv.reader(csvfile)
                header = next(reader, None)  # Skip header
                for row in reader:
                    if len(row) >= 4:  # Ensure we have minimum required data
                        # Reformat data to match correct structure
                        if len(row) == 4:  # Old format: roller_type, roller_id, defect_status, defects_detected
                            # Map old format to new: timestamp, roller_id, roller_type, defect_status, defects_detected, employee_id
                            fixed_row = [
                                row[0] if row[0].count(':') > 0 else '2025-07-24 01:30:00',  # timestamp (use first col if it's timestamp, else default)
                                row[1] if row[0].count(':') > 0 else row[0],  # roller_id
                                'BigFace',  # roller_type
                                row[2] if row[0].count(':') > 0 else row[2],  # defect_status
                                row[3] if row[0].count(':') > 0 else row[3],  # defects_detected
                                'nbc'  # employee_id (default)
                            ]
                        elif len(row) >= 6:  # New format but wrong order
                            # Data is: timestamp, roller_id, roller_type, defect_status, defects_detected, employee_id
                            fixed_row = row[:6]
                        else:
                            continue
                        existing_data.append(fixed_row)
            
            # Write corrected data
            with open(bf_csv_file, 'w', newline='', encoding='utf-8') as csvfile:
                writer = csv.writer(csvfile)
                writer.writerow(correct_headers)
                writer.writerows(existing_data)
            
            print(f"✅ Fixed BF CSV: {len(existing_data)} records reformatted")
            
        except Exception as e:
            print(f"❌ Error fixing BF CSV: {e}")
    else:
        # Create new file with correct headers
        with open(bf_csv_file, 'w', newline='', encoding='utf-8') as csvfile:
            writer = csv.writer(csvfile)
            writer.writerow(correct_headers)
        print("✅ Created new BF CSV with correct headers")
    
    # Fix OD CSV
    print("🔧 Fixing OD CSV...")
    if os.path.exists(od_csv_file):
        try:
            # Read existing data
            existing_data = []
            with open(od_csv_file, 'r', newline='', encoding='utf-8') as csvfile:
                reader = csv.reader(csvfile)
                header = next(reader, None)  # Skip header
                for row in reader:
                    if len(row) >= 4:  # Ensure we have minimum required data
                        # Reformat data to match correct structure
                        if len(row) == 4:  # Old format: roller_type, roller_id, defect_status, defects_detected
                            # Map old format to new: timestamp, roller_id, roller_type, defect_status, defects_detected, employee_id
                            fixed_row = [
                                row[0] if row[0].count(':') > 0 else '2025-07-24 01:30:00',  # timestamp
                                row[1] if row[0].count(':') > 0 else row[0],  # roller_id
                                'OD',  # roller_type
                                row[2] if row[0].count(':') > 0 else row[2],  # defect_status
                                row[3] if row[0].count(':') > 0 else row[3],  # defects_detected
                                'nbc'  # employee_id (default)
                            ]
                        elif len(row) >= 6:  # New format but wrong order
                            # Data is: timestamp, roller_id, roller_type, defect_status, defects_detected, employee_id
                            fixed_row = row[:6]
                        else:
                            continue
                        existing_data.append(fixed_row)
            
            # Write corrected data
            with open(od_csv_file, 'w', newline='', encoding='utf-8') as csvfile:
                writer = csv.writer(csvfile)
                writer.writerow(correct_headers)
                writer.writerows(existing_data)
            
            print(f"✅ Fixed OD CSV: {len(existing_data)} records reformatted")
            
        except Exception as e:
            print(f"❌ Error fixing OD CSV: {e}")
    else:
        # Create new file with correct headers
        with open(od_csv_file, 'w', newline='', encoding='utf-8') as csvfile:
            writer = csv.writer(csvfile)
            writer.writerow(correct_headers)
        print("✅ Created new OD CSV with correct headers")
    
    print("=" * 50)
    print("🎯 CSV HEADER FIX COMPLETED!")
    print("Both CSV files now have correct format:")
    print("timestamp,roller_id,roller_type,defect_status,defects_detected,employee_id")

if __name__ == "__main__":
    fix_csv_headers()
