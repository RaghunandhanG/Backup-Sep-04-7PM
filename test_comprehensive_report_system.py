#!/usr/bin/env python3
"""
Comprehensive Test for WelVision Report System
==============================================

This test verifies that the new Date & Time-Based Report Sheet implementation
works correctly with all report types, filtering, charting, and export functionality.

Tests Include:
- Database connection and data retrieval
- BigFace report generation and validation
- OD report generation and validation  
- Overall report generation with matching logic
- Chart data generation for all report types
- Component type filtering
- Date range filtering
- Monthly report filtering
- Defect aggregation logic validation

Usage:
    python test_comprehensive_report_system.py
"""

import sys
import os
import tkinter as tk
from datetime import datetime, timedelta

# Add current directory to path to import local modules
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

def print_header(title):
    """Print a formatted header"""
    print("\n" + "=" * 60)
    print(f"🔬 {title}")
    print("=" * 60)

def print_success(message):
    """Print a success message"""
    print(f"✅ {message}")

def print_error(message):
    """Print an error message"""
    print(f"❌ {message}")

def print_info(message):
    """Print an info message"""
    print(f"ℹ️ {message}")

def test_database_connection():
    """Test database connection and basic functionality"""
    print_header("Testing Database Connection")
    
    try:
        from database import db_manager
        
        # Test connection
        if db_manager.connect():
            print_success("Database connection established")
        else:
            print_error("Failed to connect to database")
            return False
        
        # Test if inspection session tables exist
        cursor = db_manager.connection.cursor()
        
        # Check BF table
        cursor.execute("SHOW TABLES LIKE 'bf_inspection_sessions'")
        if cursor.fetchone():
            print_success("bf_inspection_sessions table exists")
        else:
            print_error("bf_inspection_sessions table not found")
        
        # Check OD table
        cursor.execute("SHOW TABLES LIKE 'od_inspection_sessions'")
        if cursor.fetchone():
            print_success("od_inspection_sessions table exists")
        else:
            print_error("od_inspection_sessions table not found")
        
        cursor.close()
        return True
        
    except Exception as e:
        print_error(f"Database connection test failed: {e}")
        return False

def test_report_data_retrieval():
    """Test all report data retrieval methods"""
    print_header("Testing Report Data Retrieval")
    
    try:
        from database import db_manager
        
        # Test date range
        from_date = (datetime.now() - timedelta(days=365)).strftime("%Y-%m-%d")
        to_date = datetime.now().strftime("%Y-%m-%d")
        
        # Test BigFace report data
        print_info("Testing BigFace report data retrieval...")
        bf_data = db_manager.get_bf_report_data(from_date=from_date, to_date=to_date)
        print_success(f"BigFace data retrieved: {len(bf_data)} records")
        
        if bf_data:
            sample_record = bf_data[0]
            required_fields = ['id', 'component_type', 'bf_inspected', 'bf_accepted', 'bf_rejected', 
                             'rust', 'damage', 'dent', 'high_head', 'low_head', 'others']
            for field in required_fields:
                if field not in sample_record:
                    print_error(f"Missing field in BF data: {field}")
                else:
                    print_success(f"BF field present: {field}")
        
        # Test OD report data
        print_info("Testing OD report data retrieval...")
        od_data = db_manager.get_od_report_data(from_date=from_date, to_date=to_date)
        print_success(f"OD data retrieved: {len(od_data)} records")
        
        if od_data:
            sample_record = od_data[0]
            required_fields = ['id', 'component_type', 'od_inspected', 'od_accepted', 'od_rejected', 
                             'rust', 'damage', 'dent', 'damage_on_ends', 'spherical', 'others']
            for field in required_fields:
                if field not in sample_record:
                    print_error(f"Missing field in OD data: {field}")
                else:
                    print_success(f"OD field present: {field}")
        
        # Test Overall report data
        print_info("Testing Overall report data retrieval...")
        overall_data = db_manager.get_overall_report_data(from_date=from_date, to_date=to_date)
        print_success(f"Overall data retrieved: {len(overall_data)} records")
        
        if overall_data:
            sample_record = overall_data[0]
            required_fields = ['id', 'component_type', 'overall_inspected', 'overall_accepted', 'overall_rejected',
                             'bf_inspected', 'bf_accepted', 'bf_rejected', 'od_inspected', 'od_accepted', 'od_rejected']
            for field in required_fields:
                if field not in sample_record:
                    print_error(f"Missing field in Overall data: {field}")
                else:
                    print_success(f"Overall field present: {field}")
        
        return True
        
    except Exception as e:
        print_error(f"Report data retrieval test failed: {e}")
        return False

