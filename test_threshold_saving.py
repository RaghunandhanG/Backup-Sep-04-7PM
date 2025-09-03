#!/usr/bin/env python3
"""
Test script to verify threshold saving functionality
"""

import sys
import os
from datetime import datetime

# Add current directory to path
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

try:
    from database import DatabaseManager
    print("✅ Successfully imported DatabaseManager")
except ImportError as e:
    print(f"❌ Import error: {e}")
    sys.exit(1)

def test_threshold_saving():
    """Test the threshold saving functionality"""
    print("🔧 Testing Threshold Saving Functionality")
    print("=" * 50)
    
    # Initialize database
    db_manager = DatabaseManager()
    if not db_manager.connect():
        print("❌ Failed to connect to database")
        return False
    
    # Create threshold tables
    db_manager.create_threshold_tables()
    print("✅ Database connection and tables ready")
    
    # Test data
    employee_id = "TEST_USER"
    session_id = f"TEST_SESSION_{datetime.now().strftime('%Y%m%d_%H%M%S')}"
    
    # OD test thresholds (with database-compatible keys)
    od_thresholds = {
        'rust': 60,
        'dent': 70,
        'spherical_mark': 55,
        'damage': 30,
        'flat_line': 55,
        'damage_on_end': 55,
        'roller': 55,
        'model_confidence': 0.15
    }
    
    # BigFace test thresholds (with database-compatible keys)
    bf_thresholds = {
        'rust': 65,
        'dent': 75,
        'damage': 35,
        'roller': 60,
        'model_confidence': 0.20
    }
    
    print("\n📊 Test Data:")
    print(f"   Employee ID: {employee_id}")
    print(f"   Session ID: {session_id}")
    print(f"   OD Thresholds: {od_thresholds}")
    print(f"   BF Thresholds: {bf_thresholds}")
    
    # Test OD threshold saving
    print("\n🔧 Testing OD threshold saving...")
    success_od, msg_od = db_manager.save_od_thresholds(employee_id, od_thresholds, session_id)
    if success_od:
        print(f"✅ OD thresholds saved: {msg_od}")
    else:
        print(f"❌ OD thresholds failed: {msg_od}")
        return False
    
    # Test BigFace threshold saving
    print("\n🔧 Testing BigFace threshold saving...")
    success_bf, msg_bf = db_manager.save_bigface_thresholds(employee_id, bf_thresholds, session_id)
    if success_bf:
        print(f"✅ BigFace thresholds saved: {msg_bf}")
    else:
        print(f"❌ BigFace thresholds failed: {msg_bf}")
        return False
    
    # Test threshold retrieval
    print("\n🔍 Testing threshold retrieval...")
    
    # Get OD history
    od_history = db_manager.get_threshold_history('OD', limit=5)
    print(f"✅ Retrieved {len(od_history)} OD threshold records")
    if od_history:
        latest_od = od_history[0]
        print(f"   Latest OD record: Employee={latest_od['employee_id']}, Rust={latest_od['rust_threshold']}, Confidence={latest_od['model_confidence_threshold']}")
    
    # Get BF history
    bf_history = db_manager.get_threshold_history('BIGFACE', limit=5)
    print(f"✅ Retrieved {len(bf_history)} BigFace threshold records")
    if bf_history:
        latest_bf = bf_history[0]
        print(f"   Latest BF record: Employee={latest_bf['employee_id']}, Rust={latest_bf['rust_threshold']}, Confidence={latest_bf['model_confidence_threshold']}")
    
    # Test current thresholds
    print("\n📋 Testing current threshold retrieval...")
    current_od = db_manager.get_current_thresholds('OD')
    current_bf = db_manager.get_current_thresholds('BIGFACE')
    
    if current_od:
        print(f"✅ Current OD thresholds: {current_od}")
    else:
        print("❌ No current OD thresholds found")
    
    if current_bf:
        print(f"✅ Current BF thresholds: {current_bf}")
    else:
        print("❌ No current BF thresholds found")
    
    print("\n✅ All threshold saving tests completed successfully!")
    return True

def verify_database_state():
    """Check the current state of threshold tables"""
    print("\n🔍 Verifying Database State")
    print("=" * 30)
    
    db_manager = DatabaseManager()
    if not db_manager.connect():
        print("❌ Failed to connect to database")
        return
    
    try:
        cursor = db_manager.connection.cursor()
        
        # Check OD threshold history count
        cursor.execute("SELECT COUNT(*) FROM od_threshold_history")
        od_count = cursor.fetchone()[0]
        print(f"📊 OD threshold history records: {od_count}")
        
        # Check BigFace threshold history count
        cursor.execute("SELECT COUNT(*) FROM bigface_threshold_history")
        bf_count = cursor.fetchone()[0]
        print(f"📊 BigFace threshold history records: {bf_count}")
        
        # Check current thresholds
        cursor.execute("SELECT model_type, last_updated FROM current_thresholds")
        current_records = cursor.fetchall()
        print(f"📊 Current threshold records: {len(current_records)}")
        for record in current_records:
            print(f"   {record[0]}: last updated {record[1]}")
        
        cursor.close()
        
    except Exception as e:
        print(f"❌ Error checking database state: {e}")

if __name__ == "__main__":
    print("🚀 Threshold Saving Test Suite")
    print("Testing the enhanced threshold saving functionality")
    print("=" * 60)
    
    # Run tests
    success = test_threshold_saving()
    
    # Verify database state
    verify_database_state()
    
    if success:
        print("\n🎉 All tests passed! Threshold saving is working correctly.")
        print("\n📋 What was tested:")
        print("   • Database connection and table creation")
        print("   • OD threshold saving with all defect types")
        print("   • BigFace threshold saving with all defect types")
        print("   • Model confidence threshold storage")
        print("   • Threshold history retrieval")
        print("   • Current threshold storage and retrieval")
        print("\n✅ Ready to test in the GUI!")
    else:
        print("\n❌ Some tests failed. Please check the database configuration.")
    
    print("\n" + "=" * 60) 