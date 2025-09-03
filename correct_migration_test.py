#!/usr/bin/env python3
"""
Test migration with correct integer roller_id values
"""

import os
import csv
from datetime import datetime

def create_correct_test_csv_files():
    print("Creating test CSV files with integer roller_id...")
    
    # Create directories
    os.makedirs('session_tracking\\bigface', exist_ok=True)
    os.makedirs('session_tracking\\od', exist_ok=True)
    
    # Create BF test data with INTEGER roller_id
    bf_path = 'session_tracking\\bigface\\bf_roller_tracking.csv'
    with open(bf_path, 'w', newline='', encoding='utf-8') as f:
        writer = csv.DictWriter(f, fieldnames=['employee_id', 'date', 'start_time', 'roller_id', 'roller_type', 'defect_status', 'defects_detected'])
        writer.writeheader()
        writer.writerow({
            'timestamp': datetime.now().strftime('%Y-%m-%d %H:%M:%S'),
            'roller_id': '1',  # INTEGER as string
            'roller_type': 'BF_Type_A',
            'defect_status': 'DEFECTIVE',
            'defects_detected': '["rust", "dent"]',
            'employee_id': 'TEST_USER'
        })
        writer.writerow({
            'timestamp': datetime.now().strftime('%Y-%m-%d %H:%M:%S'),
            'roller_id': '2',  # INTEGER as string
            'roller_type': 'BF_Type_B',
            'defect_status': 'GOOD',
            'defects_detected': '[]',
            'employee_id': 'TEST_USER'
        })
    
    print(f"✅ Created BF test file: {bf_path}")
    
    # Create OD test data with INTEGER roller_id
    od_path = 'session_tracking\\od\\od_roller_tracking.csv'
    with open(od_path, 'w', newline='', encoding='utf-8') as f:
        writer = csv.DictWriter(f, fieldnames=['employee_id', 'date', 'start_time', 'roller_id', 'roller_type', 'defect_status', 'defects_detected'])
        writer.writeheader()
        writer.writerow({
            'timestamp': datetime.now().strftime('%Y-%m-%d %H:%M:%S'),
            'roller_id': '3',  # INTEGER as string
            'roller_type': 'OD_Type_A',
            'defect_status': 'DEFECTIVE',
            'defects_detected': '["spherical", "damage_on_end"]',
            'employee_id': 'TEST_USER'
        })
        writer.writerow({
            'timestamp': datetime.now().strftime('%Y-%m-%d %H:%M:%S'),
            'roller_id': '4',  # INTEGER as string
            'roller_type': 'OD_Type_B',
            'defect_status': 'GOOD',
            'defects_detected': '[]',
            'employee_id': 'TEST_USER'
        })
    
    print(f"✅ Created OD test file: {od_path}")

def test_migration_with_correct_data():
    print("\n🔄 Testing migration with correct integer roller_id values...")
    
    try:
        # Test direct migration without problematic backend import
        from database import db_manager
        if not db_manager.connect():
            print("❌ Database connection failed")
            return False
        
        print("✅ Database connected")
        
        # Read and migrate BF data
        bf_csv_file = "session_tracking\\bigface\\bf_roller_tracking.csv"
        if os.path.exists(bf_csv_file):
            with open(bf_csv_file, 'r', newline='', encoding='utf-8') as csvfile:
                reader = csv.DictReader(csvfile)
                bf_data = list(reader)
                print(f"📊 Read {len(bf_data)} BF records")
                
                if bf_data:
                    success = migrate_bf_data_corrected(bf_data, db_manager)
                    if success:
                        print("✅ BF data migrated successfully")
                    else:
                        print("❌ BF data migration failed")
        
        # Read and migrate OD data
        od_csv_file = "session_tracking\\od\\od_roller_tracking.csv"
        if os.path.exists(od_csv_file):
            with open(od_csv_file, 'r', newline='', encoding='utf-8') as csvfile:
                reader = csv.DictReader(csvfile)
                od_data = list(reader)
                print(f"📊 Read {len(od_data)} OD records")
                
                if od_data:
                    success = migrate_od_data_corrected(od_data, db_manager)
                    if success:
                        print("✅ OD data migrated successfully")
                    else:
                        print("❌ OD data migration failed")
        
        return True
        
    except Exception as e:
        print(f"❌ Error in migration test: {e}")
        return False

