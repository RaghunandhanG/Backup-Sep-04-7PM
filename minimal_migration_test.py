#!/usr/bin/env python3
"""
Minimal test to isolate the migration issue
"""

def test_database_connection():
    print("Testing database connection...")
    try:
        from database import db_manager
        if db_manager.connect():
            print("✅ Database connected successfully")
            return True
        else:
            print("❌ Database connection failed")
            return False
    except Exception as e:
        print(f"❌ Database connection error: {e}")
        return False

def test_csv_reading():
    print("Testing CSV file reading...")
    import csv
    import os
    
    bf_path = "session_tracking\\bigface\\bf_roller_tracking.csv"
    od_path = "session_tracking\\od\\od_roller_tracking.csv"
    
    if os.path.exists(bf_path):
        print(f"✅ BF CSV file exists: {bf_path}")
        try:
            with open(bf_path, 'r', newline='', encoding='utf-8') as f:
                reader = csv.DictReader(f)
                data = list(reader)
                print(f"   📊 BF CSV has {len(data)} data rows")
                if data:
                    print(f"   📋 First row: {data[0]}")
        except Exception as e:
            print(f"   ❌ Error reading BF CSV: {e}")
    else:
        print(f"❌ BF CSV file not found: {bf_path}")
    
    if os.path.exists(od_path):
        print(f"✅ OD CSV file exists: {od_path}")
        try:
            with open(od_path, 'r', newline='', encoding='utf-8') as f:
                reader = csv.DictReader(f)
                data = list(reader)
                print(f"   📊 OD CSV has {len(data)} data rows")
                if data:
                    print(f"   📋 First row: {data[0]}")
        except Exception as e:
            print(f"   ❌ Error reading OD CSV: {e}")
    else:
        print(f"❌ OD CSV file not found: {od_path}")

def test_migration_functions():
    print("Testing migration functions individually...")
    
    # Test BF migration function
    try:
        from backend import update_roller_tracking_from_csv
        print("✅ BF migration function imported successfully")
    except Exception as e:
        print(f"❌ Error importing BF migration function: {e}")
        return False
    
    # Test OD migration function
    try:
        from backend import update_od_roller_tracking_from_csv
        print("✅ OD migration function imported successfully")
    except Exception as e:
        print(f"❌ Error importing OD migration function: {e}")
        return False
    
    return True

def main():
    print("🔍 MINIMAL MIGRATION ISSUE DIAGNOSTIC")
    print("=" * 50)
    
    # Test 1: Database connection
    db_ok = test_database_connection()
    
    # Test 2: CSV file reading
    test_csv_reading()
    
    # Test 3: Function imports
    functions_ok = test_migration_functions()
    
    if db_ok and functions_ok:
        print("\n✅ Basic components are working")
        print("🔍 The issue might be in the migration function logic")
        print("💡 Try running the migration with verbose logging")
    else:
        print("\n❌ Found basic issues that need to be fixed first")

if __name__ == "__main__":
    main()
