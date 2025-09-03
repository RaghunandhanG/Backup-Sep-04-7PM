#!/usr/bin/env python3
"""
Test Model Validation Fix

This script tests the updated model validation system to ensure the
"Model Validation Failed" error is resolved.
"""

import tkinter as tk
import sys
import os

# Add current directory to path
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

# Test validation function
def test_model_validation():
    print("🧪 Testing Model Validation Fix...")
    print("=" * 60)
    
    # Create a root window for tkinter variables
    root = tk.Tk()
    root.withdraw()  # Hide the window
    
    # Create a mock app instance
    class MockApp:
        def __init__(self):
            # Method 1: Legacy variables (should be added to main.py)
            self.od_model_var = tk.StringVar()
            self.bf_model_var = tk.StringVar()
            
            # Method 2: Current model objects
            self.current_od_model = None
            self.current_bf_model = None
            
            # Method 3: Model paths
            self.model_od_path = None
            self.model_bigface_path = None
            
            # Method 4: Display variables
            self.od_model_display_var = tk.StringVar()
            self.bf_model_display_var = tk.StringVar()
    
    # Import the popup system
    try:
        from popup_alert_system import PopupAlertSystem
        
        # Test Case 1: No models selected
        print("\n🔍 Test Case 1: No models selected")
        app1 = MockApp()
        popup1 = PopupAlertSystem(app1)
        
        available, message = popup1.validate_models_available()
        print(f"   Available: {available}")
        print(f"   Message: {message}")
        
        # Test Case 2: Only legacy variables set
        print("\n🔍 Test Case 2: Legacy variables set")
        app2 = MockApp()
        app2.od_model_var.set("Test_OD_Model")
        app2.bf_model_var.set("Test_BF_Model")
        popup2 = PopupAlertSystem(app2)
        
        available, message = popup2.validate_models_available()
        print(f"   Available: {available}")
        print(f"   Message: {message}")
        
        # Test Case 3: Model paths set
        print("\n🔍 Test Case 3: Model paths set")
        app3 = MockApp()
        app3.model_od_path = "path/to/od_model.pt"
        app3.model_bigface_path = "path/to/bf_model.pt"
        popup3 = PopupAlertSystem(app3)
        
        available, message = popup3.validate_models_available()
        print(f"   Available: {available}")
        print(f"   Message: {message}")
        
        # Test Case 4: Current model objects set
        print("\n🔍 Test Case 4: Current model objects set")
        app4 = MockApp()
        app4.current_od_model = {'model_path': 'path/to/od_model.pt', 'model_name': 'OD_Model'}
        app4.current_bf_model = {'model_path': 'path/to/bf_model.pt', 'model_name': 'BF_Model'}
        popup4 = PopupAlertSystem(app4)
        
        available, message = popup4.validate_models_available()
        print(f"   Available: {available}")
        print(f"   Message: {message}")
        
        # Test Case 5: Display variables set
        print("\n🔍 Test Case 5: Display variables set")
        app5 = MockApp()
        app5.od_model_display_var.set("OD_Model_Display")
        app5.bf_model_display_var.set("BF_Model_Display")
        popup5 = PopupAlertSystem(app5)
        
        available, message = popup5.validate_models_available()
        print(f"   Available: {available}")
        print(f"   Message: {message}")
        
        # Test Case 6: Partial selection (only OD)
        print("\n🔍 Test Case 6: Only OD model selected")
        app6 = MockApp()
        app6.od_model_var.set("OD_Model")
        popup6 = PopupAlertSystem(app6)
        
        available, message = popup6.validate_models_available()
        print(f"   Available: {available}")
        print(f"   Message: {message}")
        
        print("\n" + "=" * 60)
        print("✅ Model validation test completed successfully!")
        
        # Clean up
        root.destroy()
        
    except Exception as e:
        print(f"❌ Error during model validation test: {e}")
        import traceback
        traceback.print_exc()
        root.destroy()

if __name__ == "__main__":
    test_model_validation()
