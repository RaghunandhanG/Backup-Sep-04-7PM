"""
CSV File Fixer - Repair Corrupted Session CSV Files
Fixes missing headers in od_inspection_sessions.csv and bf_inspection_sessions.csv
"""

import csv
import os
import shutil
from datetime import datetime

def fix_inspection_csv_files():
    """Fix corrupted CSV files by adding proper headers"""
    
    # Define proper headers
    od_headers = [
        'session_id',
        'start_of_session', 
        'end_of_session',
        'total_inspected',
        'total_accepted',
        'total_rejected',
        'rust_detections',
        'dent_detections',
        'spherical_mark_detections',
        'damage_detections',
        'flat_line_detections',
        'damage_on_end_detections',
        'roller_detections'
    ]
    
    bf_headers = [
        'session_id',
        'start_of_session',
        'end_of_session', 
        'total_inspected',
        'total_accepted',
        'total_rejected',
        'rust_detections',
        'dent_detections',
        'damage_detections',
        'roller_detections'
    ]
    
    files_to_fix = [
        ('od_inspection_sessions.csv', od_headers),
        ('bf_inspection_sessions.csv', bf_headers)
    ]
    
    for csv_file, headers in files_to_fix:
        try:
            if not os.path.exists(csv_file):
                print(f"📁 {csv_file} does not exist, creating with headers...")
                with open(csv_file, 'w', newline='', encoding='utf-8') as file:
                    writer = csv.writer(file)
                    writer.writerow(headers)
                continue
            
            # Backup original file
            backup_file = f"{csv_file}.backup_{datetime.now().strftime('%Y%m%d_%H%M%S')}"
            shutil.copy2(csv_file, backup_file)
            print(f"📋 Backed up {csv_file} to {backup_file}")
            
            # Read existing data
            existing_data = []
            with open(csv_file, 'r', encoding='utf-8') as file:
                reader = csv.reader(file)
                for row in reader:
                    if row:  # Skip empty rows
                        existing_data.append(row)
            
            # Check if file already has proper headers
            if existing_data and existing_data[0] == headers:
                print(f"✅ {csv_file} already has proper headers")
                continue
            
            # Write fixed file with headers
            with open(csv_file, 'w', newline='', encoding='utf-8') as file:
                writer = csv.writer(file)
                writer.writerow(headers)  # Write headers first
                
                # Write existing data
                for row in existing_data:
                    # Ensure row has correct number of columns
                    while len(row) < len(headers):
                        row.append('')  # Fill missing columns with empty strings
                    if len(row) > len(headers):
                        row = row[:len(headers)]  # Trim extra columns
                    writer.writerow(row)
            
            print(f"✅ Fixed {csv_file} - Added headers and formatted {len(existing_data)} data rows")
            
        except Exception as e:
            print(f"❌ Error fixing {csv_file}: {e}")

def verify_csv_integrity():
    """Verify that CSV files can be read properly"""
    files_to_check = ['od_inspection_sessions.csv', 'bf_inspection_sessions.csv']
    
    for csv_file in files_to_check:
        try:
            if not os.path.exists(csv_file):
                print(f"⚠️ {csv_file} does not exist")
                continue
                
            with open(csv_file, 'r', encoding='utf-8') as file:
                reader = csv.DictReader(file)
                row_count = 0
                for row in reader:
                    if 'session_id' in row:
                        row_count += 1
                    else:
                        print(f"❌ Invalid row in {csv_file}: missing session_id")
                        return False
                        
                print(f"✅ {csv_file} - Valid CSV with {row_count} data rows")
                
        except Exception as e:
            print(f"❌ Error verifying {csv_file}: {e}")
            return False
    
    return True

if __name__ == "__main__":
    print("🔧 Starting CSV File Repair...")
    fix_inspection_csv_files()
    print("\n🔍 Verifying CSV File Integrity...")
    if verify_csv_integrity():
        print("\n✅ All CSV files are now properly formatted!")
    else:
        print("\n❌ Some CSV files still have issues!") 