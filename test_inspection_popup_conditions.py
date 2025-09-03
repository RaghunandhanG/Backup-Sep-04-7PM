"""
Test Script for Inspection Popup Conditions
Tests the three critical popup conditions that only trigger during inspection:
1. PLC No Response (5 seconds) - Yes/No buttons
2. No Roller Detected (15 seconds) - Yes/No buttons 
3. 10 Consecutive NOT OK Rollers - OK button only
"""

import tkinter as tk
from tkinter import ttk, messagebox
import threading
import time
from datetime import datetime
import sys
import os

# Add the project root to the path so we can import modules
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

from popup_alert_system import PopupAlertSystem

class InspectionPopupTestApp:
    """Test application for inspection-specific popup conditions"""
    
    def __init__(self):
        self.root = tk.Tk()
        self.root.title("Inspection Popup Conditions Test")
        self.root.geometry("800x900")
        self.root.configure(bg="#2c3e50")
        
        # Initialize popup system
        self.popup_system = PopupAlertSystem(self.root)
        
        # Mock inspection state
        self.inspection_running = False
        self.last_plc_response_time = time.time()
        self.last_roller_detection_time = time.time()
        self.consecutive_not_ok_count = 0
        
        # Test monitoring flags
        self.monitoring_active = False
        self.monitoring_thread = None
        
        self.setup_ui()
        self.start_logging()
        
    def setup_ui(self):
        """Setup the test UI"""
        # Title
        title_label = tk.Label(self.root, text="Inspection Popup Conditions Test", 
                              font=("Arial", 18, "bold"), fg="white", bg="#2c3e50")
        title_label.pack(pady=20)
        
        # Instructions
        instructions = tk.Label(self.root, 
                               text="This tests the three popup conditions that only work during inspection:",
                               font=("Arial", 12), fg="white", bg="#2c3e50", wraplength=750)
        instructions.pack(pady=10)
        
        # Inspection control frame
        control_frame = tk.LabelFrame(self.root, text="Inspection Control", 
                                     font=("Arial", 12, "bold"), fg="white", bg="#2c3e50")
        control_frame.pack(fill=tk.X, padx=20, pady=10)
        
        # Start/Stop buttons
        button_frame = tk.Frame(control_frame, bg="#2c3e50")
        button_frame.pack(pady=10)
        
        self.start_button = tk.Button(button_frame, text="START INSPECTION", 
                                     font=("Arial", 12, "bold"), bg="#27ae60", fg="white",
                                     padx=20, pady=10, command=self.start_inspection)
        self.start_button.pack(side=tk.LEFT, padx=10)
        
        self.stop_button = tk.Button(button_frame, text="STOP INSPECTION", 
                                    font=("Arial", 12, "bold"), bg="#e74c3c", fg="white",
                                    padx=20, pady=10, command=self.stop_inspection,
                                    state=tk.DISABLED)
        self.stop_button.pack(side=tk.LEFT, padx=10)
        
        # Status display
        self.status_var = tk.StringVar(value="❌ Inspection NOT RUNNING - Popups will not appear")
        status_label = tk.Label(control_frame, textvariable=self.status_var,
                               font=("Arial", 12, "bold"), fg="#e74c3c", bg="#2c3e50")
        status_label.pack(pady=10)
        
        # Test conditions frame
        test_frame = tk.LabelFrame(self.root, text="Test Popup Conditions", 
                                  font=("Arial", 12, "bold"), fg="white", bg="#2c3e50")
        test_frame.pack(fill=tk.X, padx=20, pady=10)
        
        # Individual test buttons
        self.create_test_buttons(test_frame)
        
        # Current state display
        state_frame = tk.LabelFrame(self.root, text="Current State", 
                                   font=("Arial", 12, "bold"), fg="white", bg="#2c3e50")
        state_frame.pack(fill=tk.X, padx=20, pady=10)
        
        self.state_text = tk.Text(state_frame, height=6, bg="#34495e", fg="white",
                                 font=("Consolas", 10))
        state_scrollbar = tk.Scrollbar(state_frame, orient="vertical", command=self.state_text.yview)
        self.state_text.configure(yscrollcommand=state_scrollbar.set)
        
        self.state_text.pack(side="left", fill="both", expand=True, padx=5, pady=5)
        state_scrollbar.pack(side="right", fill="y")
        
        # Log display
        log_frame = tk.LabelFrame(self.root, text="Test Log", 
                                 font=("Arial", 12, "bold"), fg="white", bg="#2c3e50")
        log_frame.pack(fill=tk.BOTH, expand=True, padx=20, pady=10)
        
        self.log_text = tk.Text(log_frame, bg="#34495e", fg="white",
                               font=("Consolas", 9))
        log_scrollbar = tk.Scrollbar(log_frame, orient="vertical", command=self.log_text.yview)
        self.log_text.configure(yscrollcommand=log_scrollbar.set)
        
        self.log_text.pack(side="left", fill="both", expand=True, padx=5, pady=5)
        log_scrollbar.pack(side="right", fill="y")
        
        # Start state update timer
        self.update_state_display()
        
    def create_test_buttons(self, parent):
        """Create test buttons for each condition"""
        
        # Condition 1: PLC No Response
        plc_frame = tk.Frame(parent, bg="#2c3e50")
        plc_frame.pack(fill=tk.X, padx=10, pady=5)
        
        plc_label = tk.Label(plc_frame, text="1. PLC No Response (5 sec):", 
                            font=("Arial", 11, "bold"), fg="white", bg="#2c3e50", width=25, anchor="w")
        plc_label.pack(side=tk.LEFT)
        
        plc_button = tk.Button(plc_frame, text="Test PLC Timeout", 
                              font=("Arial", 10), bg="#e74c3c", fg="white",
                              padx=15, pady=5, command=self.test_plc_timeout)
        plc_button.pack(side=tk.LEFT, padx=10)
        
        # Condition 2: No Roller Detected
        roller_frame = tk.Frame(parent, bg="#2c3e50")
        roller_frame.pack(fill=tk.X, padx=10, pady=5)
        
        roller_label = tk.Label(roller_frame, text="2. No Roller Detected (15 sec):", 
                               font=("Arial", 11, "bold"), fg="white", bg="#2c3e50", width=25, anchor="w")
        roller_label.pack(side=tk.LEFT)
        
        roller_button = tk.Button(roller_frame, text="Test Roller Timeout", 
                                 font=("Arial", 10), bg="#f39c12", fg="white",
                                 padx=15, pady=5, command=self.test_roller_timeout)
        roller_button.pack(side=tk.LEFT, padx=10)
        
        # Condition 3: 10 Consecutive NOT OK
        consecutive_frame = tk.Frame(parent, bg="#2c3e50")
        consecutive_frame.pack(fill=tk.X, padx=10, pady=5)
        
        consecutive_label = tk.Label(consecutive_frame, text="3. 10 Consecutive NOT OK:", 
                                    font=("Arial", 11, "bold"), fg="white", bg="#2c3e50", width=25, anchor="w")
        consecutive_label.pack(side=tk.LEFT)
        
        consecutive_button = tk.Button(consecutive_frame, text="Test 10 NOT OK", 
                                      font=("Arial", 10), bg="#8e44ad", fg="white",
                                      padx=15, pady=5, command=self.test_consecutive_not_ok)
        consecutive_button.pack(side=tk.LEFT, padx=10)
        
        # Sequential test button
        sequential_frame = tk.Frame(parent, bg="#2c3e50")
        sequential_frame.pack(fill=tk.X, padx=10, pady=15)
        
        sequential_button = tk.Button(sequential_frame, text="RUN ALL TESTS SEQUENTIALLY", 
                                     font=("Arial", 12, "bold"), bg="#2980b9", fg="white",
                                     padx=20, pady=10, command=self.run_sequential_tests)
        sequential_button.pack()
        
    def start_inspection(self):
        """Start mock inspection"""
        try:
            self.inspection_running = True
            self.popup_system.set_inspection_active(True)
            
            # Reset timers
            self.last_plc_response_time = time.time()
            self.last_roller_detection_time = time.time()
            self.consecutive_not_ok_count = 0
            
            # Update UI
            self.start_button.config(state=tk.DISABLED)
            self.stop_button.config(state=tk.NORMAL)
            self.status_var.set("✅ Inspection RUNNING - Popups will now appear")
            
            # Start monitoring
            self.start_monitoring()
            
            self.log(f"🚀 INSPECTION STARTED - Popup monitoring activated")
            self.log(f"   • PLC timeout threshold: 5 seconds")
            self.log(f"   • Roller detection timeout: 15 seconds")
            self.log(f"   • Consecutive NOT OK threshold: 10 rollers")
            
        except Exception as e:
            self.log(f"❌ Error starting inspection: {e}")
            
    def stop_inspection(self):
        """Stop mock inspection"""
        try:
            self.inspection_running = False
            self.popup_system.set_inspection_active(False)
            
            # Update UI
            self.start_button.config(state=tk.NORMAL)
            self.stop_button.config(state=tk.DISABLED)
            self.status_var.set("❌ Inspection NOT RUNNING - Popups will not appear")
            
            # Stop monitoring
            self.stop_monitoring()
            
            self.log(f"⏹️ INSPECTION STOPPED - Popup monitoring deactivated")
            
        except Exception as e:
            self.log(f"❌ Error stopping inspection: {e}")
            
    def start_monitoring(self):
        """Start background monitoring of conditions"""
        if not self.monitoring_active:
            self.monitoring_active = True
            self.monitoring_thread = threading.Thread(target=self.monitor_conditions, daemon=True)
            self.monitoring_thread.start()
            
    def stop_monitoring(self):
        """Stop background monitoring"""
        self.monitoring_active = False
        
    def monitor_conditions(self):
        """Background monitoring thread"""
        while self.monitoring_active and self.inspection_running:
            try:
                current_time = time.time()
                
                # Check PLC timeout
                if current_time - self.last_plc_response_time > 5:
                    if self.popup_system.check_condition_4_plc_no_response(self.last_plc_response_time):
                        # User chose to retry, reset timer
                        self.last_plc_response_time = current_time
                        self.log("✅ PLC timeout popup: User chose to retry")
                    else:
                        # User chose to abort or popup failed
                        self.log("❌ PLC timeout popup: User chose to abort or popup failed")
                        
                # Check roller detection timeout
                if current_time - self.last_roller_detection_time > 15:
                    if self.popup_system.check_condition_8_no_roller_detected(self.last_roller_detection_time):
                        # User chose to continue waiting, reset timer
                        self.last_roller_detection_time = current_time
                        self.log("✅ Roller timeout popup: User chose to continue waiting")
                    else:
                        # User chose to pause or popup failed
                        self.log("❌ Roller timeout popup: User chose to pause or popup failed")
                
                time.sleep(1)
                
            except Exception as e:
                self.log(f"❌ Error in monitoring: {e}")
                time.sleep(1)
                
    def test_plc_timeout(self):
        """Test PLC no response condition"""
        if not self.inspection_running:
            messagebox.showwarning("Not Running", 
                                 "Start inspection first!\n\nPopups only work during inspection.")
            return
            
        self.log("🧪 Testing PLC No Response condition...")
        
        # Set PLC response time to 6 seconds ago
        self.last_plc_response_time = time.time() - 6
        
        # Trigger the check
        result = self.popup_system.check_condition_4_plc_no_response(self.last_plc_response_time)
        
        if result:
            self.log("✅ PLC popup test: User responded positively (retry)")
            self.last_plc_response_time = time.time()  # Reset timer
        else:
            self.log("❌ PLC popup test: User responded negatively (abort)")
            
    def test_roller_timeout(self):
        """Test no roller detected condition"""
        if not self.inspection_running:
            messagebox.showwarning("Not Running", 
                                 "Start inspection first!\n\nPopups only work during inspection.")
            return
            
        self.log("🧪 Testing No Roller Detected condition...")
        
        # Set roller detection time to 16 seconds ago
        self.last_roller_detection_time = time.time() - 16
        
        # Trigger the check
        result = self.popup_system.check_condition_8_no_roller_detected(self.last_roller_detection_time)
        
        if result:
            self.log("✅ Roller popup test: User chose to continue waiting")
            self.last_roller_detection_time = time.time()  # Reset timer
        else:
            self.log("❌ Roller popup test: User chose to pause")
            
    def test_consecutive_not_ok(self):
        """Test 10 consecutive NOT OK rollers condition"""
        if not self.inspection_running:
            messagebox.showwarning("Not Running", 
                                 "Start inspection first!\n\nPopups only work during inspection.")
            return
            
        self.log("🧪 Testing 10 Consecutive NOT OK Rollers condition...")
        
        # Set consecutive count to 10
        self.consecutive_not_ok_count = 10
        
        # Trigger the check
        self.popup_system.check_condition_5_consecutive_not_ok(self.consecutive_not_ok_count)
        
        self.log("✅ Consecutive NOT OK popup test: User acknowledged (OK button)")
        self.consecutive_not_ok_count = 0  # Reset counter
        
    def run_sequential_tests(self):
        """Run all tests sequentially with delays"""
        if not self.inspection_running:
            messagebox.showwarning("Not Running", 
                                 "Start inspection first!\n\nPopups only work during inspection.")
            return
            
        def run_tests():
            try:
                self.log("🔄 Starting sequential test of all conditions...")
                
                # Test 1: PLC No Response
                self.log("\n--- Test 1: PLC No Response ---")
                time.sleep(1)
                self.test_plc_timeout()
                
                # Wait between tests
                time.sleep(3)
                
                # Test 2: No Roller Detected
                self.log("\n--- Test 2: No Roller Detected ---")
                time.sleep(1)
                self.test_roller_timeout()
                
                # Wait between tests
                time.sleep(3)
                
                # Test 3: 10 Consecutive NOT OK
                self.log("\n--- Test 3: 10 Consecutive NOT OK ---")
                time.sleep(1)
                self.test_consecutive_not_ok()
                
                self.log("\n✅ Sequential test completed!")
                
            except Exception as e:
                self.log(f"❌ Error in sequential test: {e}")
                
        # Run in separate thread to avoid blocking UI
        test_thread = threading.Thread(target=run_tests, daemon=True)
        test_thread.start()
        
    def update_state_display(self):
        """Update current state display"""
        try:
            current_time = time.time()
            
            state_info = f"Inspection Running: {'YES' if self.inspection_running else 'NO'}\n"
            state_info += f"Popup System Active: {'YES' if self.popup_system.is_inspection_active() else 'NO'}\n"
            
            if self.inspection_running:
                plc_elapsed = current_time - self.last_plc_response_time
                roller_elapsed = current_time - self.last_roller_detection_time
                
                state_info += f"Time since last PLC response: {plc_elapsed:.1f}s {'(TIMEOUT!)' if plc_elapsed > 5 else ''}\n"
                state_info += f"Time since last roller detected: {roller_elapsed:.1f}s {'(TIMEOUT!)' if roller_elapsed > 15 else ''}\n"
                state_info += f"Consecutive NOT OK count: {self.consecutive_not_ok_count} {'(THRESHOLD!)' if self.consecutive_not_ok_count >= 10 else ''}\n"
            else:
                state_info += "PLC Response: N/A (inspection not running)\n"
                state_info += "Roller Detection: N/A (inspection not running)\n"
                state_info += "Consecutive Count: N/A (inspection not running)\n"
            
            state_info += f"Last Updated: {datetime.now().strftime('%H:%M:%S')}"
            
            self.state_text.delete(1.0, tk.END)
            self.state_text.insert(1.0, state_info)
            
            # Schedule next update
            self.root.after(1000, self.update_state_display)
            
        except Exception as e:
            print(f"Error updating state display: {e}")
            
    def log(self, message):
        """Add message to log display"""
        try:
            timestamp = datetime.now().strftime("%H:%M:%S")
            log_entry = f"[{timestamp}] {message}\n"
            
            self.log_text.insert(tk.END, log_entry)
            self.log_text.see(tk.END)
            
            # Also print to console
            print(log_entry.strip())
            
        except Exception as e:
            print(f"Error logging message: {e}")
            
    def start_logging(self):
        """Initialize logging"""
        self.log("📋 Inspection Popup Conditions Test Started")
        self.log("📋 This test verifies the three critical popup conditions:")
        self.log("   1. PLC No Response (5 seconds) - Yes/No buttons")
        self.log("   2. No Roller Detected (15 seconds) - Yes/No buttons") 
        self.log("   3. 10 Consecutive NOT OK Rollers - OK button only")
        self.log("📋 All conditions only work when inspection is RUNNING")
        self.log("")
        
    def run(self):
        """Run the test application"""
        try:
            self.log("🚀 Test application ready - Click START INSPECTION to begin")
            self.root.mainloop()
        except KeyboardInterrupt:
            self.log("👋 Test application closed by user")
        except Exception as e:
            self.log(f"❌ Fatal error: {e}")

if __name__ == "__main__":
    # Run the test application
    app = InspectionPopupTestApp()
    app.run() 