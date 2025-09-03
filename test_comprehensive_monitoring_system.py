#!/usr/bin/env python3
"""
Comprehensive Monitoring System Test
Tests all monitoring features implemented for WelVision application
"""

import sys
import os
import time
import threading
import tkinter as tk
from tkinter import messagebox
import cv2
import numpy as np
from datetime import datetime

# Add current directory to path
sys.path.append(os.getcwd())

try:
    from comprehensive_monitoring_system import ComprehensiveMonitoringSystem
except ImportError as e:
    print(f"❌ Error importing monitoring system: {e}")
    sys.exit(1)

class MockApp:
    """Mock application for testing monitoring system"""
    
    def __init__(self):
        self.root = tk.Tk()
        self.root.title("Monitoring System Test")
        self.root.geometry("600x400")
        
        # Initialize monitoring system
        self.monitoring_system = ComprehensiveMonitoringSystem(self)
        
        # Test controls
        self.create_test_interface()
        
        print("🧪 Mock application initialized for monitoring system testing")
    
    def create_test_interface(self):
        """Create test interface with buttons to trigger monitoring events"""
        
        tk.Label(self.root, text="Comprehensive Monitoring System Test", 
                font=("Arial", 16, "bold")).pack(pady=10)
        
        # Test buttons
        test_frame = tk.Frame(self.root)
        test_frame.pack(pady=10)
        
        tk.Button(test_frame, text="Start Monitoring", 
                 command=self.start_monitoring, bg="green", fg="white").pack(side=tk.LEFT, padx=5)
        
        tk.Button(test_frame, text="Start Inspection", 
                 command=self.start_inspection, bg="blue", fg="white").pack(side=tk.LEFT, padx=5)
        
        tk.Button(test_frame, text="Test Camera Disconnect", 
                 command=self.test_camera_disconnect, bg="orange", fg="white").pack(side=tk.LEFT, padx=5)
        
        # Test events frame
        events_frame = tk.Frame(self.root)
        events_frame.pack(pady=10)
        
        tk.Button(events_frame, text="Test 10 NOT OK Rollers", 
                 command=self.test_consecutive_not_ok, bg="red", fg="white").pack(side=tk.LEFT, padx=5)
        
        tk.Button(events_frame, text="Test Database Failure", 
                 command=self.test_database_failure, bg="purple", fg="white").pack(side=tk.LEFT, padx=5)
        
        tk.Button(events_frame, text="Test Image Storage Failure", 
                 command=self.test_image_storage_failure, bg="brown", fg="white").pack(side=tk.LEFT, padx=5)
        
        # Model loading test frame
        model_frame = tk.Frame(self.root)
        model_frame.pack(pady=10)
        
        tk.Button(model_frame, text="Test Model Load Success", 
                 command=self.test_model_load_success, bg="darkgreen", fg="white").pack(side=tk.LEFT, padx=5)
        
        tk.Button(model_frame, text="Test Model Load Failure", 
                 command=self.test_model_load_failure, bg="darkred", fg="white").pack(side=tk.LEFT, padx=5)
        
        # Login security test frame
        login_frame = tk.Frame(self.root)
        login_frame.pack(pady=10)
        
        tk.Button(login_frame, text="Test Login Security", 
                 command=self.test_login_security, bg="navy", fg="white").pack(side=tk.LEFT, padx=5)
        
        tk.Button(login_frame, text="Test PLC Timeout", 
                 command=self.test_plc_timeout, bg="maroon", fg="white").pack(side=tk.LEFT, padx=5)
        
        # Status display
        self.status_text = tk.Text(self.root, height=10, width=70)
        self.status_text.pack(pady=10, fill=tk.BOTH, expand=True)
        
        # Quit button
        tk.Button(self.root, text="Quit Test", command=self.quit_test, 
                 bg="gray", fg="white").pack(pady=10)
    
    def log_status(self, message):
        """Log status message to display"""
        timestamp = datetime.now().strftime("%H:%M:%S")
        self.status_text.insert(tk.END, f"[{timestamp}] {message}\n")
        self.status_text.see(tk.END)
        self.root.update()
    
    def start_monitoring(self):
        """Start the monitoring system"""
        self.monitoring_system.start_monitoring()
        self.log_status("✅ Monitoring system started")
    
    def start_inspection(self):
        """Start inspection mode"""
        self.monitoring_system.set_inspection_running(True)
        self.log_status("✅ Inspection mode started")
    
    def test_camera_disconnect(self):
        """Simulate camera disconnection"""
        self.log_status("🔍 Testing camera disconnection (wait 3 seconds)...")
        # Camera frames will timeout after 2 seconds of no reports
        # The monitoring system will detect this automatically
        
    def test_consecutive_not_ok(self):
        """Test consecutive NOT OK roller detection"""
        self.log_status("🔍 Simulating 10 consecutive NOT OK rollers...")
        
        def simulate_not_ok_rollers():
            for i in range(10):
                self.monitoring_system.report_roller_result(False)  # NOT OK
                self.log_status(f"   Roller {i+1}: NOT OK")
                time.sleep(0.5)
        
        threading.Thread(target=simulate_not_ok_rollers, daemon=True).start()
    
    def test_database_failure(self):
        """Test database failure detection"""
        self.monitoring_system.report_database_failure("test_operation", "Simulated database connection error")
        self.log_status("✅ Database failure test triggered")
    
    def test_image_storage_failure(self):
        """Test image storage failure detection"""
        self.monitoring_system.report_image_storage_failure("/invalid/path/test_image.jpg")
        self.log_status("✅ Image storage failure test triggered")
    
    def test_model_load_success(self):
        """Test model loading success"""
        self.monitoring_system.report_model_load_success("TestModel")
        self.log_status("✅ Model load success test triggered")
    
    def test_model_load_failure(self):
        """Test model loading failure"""
        self.monitoring_system.report_model_load_failure("TestModel", "Simulated model loading error")
        self.log_status("✅ Model load failure test triggered")
    
    def test_login_security(self):
        """Test login security limit"""
        self.log_status("🔍 Testing login security (4 failed attempts)...")
        
        def simulate_failed_logins():
            for i in range(4):
                self.monitoring_system.report_login_attempt("testuser", False)
                self.log_status(f"   Failed login attempt {i+1}")
                time.sleep(0.3)
        
        threading.Thread(target=simulate_failed_logins, daemon=True).start()
    
    def test_plc_timeout(self):
        """Test PLC connection timeout"""
        self.monitoring_system.start_plc_connection_timer()
        self.log_status("🔍 PLC timeout test started (wait 6 seconds)...")
        # The monitoring system will trigger timeout after 5 seconds
    
    def quit_test(self):
        """Stop monitoring and quit"""
        self.monitoring_system.stop_monitoring()
        self.log_status("✅ Monitoring system stopped")
        self.root.quit()
    
    def controlled_exit(self):
        """Handle controlled application exit"""
        self.log_status("🛑 Application exit requested by monitoring system")
        messagebox.showinfo("Exit", "Application exit was requested by the monitoring system")

