"""
Insert sample data for testing diagnosis page improvements
"""

from database import db_manager
from datetime import datetime, timedelta
import random

def insert_test_data():
    """Insert sample test data"""
    print("🔄 Inserting sample test data...")
    try:
        if not db_manager.connection or not db_manager.connection.is_connected():
            if not db_manager.connect():
                return False
        
        cursor = db_manager.connection.cursor()
        
        # Insert sample BF data
        bf_data = [
            ("Type A", "EMP001", "2025-08-15", "2025-08-15 09:00:00", "2025-08-15 09:30:00", 25, 20, 5, 2, 1, 1, 0, 1, 0),
            ("Type B", "EMP002", "2025-08-15", "2025-08-15 10:00:00", "2025-08-15 10:45:00", 30, 28, 2, 1, 0, 0, 1, 0, 0),
            ("Type A", "EMP001", "2025-08-16", "2025-08-16 14:00:00", "2025-08-16 14:30:00", 20, 15, 5, 3, 2, 0, 0, 0, 0),
        ]
        
        for data in bf_data:
            insert_query = """
            INSERT INTO bf_roller_tracking (
                roller_type, employee_id, report_date, start_time, end_time,
                total_inspected, total_accepted, total_rejected,
                total_rust, total_dent, total_damage, total_high_head, total_low_head, others
            ) VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
            """
            cursor.execute(insert_query, data)
        
        # Insert sample OD data (matching times for Overall report)
        od_data = [
            ("Type A", "EMP001", "2025-08-15", "2025-08-15 09:00:00", "2025-08-15 09:30:00", 22, 18, 4, 1, 1, 1, 1, 0, 0),
            ("Type B", "EMP002", "2025-08-15", "2025-08-15 10:00:00", "2025-08-15 10:45:00", 28, 25, 3, 0, 1, 1, 0, 1, 0),
            ("Type A", "EMP001", "2025-08-16", "2025-08-16 14:00:00", "2025-08-16 14:30:00", 18, 12, 6, 2, 2, 1, 1, 0, 0),
        ]
        
        for data in od_data:
            insert_query = """
            INSERT INTO od_roller_tracking (
                roller_type, employee_id, report_date, start_time, end_time,
                total_inspected, total_accepted, total_rejected,
                total_rust, total_dent, total_damage, total_damage_on_end, total_spherical, others
            ) VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
            """
            cursor.execute(insert_query, data)
        
        db_manager.connection.commit()
        cursor.close()
        
        print("✅ Sample test data inserted successfully")
        print("📊 Inserted 3 BF records and 3 OD records with matching times")
        return True
        
    except Exception as e:
        print(f"❌ Error inserting test data: {e}")
        return False

if __name__ == "__main__":
    insert_test_data()