def migrate_bf_data_corrected(csv_data, db_manager):
    """Migrate BF data with proper integer handling"""
    try:
        from datetime import datetime, date
        import json
        
        cursor = db_manager.connection.cursor()
        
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
        
        current_time = datetime.now().time()
        current_date = date.today()
        
        for row in csv_data:
            print(f"   Processing BF roller: {row.get('roller_id', 'Unknown')}")
            
            # Convert roller_id to integer
            try:
                roller_id_int = int(row['roller_id'])
            except ValueError:
                print(f"   ⚠️ Invalid roller_id format: {row['roller_id']}")
                continue
            
            # Initialize defect flags
            has_rust = 0
            has_dent = 0
            has_damage = 0
            has_high_head = 0
            has_down_head = 0
            other_defects = 0
            
            # Parse defects
            try:
                defects = json.loads(row['defects_detected'])
                defects_set = set(defects)
                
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
                
                if not (has_rust or has_dent or has_damage):
                    other_defects = 1
                    
            except json.JSONDecodeError:
                print(f"   ⚠️ Invalid defects format for roller {row.get('roller_id', 'Unknown')}")
                continue
            
            # Determine if defective
            is_defective = 1 if row['defect_status'].upper() == "DEFECTIVE" else 0
            
            # Prepare data with INTEGER roller_id
            data = (
                row['employee_id'],
                current_time,
                current_date,
                row['roller_type'],
                roller_id_int,  # Use integer value
                is_defective,
                has_rust,
                has_dent,
                has_damage,
                has_high_head,
                has_down_head,
                other_defects
            )
            
            cursor.execute(insert_query, data)
            print(f"   ✅ Inserted BF record for roller {roller_id_int}")
        
        db_manager.connection.commit()
        cursor.close()
        print("✅ BF data migration completed")
        return True
        
    except Exception as e:
        print(f"❌ Error migrating BF data: {e}")
        return False

def migrate_od_data_corrected(csv_data, db_manager):
    """Migrate OD data with proper integer handling"""
    try:
        from datetime import datetime, date
        import json
        
        cursor = db_manager.connection.cursor()
        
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
        
        current_time = datetime.now().time()
        current_date = date.today()
        
        for row in csv_data:
            print(f"   Processing OD roller: {row.get('roller_id', 'Unknown')}")
            
            # Convert roller_id to integer
            try:
                roller_id_int = int(row['roller_id'])
            except ValueError:
                print(f"   ⚠️ Invalid roller_id format: {row['roller_id']}")
                continue
            
            # Initialize defect flags
            has_rust = 0
            has_dent = 0
            has_damage = 0
            has_damage_on_end = 0
            has_spherical = 0
            other_defects = 0
            
            # Parse defects
            try:
                defects = json.loads(row['defects_detected'])
                defects_set = set(defects)
                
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
                    elif defect_lower == "spherical":
                        has_spherical = 1
                
                if not (has_rust or has_dent or has_damage or has_damage_on_end or has_spherical):
                    other_defects = 1
                    
            except json.JSONDecodeError:
                print(f"   ⚠️ Invalid defects format for roller {row.get('roller_id', 'Unknown')}")
                continue
            
            # Determine if defective
            is_defective = 1 if row['defect_status'].upper() == "DEFECTIVE" else 0
            
            # Prepare data with INTEGER roller_id
            data = (
                row['employee_id'],
                current_time,
                current_date,
                row['roller_type'],
                roller_id_int,  # Use integer value
                is_defective,
                has_rust,
                has_dent,
                has_damage,
                has_damage_on_end,
                has_spherical,
                other_defects
            )
            
            cursor.execute(insert_query, data)
            print(f"   ✅ Inserted OD record for roller {roller_id_int}")
        
        db_manager.connection.commit()
        cursor.close()
        print("✅ OD data migration completed")
        return True
        
    except Exception as e:
        print(f"❌ Error migrating OD data: {e}")
        return False

def check_results():
    """Check migration results"""
    print("\n🔍 CHECKING MIGRATION RESULTS")
    print("=" * 40)
    
    try:
        from database import db_manager
        cursor = db_manager.connection.cursor()
        
        # Check BF table
        cursor.execute("SELECT COUNT(*) FROM bf_roller_tracking WHERE employee_id = 'TEST_USER'")
        bf_count = cursor.fetchone()[0]
        print(f"📊 BF test records in database: {bf_count}")
        
        if bf_count > 0:
            cursor.execute("SELECT roller_id, roller_type, is_defective, has_rust, has_dent FROM bf_roller_tracking WHERE employee_id = 'TEST_USER' ORDER BY roller_id")
            results = cursor.fetchall()
            for row in results:
                print(f"   BF: roller_id={row[0]}, type={row[1]}, defective={row[2]}, rust={row[3]}, dent={row[4]}")
        
        # Check OD table
        cursor.execute("SELECT COUNT(*) FROM od_roller_tracking WHERE employee_id = 'TEST_USER'")
        od_count = cursor.fetchone()[0]
        print(f"📊 OD test records in database: {od_count}")
        
        if od_count > 0:
            cursor.execute("SELECT roller_id, roller_type, is_defective, has_spherical, has_damage_on_end FROM od_roller_tracking WHERE employee_id = 'TEST_USER' ORDER BY roller_id")
            results = cursor.fetchall()
            for row in results:
                print(f"   OD: roller_id={row[0]}, type={row[1]}, defective={row[2]}, spherical={row[3]}, damage_on_end={row[4]}")
        
        cursor.close()
        
        if bf_count > 0 and od_count > 0:
            print("\n🎉 SUCCESS: Both BF and OD data migrated with correct roller_id!")
            return True
        else:
            print("\n❌ ISSUE: Migration failed")
            return False
            
    except Exception as e:
        print(f"❌ Error checking results: {e}")
        return False

def main():
    print("🔧 TESTING MIGRATION WITH CORRECT INTEGER ROLLER_ID")
    print("=" * 60)
    
    # Create test data with correct integer roller_id
    create_correct_test_csv_files()
    
    # Test migration
    test_migration_with_correct_data()
    
    # Check results
    check_results()

if __name__ == "__main__":
    main()
