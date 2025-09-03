#!/usr/bin/env python3
"""
Final test to confirm the fix works - run the reset button migration manually
"""

import os
import csv
import pandas as pd
import json
import mysql.connector
from mysql.connector import Error
from datetime import datetime

# Database connection parameters
DB_CONFIG = {
    'host': 'localhost',
    'user': 'root',
    'password': 'welvision@123',
    'database': 'welvision_db'
}

def manual_reset_migration():
    """
    Manually run the same logic as the reset button with all fixes applied
    """
    try:
        print("🔧 MANUAL RESET MIGRATION TEST")
        print("=" * 50)
        
        # Connect to database
        connection = mysql.connector.connect(**DB_CONFIG)
        cursor = connection.cursor()
        print("✅ Database connected")
        
        # Clear tables first
        cursor.execute("DELETE FROM bf_roller_tracking")
        cursor.execute("DELETE FROM od_roller_tracking")
        connection.commit()
        print("✅ Tables cleared")
        
        employee_id = 'nbc'
        bf_success = False
        od_success = False
        
        # Define CSV file paths
        bf_csv_file = r"session_tracking\bigface\bf_roller_tracking.csv"
        od_csv_file = r"session_tracking\od\od_roller_tracking.csv"
        
        print(f"📁 Using CSV paths:")
        print(f"   BF: {bf_csv_file}")
        print(f"   OD: {od_csv_file}")
        
        # Process BF roller tracking CSV
        if os.path.exists(bf_csv_file):
            try:
                bf_csv_data = []
                with open(bf_csv_file, 'r', newline='', encoding='utf-8') as csvfile:
                    reader = csv.DictReader(csvfile)
                    for row in reader:
                        bf_csv_data.append(row)
                
                print(f"📊 Processing {len(bf_csv_data)} BF roller records for database update...")
                
                if bf_csv_data:
                    # BF migration logic with fixes
                    for row in bf_csv_data:
                        # Parse timestamp from CSV
                        if 'timestamp' in row and row['timestamp']:
                            try:
                                timestamp_obj = datetime.strptime(row['timestamp'], "%Y-%m-%d %H:%M:%S")
                                report_date = timestamp_obj.date()
                                report_time = timestamp_obj.time()
                            except ValueError:
                                report_date = datetime.now().date()
                                report_time = datetime.now().time()
                        else:
                            report_date = datetime.now().date()
                            report_time = datetime.now().time()
                        
                        # Initialize defect flags
                        has_rust = 0
                        has_dent = 0
                        has_damage = 0
                        has_high_head = 0
                        has_down_head = 0
                        other_defects = 0

                        # Parse defects_detected
                        try:
                            defects = json.loads(row['defects_detected'])
                            defects_set = set(defects)
                            print(f"   🔍 BF defects for roller {row['roller_id']}: {list(defects_set)}")
                        except json.JSONDecodeError:
                            print(f"❌ Invalid defects_detected format for BF roller_id {row['roller_id']}: '{row.get('defects_detected', 'None')}'")
                            continue

                        # Map defects to database columns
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

                        # Determine is_defective
                        is_defective = 1 if row['defect_status'].upper() == "DEFECTIVE" else 0

                        # Insert into database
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
                        
                        data = (
                            row['employee_id'],
                            report_time,
                            report_date,
                            row['roller_type'],
                            int(row['roller_id']),
                            is_defective,
                            has_rust,
                            has_dent,
                            has_damage,
                            has_high_head,
                            has_down_head,
                            other_defects
                        )
                        
                        cursor.execute(insert_query, data)
                        print(f"   ✅ Inserted BF record for roller {row['roller_id']}")
                    
                    connection.commit()
                    bf_success = True
                    print("✅ Successfully updated bf_roller_tracking from CSV data")
                    
                    # Clear CSV file after successful update
                    with open(bf_csv_file, 'w', newline='', encoding='utf-8') as csvfile:
                        writer = csv.writer(csvfile)
                        writer.writerow(['employee_id', 'date', 'start_time', 'roller_id', 'roller_type', 'defect_status', 'defects_detected'])
                    print("✅ BF CSV file cleared after database update")
                else:
                    print("ℹ️ No BF data to update in database")
                    bf_success = True
                    
            except Exception as e:
                print(f"❌ Error processing BF CSV: {e}")
                import traceback
                traceback.print_exc()
        else:
            print("ℹ️ BF CSV file not found")
            bf_success = True
        
        # Process OD roller tracking CSV
        if os.path.exists(od_csv_file):
            try:
                od_csv_data = []
                with open(od_csv_file, 'r', newline='', encoding='utf-8') as csvfile:
                    reader = csv.DictReader(csvfile)
                    for row in reader:
                        od_csv_data.append(row)
                
                print(f"📊 Processing {len(od_csv_data)} OD roller records for database update...")
                
                if od_csv_data:
                    # OD migration logic with fixes
                    for row in od_csv_data:
                        # Parse timestamp from CSV
                        if 'timestamp' in row and row['timestamp']:
                            try:
                                timestamp_obj = datetime.strptime(row['timestamp'], "%Y-%m-%d %H:%M:%S")
                                report_date = timestamp_obj.date()
                                report_time = timestamp_obj.time()
                            except ValueError:
                                report_date = datetime.now().date()
                                report_time = datetime.now().time()
                        else:
                            report_date = datetime.now().date()
                            report_time = datetime.now().time()
                        
                        # Initialize defect flags
                        has_rust = 0
                        has_dent = 0
                        has_damage = 0
                        has_damage_on_end = 0
                        has_spherical = 0
                        other_defects = 0

                        # Parse defects_detected
                        try:
                            defects = json.loads(row['defects_detected'])
                            defects_set = set(defects)
                            print(f"   🔍 OD defects for roller {row['roller_id']}: {list(defects_set)}")
                        except json.JSONDecodeError:
                            print(f"❌ Invalid defects_detected format for OD roller_id {row['roller_id']}: '{row.get('defects_detected', 'None')}'")
                            continue

                        # Map defects to database columns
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
                            elif defect_lower == "down_head":
                                # Down Head is an OD defect that counts as other_defects
                                other_defects = 1
                            else:
                                other_defects = 1

                        # Determine is_defective
                        is_defective = 1 if row['defect_status'].upper() == "DEFECTIVE" else 0

                        # Insert into database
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
                        
                        data = (
                            row['employee_id'],
                            report_time,
                            report_date,
                            row['roller_type'],
                            int(row['roller_id']),
                            is_defective,
                            has_rust,
                            has_dent,
                            has_damage,
                            has_damage_on_end,
                            has_spherical,
                            other_defects
                        )
                        
                        cursor.execute(insert_query, data)
                        print(f"   ✅ Inserted OD record for roller {row['roller_id']}")
                    
                    connection.commit()
                    od_success = True
                    print("✅ Successfully updated od_roller_tracking from CSV data")
                    
                    # Clear CSV file after successful update
                    with open(od_csv_file, 'w', newline='', encoding='utf-8') as csvfile:
                        writer = csv.writer(csvfile)
                        writer.writerow(['employee_id', 'date', 'start_time', 'roller_id', 'roller_type', 'defect_status', 'defects_detected'])
                    print("✅ OD CSV file cleared after database update")
                else:
                    print("ℹ️ No OD data to update in database")
                    od_success = True
                    
            except Exception as e:
                print(f"❌ Error processing OD CSV: {e}")
                import traceback
                traceback.print_exc()
        else:
            print("ℹ️ OD CSV file not found")
            od_success = True
        
        # Verify results
        print("\n🔍 FINAL VERIFICATION")
        print("=" * 40)
        
        cursor.execute("SELECT COUNT(*) FROM bf_roller_tracking")
        bf_count = cursor.fetchone()[0]
        print(f"📊 BF records in database: {bf_count}")
        
        cursor.execute("SELECT COUNT(*) FROM od_roller_tracking")
        od_count = cursor.fetchone()[0]
        print(f"📊 OD records in database: {od_count}")
        
        if bf_count > 0:
            cursor.execute("SELECT roller_id, roller_type, is_defective, has_rust, has_dent FROM bf_roller_tracking LIMIT 3")
            for record in cursor.fetchall():
                roller_id, roller_type, is_defective, has_rust, has_dent = record
                print(f"   BF: roller_id={roller_id}, type={roller_type}, defective={is_defective}, rust={has_rust}, dent={has_dent}")
        
        if od_count > 0:
            cursor.execute("SELECT roller_id, roller_type, is_defective, has_spherical, other_defects FROM od_roller_tracking LIMIT 3")
            for record in cursor.fetchall():
                roller_id, roller_type, is_defective, has_spherical, other_defects = record
                print(f"   OD: roller_id={roller_id}, type={roller_type}, defective={is_defective}, spherical={has_spherical}, other_defects={other_defects}")
        
        if bf_success and od_success:
            print("🎉 SUCCESS: Both BF and OD data migrated and CSV files cleared!")
            return True
        else:
            print("❌ PARTIAL SUCCESS: Some issues occurred")
            return False
        
    except Error as e:
        print(f"❌ Database error: {e}")
        return False
    except Exception as e:
        print(f"❌ Error: {e}")
        import traceback
        traceback.print_exc()
        return False
    finally:
        if 'connection' in locals() and connection.is_connected():
            cursor.close()
            connection.close()

if __name__ == "__main__":
    manual_reset_migration()
