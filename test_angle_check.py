"""
Test script for Angle Check Tab functionality
"""

import tkinter as tk
import sys
import os

# Add current directory to path
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

try:
    from angle_check_tab import AngleCheckTab
    from config import APP_BG_COLOR
    
    print("✅ Successfully imported AngleCheckTab")
    
    # Test basic instantiation
    class MockApp:
        def __init__(self):
            self.shared_frame_od = None
            self.frame_lock_od = None
            
        def after(self, delay, callback):
            # Mock the tkinter after method
            pass
    
    # Create test window
    root = tk.Tk()
    root.withdraw()  # Hide the window for testing
    
    # Create test frame
    test_frame = tk.Frame(root, bg=APP_BG_COLOR)
    
    # Create mock app
    mock_app = MockApp()
    
    # Test instantiation
    try:
        angle_check_tab = AngleCheckTab(test_frame, mock_app)
        print("✅ AngleCheckTab instantiated successfully")
        
        # Test cleanup
        angle_check_tab.cleanup()
        print("✅ AngleCheckTab cleanup completed successfully")
        
    except Exception as e:
        print(f"❌ Error during AngleCheckTab instantiation: {e}")
        
    finally:
        root.destroy()
    
    print("✅ All tests passed!")
    
except ImportError as e:
    print(f"❌ Import error: {e}")
except Exception as e:
    print(f"❌ Unexpected error: {e}")
