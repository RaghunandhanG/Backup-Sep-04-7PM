#!/usr/bin/env python3
"""
Test script for settings tab with model name column
"""

import sys
import os
import tkinter as tk
from datetime import datetime

# Add the current directory to the path
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

try:
    from database import DatabaseManager
    from settings_tab import SettingsTab
    print("✅ Successfully imported required modules")
except ImportError as e:
    print(f"❌ Import error: {e}")
    sys.exit(1)

def test_settings_gui():
    """Test the settings GUI with model name column"""
    print("🖥️ Testing Settings GUI with Model Name Column")
    print("=" * 50)
    
    # Create root window
    root = tk.Tk()
    root.title("Settings History Test")
    root.geometry("1200x700")
    root.configure(bg="#0a2158")
    
    # Create mock app instance
    class MockApp:
        def __init__(self):
            self.db_manager = DatabaseManager()
            self.current_role = "Super Admin"
            self.current_user = "test_user"
            self.custom_gui_title = "TEST_WELVISION"
    
    # Initialize mock app
    mock_app = MockApp()
    
    if mock_app.db_manager.connect():
        print("✅ Database connected successfully")
        
        # Create settings tab
        settings_tab = SettingsTab(root, mock_app)
        print("✅ Settings tab created successfully")
        
        # Create a test button to show history
        test_btn = tk.Button(root, text="🔧 Show Threshold History", 
                           font=("Arial", 14, "bold"), bg="#28a745", fg="white",
                           command=settings_tab.show_setting_history)
        test_btn.pack(pady=20)
        
        info_label = tk.Label(root, 
                             text="Click the button above to view threshold history with model names.\n"
                                  "You should see a Model Name column in the table.",
                             font=("Arial", 12), fg="white", bg="#0a2158")
        info_label.pack(pady=10)
        
        print("✅ GUI initialized successfully")
        print("🔧 Check the threshold history table for the new Model Name column")
        
        # Run the GUI
        root.mainloop()
        
    else:
        print("❌ Failed to connect to database")
        messagebox.showerror("Database Error", "Failed to connect to database")

if __name__ == "__main__":
    test_settings_gui()
