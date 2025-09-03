"""
Test Script for PLC Alarm System

This script tests the PLC alarm system functionality by simulating
unreachable peer errors and verifying the popup behavior.
"""

import tkinter as tk
import threading
import time
from plc_alarm_system import PLCAlarmSystem
from config import PLC_CONFIG


class TestPLCAlarmApp(tk.Tk):
    """Test application for PLC alarm system"""
    
    def __init__(self):
        super().__init__()
        self.title("PLC Alarm System Test")
        self.geometry("600x400")
        self.configure(bg="#0a2158")
        
        # Initialize PLC alarm system
        self.plc_alarm_system = PLCAlarmSystem(self, PLC_CONFIG)
        
        # Create test interface
        self.create_test_interface()
        
        print("✅ Test application initialized")
    
    def create_test_interface(self):
        """Create the test interface"""
        # Main frame
        main_frame = tk.Frame(self, bg="#0a2158", padx=20, pady=20)
        main_frame.pack(fill=tk.BOTH, expand=True)
        
        # Title
        title_label = tk.Label(
            main_frame,
            text="PLC Alarm System Test",
            font=("Arial", 18, "bold"),
            fg="white",
            bg="#0a2158"
        )
        title_label.pack(pady=(0, 30))
        
        # Test buttons frame
        button_frame = tk.Frame(main_frame, bg="#0a2158")
        button_frame.pack(pady=20)
        
        # Test button 1: Simulate unreachable peer error
        test_button1 = tk.Button(
            button_frame,
            text="Test Unreachable Peer Error",
            font=("Arial", 12, "bold"),
            bg="#dc3545",
            fg="white",
            width=25,
            height=2,
            command=self.test_unreachable_peer_error
        )
        test_button1.pack(pady=10)
        
        # Test button 2: Simulate connection timeout
        test_button2 = tk.Button(
            button_frame,
            text="Test Connection Timeout",
            font=("Arial", 12, "bold"),
            bg="#ffc107",
            fg="black",
            width=25,
            height=2,
            command=self.test_connection_timeout
        )
        test_button2.pack(pady=10)
        
        # Test button 3: Simulate network error
        test_button3 = tk.Button(
            button_frame,
            text="Test Network Error",
            font=("Arial", 12, "bold"),
            bg="#17a2b8",
            fg="white",
            width=25,
            height=2,
            command=self.test_network_error
        )
        test_button3.pack(pady=10)
        
        # Status label
        self.status_label = tk.Label(
            main_frame,
            text="Ready for testing",
            font=("Arial", 10),
            fg="white",
            bg="#0a2158"
        )
        self.status_label.pack(pady=20)
        
        # Instructions
        instructions = tk.Label(
            main_frame,
            text=(
                "Instructions:\n"
                "1. Click any test button to simulate a PLC error\n"
                "2. An alert popup will appear with error details\n"
                "3. Click 'OK' to close the popup\n"
                "4. The application will automatically close\n"
                "5. Test different error types to verify detection"
            ),
            font=("Arial", 10),
            fg="lightgray",
            bg="#0a2158",
            justify=tk.LEFT
        )
        instructions.pack(pady=20)
    
    def test_unreachable_peer_error(self):
        """Test unreachable peer error simulation"""
        self.status_label.config(text="Testing unreachable peer error...")
        print("🧪 Testing unreachable peer error")
        
        # Simulate the error by directly calling the alarm system
        error = Exception("Unreachable peer")
        self.plc_alarm_system._handle_plc_disconnection(error)
    
    def test_connection_timeout(self):
        """Test connection timeout simulation"""
        self.status_label.config(text="Testing connection timeout...")
        print("🧪 Testing connection timeout")
        
        # Simulate the error by directly calling the alarm system
        error = Exception("Connection timeout")
        self.plc_alarm_system._handle_plc_disconnection(error)
    
    def test_network_error(self):
        """Test network error simulation"""
        self.status_label.config(text="Testing network error...")
        print("🧪 Testing network error")
        
        # Simulate the error by directly calling the alarm system
        error = Exception("Network is unreachable")
        self.plc_alarm_system._handle_plc_disconnection(error)


def test_plc_connection_monitoring():
    """Test PLC connection monitoring functionality"""
    print("\n🧪 Testing PLC connection monitoring...")
    
    # Create test app
    app = TestPLCAlarmApp()
    
    # Start PLC alarm monitoring
    app.plc_alarm_system.start_monitoring()
    
    print("✅ PLC alarm monitoring started")
    print("📋 Test interface ready - click buttons to test different scenarios")
    
    # Run the application
    app.mainloop()


if __name__ == "__main__":
    print("🚨 PLC Alarm System Test")
    print("=" * 50)
    
    # Test the system
    test_plc_connection_monitoring() 