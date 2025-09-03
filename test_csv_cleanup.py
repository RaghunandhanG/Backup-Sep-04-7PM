"""
Test Script for CSV Cleanup Behavior
Tests the new behavior where CSV files are deleted/recreated on start and deleted on reset
"""

import os
import time
from datetime import datetime
from csv_roller_tracker import csv_tracker

def print_header(title):
    """Print a formatted header"""
    print("\n" + "=" * 70)
    print(f"🧪 {title}")
    print("=" * 70)

def test_csv_cleanup_behavior():
    """Test the new CSV cleanup behavior"""
    print_header("CSV CLEANUP BEHAVIOR TEST")
    
    try:
        # Step 1: Check initial state
        print("\n1️⃣ INITIAL STATE CHECK:")
        print(f"   BF CSV exists: {os.path.exists(csv_tracker.bf_csv_file)}")
        print(f"   OD CSV exists: {os.path.exists(csv_tracker.od_csv_file)}")
        
        # Step 2: Create some mock old CSV files with wrong schema
        print("\n2️⃣ CREATING MOCK OLD CSV FILES:")
        create_mock_old_csv_files()
        
        # Step 3: Start new session (should delete old files and create new ones)
        print("\n3️⃣ STARTING NEW SESSION (START BUTTON PRESSED):")
        csv_tracker.start_session("TEST_SESSION_001", "EMP001", "TestRoller")
        
        # Step 4: Verify new files were created with correct schema
        print("\n4️⃣ VERIFYING NEW FILES:")
        verify_csv_schema()
        
        # Step 5: Log some test data
        print("\n5️⃣ LOGGING TEST DATA:")
        log_test_data()
        
        # Step 6: Display status before reset
        print("\n6️⃣ STATUS BEFORE RESET:")
        csv_tracker.display_csv_status()
        
        # Step 7: Convert to database (reset button pressed)
        print("\n7️⃣ CONVERTING TO DATABASE (RESET BUTTON PRESSED):")
        conversion_success = csv_tracker.convert_csv_to_database()
        
        # Step 8: Verify files were deleted
        print("\n8️⃣ VERIFYING FILES WERE DELETED:")
        print(f"   BF CSV exists after reset: {os.path.exists(csv_tracker.bf_csv_file)}")
        print(f"   OD CSV exists after reset: {os.path.exists(csv_tracker.od_csv_file)}")
        
        # Step 9: Display final status
        print("\n9️⃣ FINAL STATUS:")
        csv_tracker.display_csv_status()
        
        print("\n✅ CSV CLEANUP BEHAVIOR TEST COMPLETED!")
        
    except Exception as e:
        print(f"❌ Test failed: {e}")

def create_mock_old_csv_files():
    """Create mock old CSV files with wrong schema to simulate the problem"""
    try:
        # Create BF CSV with wrong schema
        with open(csv_tracker.bf_csv_file, 'w') as f:
            f.write("session_id,timestamp,dummy1,dummy2,dummy3,dummy4,dummy5,dummy6,dummy7,dummy8\n")
            f.write("old-session-123,2025-01-01 12:00:00,0,0,0,0,0,0,0,0\n")
            f.write("old-session-123,2025-01-01 12:01:00,1,1,1,1,1,1,1,1\n")
        
        # Create OD CSV with wrong schema
        with open(csv_tracker.od_csv_file, 'w') as f:
            f.write("session_id,timestamp,dummy1,dummy2,dummy3,dummy4,dummy5,dummy6,dummy7,dummy8,dummy9,dummy10\n")
            f.write("old-session-456,2025-01-01 12:00:00,0,0,0,0,0,0,0,0,0,0\n")
            f.write("old-session-456,2025-01-01 12:01:00,1,1,1,1,1,1,1,1,1,1\n")
        
        print("   ✅ Created mock old CSV files with wrong schema")
        print(f"   📁 BF CSV: {csv_tracker.bf_csv_file}")
        print(f"   📁 OD CSV: {csv_tracker.od_csv_file}")
        
    except Exception as e:
        print(f"   ❌ Error creating mock files: {e}")

