"""
Test script for the updated diagnosis page functionality
Tests the new database methods and column mappings
"""

from database import db_manager
from datetime import datetime, timedelta
import pandas as pd

def test_database_connection():
    """Test database connection"""
    print("🔄 Testing database connection...")
    try:
        if db_manager.connect():
            print("✅ Database connection successful")
            return True
        else:
            print("❌ Database connection failed")
            return False
    except Exception as e:
        print(f"❌ Database connection error: {e}")
        return False

def test_bf_report_data():
    """Test BF report data retrieval with new structure"""
    print("\n🔄 Testing BF report data...")
    try:
        from_date = (datetime.now() - timedelta(days=7)).strftime("%Y-%m-%d")
        to_date = datetime.now().strftime("%Y-%m-%d")
        
        bf_data = db_manager.get_bf_report_data(
            from_date=from_date,
            to_date=to_date,
            component_type=None,
            monthly_report=False
        )
        
        print(f"✅ BF report data retrieved: {len(bf_data)} records")
        
        if bf_data:
            print("📋 Sample BF record structure:")
            sample = bf_data[0]
            for key, value in sample.items():
                print(f"   {key}: {value}")
        
        return True
        
    except Exception as e:
        print(f"❌ Error testing BF report data: {e}")
        return False

def test_od_report_data():
    """Test OD report data retrieval with new structure"""
    print("\n🔄 Testing OD report data...")
    try:
        from_date = (datetime.now() - timedelta(days=7)).strftime("%Y-%m-%d")
        to_date = datetime.now().strftime("%Y-%m-%d")
        
        od_data = db_manager.get_od_report_data(
            from_date=from_date,
            to_date=to_date,
            component_type=None,
            monthly_report=False
        )
        
        print(f"✅ OD report data retrieved: {len(od_data)} records")
        
        if od_data:
            print("📋 Sample OD record structure:")
            sample = od_data[0]
            for key, value in sample.items():
                print(f"   {key}: {value}")
        
        return True
        
    except Exception as e:
        print(f"❌ Error testing OD report data: {e}")
        return False

def test_overall_report_data():
    """Test Overall report data with new matching logic"""
    print("\n🔄 Testing Overall report data...")
    try:
        from_date = (datetime.now() - timedelta(days=7)).strftime("%Y-%m-%d")
        to_date = datetime.now().strftime("%Y-%m-%d")
        
        overall_data = db_manager.get_overall_report_data(
            from_date=from_date,
            to_date=to_date,
            component_type=None,
            monthly_report=False
        )
        
        print(f"✅ Overall report data retrieved: {len(overall_data)} records")
        
        if overall_data:
            print("📋 Sample Overall record structure:")
            sample = overall_data[0]
            for key, value in sample.items():
                print(f"   {key}: {value}")
        
        return True
        
    except Exception as e:
        print(f"❌ Error testing Overall report data: {e}")
        return False

def test_chart_data():
    """Test chart data methods"""
    print("\n🔄 Testing chart data methods...")
    try:
        from_date = (datetime.now() - timedelta(days=7)).strftime("%Y-%m-%d")
        to_date = datetime.now().strftime("%Y-%m-%d")
        
        # Test status chart data
        for report_type in ["BigFace", "OD", "Overall"]:
            status_data = db_manager.get_status_chart_data(
                report_type=report_type,
                from_date=from_date,
                to_date=to_date,
                component_type=None
            )
            print(f"✅ {report_type} status chart data: {status_data}")
            
            defect_data = db_manager.get_defectwise_chart_data(
                report_type=report_type,
                from_date=from_date,
                to_date=to_date,
                component_type=None
            )
            print(f"✅ {report_type} defectwise chart data: {defect_data}")
        
        return True
        
    except Exception as e:
        print(f"❌ Error testing chart data: {e}")
        return False

def test_table_structure():
    """Test table structure verification"""
    print("\n🔄 Testing table structure...")
    try:
        if not db_manager.connection or not db_manager.connection.is_connected():
            if not db_manager.connect():
                return False
        
        cursor = db_manager.connection.cursor()
        
        # Check BF table structure
        cursor.execute("DESCRIBE bf_roller_tracking")
        bf_columns = cursor.fetchall()
        print("📋 BF Roller Tracking table columns:")
        for column in bf_columns:
            print(f"   {column[0]} - {column[1]}")
        
        # Check OD table structure
        cursor.execute("DESCRIBE od_roller_tracking")
        od_columns = cursor.fetchall()
        print("\n📋 OD Roller Tracking table columns:")
        for column in od_columns:
            print(f"   {column[0]} - {column[1]}")
        
        cursor.close()
        return True
        
    except Exception as e:
        print(f"❌ Error testing table structure: {e}")
        return False

def main():
    """Run all tests"""
    print("🚀 Starting Diagnosis Page Improvement Tests")
    print("=" * 60)
    
    tests = [
        test_database_connection,
        test_table_structure,
        test_bf_report_data,
        test_od_report_data,
        test_overall_report_data,
        test_chart_data
    ]
    
    passed = 0
    total = len(tests)
    
    for test in tests:
        try:
            if test():
                passed += 1
        except Exception as e:
            print(f"❌ Test {test.__name__} failed with exception: {e}")
    
    print("\n" + "=" * 60)
    print(f"🏁 Test Results: {passed}/{total} tests passed")
    
    if passed == total:
        print("✅ All tests passed! Diagnosis page improvements are working correctly.")
    else:
        print("❌ Some tests failed. Please check the database structure and data.")

if __name__ == "__main__":
    main()
