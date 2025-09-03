#!/usr/bin/env python3
"""
Direct test of the migration function without full backend import
"""

import sys
import os

def test_direct_migration():
    print("🔍 TESTING DIRECT MIGRATION APPROACH")
    print("=" * 50)
    
    # Let's try to run the migration logic directly without importing backend
    try:
        # Import only what we need
        import csv
        from datetime import datetime, date
        
        print("✅ Basic imports successful")
        
        # Import database manager
        from database import db_manager
        
        if not db_manager.connection or not db_manager.connection.is_connected():
            if not db_manager.connect():
                print("❌ Database connection failed")
                return False
        
        print("✅ Database connection successful")
        
        # Read CSV files directly
        bf_csv_file = "session_tracking\\bigface\\bf_roller_tracking.csv"
        od_csv_file = "session_tracking\\od\\od_roller_tracking.csv"
        
        if os.path.exists(bf_csv_file):
            with open(bf_csv_file, 'r', newline='', encoding='utf-8') as csvfile:
                reader = csv.DictReader(csvfile)
                bf_csv_data = list(reader)
                print(f"✅ Read {len(bf_csv_data)} BF records from CSV")
        else:
            bf_csv_data = []
            print("ℹ️ No BF CSV file found")
        
        if os.path.exists(od_csv_file):
            with open(od_csv_file, 'r', newline='', encoding='utf-8') as csvfile:
                reader = csv.DictReader(csvfile)
                od_csv_data = list(reader)
                print(f"✅ Read {len(od_csv_data)} OD records from CSV")
        else:
            od_csv_data = []
            print("ℹ️ No OD CSV file found")
        
        # Now let's manually implement the migration logic
        if bf_csv_data:
            print("🔄 Processing BF data...")
            success = migrate_bf_data_directly(bf_csv_data, db_manager)
            if success:
                print("✅ BF data migrated successfully")
            else:
                print("❌ BF data migration failed")
        
        if od_csv_data:
            print("🔄 Processing OD data...")
            success = migrate_od_data_directly(od_csv_data, db_manager)
            if success:
                print("✅ OD data migrated successfully")
            else:
                print("❌ OD data migration failed")
        
        return True
        
    except Exception as e:
        print(f"❌ Error in direct migration test: {e}")
        return False

def migrate_bf_data_directly(csv_data, db_manager):
    """Migrate BF data directly to database"""
    try:
        from datetime import datetime, date
        cursor = db_manager.connection.cursor()
        
        # SQL query for inserting BF data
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
            
            # Initialize defect flags
            has_rust = 0
            has_dent = 0
            has_damage = 0
            has_high_head = 0
            has_down_head = 0
            other_defects = 0
            
            # Parse defects
            import json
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
                print(f"   ⚠️ Invalid defects format for {row.get('roller_id', 'Unknown')}")
                continue
            
            # Determine if defective
            is_defective = 1 if row['defect_status'].upper() == "DEFECTIVE" else 0
            
            # Prepare data
            data = (
                row['employee_id'],
                current_time,
                current_date,
                row['roller_type'],
                row['roller_id'],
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
        
        db_manager.connection.commit()
        cursor.close()
        print("✅ BF data migration completed")
        return True
        
    except Exception as e:
        print(f"❌ Error migrating BF data: {e}")
        return False

def migrate_od_data_directly(csv_data, db_manager):
    """Migrate OD data directly to database"""
    try:
        from datetime import datetime, date
        cursor = db_manager.connection.cursor()
        
        # SQL query for inserting OD data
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
            
            # Initialize defect flags
            has_rust = 0
            has_dent = 0
            has_damage = 0
            has_damage_on_end = 0
            has_spherical = 0
            other_defects = 0
            
            # Parse defects
            import json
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
                print(f"   ⚠️ Invalid defects format for {row.get('roller_id', 'Unknown')}")
                continue
            
            # Determine if defective
            is_defective = 1 if row['defect_status'].upper() == "DEFECTIVE" else 0
            
            # Prepare data
            data = (
                row['employee_id'],
                current_time,
                current_date,
                row['roller_type'],
                row['roller_id'],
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
        
        db_manager.connection.commit()
        cursor.close()
        print("✅ OD data migration completed")
        return True
        
    except Exception as e:
        print(f"❌ Error migrating OD data: {e}")
        return False

def check_results():
    """Check if data was migrated to database"""
    print("\n🔍 CHECKING MIGRATION RESULTS")
    print("=" * 40)
    
    try:
        from database import db_manager
        cursor = db_manager.connection.cursor()
        
        # Check BF table
        cursor.execute("SELECT COUNT(*) FROM bf_roller_tracking WHERE roller_id LIKE 'TEST_%'")
        bf_count = cursor.fetchone()[0]
        print(f"📊 BF test records in database: {bf_count}")
        
        if bf_count > 0:
            cursor.execute("SELECT roller_id, roller_type, is_defective, has_rust, has_dent FROM bf_roller_tracking WHERE roller_id LIKE 'TEST_%' LIMIT 3")
            results = cursor.fetchall()
            for row in results:
                print(f"   BF: {row}")
        
        # Check OD table  
        cursor.execute("SELECT COUNT(*) FROM od_roller_tracking WHERE roller_id LIKE 'TEST_%'")
        od_count = cursor.fetchone()[0]
        print(f"📊 OD test records in database: {od_count}")
        
        if od_count > 0:
            cursor.execute("SELECT roller_id, roller_type, is_defective, has_spherical, has_damage_on_end FROM od_roller_tracking WHERE roller_id LIKE 'TEST_%' LIMIT 3")
            results = cursor.fetchall()
            for row in results:
                print(f"   OD: {row}")
        
        cursor.close()
        
        if bf_count > 0 and od_count > 0:
            print("\n🎉 SUCCESS: Both BF and OD data migrated correctly!")
            return True
        else:
            print("\n❌ ISSUE: Not all data was migrated")
            return False
            
    except Exception as e:
        print(f"❌ Error checking results: {e}")
        return False

def main():
    test_direct_migration()
    check_results()

if __name__ == "__main__":
    main()
