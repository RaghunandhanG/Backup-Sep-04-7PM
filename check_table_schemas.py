#!/usr/bin/env python3
"""
Check database table schemas
"""

def check_table_schemas():
    try:
        from database import db_manager
        db_manager.connect()
        cursor = db_manager.connection.cursor()
        
        print("BF table schema:")
        cursor.execute('DESCRIBE bf_roller_tracking')
        for row in cursor.fetchall():
            print(f"  {row}")
        
        print("\nOD table schema:")
        cursor.execute('DESCRIBE od_roller_tracking')
        for row in cursor.fetchall():
            print(f"  {row}")
        
        cursor.close()
        
    except Exception as e:
        print(f"Error: {e}")

if __name__ == "__main__":
    check_table_schemas()
