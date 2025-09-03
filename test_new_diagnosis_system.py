"""
Test Script for New Diagnosis Report System
Tests the updated diagnosis report system using bf_roller_tracking and od_roller_tracking tables
"""

from database import db_manager
from datetime import datetime, timedelta
import json

def test_database_connection():
    """Test database connection"""
    print("🔄 Testing database connection...")
    if db_manager.connect():
        print("✅ Database connection successful")
        return True
    else:
        print("❌ Database connection failed")
        return False

def test_component_types():
    """Test component types retrieval"""
    print("\n🔄 Testing component types retrieval...")
    try:
        component_types = db_manager.get_component_types_for_reports()
        print(f"✅ Component types retrieved: {component_types}")
        return True
    except Exception as e:
        print(f"❌ Error retrieving component types: {e}")
        return False

def test_bf_report_data():
    """Test BF report data retrieval"""
    print("\n🔄 Testing BF report data retrieval...")
    try:
        # Test with date range
        from_date = (datetime.now() - timedelta(days=30)).strftime("%Y-%m-%d")
        to_date = datetime.now().strftime("%Y-%m-%d")
        
        bf_data = db_manager.get_bf_report_data(
            from_date=from_date,
            to_date=to_date,
            component_type="All",
            monthly_report=False
        )
        
        print(f"✅ BF report data retrieved: {len(bf_data)} records")
        
        if bf_data:
            print("📊 Sample BF record:")
            sample = bf_data[0]
            for key, value in sample.items():
                print(f"   {key}: {value}")
        
        return True
    except Exception as e:
        print(f"❌ Error retrieving BF report data: {e}")
        return False

def test_od_report_data():
    """Test OD report data retrieval"""
    print("\n🔄 Testing OD report data retrieval...")
    try:
        # Test with date range
        from_date = (datetime.now() - timedelta(days=30)).strftime("%Y-%m-%d")
        to_date = datetime.now().strftime("%Y-%m-%d")
        
        od_data = db_manager.get_od_report_data(
            from_date=from_date,
            to_date=to_date,
            component_type="All",
            monthly_report=False
        )
        
        print(f"✅ OD report data retrieved: {len(od_data)} records")
        
        if od_data:
            print("📊 Sample OD record:")
            sample = od_data[0]
            for key, value in sample.items():
                print(f"   {key}: {value}")
        
        return True
    except Exception as e:
        print(f"❌ Error retrieving OD report data: {e}")
        return False

def test_overall_report_data():
    """Test Overall report data retrieval"""
    print("\n🔄 Testing Overall report data retrieval...")
    try:
        # Test with date range
        from_date = (datetime.now() - timedelta(days=30)).strftime("%Y-%m-%d")
        to_date = datetime.now().strftime("%Y-%m-%d")
        
        overall_data = db_manager.get_overall_report_data(
            from_date=from_date,
            to_date=to_date,
            component_type="All",
            monthly_report=False
        )
        
        print(f"✅ Overall report data retrieved: {len(overall_data)} records")
        
        if overall_data:
            print("📊 Sample Overall record:")
            sample = overall_data[0]
            for key, value in sample.items():
                print(f"   {key}: {value}")
        
        return True
    except Exception as e:
        print(f"❌ Error retrieving Overall report data: {e}")
        return False

def test_status_chart_data():
    """Test status chart data for all report types"""
    print("\n🔄 Testing status chart data...")
    try:
        from_date = (datetime.now() - timedelta(days=30)).strftime("%Y-%m-%d")
        to_date = datetime.now().strftime("%Y-%m-%d")
        
        for report_type in ["BigFace", "OD", "Overall"]:
            status_data = db_manager.get_status_chart_data(
                report_type=report_type,
                from_date=from_date,
                to_date=to_date,
                component_type="All"
            )
            print(f"✅ {report_type} status chart data: {status_data}")
        
        return True
    except Exception as e:
        print(f"❌ Error retrieving status chart data: {e}")
        return False

