#!/usr/bin/env python3
"""
Test the exact backend migration function that the reset button calls
"""

import os
import sys
import pandas as pd
import json
import mysql.connector
from mysql.connector import Error

# Database connection parameters
DB_CONFIG = {
    'host': 'localhost',
    'user': 'root',
    'password': 'welvision@123',
    'database': 'welvision_db'
}

def test_backend_migration():
    """
    Simulate the exact backend migration logic
    """
    try:
        print("🔧 TESTING BACKEND MIGRATION LOGIC")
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
                
                # Initialize defect flags
                has_rust = 0
                has_dent = 0
                has_damage = 0
                
                # Parse defects_detected (assuming it's a JSON string of a list)
                try:
                    defects = json.loads(row['defects_detected'])
                    defects_set = set(defects)  # Remove duplicates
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

                # Calculate if defective
                is_defective = 1 if (has_rust or has_dent or has_damage) else 0
                
                # Insert into database
                query = """
                INSERT INTO bf_roller_tracking 
                (timestamp, roller_id, roller_type, defective, rust, dent, damage, employee_id)
                VALUES (%s, %s, %s, %s, %s, %s, %s, %s)
                ON DUPLICATE KEY UPDATE
                    timestamp = VALUES(timestamp),
                    roller_type = VALUES(roller_type),
                    defective = VALUES(defective),
                    rust = VALUES(rust),
                    dent = VALUES(dent),
                    damage = VALUES(damage),
                    employee_id = VALUES(employee_id)
                """
                
                values = (
                    row['timestamp'],
                    int(row['roller_id']),
                    row['roller_type'],
                    is_defective,
                    has_rust,
                    has_dent,
                    has_damage,
                    row['employee_id']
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
                
                # Initialize defect flags
                has_damage_on_end = 0
                has_spherical = 0
                has_high_head = 0
                has_down_head = 0
                other_defects = 0
                
                # Parse defects_detected (assuming it's a JSON string of a list)
                try:
                    defects = json.loads(row['defects_detected'])
                    defects_set = set(defects)  # Remove duplicates
                    print(f"   🔍 Detected defects: {list(defects_set)}")
                except json.JSONDecodeError:
                    print(f"❌ Invalid defects_detected format for roller_id {row['roller_id']}: '{row.get('defects_detected', 'None')}'")
                    continue

                # Map defects to database columns
                for defect in defects_set:
                    defect_lower = defect.lower().replace(" ", "_")
                    if defect_lower == "damage_on_end":
                        has_damage_on_end = 1
                    elif defect_lower == "spherical" or defect_lower == "spherical_mark":
                        has_spherical = 1
                    elif defect_lower == "high_head":
                        has_high_head = 1
                    elif defect_lower == "down_head":
                        has_down_head = 1
                    else:
                        other_defects = 1

                # Calculate if defective
                is_defective = 1 if (has_damage_on_end or has_spherical or has_high_head or has_down_head or other_defects) else 0
                
                # Insert into database
                query = """
                INSERT INTO od_roller_tracking 
                (timestamp, roller_id, roller_type, defective, spherical, damage_on_end, high_head, down_head, other_defects, employee_id)
                VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
                ON DUPLICATE KEY UPDATE
                    timestamp = VALUES(timestamp),
                    roller_type = VALUES(roller_type),
                    defective = VALUES(defective),
                    spherical = VALUES(spherical),
                    damage_on_end = VALUES(damage_on_end),
                    high_head = VALUES(high_head),
                    down_head = VALUES(down_head),
                    other_defects = VALUES(other_defects),
                    employee_id = VALUES(employee_id)
                """
                
                values = (
                    row['timestamp'],
                    int(row['roller_id']),
                    row['roller_type'],
                    is_defective,
                    has_spherical,
                    has_damage_on_end,
                    has_high_head,
                    has_down_head,
                    other_defects,
                    row['employee_id']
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
        
        if bf_count > 0 and od_count > 0:
            print("🎉 SUCCESS: Both BF and OD data migrated!")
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
    test_backend_migration()