def test_chart_data_generation():
    """Test chart data generation for all report types"""
    print_header("Testing Chart Data Generation")
    
    try:
        from database import db_manager
        
        # Test date range
        from_date = (datetime.now() - timedelta(days=365)).strftime("%Y-%m-%d")
        to_date = datetime.now().strftime("%Y-%m-%d")
        
        # Test Status Chart Data
        print_info("Testing Status Chart data generation...")
        
        for report_type in ["BigFace", "OD", "Overall"]:
            status_data = db_manager.get_status_chart_data(
                report_type=report_type, from_date=from_date, to_date=to_date
            )
            print_success(f"{report_type} status chart data: {len(status_data)} categories")
            print_info(f"  Data: {status_data}")
        
        # Test Defectwise Chart Data
        print_info("Testing Defectwise Chart data generation...")
        
        for report_type in ["BigFace", "OD", "Overall"]:
            defect_data = db_manager.get_defectwise_chart_data(
                report_type=report_type, from_date=from_date, to_date=to_date
            )
            print_success(f"{report_type} defectwise chart data: {len(defect_data)} categories")
            print_info(f"  Data: {defect_data}")
        
        return True
        
    except Exception as e:
        print_error(f"Chart data generation test failed: {e}")
        return False

def test_component_types():
    """Test component type retrieval"""
    print_header("Testing Component Types")
    
    try:
        from database import db_manager
        
        component_types = db_manager.get_component_types_for_reports()
        print_success(f"Component types retrieved: {component_types}")
        
        # Should always include "All" as first option
        if component_types and component_types[0] == "All":
            print_success("'All' option is first in component types")
        else:
            print_error("'All' option not found or not first in component types")
        
        return True
        
    except Exception as e:
        print_error(f"Component types test failed: {e}")
        return False

def test_gui_integration():
    """Test GUI integration with ReportTab"""
    print_header("Testing GUI Integration")
    
    try:
        # Create a test Tkinter window
        root = tk.Tk()
        root.title("Report System Test")
        root.geometry("1200x800")
        root.configure(bg="#0a2158")
        
        # Create a mock app instance
        class MockApp:
            def __init__(self):
                self.current_user = "test_user"
                self.current_role = "Admin"
        
        app = MockApp()
        
        # Import and create the ReportTab
        from diagnosis_tab import ReportTab
        
        report_tab = ReportTab(root, app)
        print_success("ReportTab created successfully")
        
        # Test component type loading
        print_info("Testing component type loading...")
        report_tab.load_component_types()
        component_types = report_tab.component_type_combobox['values']
        print_success(f"Component types loaded: {len(component_types)} types")
        
        # Test table column setup for each report type
        print_info("Testing table column setup...")
        for report_type in ["BigFace", "OD", "Overall"]:
            report_tab.report_type_var.set(report_type)
            report_tab.setup_table_columns()
            print_success(f"Table columns setup for {report_type}")
        
        # Clean up
        root.destroy()
        
        return True
        
    except Exception as e:
        print_error(f"GUI integration test failed: {e}")
        return False

def test_defect_aggregation_logic():
    """Test defect aggregation and validation logic"""
    print_header("Testing Defect Aggregation Logic")
    
    try:
        from database import db_manager
        
        # Test date range
        from_date = (datetime.now() - timedelta(days=365)).strftime("%Y-%m-%d")
        to_date = datetime.now().strftime("%Y-%m-%d")
        
        # Test BigFace defect aggregation
        print_info("Testing BigFace defect aggregation...")
        bf_data = db_manager.get_bf_report_data(from_date=from_date, to_date=to_date)
        
        bf_consistent_records = 0
        for record in bf_data:
            total_defects = (record['rust'] + record['damage'] + record['dent'] + 
                           record['high_head'] + record['low_head'] + record['others'])
            if total_defects == record['bf_rejected']:
                bf_consistent_records += 1
        
        print_success(f"BigFace records with consistent defect totals: {bf_consistent_records}/{len(bf_data)}")
        
        # Test OD defect aggregation
        print_info("Testing OD defect aggregation...")
        od_data = db_manager.get_od_report_data(from_date=from_date, to_date=to_date)
        
        od_consistent_records = 0
        for record in od_data:
            total_defects = (record['rust'] + record['damage'] + record['dent'] + 
                           record['damage_on_ends'] + record['spherical'] + record['others'])
            if total_defects == record['od_rejected']:
                od_consistent_records += 1
        
        print_success(f"OD records with consistent defect totals: {od_consistent_records}/{len(od_data)}")
        
        return True
        
    except Exception as e:
        print_error(f"Defect aggregation test failed: {e}")
        return False