def run_comprehensive_test():
    """Run comprehensive monitoring system test"""
    print("="*80)
    print("🧪 COMPREHENSIVE MONITORING SYSTEM TEST")
    print("="*80)
    print("This test validates all implemented monitoring features:")
    print("📹 Camera disconnection detection (>2 seconds)")
    print("💾 System disk monitoring (<10% free space)")
    print("📂 Image storage validation (file not found)")
    print("🚨 10 consecutive NOT OK rollers detection")
    print("🛑 Database write failure detection")
    print("🧠 Model loading verification")
    print("🔐 Login security limits (3 attempts)")
    print("🔌 PLC communication timeout (5 seconds)")
    print("="*80)
    print("\n💡 Instructions:")
    print("1. Click 'Start Monitoring' to begin")
    print("2. Click 'Start Inspection' to enable inspection-specific monitoring")
    print("3. Use test buttons to trigger various monitoring conditions")
    print("4. Observe popup alerts and console messages")
    print("5. Click 'Quit Test' when finished")
    print("\n🚀 Starting test application...\n")
    
    try:
        app = MockApp()
        app.root.mainloop()
        print("\n✅ Test completed successfully")
        
    except Exception as e:
        print(f"\n❌ Test failed with error: {e}")
        import traceback
        traceback.print_exc()

if __name__ == "__main__":
    run_comprehensive_test() 