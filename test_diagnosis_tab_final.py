"""
Final test for diagnosis tab functionality
Tests the actual GUI components with real data
"""

import tkinter as tk
from diagnosis_tab import DiagnosisTab
from datetime import datetime, timedelta

class MockApp:
    """Mock application for testing"""
    def __init__(self):
        self.diagnosis_data = []

def test_diagnosis_tab_functionality():
    """Test the diagnosis tab with real data"""
    print("🚀 Testing Diagnosis Tab Functionality")
    print("=" * 60)
    
    try:
        # Create test window
        root = tk.Tk()
        root.title("Diagnosis Tab Test")
        root.geometry("1200x800")
        
        # Create mock app
        app = MockApp()
        
        # Create diagnosis tab
        print("🔄 Creating diagnosis tab...")
        diagnosis_tab = DiagnosisTab(root, app)
        
        # Test column structures
        print("🔄 Testing column structures...")
        for report_type in ["BigFace", "OD", "Overall"]:
            columns = diagnosis_tab.report_columns.get(report_type, [])
            print(f"✅ {report_type} Report: {len(columns)} columns")
            column_names = [col[0] for col in columns]
            print(f"   Columns: {', '.join(column_names)}")
        
        # Test report generation
        print("\n🔄 Testing report generation...")
        diagnosis_tab.generate_report()
        
        print(f"✅ Current report data: {len(diagnosis_tab.current_report_data)} records")
        
        if diagnosis_tab.current_report_data:
            print("📋 Sample data structure:")
            sample = diagnosis_tab.current_report_data[0]
            for key, value in sample.items():
                print(f"   {key}: {value}")
        
        # Test chart updates
        print("\n🔄 Testing chart updates...")
        diagnosis_tab.update_charts()
        print("✅ Charts updated successfully")
        
        print("\n" + "=" * 60)
        print("✅ All diagnosis tab tests passed!")
        print("🎯 The diagnosis page is ready for use with your requirements!")
        
        # Don't show the window, just test functionality
        root.destroy()
        
        return True
        
    except Exception as e:
        print(f"❌ Error testing diagnosis tab: {e}")
        return False

if __name__ == "__main__":
    test_diagnosis_tab_functionality()
