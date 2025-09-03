#!/usr/bin/env python3
"""
Test migration with correct database schema
"""

import os
import sys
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

def test_corrected_migration():
    """
    Test migration with correct database schema
    """
    try:
        print("🔧 TESTING CORRECTED MIGRATION")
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
        
        # Test BF migration
        bf_csv_path = r"session_tracking\bigface\bf_roller_tracking.csv"
        print(f"\n📂 Processing BF CSV: {bf_csv_path}")
        
        if os.path.exists(bf_csv_path):
            df = pd.read_csv(bf_csv_path)
            print(f"📊 Processing {len(df)} BF roller records for database update...")
            
            for _, row in df.iterrows():
                print(f"📊 Processing BF roller: {row['roller_id']} - {row['roller_type']}")
                
                # Parse timestamp into date and time
                timestamp_str = row['timestamp']
                timestamp_obj = datetime.strptime(timestamp_str, "%Y-%m-%d %H:%M:%S")
                report_date = timestamp_obj.date()
                report_time = timestamp_obj.time()
                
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
                    print(f"   🔍 Detected defects: {list(defects_set)}")
                except json.JSONDecodeError:
                    print(f"❌ Invalid defects_detected format for roller_id {row['roller_id']}: '{row.get('defects_detected', 'None')}'")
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
                    else:
                        other_defects = 1

                # Calculate if defective
                is_defective = 1 if (has_rust or has_dent or has_damage or has_high_head or has_down_head or other_defects) else 0
                
                # Insert into database with correct column names
                query = """
                INSERT INTO bf_roller_tracking 
                (employee_id, report_date, report_time, roller_type, roller_id, is_defective, has_rust, has_dent, has_damage, has_high_head, has_down_head, other_defects)
                VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
                ON DUPLICATE KEY UPDATE
                    employee_id = VALUES(employee_id),
                    report_date = VALUES(report_date),
                    report_time = VALUES(report_time),
                    roller_type = VALUES(roller_type),
                    is_defective = VALUES(is_defective),
                    has_rust = VALUES(has_rust),
                    has_dent = VALUES(has_dent),
                    has_damage = VALUES(has_damage),
                    has_high_head = VALUES(has_high_head),
                    has_down_head = VALUES(has_down_head),
                    other_defects = VALUES(other_defects)
                """
                
                values = (
                    row['employee_id'],
                    report_date,
                    report_time,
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
                
                cursor.execute(query, values)
                print(f"   ✅ Inserted BF record")
            
            connection.commit()
            print("✅ Successfully updated bf_roller_tracking from CSV data")
        
        # Test OD migration
        od_csv_path = r"session_tracking\od\od_roller_tracking.csv"
        print(f"\n📂 Processing OD CSV: {od_csv_path}")
        
        if os.path.exists(od_csv_path):
            df = pd.read_csv(od_csv_path)
            print(f"📊 Processing {len(df)} OD roller records for database update...")
            
            for _, row in df.iterrows():
                print(f"📊 Processing OD roller: {row['roller_id']} - {row['roller_type']}")
                
                # Parse timestamp into date and time
                timestamp_str = row['timestamp']
                timestamp_obj = datetime.strptime(timestamp_str, "%Y-%m-%d %H:%M:%S")
                report_date = timestamp_obj.date()
                report_time = timestamp_obj.time()
                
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
                    print(f"   🔍 Detected defects: {list(defects_set)}")
                except json.JSONDecodeError:
                    print(f"❌ Invalid defects_detected format for roller_id {row['roller_id']}: '{row.get('defects_detected', 'None')}'")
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
                        # Down Head is an OD defect that should be counted as other_defects
                        other_defects = 1
                    else:
                        other_defects = 1

                # Calculate if defective
                is_defective = 1 if (has_rust or has_dent or has_damage or has_damage_on_end or has_spherical or other_defects) else 0
                
                # Insert into database with correct column names
                query = """
                INSERT INTO od_roller_tracking 
                (employee_id, report_date, report_time, roller_type, roller_id, is_defective, has_rust, has_dent, has_damage, has_damage_on_end, has_spherical, other_defects)
                VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
                ON DUPLICATE KEY UPDATE
                    employee_id = VALUES(employee_id),
                    report_date = VALUES(report_date),
                    report_time = VALUES(report_time),
                    roller_type = VALUES(roller_type),
                    is_defective = VALUES(is_defective),
                    has_rust = VALUES(has_rust),
                    has_dent = VALUES(has_dent),
                    has_damage = VALUES(has_damage),
                    has_damage_on_end = VALUES(has_damage_on_end),
                    has_spherical = VALUES(has_spherical),
                    other_defects = VALUES(other_defects)
                """
                
                values = (
                    row['employee_id'],
                    report_date,
                    report_time,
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
                
                cursor.execute(query, values)
                print(f"   ✅ Inserted OD record")
            
            connection.commit()
            print("✅ Successfully updated od_roller_tracking from CSV data")
        
        # Verify results
        print("\n🔍 VERIFICATION")
        print("=" * 30)
        
        cursor.execute("SELECT COUNT(*) FROM bf_roller_tracking")
        bf_count = cursor.fetchone()[0]
        print(f"📊 BF records: {bf_count}")
        
        cursor.execute("SELECT COUNT(*) FROM od_roller_tracking")
        od_count = cursor.fetchone()[0]
        print(f"📊 OD records: {od_count}")
        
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
        
        if bf_count > 0 and od_count > 0:
            print("🎉 SUCCESS: Both BF and OD data migrated with correct schema!")
        else:
            print("❌ Migration incomplete")
        
    except Error as e:
        print(f"❌ Database error: {e}")
    except Exception as e:
        print(f"❌ Error: {e}")
        import traceback
        traceback.print_exc()
    finally:
        if 'connection' in locals() and connection.is_connected():
            cursor.close()
            connection.close()

if __name__ == "__main__":
    test_corrected_migration()
