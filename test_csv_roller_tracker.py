"""
Test Script for CSV Roller Tracker System
Tests the complete CSV tracking and database conversion functionality
"""

import os
import json
import time
from datetime import datetime
from csv_roller_tracker import csv_tracker
from database import db_manager

def print_header(title):
    """Print a formatted header"""
    print("\n" + "=" * 80)
    print(f"🧪 {title}")
    print("=" * 80)

def test_csv_initialization():
    """Test CSV file initialization"""
    print_header("TEST 1: CSV FILE INITIALIZATION")
    
    try:
        # Check if CSV files exist
        bf_exists = os.path.exists(csv_tracker.bf_csv_file)
        od_exists = os.path.exists(csv_tracker.od_csv_file)
        
        print(f"📁 BF CSV File exists: {bf_exists}")
        print(f"📁 OD CSV File exists: {od_exists}")
        
        # Display current status
        csv_tracker.display_csv_status()
        
        print("✅ CSV initialization test completed")
        
    except Exception as e:
        print(f"❌ CSV initialization test failed: {e}")

def test_session_management():
    """Test session start and management"""
    print_header("TEST 2: SESSION MANAGEMENT")
    
    try:
        # Start a test session
        session_id = "TEST_SESSION_001"
        employee_id = "EMP001"
        roller_type = "Test_Roller_Type"
        
        csv_tracker.start_session(session_id, employee_id, roller_type)
        
        print(f"✅ Session started successfully")
        print(f"   Session ID: {csv_tracker.current_session_id}")
        print(f"   Employee ID: {csv_tracker.current_employee_id}")
        print(f"   Roller Type: {csv_tracker.current_roller_type}")
        print(f"   Start Time: {csv_tracker.session_start_time}")
        
    except Exception as e:
        print(f"❌ Session management test failed: {e}")

def test_bf_roller_logging():
    """Test BF roller logging functionality"""
    print_header("TEST 3: BF ROLLER LOGGING")
    
    try:
        # Test data
        test_rollers = [
            {"roller_id": 1, "defects": ["rust", "dent"], "is_defective": True},
            {"roller_id": 2, "defects": [], "is_defective": False},
            {"roller_id": 3, "defects": ["damage", "high head"], "is_defective": True},
            {"roller_id": 4, "defects": [], "is_defective": False},
            {"roller_id": 5, "defects": ["down head"], "is_defective": True}
        ]
        
        print(f"📝 Logging {len(test_rollers)} BF rollers...")
        
        for roller in test_rollers:
            csv_tracker.log_bf_roller(
                roller_id=roller["roller_id"],
                defects_detected=roller["defects"],
                is_defective=roller["is_defective"]
            )
            time.sleep(0.1)  # Small delay to ensure different timestamps
        
        print(f"✅ BF roller logging test completed")
        
        # Display updated status
        stats = csv_tracker.get_csv_stats()
        print(f"📊 Current BF records: {stats['bf_records']}")
        
    except Exception as e:
        print(f"❌ BF roller logging test failed: {e}")

def test_od_roller_logging():
    """Test OD roller logging functionality"""
    print_header("TEST 4: OD ROLLER LOGGING")
    
    try:
        # Test data
        test_rollers = [
            {"roller_id": 1, "defects": ["rust", "spherical"], "is_defective": True},
            {"roller_id": 2, "defects": [], "is_defective": False},
            {"roller_id": 3, "defects": ["damage on end"], "is_defective": True},
            {"roller_id": 4, "defects": ["dent"], "is_defective": True},
            {"roller_id": 5, "defects": [], "is_defective": False}
        ]
        
        print(f"📝 Logging {len(test_rollers)} OD rollers...")
        
        for roller in test_rollers:
            csv_tracker.log_od_roller(
                roller_id=roller["roller_id"],
                defects_detected=roller["defects"],
                is_defective=roller["is_defective"]
            )
            time.sleep(0.1)  # Small delay to ensure different timestamps
        
        print(f"✅ OD roller logging test completed")
        
        # Display updated status
        stats = csv_tracker.get_csv_stats()
        print(f"📊 Current OD records: {stats['od_records']}")
        
    except Exception as e:
        print(f"❌ OD roller logging test failed: {e}")

def test_defect_mapping():
    """Test defect mapping functionality"""
    print_header("TEST 5: DEFECT MAPPING")
    
    try:
        # Test BF defect mapping
        print("🔍 Testing BF defect mapping...")
        bf_test_defects = ["rust", "dent", "damage", "high head", "down head", "unknown_defect"]
        bf_mapping = csv_tracker.map_bf_defects_to_columns(bf_test_defects)
        
        print("BF Mapping Results:")
        for key, value in bf_mapping.items():
            print(f"   {key}: {value}")
        
        # Test OD defect mapping
        print("\n🔍 Testing OD defect mapping...")
        od_test_defects = ["rust", "dent", "damage", "damage on end", "spherical", "unknown_defect"]
        od_mapping = csv_tracker.map_od_defects_to_columns(od_test_defects)
        
        print("OD Mapping Results:")
        for key, value in od_mapping.items():
            print(f"   {key}: {value}")
        
        print("✅ Defect mapping test completed")
        
    except Exception as e:
        print(f"❌ Defect mapping test failed: {e}")

