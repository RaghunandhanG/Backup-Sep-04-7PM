"""
Sample data insertion script for testing the improved diagnosis page
Inserts test data into bf_roller_tracking and od_roller_tracking tables
"""

from database import db_manager
from datetime import datetime, timedelta
import random

def insert_sample_bf_data():
    """Insert sample BF roller tracking data"""
    print("🔄 Inserting sample BF data...")
    try:
        if not db_manager.connection or not db_manager.connection.is_connected():
            if not db_manager.connect():
                return False
        
        cursor = db_manager.connection.cursor()
        
        # Sample data for the last 7 days
        base_date = datetime.now() - timedelta(days=7)
        roller_types = ["Type A", "Type B", "Type C"]
        employees = ["EMP001", "EMP002", "EMP003"]
        
        for day in range(7):
            current_date = base_date + timedelta(days=day)
            
            for _ in range(3):  # 3 records per day
                roller_type = random.choice(roller_types)
                employee_id = random.choice(employees)
                
                # Generate random times
                hour = random.randint(8, 17)
                start_minute = random.randint(0, 59)
                end_minute = random.randint(start_minute + 10, 59)
                
                start_time = current_date.replace(hour=hour, minute=start_minute, second=0)
                end_time = current_date.replace(hour=hour, minute=end_minute, second=0)
                
                # Generate random inspection data
                total_inspected = random.randint(10, 50)
                total_accepted = random.randint(int(total_inspected * 0.7), total_inspected)
                total_rejected = total_inspected - total_accepted
                
                # Generate random defect counts
                total_rust = random.randint(0, 5)
                total_dent = random.randint(0, 3)
                total_damage = random.randint(0, 4)
                total_high_head = random.randint(0, 2)
                total_low_head = random.randint(0, 2)
                others = random.randint(0, 1)
                
                insert_query = """
                INSERT INTO bf_roller_tracking (
                    roller_type, employee_id, report_date, start_time, end_time,
                    total_inspected, total_accepted, total_rejected,
                    total_rust, total_dent, total_damage, total_high_head, total_low_head, others
                ) VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
                """
                
                cursor.execute(insert_query, (
                    roller_type, employee_id, current_date.date(), start_time, end_time,
                    total_inspected, total_accepted, total_rejected,
                    total_rust, total_dent, total_damage, total_high_head, total_low_head, others
                ))
        
        db_manager.connection.commit()
        cursor.close()
        
        print("✅ Sample BF data inserted successfully")
        return True
        
    except Exception as e:
        print(f"❌ Error inserting sample BF data: {e}")
        return False

def insert_sample_od_data():
    """Insert sample OD roller tracking data"""
    print("🔄 Inserting sample OD data...")
    try:
        if not db_manager.connection or not db_manager.connection.is_connected():
            if not db_manager.connect():
                return False
        
        cursor = db_manager.connection.cursor()
        
        # Sample data for the last 7 days
        base_date = datetime.now() - timedelta(days=7)
        roller_types = ["Type A", "Type B", "Type C"]
        employees = ["EMP001", "EMP002", "EMP003"]
        
        for day in range(7):
            current_date = base_date + timedelta(days=day)
            
            for _ in range(3):  # 3 records per day
                roller_type = random.choice(roller_types)
                employee_id = random.choice(employees)
                
                # Generate random times
                hour = random.randint(8, 17)
                start_minute = random.randint(0, 59)
                end_minute = random.randint(start_minute + 10, 59)
                
                start_time = current_date.replace(hour=hour, minute=start_minute, second=0)
                end_time = current_date.replace(hour=hour, minute=end_minute, second=0)
                
                # Generate random inspection data
                total_inspected = random.randint(15, 45)
                total_accepted = random.randint(int(total_inspected * 0.6), total_inspected)
                total_rejected = total_inspected - total_accepted
                
                # Generate random defect counts
                total_rust = random.randint(0, 4)
                total_dent = random.randint(0, 3)
                total_damage = random.randint(0, 3)
                total_damage_on_end = random.randint(0, 2)
                total_spherical = random.randint(0, 2)
                others = random.randint(0, 1)
                
                insert_query = """
                INSERT INTO od_roller_tracking (
                    roller_type, employee_id, report_date, start_time, end_time,
                    total_inspected, total_accepted, total_rejected,
                    total_rust, total_dent, total_damage, total_damage_on_end, total_spherical, others
                ) VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
                """
                
                cursor.execute(insert_query, (
                    roller_type, employee_id, current_date.date(), start_time, end_time,
                    total_inspected, total_accepted, total_rejected,
                    total_rust, total_dent, total_damage, total_damage_on_end, total_spherical, others
                ))
        
        db_manager.connection.commit()
        cursor.close()
        
        print("✅ Sample OD data inserted successfully")
        return True
        
    except Exception as e:
        print(f"❌ Error inserting sample OD data: {e}")
        return False

def clear_sample_data():
    """Clear all sample data from tracking tables"""
    print("🔄 Clearing sample data...")
    try:
        if not db_manager.connection or not db_manager.connection.is_connected():
            if not db_manager.connect():
                return False
        
        cursor = db_manager.connection.cursor()
        
        cursor.execute("DELETE FROM bf_roller_tracking")
        cursor.execute("DELETE FROM od_roller_tracking")
        
        db_manager.connection.commit()
        cursor.close()
        
        print("✅ Sample data cleared successfully")
        return True
        
    except Exception as e:
        print(f"❌ Error clearing sample data: {e}")
        return False

def main():
    """Main function"""
    print("🚀 Sample Data Management for Diagnosis Page Testing")
    print("=" * 60)
    
    choice = input("Choose action: (1) Insert Sample Data, (2) Clear Sample Data, (3) Exit: ")
    
    if choice == "1":
        print("📝 Inserting sample data...")
        bf_success = insert_sample_bf_data()
        od_success = insert_sample_od_data()
        
        if bf_success and od_success:
            print("✅ All sample data inserted successfully!")
            print("📊 You can now test the diagnosis page with this data.")
        else:
            print("❌ Some data insertion failed.")
    
    elif choice == "2":
        confirm = input("⚠️ This will delete all data in tracking tables. Confirm? (y/N): ")
        if confirm.lower() == 'y':
            if clear_sample_data():
                print("✅ Sample data cleared successfully!")
            else:
                print("❌ Failed to clear sample data.")
        else:
            print("ℹ️ Operation cancelled.")
    
    elif choice == "3":
        print("👋 Goodbye!")
    
    else:
        print("❌ Invalid choice.")

if __name__ == "__main__":
    main()
