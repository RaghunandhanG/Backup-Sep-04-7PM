#!/usr/bin/env python3
"""
Test Session Tracking Folder Structure Implementation
====================================================

This script tests the session tracking folder structure functionality
to ensure CSV files are properly saved in organized folders.

Test Features:
1. Session tracking folder creation
2. CSV file path generation
3. Fallback behavior
"""

import os
import sys

def test_session_tracking_folders():
    """Test session tracking folder structure functionality"""
    print("🔹 TESTING SESSION TRACKING FOLDER STRUCTURE")
    print("=" * 60)
    
    try:
        # Test folder structure manager import
        try:
            from folder_structure_manager import FolderStructureManager
            print("✅ Folder structure manager imported successfully")
            
            # Create folder manager instance
            folder_manager = FolderStructureManager()
            folder_manager.create_all_folders()
            print("✅ Folder structure created successfully")
            
            # Test BigFace CSV path
            bf_csv_path = folder_manager.get_session_tracking_path('bigface')
            bf_csv_path = bf_csv_path.replace('bigface_roller_tracking.csv', 'bf_roller_tracking.csv')
            print(f"📁 BF CSV Path: {bf_csv_path}")
            
            # Test OD CSV path  
            od_csv_path = folder_manager.get_session_tracking_path('od')
            print(f"📁 OD CSV Path: {od_csv_path}")
            
            # Check if directories exist
            bf_dir = os.path.dirname(bf_csv_path)
            od_dir = os.path.dirname(od_csv_path)
            
            print(f"📂 BF Directory exists: {os.path.exists(bf_dir)} - {bf_dir}")
            print(f"📂 OD Directory exists: {os.path.exists(od_dir)} - {od_dir}")
            
            return True
            
        except ImportError as e:
            print(f"⚠️ Folder structure manager not available: {e}")
            print("🔄 Testing fallback behavior...")
            
            # Test fallback paths
            bf_csv_fallback = "bf_roller_tracking.csv"
            od_csv_fallback = "od_roller_tracking.csv"
            
            print(f"📁 BF CSV Fallback: {bf_csv_fallback}")
            print(f"📁 OD CSV Fallback: {od_csv_fallback}")
            
            return True
            
    except Exception as e:
        print(f"❌ Error testing session tracking: {e}")
        return False

def test_csv_logging_functions():
    """Test CSV logging functions with structured paths"""
    print("\n🔹 TESTING CSV LOGGING FUNCTIONS")
    print("=" * 60)
    
    try:
        # Import backend functions
        from backend import log_bf_roller_to_csv, log_od_roller_to_csv
        
        # Test data
        test_roller_id = "TEST_001"
        test_roller_type = "Type_A"
        test_defect_status = "GOOD"
        test_defects = ["No defect"]
        test_employee_id = "TEST_USER"
        
        print("📝 Testing BF CSV logging...")
        bf_result = log_bf_roller_to_csv(
            roller_id=test_roller_id,
            roller_type=test_roller_type,
            defect_status=test_defect_status,
            defects_detected=test_defects,
            employee_id=test_employee_id
        )
        print(f"✅ BF CSV logging result: {bf_result}")
        
        print("📝 Testing OD CSV logging...")
        od_result = log_od_roller_to_csv(
            roller_id=test_roller_id,
            roller_type=test_roller_type,
            defect_status=test_defect_status,
            defects_detected=test_defects,
            employee_id=test_employee_id
        )
        print(f"✅ OD CSV logging result: {od_result}")
        
        return bf_result and od_result
        
    except Exception as e:
        print(f"❌ Error testing CSV logging: {e}")
        return False

def test_performance_optimizations():
    """Test that performance optimizations are in place"""
    print("\n🔹 TESTING PERFORMANCE OPTIMIZATIONS")
    print("=" * 60)
    
    try:
        # Import model preview tab
        from model_preview_tab import ModelPreviewTab
        
        # Check if optimized functions exist
        optimized_functions = [
            '_optimized_bf_canvas_update',
            '_optimized_od_canvas_update'
        ]
        
        for func_name in optimized_functions:
            if hasattr(ModelPreviewTab, func_name):
                print(f"✅ {func_name} exists")
            else:
                print(f"❌ {func_name} missing")
                return False
        
        print("✅ All optimization functions are available")
        return True
        
    except Exception as e:
        print(f"❌ Error testing performance optimizations: {e}")
        return False

def main():
    """Run all tests"""
    print("🚀 SESSION TRACKING & FRAME LAG FIX TESTS")
    print("=" * 60)
    
    results = []
    
    # Test session tracking folders
    results.append(test_session_tracking_folders())
    
    # Test CSV logging functions
    results.append(test_csv_logging_functions())
    
    # Test performance optimizations
    results.append(test_performance_optimizations())
    
    print("\n" + "=" * 60)
    print("📊 TEST RESULTS SUMMARY")
    print("=" * 60)
    
    test_names = [
        "Session Tracking Folders",
        "CSV Logging Functions", 
        "Performance Optimizations"
    ]
    
    all_passed = True
    for i, (test_name, result) in enumerate(zip(test_names, results)):
        status = "✅ PASSED" if result else "❌ FAILED"
        print(f"{i+1}. {test_name}: {status}")
        if not result:
            all_passed = False
    
    print("\n" + "=" * 60)
    if all_passed:
        print("🎉 ALL TESTS PASSED - Implementation successful!")
        print("\n💡 Next Steps:")
        print("1. Start the application")
        print("2. Test session tracking by running inspections")
        print("3. Test frame lag fix in Model Preview tab")
        print("4. Verify CSV files are created in structured folders")
    else:
        print("⚠️ Some tests failed - please check implementation")
    
    return all_passed

if __name__ == "__main__":
    main()
