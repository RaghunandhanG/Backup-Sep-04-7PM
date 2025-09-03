#!/usr/bin/env python3
"""
CSV Database Integration Test Script
===================================

This script tests the CSV to database integration to ensure everything works correctly.

Usage:
    python test_csv_integration.py
"""

import os
import csv
import json
from datetime import datetime
from csv_database_integration import CSVDatabaseIntegrator
from database import DatabaseManager

def create_test_data():
    """Create sample test data in CSV files"""
    print("🧪 Creating test data...")
    
    # Create test OD defects data
    od_test_data = [
        ["999", "Defective", "Rejected", "{'defect': True, 'defect_names': ['No defect', 'rust', 'dent', 'damage']}"],
        ["998", "No Defect", "Accepted", "{'defect': False, 'defect_names': ['No defect']}"]
    ]
    
    with open("test_od_defects_log.csv", 'w', newline='') as file:
        writer = csv.writer(file)
        writer.writerow(["roller_id", "defect_status", "plc_status", "od_dictionary"])
        writer.writerows(od_test_data)
    
    # Create test BigFace defects data
    bf_test_data = [
        ["999", "Defective", "Rejected"],
        ["998", "No Defect", "Accepted"]
    ]
    
    with open("test_bigface_defects_log.csv", 'w', newline='') as file:
        writer = csv.writer(file)
        writer.writerow(["roller_id", "defect_status", "plc_status"])
        writer.writerows(bf_test_data)
    
    # Create test session data
    session_data = [
        ["test-session-001", "2024-01-01 10:00:00", "2024-01-01 10:30:00", "10", "8", "2", "1", "1", "0", "0", "0", "0", "0"]
    ]
    
    with open("test_od_inspection_sessions.csv", 'w', newline='') as file:
        writer = csv.writer(file)
        writer.writerows(session_data)
    
    with open("test_bf_inspection_sessions.csv", 'w', newline='') as file:
        writer = csv.writer(file)
        # BF has fewer columns
        bf_session_data = [
            ["test-session-001", "2024-01-01 10:00:00", "2024-01-01 10:30:00", "10", "8", "2", "1", "1", "0", "0"]
        ]
        writer.writerows(bf_session_data)
    
    print("✅ Test data created")

def test_database_connection():
    """Test database connectivity"""
    print("\n🔍 Testing database connection...")
    
    db_manager = DatabaseManager()
    if db_manager.connect():
        print("✅ Database connection successful")
        db_manager.disconnect()
        return True
    else:
        print("❌ Database connection failed")
        return False

def test_integration():
    """Test the CSV integration"""
    print("\n🔄 Testing CSV integration...")
    
    # Create integrator with test files
    integrator = CSVDatabaseIntegrator()
    
    # Temporarily modify file paths for testing
    original_files = integrator.csv_files.copy()
    integrator.csv_files = {
        'od_defects_log': 'test_od_defects_log.csv',
        'bf_defects_log': 'test_bigface_defects_log.csv',
        'od_sessions': 'test_od_inspection_sessions.csv',
        'bf_sessions': 'test_bf_inspection_sessions.csv',
        'od_predictions': 'test_od_predictions.csv',
        'bf_predictions': 'test_bf_predictions.csv'
    }
    
    # Run sync
    success = integrator.run_full_sync()
    
    # Restore original file paths
    integrator.csv_files = original_files
    
    return success

