#!/usr/bin/env python3
"""
Test real migration using the existing CSV files and reset function
"""

import os
import sys
import mysql.connector
from mysql.connector import Error

# Database connection parameters
DB_CONFIG = {
    'host': 'localhost',
    'user': 'root',
    'password': 'nbc',
    'database': 'welvision_db'
}

def clear_database_tables():
    """Clear the roller tracking tables"""
    try:
        connection = mysql.connector.connect(**DB_CONFIG)
        cursor = connection.cursor()
        
        # Clear both tables
        cursor.execute("DELETE FROM bf_roller_tracking")
        cursor.execute("DELETE FROM od_roller_tracking")
        connection.commit()
        
        print("✅ Database tables cleared")
        
    except Error as e:
        print(f"❌ Error clearing tables: {e}")
    finally:
        if connection.is_connected():
            cursor.close()
            connection.close()

def migrate_csv_to_database():
    """
    Direct migration function using the same logic as in inference_tab.py
    """
    try:
        import mysql.connector
        
        # Clear existing records first
        clear_database_tables()
        
        connection = mysql.connector.connect(**DB_CONFIG)
        cursor = connection.cursor()
        
        print("✅ Database connected")
        
        # Define file paths
        bf_csv_path = r"session_tracking\bigface\bf_roller_tracking.csv"
        od_csv_path = r"session_tracking\od\od_roller_tracking.csv"
        
        # Migrate BF data
        if os.path.exists(bf_csv_path):
            print(f"📂 Found BF CSV: {bf_csv_path}")
            
            import pandas as pd
            df = pd.read_csv(bf_csv_path)
            print(f"📊 Read {len(df)} BF records")
            
            for _, row in df.iterrows():
                try:
                    # Convert roller_id to integer
                    roller_id = int(row['roller_id'])
                    
                    # Parse defects
                    defects_str = str(row['defects_detected']).strip()
                    if defects_str and defects_str != '[]' and defects_str != 'nan':
                        # Parse the defects list
                        import ast
                        try:
                            defects = ast.literal_eval(defects_str)
                            if isinstance(defects, list):
                                rust = 1 if 'rust' in defects else 0
                                dent = 1 if 'dent' in defects else 0
                                damage = 1 if 'damage' in defects else 0
                            else:
                                rust = dent = damage = 0
                        except:
                            rust = dent = damage = 0
                    else:
                        rust = dent = damage = 0
                    
                    defective = 1 if (rust or dent or damage) else 0
                    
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
                        roller_id,
                        row['roller_type'],
                        defective,
                        rust,
                        dent,
                        damage,
                        row['employee_id']
                    )
                    
                    cursor.execute(query, values)
                    print(f"   ✅ Inserted BF record for roller {roller_id}")
                    
                except Exception as e:
                    print(f"   ❌ Error processing BF roller {row.get('roller_id', 'unknown')}: {e}")
                    continue
            
            connection.commit()
            print("✅ BF data migrated successfully")
        else:
            print(f"❌ BF CSV not found: {bf_csv_path}")
        
        # Migrate OD data
        if os.path.exists(od_csv_path):
            print(f"📂 Found OD CSV: {od_csv_path}")
            
            import pandas as pd
            df = pd.read_csv(od_csv_path)
            print(f"📊 Read {len(df)} OD records")
            
            for _, row in df.iterrows():
                try:
                    # Convert roller_id to integer
                    roller_id = int(row['roller_id'])
                    
                    # Parse defects
                    defects_str = str(row['defects_detected']).strip()
                    if defects_str and defects_str != '[]' and defects_str != 'nan':
                        # Parse the defects list
                        import ast
                        try:
                            defects = ast.literal_eval(defects_str)
                            if isinstance(defects, list):
                                spherical = 1 if 'spherical' in defects else 0
                                damage_on_end = 1 if 'damage_on_end' in defects else 0
                            else:
                                spherical = damage_on_end = 0
                        except:
                            spherical = damage_on_end = 0
                    else:
                        spherical = damage_on_end = 0
                    
                    defective = 1 if (spherical or damage_on_end) else 0
                    
                    # Insert into database
                    query = """
                    INSERT INTO od_roller_tracking 
                    (timestamp, roller_id, roller_type, defective, spherical, damage_on_end, employee_id)
                    VALUES (%s, %s, %s, %s, %s, %s, %s)
                    ON DUPLICATE KEY UPDATE
                        timestamp = VALUES(timestamp),
                        roller_type = VALUES(roller_type),
                        defective = VALUES(defective),
                        spherical = VALUES(spherical),
                        damage_on_end = VALUES(damage_on_end),
                        employee_id = VALUES(employee_id)
                    """
                    
                    values = (
                        row['timestamp'],
                        roller_id,
                        row['roller_type'],
                        defective,
                        spherical,
                        damage_on_end,
                        row['employee_id']
                    )
                    
                    cursor.execute(query, values)
                    print(f"   ✅ Inserted OD record for roller {roller_id}")
                    
                except Exception as e:
                    print(f"   ❌ Error processing OD roller {row.get('roller_id', 'unknown')}: {e}")
                    continue
            
            connection.commit()
            print("✅ OD data migrated successfully")
        else:
            print(f"❌ OD CSV not found: {od_csv_path}")
        
        # Verify migration results
        print("\n🔍 CHECKING MIGRATION RESULTS")
        print("=" * 40)
        
        # Check BF records
        cursor.execute("SELECT COUNT(*) FROM bf_roller_tracking")
        bf_count = cursor.fetchone()[0]
        print(f"📊 BF records in database: {bf_count}")
        
        if bf_count > 0:
            cursor.execute("SELECT roller_id, roller_type, defective, rust, dent FROM bf_roller_tracking LIMIT 5")
            for record in cursor.fetchall():
                roller_id, roller_type, defective, rust, dent = record
                print(f"   BF: roller_id={roller_id}, type={roller_type}, defective={defective}, rust={rust}, dent={dent}")
        
        # Check OD records
        cursor.execute("SELECT COUNT(*) FROM od_roller_tracking")
        od_count = cursor.fetchone()[0]
        print(f"📊 OD records in database: {od_count}")
        
        if od_count > 0:
            cursor.execute("SELECT roller_id, roller_type, defective, spherical, damage_on_end FROM od_roller_tracking LIMIT 5")
            for record in cursor.fetchall():
                roller_id, roller_type, defective, spherical, damage_on_end = record
                print(f"   OD: roller_id={roller_id}, type={roller_type}, defective={defective}, spherical={spherical}, damage_on_end={damage_on_end}")
        
        if bf_count > 0 and od_count > 0:
            print("🎉 SUCCESS: Both BF and OD data migrated successfully!")
        elif bf_count > 0 or od_count > 0:
            print("⚠️ PARTIAL SUCCESS: Some data migrated")
        else:
            print("❌ FAILURE: No data migrated")
        
    except Error as e:
        print(f"❌ Database error: {e}")
    except Exception as e:
        print(f"❌ General error: {e}")
    finally:
        if 'connection' in locals() and connection.is_connected():
            cursor.close()
            connection.close()

if __name__ == "__main__":
    print("🔧 TESTING REAL MIGRATION FROM EXISTING CSV FILES")
    print("=" * 60)
    migrate_csv_to_database()