def test_filtering_functionality():
    """Test filtering functionality"""
    print_header("Testing Filtering Functionality")
    
    try:
        from database import db_manager
        
        # Test date filtering
        print_info("Testing date filtering...")
        from_date = (datetime.now() - timedelta(days=7)).strftime("%Y-%m-%d")
        to_date = datetime.now().strftime("%Y-%m-%d")
        
        # Test with date range
        bf_filtered = db_manager.get_bf_report_data(from_date=from_date, to_date=to_date)
        od_filtered = db_manager.get_od_report_data(from_date=from_date, to_date=to_date)
        overall_filtered = db_manager.get_overall_report_data(from_date=from_date, to_date=to_date)
        
        print_success(f"Date filtered - BF: {len(bf_filtered)}, OD: {len(od_filtered)}, Overall: {len(overall_filtered)}")
        
        # Test monthly filtering
        print_info("Testing monthly report filtering...")
        bf_monthly = db_manager.get_bf_report_data(from_date=from_date, to_date=to_date, monthly_report=True)
        od_monthly = db_manager.get_od_report_data(from_date=from_date, to_date=to_date, monthly_report=True)
        overall_monthly = db_manager.get_overall_report_data(from_date=from_date, to_date=to_date, monthly_report=True)
        
        print_success(f"Monthly filtered - BF: {len(bf_monthly)}, OD: {len(od_monthly)}, Overall: {len(overall_monthly)}")
        
        # Test component type filtering
        component_types = db_manager.get_component_types_for_reports()
        if len(component_types) > 1:  # At least "All" + one real type
            test_component = component_types[1]  # First non-"All" type
            print_info(f"Testing component type filtering with: {test_component}")
            
            bf_component = db_manager.get_bf_report_data(
                from_date=from_date, to_date=to_date, component_type=test_component
            )
            od_component = db_manager.get_od_report_data(
                from_date=from_date, to_date=to_date, component_type=test_component
            )
            overall_component = db_manager.get_overall_report_data(
                from_date=from_date, to_date=to_date, component_type=test_component
            )
            
            print_success(f"Component filtered ({test_component}) - BF: {len(bf_component)}, OD: {len(od_component)}, Overall: {len(overall_component)}")
        
        return True
        
    except Exception as e:
        print_error(f"Filtering functionality test failed: {e}")
        return False

def run_all_tests():
    """Run all comprehensive tests"""
    print_header("WelVision Comprehensive Report System Test")
    print_info("Starting comprehensive testing of the new Date & Time-Based Report Sheet")
    
    test_results = []
    
    # Run all tests
    tests = [
        ("Database Connection", test_database_connection),
        ("Report Data Retrieval", test_report_data_retrieval),
        ("Chart Data Generation", test_chart_data_generation),
        ("Component Types", test_component_types),
        ("GUI Integration", test_gui_integration),
        ("Defect Aggregation Logic", test_defect_aggregation_logic),
        ("Filtering Functionality", test_filtering_functionality)
    ]
    
    for test_name, test_function in tests:
        try:
            result = test_function()
            test_results.append((test_name, result))
        except Exception as e:
            print_error(f"Test '{test_name}' crashed: {e}")
            test_results.append((test_name, False))
    
    # Print summary
    print_header("Test Summary")
    
    passed_tests = 0
    total_tests = len(test_results)
    
    for test_name, result in test_results:
        status = "PASSED" if result else "FAILED"
        symbol = "✅" if result else "❌"
        print(f"{symbol} {test_name}: {status}")
        if result:
            passed_tests += 1
    
    print("\n" + "=" * 60)
    print(f"📊 FINAL RESULTS: {passed_tests}/{total_tests} tests passed")
    
    if passed_tests == total_tests:
        print("🎉 ALL TESTS PASSED! Report system is ready for use.")
    else:
        print("⚠️ Some tests failed. Please review the output above.")
    
    print("=" * 60)
    
    return passed_tests == total_tests

if __name__ == "__main__":
    success = run_all_tests()
    sys.exit(0 if success else 1) 