def verify_data_in_database():
    """Verify that test data was inserted into database"""
    print("\n✅ Verifying data in database...")
    
    db_manager = DatabaseManager()
    if not db_manager.connect():
        print("❌ Cannot connect to database for verification")
        return False
    
    try:
        cursor = db_manager.connection.cursor()
        
        # Check if test defect data exists
        cursor.execute("SELECT COUNT(*) FROM od_defect_details WHERE roller_id IN (998, 999)")
        od_count = cursor.fetchone()[0]
        print(f"📊 Found {od_count} OD defect records")
        
        cursor.execute("SELECT COUNT(*) FROM bf_defect_details WHERE roller_id IN (998, 999)")
        bf_count = cursor.fetchone()[0]
        print(f"📊 Found {bf_count} BigFace defect records")
        
        # Check session data
        cursor.execute("SELECT COUNT(*) FROM od_inspection_sessions WHERE session_id = 'test-session-001'")
        od_session_count = cursor.fetchone()[0]
        print(f"📊 Found {od_session_count} OD session records")
        
        cursor.execute("SELECT COUNT(*) FROM bf_inspection_sessions WHERE session_id = 'test-session-001'")
        bf_session_count = cursor.fetchone()[0]
        print(f"📊 Found {bf_session_count} BigFace session records")
        
        cursor.close()
        
        if od_count > 0 and bf_count > 0:
            print("✅ Data verification successful")
            return True
        else:
            print("❌ Data verification failed - no records found")
            return False
    
    except Exception as e:
        print(f"❌ Error during verification: {e}")
        return False
    
    finally:
        db_manager.disconnect()

def cleanup_test_data():
    """Clean up test files and database records"""
    print("\n🧹 Cleaning up test data...")
    
    # Remove test CSV files
    test_files = [
        "test_od_defects_log.csv",
        "test_bigface_defects_log.csv", 
        "test_od_inspection_sessions.csv",
        "test_bf_inspection_sessions.csv",
        "test_od_predictions.csv",
        "test_bf_predictions.csv"
    ]
    
    for file in test_files:
        if os.path.exists(file):
            os.remove(file)
            print(f"🗑️ Removed {file}")
    
    # Clean up database test records
    db_manager = DatabaseManager()
    if db_manager.connect():
        try:
            cursor = db_manager.connection.cursor()
            
            # Remove test records
            cursor.execute("DELETE FROM od_defect_details WHERE roller_id IN (998, 999)")
            cursor.execute("DELETE FROM bf_defect_details WHERE roller_id IN (998, 999)")
            cursor.execute("DELETE FROM od_inspection_sessions WHERE session_id = 'test-session-001'")
            cursor.execute("DELETE FROM bf_inspection_sessions WHERE session_id = 'test-session-001'")
            
            db_manager.connection.commit()
            cursor.close()
            print("🗑️ Removed test database records")
            
        except Exception as e:
            print(f"⚠️ Error cleaning database: {e}")
        
        finally:
            db_manager.disconnect()
    
    print("✅ Cleanup completed")

def run_full_test():
    """Run complete integration test"""
    print("=" * 60)
    print("CSV Database Integration Test")
    print("=" * 60)
    print(f"⏰ Test started at: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    
    try:
        # Step 1: Test database connection
        if not test_database_connection():
            print("❌ Test failed: Cannot connect to database")
            return False
        
        # Step 2: Create test data
        create_test_data()
        
        # Step 3: Test integration
        if not test_integration():
            print("❌ Test failed: Integration error")
            cleanup_test_data()
            return False
        
        # Step 4: Verify data
        if not verify_data_in_database():
            print("❌ Test failed: Data verification error")
            cleanup_test_data()
            return False
        
        # Step 5: Clean up
        cleanup_test_data()
        
        print("\n🎉 All tests passed! Integration is working correctly.")
        return True
    
    except Exception as e:
        print(f"\n❌ Test failed with exception: {e}")
        cleanup_test_data()
        return False

def main():
    """Main test function"""
    success = run_full_test()
    
    if success:
        print("\n✅ CSV Database Integration is ready to use!")
        print("\nNext steps:")
        print("1. Run 'python csv_database_integration.py' to sync existing CSV data")
        print("2. Run 'python csv_database_integration.py --monitor' for continuous monitoring")
        print("3. Your inspection system will now automatically sync data to database")
    else:
        print("\n❌ Integration test failed. Please check your database configuration.")

if __name__ == "__main__":
    main() 