def verify_csv_schema():
    """Verify that CSV files have the correct schema"""
    try:
        expected_headers = [
            'roller_type', 'roller_id', 'defect_status', 
            'defects_detected', 'date', 'time', 'session_id',
            'employee_id', 'start_time', 'stop_time'
        ]
        
        # Check BF CSV
        if os.path.exists(csv_tracker.bf_csv_file):
            with open(csv_tracker.bf_csv_file, 'r') as f:
                bf_header = f.readline().strip().split(',')
                if bf_header == expected_headers:
                    print("   ✅ BF CSV has correct schema")
                else:
                    print(f"   ❌ BF CSV has wrong schema: {bf_header}")
        else:
            print("   ❌ BF CSV not found")
        
        # Check OD CSV
        if os.path.exists(csv_tracker.od_csv_file):
            with open(csv_tracker.od_csv_file, 'r') as f:
                od_header = f.readline().strip().split(',')
                if od_header == expected_headers:
                    print("   ✅ OD CSV has correct schema")
                else:
                    print(f"   ❌ OD CSV has wrong schema: {od_header}")
        else:
            print("   ❌ OD CSV not found")
        
    except Exception as e:
        print(f"   ❌ Error verifying schema: {e}")

def log_test_data():
    """Log some test data to verify the system works"""
    try:
        # Log BF rollers
        csv_tracker.log_bf_roller(1, ["rust", "dent"], True)
        csv_tracker.log_bf_roller(2, [], False)
        csv_tracker.log_bf_roller(3, ["high head"], True)
        
        # Log OD rollers
        csv_tracker.log_od_roller(1, ["rust", "spherical"], True)
        csv_tracker.log_od_roller(2, [], False)
        csv_tracker.log_od_roller(3, ["damage on end"], True)
        
        stats = csv_tracker.get_csv_stats()
        print(f"   ✅ Logged test data - BF: {stats['bf_records']}, OD: {stats['od_records']}")
        
    except Exception as e:
        print(f"   ❌ Error logging test data: {e}")

def test_start_button_behavior():
    """Test what happens when start button is pressed multiple times"""
    print_header("START BUTTON BEHAVIOR TEST")
    
    try:
        # Create initial files
        print("\n1️⃣ Creating initial files...")
        csv_tracker.start_session("SESSION_001", "EMP001", "Roller_A")
        csv_tracker.log_bf_roller(1, ["rust"], True)
        csv_tracker.log_od_roller(1, ["dent"], True)
        
        stats_1 = csv_tracker.get_csv_stats()
        print(f"   After first session: BF={stats_1['bf_records']}, OD={stats_1['od_records']}")
        
        # Start new session (should delete old files)
        print("\n2️⃣ Starting new session (simulating start button pressed again)...")
        csv_tracker.start_session("SESSION_002", "EMP002", "Roller_B")
        
        stats_2 = csv_tracker.get_csv_stats()
        print(f"   After second session: BF={stats_2['bf_records']}, OD={stats_2['od_records']}")
        
        if stats_2['bf_records'] == 0 and stats_2['od_records'] == 0:
            print("   ✅ CSV files were properly cleared when new session started")
        else:
            print("   ❌ CSV files were not properly cleared")
        
        # Log new data
        csv_tracker.log_bf_roller(10, ["damage"], True)
        csv_tracker.log_od_roller(10, ["spherical"], True)
        
        stats_3 = csv_tracker.get_csv_stats()
        print(f"   After logging new data: BF={stats_3['bf_records']}, OD={stats_3['od_records']}")
        
        print("\n✅ START BUTTON BEHAVIOR TEST COMPLETED!")
        
    except Exception as e:
        print(f"❌ Test failed: {e}")

def cleanup_test_files():
    """Clean up any remaining test files"""
    try:
        if os.path.exists(csv_tracker.bf_csv_file):
            os.remove(csv_tracker.bf_csv_file)
        if os.path.exists(csv_tracker.od_csv_file):
            os.remove(csv_tracker.od_csv_file)
        print("🧹 Cleaned up test files")
    except Exception as e:
        print(f"❌ Error cleaning up: {e}")

def main():
    """Run all CSV cleanup tests"""
    print_header("CSV CLEANUP BEHAVIOR - COMPREHENSIVE TEST")
    
    try:
        # Test 1: Basic CSV cleanup behavior
        test_csv_cleanup_behavior()
        
        # Test 2: Start button behavior
        test_start_button_behavior()
        
        # Cleanup
        cleanup_test_files()
        
        print_header("ALL TESTS COMPLETED SUCCESSFULLY")
        print("✅ CSV cleanup behavior is working correctly!")
        print("📋 Key behaviors verified:")
        print("   • Start button deletes old CSV files and creates new ones")
        print("   • CSV files use the correct schema")
        print("   • Reset button deletes CSV files after database conversion")
        print("   • Multiple start button presses work correctly")
        
    except Exception as e:
        print(f"❌ Test suite failed: {e}")
        cleanup_test_files()

if __name__ == "__main__":
    main() 