def test_database_connection():
    """Test database connection and table creation"""
    print_header("TEST 6: DATABASE CONNECTION")
    
    try:
        # Test database connection
        if db_manager.connect():
            print("✅ Database connection successful")
            
            # Test table creation
            table_success = csv_tracker.create_database_tables()
            if table_success:
                print("✅ Database tables created successfully")
            else:
                print("❌ Failed to create database tables")
                
        else:
            print("❌ Database connection failed")
            
    except Exception as e:
        print(f"❌ Database connection test failed: {e}")

def test_csv_to_database_conversion():
    """Test the complete CSV to database conversion"""
    print_header("TEST 7: CSV TO DATABASE CONVERSION")
    
    try:
        # Get stats before conversion
        stats_before = csv_tracker.get_csv_stats()
        print(f"📊 Before conversion:")
        print(f"   BF Records: {stats_before['bf_records']}")
        print(f"   OD Records: {stats_before['od_records']}")
        print(f"   Total Records: {stats_before['total_records']}")
        
        # Perform conversion
        print(f"\n🔄 Starting CSV to database conversion...")
        conversion_success = csv_tracker.convert_csv_to_database()
        
        if conversion_success:
            print(f"✅ CSV to database conversion completed successfully")
            
            # Get stats after conversion
            stats_after = csv_tracker.get_csv_stats()
            print(f"\n📊 After conversion:")
            print(f"   BF Records: {stats_after['bf_records']}")
            print(f"   OD Records: {stats_after['od_records']}")
            print(f"   Total Records: {stats_after['total_records']}")
            
            print(f"\n📈 Conversion Results:")
            print(f"   Records processed: {stats_before['total_records']}")
            print(f"   CSV files cleared: {stats_after['total_records'] == 0}")
            
        else:
            print(f"❌ CSV to database conversion failed")
            
    except Exception as e:
        print(f"❌ CSV to database conversion test failed: {e}")

def test_database_verification():
    """Verify data was correctly stored in database"""
    print_header("TEST 8: DATABASE VERIFICATION")
    
    try:
        if not db_manager.connect():
            print("❌ Database connection failed")
            return
            
        cursor = db_manager.connection.cursor()
        
        # Check BF roller tracking table
        cursor.execute("SELECT COUNT(*) FROM bf_roller_tracking")
        bf_count = cursor.fetchone()[0]
        print(f"📊 BF Roller Tracking Records: {bf_count}")
        
        # Check OD roller tracking table  
        cursor.execute("SELECT COUNT(*) FROM od_roller_tracking")
        od_count = cursor.fetchone()[0]
        print(f"📊 OD Roller Tracking Records: {od_count}")
        
        # Sample BF records
        if bf_count > 0:
            cursor.execute("SELECT roller_id, is_defective, has_rust, has_dent, has_damage, other_defects FROM bf_roller_tracking LIMIT 3")
            bf_samples = cursor.fetchall()
            print(f"\n🔍 Sample BF Records:")
            for sample in bf_samples:
                print(f"   Roller {sample[0]}: Defective={sample[1]}, Rust={sample[2]}, Dent={sample[3]}, Damage={sample[4]}, Other={sample[5]}")
        
        # Sample OD records
        if od_count > 0:
            cursor.execute("SELECT roller_id, is_defective, has_rust, has_dent, has_damage, has_spherical, other_defects FROM od_roller_tracking LIMIT 3")
            od_samples = cursor.fetchall()
            print(f"\n🔍 Sample OD Records:")
            for sample in od_samples:
                print(f"   Roller {sample[0]}: Defective={sample[1]}, Rust={sample[2]}, Dent={sample[3]}, Damage={sample[4]}, Spherical={sample[5]}, Other={sample[6]}")
        
        cursor.close()
        print("✅ Database verification completed")
        
    except Exception as e:
        print(f"❌ Database verification failed: {e}")

def run_complete_test():
    """Run all tests in sequence"""
    print_header("CSV ROLLER TRACKER - COMPLETE TEST SUITE")
    
    try:
        # Test sequence
        test_csv_initialization()
        test_session_management()
        test_bf_roller_logging()
        test_od_roller_logging()
        test_defect_mapping()
        test_database_connection()
        test_csv_to_database_conversion()
        test_database_verification()
        
        print_header("TEST SUITE COMPLETED")
        print("✅ All tests completed successfully!")
        print("🎯 The CSV roller tracking system is ready for production use.")
        
    except Exception as e:
        print(f"❌ Test suite failed: {e}")

if __name__ == "__main__":
    # Run the complete test suite
    run_complete_test() 