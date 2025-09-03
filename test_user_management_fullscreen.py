"""
Test script to verify User Management tab button visibility in full-screen mode
"""

import tkinter as tk
import tkinter.ttk as ttk
import tkinter.messagebox as messagebox
from user_management_tab import UserManagementTab
import time

class MockApp:
    """Mock application for testing"""
    def __init__(self):
        self.current_user = "test_super_admin"
        self.current_role = "Super Admin"

class TestUserManagementFullScreen:
    def __init__(self):
        self.root = tk.Tk()
        self.root.title("User Management Full-Screen Test")
        self.root.geometry("1200x800")
        self.root.configure(bg="#0a2158")
        
        # Mock app instance
        self.app = MockApp()
        
        # Create notebook to simulate tab environment
        self.notebook = ttk.Notebook(self.root)
        self.notebook.pack(fill=tk.BOTH, expand=True, padx=10, pady=10)
        
        # User Management tab
        self.user_tab_frame = tk.Frame(self.notebook, bg="#0a2158")
        self.notebook.add(self.user_tab_frame, text="User Management")
        
        # Initialize User Management tab
        self.user_management_tab = UserManagementTab(self.user_tab_frame, self.app)
        
        # Add control buttons at the bottom
        control_frame = tk.Frame(self.root, bg="#0a2158")
        control_frame.pack(fill=tk.X, padx=10, pady=5)
        
        # Toggle full-screen button
        self.fullscreen = False
        self.toggle_btn = tk.Button(control_frame, text="Toggle Full-Screen", 
                                   font=("Arial", 12, "bold"), bg="#007bff", fg="white",
                                   command=self.toggle_fullscreen)
        self.toggle_btn.pack(side=tk.LEFT, padx=10)
        
        # Status label
        self.status_label = tk.Label(control_frame, text="Normal Mode", 
                                    font=("Arial", 12), fg="white", bg="#0a2158")
        self.status_label.pack(side=tk.LEFT, padx=20)
        
        # Close button
        close_btn = tk.Button(control_frame, text="Close Test", 
                             font=("Arial", 12, "bold"), bg="#dc3545", fg="white",
                             command=self.close_test)
        close_btn.pack(side=tk.RIGHT, padx=10)
        
        # Bind escape key to exit full-screen
        self.root.bind('<Escape>', lambda e: self.exit_fullscreen())
        
        print("✅ User Management Full-Screen Test initialized")
        print("📝 Instructions:")
        print("   - Click 'Toggle Full-Screen' to test full-screen mode")
        print("   - Press 'Escape' to exit full-screen mode")
        print("   - Verify that all User Management buttons are visible in both modes")
        
    def toggle_fullscreen(self):
        """Toggle between full-screen and normal mode"""
        if not self.fullscreen:
            self.enter_fullscreen()
        else:
            self.exit_fullscreen()
    
    def enter_fullscreen(self):
        """Enter full-screen mode"""
        self.fullscreen = True
        self.root.attributes('-fullscreen', True)
        self.toggle_btn.config(text="Exit Full-Screen")
        self.status_label.config(text="Full-Screen Mode", fg="#ffc107")
        print("🖥️ Entered full-screen mode - Check if User Management buttons are visible")
    
    def exit_fullscreen(self):
        """Exit full-screen mode"""
        self.fullscreen = False
        self.root.attributes('-fullscreen', False)
        self.toggle_btn.config(text="Toggle Full-Screen")
        self.status_label.config(text="Normal Mode", fg="white")
        print("🖥️ Exited full-screen mode")
    
    def close_test(self):
        """Close the test application"""
        print("👋 Closing User Management Full-Screen Test")
        self.root.destroy()
    
    def run(self):
        """Run the test application"""
        self.root.mainloop()

if __name__ == "__main__":
    test_app = TestUserManagementFullScreen()
    test_app.run()