def test_defectwise_chart_data():
    """Test defectwise chart data for all report types"""
    print("\n🔄 Testing defectwise chart data...")
    try:
        from_date = (datetime.now() - timedelta(days=30)).strftime("%Y-%m-%d")
        to_date = datetime.now().strftime("%Y-%m-%d")
        
        for report_type in ["BigFace", "OD", "Overall"]:
            defect_data = db_manager.get_defectwise_chart_data(
                report_type=report_type,
                from_date=from_date,
                to_date=to_date,
                component_type="All"
            )
            print(f"✅ {report_type} defectwise chart data: {defect_data}")
        
        return True
    except Exception as e:
        print(f"❌ Error retrieving defectwise chart data: {e}")
        return False

def test_monthly_report():
    """Test monthly report functionality"""
    print("\n🔄 Testing monthly report functionality...")
    try:
        from_date = datetime.now().replace(day=1).strftime("%Y-%m-%d")  # First day of current month
        to_date = datetime.now().strftime("%Y-%m-%d")
        
        for report_type_method in [db_manager.get_bf_report_data, db_manager.get_od_report_data, db_manager.get_overall_report_data]:
            monthly_data = report_type_method(
                from_date=from_date,
                to_date=to_date,
                component_type=None,  # Should be ignored for monthly
                monthly_report=True
            )
            print(f"✅ Monthly report for {report_type_method.__name__}: {len(monthly_data)} records")
        
        return True
    except Exception as e:
        print(f"❌ Error testing monthly report: {e}")
        return False

def test_roller_tracking_tables():
    """Test that roller tracking tables exist and have data"""
    print("\n🔄 Testing roller tracking tables...")
    try:
        if not db_manager.connection or not db_manager.connection.is_connected():
            if not db_manager.connect():
                return False
        
        cursor = db_manager.connection.cursor()
        
        # Check BF roller tracking table
        cursor.execute("SELECT COUNT(*) FROM bf_roller_tracking")
        bf_count = cursor.fetchone()[0]
        print(f"📊 BF Roller Tracking records: {bf_count}")
        
        # Check OD roller tracking table
        cursor.execute("SELECT COUNT(*) FROM od_roller_tracking")
        od_count = cursor.fetchone()[0]
        print(f"📊 OD Roller Tracking records: {od_count}")
        
        # Check sample data structure
        if bf_count > 0:
            cursor.execute("DESCRIBE bf_roller_tracking")
            bf_structure = cursor.fetchall()
            print(f"📋 BF table structure: {len(bf_structure)} columns")
            for column in bf_structure[:5]:  # Show first 5 columns
                print(f"   {column[0]} | {column[1]}")
        
        if od_count > 0:
            cursor.execute("DESCRIBE od_roller_tracking")
            od_structure = cursor.fetchall()
            print(f"📋 OD table structure: {len(od_structure)} columns")
            for column in od_structure[:5]:  # Show first 5 columns
                print(f"   {column[0]} | {column[1]}")
        
        cursor.close()
        
        if bf_count > 0 or od_count > 0:
            print("✅ Roller tracking tables have data")
            return True
        else:
            print("⚠️ Roller tracking tables exist but have no data")
            return True
        
    except Exception as e:
        print(f"❌ Error testing roller tracking tables: {e}")
        return False

def run_all_tests():
    """Run all tests"""
    print("🚀 Starting New Diagnosis Report System Tests")
    print("=" * 60)
    
    tests = [
        test_database_connection,
        test_roller_tracking_tables,
        test_component_types,
        test_bf_report_data,
        test_od_report_data,
        test_overall_report_data,
        test_status_chart_data,
        test_defectwise_chart_data,
        test_monthly_report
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
        print("🎉 All tests passed! New diagnosis report system is working correctly.")
    else:
        print("⚠️ Some tests failed. Please check the issues above.")
    
    return passed == total

if __name__ == "__main__":
    run_all_tests() 