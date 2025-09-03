"""
Test Script for Frame Capture Timeout Monitoring

This script tests the new frame capture timeout alert system that monitors
capture_frames_bigface and capture_frames_od processes for 7-second timeouts.

Features tested:
- Frame capture timeout detection (7 seconds)
- Popup alert display with restart/continue options
- Integration with inspection start/stop
- Shared data monitoring
"""

import tkinter as tk
from tkinter import messagebox
import threading
import time
from datetime import datetime
import sys
import os

# Add the project root to the path so we can import modules
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

from popup_alert_system import PopupAlertSystem

class FrameCaptureTimeoutTestApp:
    """Test application for frame capture timeout monitoring"""
    
    def __init__(self):
        self.root = tk.Tk()
        self.root.title("Frame Capture Timeout Monitoring Test")
        self.root.geometry("900x800")
        self.root.configure(bg="#2c3e50")
        
        # Initialize popup system
        self.popup_system = PopupAlertSystem(self.root)
        
        # Mock inspection and frame capture state
        self.inspection_running = False
        self.frame_monitoring_active = False
        
        # Mock shared data to simulate capture processes
        self.mock_shared_data = {
            'bf_last_frame_time': time.time(),
            'od_last_frame_time': time.time(),
            'bf_frame_count': 0,
            'od_frame_count': 0
        }
        
        # Test monitoring flags
        self.test_monitoring_active = False
        self.test_monitoring_thread = None
        
        self.setup_ui()
        self.start_logging()
    
    def setup_ui(self):
        """Setup test UI"""
        # Title
        title_label = tk.Label(
            self.root,
            text="Frame Capture Timeout Monitoring Test",
            font=("Arial", 16, "bold"),
            bg="#2c3e50",
            fg="white"
        )
        title_label.pack(pady=20)
        
        # Description
        desc_text = (
            "This test verifies frame capture timeout monitoring functionality:\n"
            "• Wait for initial frame capture from both cameras\n"
            "• THEN monitor for 7-second timeout after frames start\n"
            "• Single combined alert (not separate camera alerts)\n"
            "• Stop & Restart or Continue options\n"
            "• Integration with inspection state"
        )
        
        desc_label = tk.Label(
            self.root,
            text=desc_text,
            font=("Arial", 10),
            bg="#2c3e50",
            fg="white",
            justify=tk.LEFT
        )
        desc_label.pack(pady=10)
        
        # Control buttons frame
        control_frame = tk.Frame(self.root, bg="#2c3e50")
        control_frame.pack(pady=20)
        
        # Start/Stop Inspection buttons
        self.start_inspection_btn = tk.Button(
            control_frame,
            text="START INSPECTION",
            font=("Arial", 12, "bold"),
            bg="#28a745",
            fg="white",
            width=20,
            command=self.start_inspection
        )
        self.start_inspection_btn.pack(side=tk.LEFT, padx=10)
        
        self.stop_inspection_btn = tk.Button(
            control_frame,
            text="STOP INSPECTION",
            font=("Arial", 12, "bold"),
            bg="#dc3545",
            fg="white",
            width=20,
            command=self.stop_inspection,
            state=tk.DISABLED
        )
        self.stop_inspection_btn.pack(side=tk.LEFT, padx=10)
        
        # Test scenario buttons frame
        test_frame = tk.Frame(self.root, bg="#2c3e50")
        test_frame.pack(pady=20)
        
        test_label = tk.Label(
            test_frame,
            text="Test Scenarios (requires inspection running):",
            font=("Arial", 12, "bold"),
            bg="#2c3e50",
            fg="white"
        )
        test_label.pack(pady=(0, 10))
        
        # Test buttons
        self.stop_bf_btn = tk.Button(
            test_frame,
            text="Stop BF Frames",
            font=("Arial", 10),
            bg="#f39c12",
            fg="white",
            width=18,
            command=self.stop_bf_frames
        )
        self.stop_bf_btn.pack(side=tk.LEFT, padx=5)
        
        self.stop_od_btn = tk.Button(
            test_frame,
            text="Stop OD Frames",
            font=("Arial", 10),
            bg="#f39c12",
            fg="white",
            width=18,
            command=self.stop_od_frames
        )
        self.stop_od_btn.pack(side=tk.LEFT, padx=5)
        
        self.stop_both_btn = tk.Button(
            test_frame,
            text="Stop Both Cameras",
            font=("Arial", 10),
            bg="#e74c3c",
            fg="white",
            width=18,
            command=self.stop_both_frames
        )
        self.stop_both_btn.pack(side=tk.LEFT, padx=5)
        
        self.resume_frames_btn = tk.Button(
            test_frame,
            text="Resume All Frames",
            font=("Arial", 10),
            bg="#28a745",
            fg="white",
            width=18,
            command=self.resume_all_frames
        )
        self.resume_frames_btn.pack(side=tk.LEFT, padx=5)
        
        # Status display frame
        status_frame = tk.Frame(self.root, bg="#34495e", relief=tk.RAISED, bd=2)
        status_frame.pack(fill=tk.BOTH, expand=True, padx=20, pady=20)
        
        status_title = tk.Label(
            status_frame,
            text="Real-Time Status",
            font=("Arial", 14, "bold"),
            bg="#34495e",
            fg="white"
        )
        status_title.pack(pady=10)
        
        # State text area
        self.state_text = tk.Text(
            status_frame,
            height=12,
            bg="#2c3e50",
            fg="white",
            font=("Courier", 10),
            wrap=tk.WORD
        )
        self.state_text.pack(fill=tk.BOTH, expand=True, padx=10, pady=10)
        
        # Log display frame
        log_frame = tk.Frame(self.root, bg="#34495e", relief=tk.RAISED, bd=2)
        log_frame.pack(fill=tk.BOTH, expand=True, padx=20, pady=(0, 20))
        
        log_title = tk.Label(
            log_frame,
            text="Event Log",
            font=("Arial", 14, "bold"),
            bg="#34495e",
            fg="white"
        )
        log_title.pack(pady=10)
        
        # Log text area with scrollbar
        log_text_frame = tk.Frame(log_frame, bg="#34495e")
        log_text_frame.pack(fill=tk.BOTH, expand=True, padx=10, pady=10)
        
        self.log_text = tk.Text(
            log_text_frame,
            height=8,
            bg="#1a252f",
            fg="#00ff00",
            font=("Courier", 9),
            wrap=tk.WORD
        )
        
        log_scrollbar = tk.Scrollbar(log_text_frame, orient=tk.VERTICAL, command=self.log_text.yview)
        self.log_text.config(yscrollcommand=log_scrollbar.set)
        
        self.log_text.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        log_scrollbar.pack(side=tk.RIGHT, fill=tk.Y)
        
        # Start state display updates
        self.update_state_display()
    
    def start_inspection(self):
        """Start inspection and activate timeout monitoring"""
        if self.inspection_running:
            self.log("⚠️ Inspection is already running")
            return
        
        try:
            self.inspection_running = True
            
            # Activate popup system monitoring
            self.popup_system.set_inspection_active(True)
            
            # Reset frame times
            current_time = time.time()
            self.mock_shared_data['bf_last_frame_time'] = current_time
            self.mock_shared_data['od_last_frame_time'] = current_time
            
            # Update UI
            self.start_inspection_btn.config(state=tk.DISABLED)
            self.stop_inspection_btn.config(state=tk.NORMAL)
            
            # Start mock frame monitoring
            self.start_mock_frame_simulation()
            
            self.log("✅ Inspection started - frame timeout monitoring activated")
            
        except Exception as e:
            self.log(f"❌ Error starting inspection: {e}")
    
    def stop_inspection(self):
        """Stop inspection and deactivate monitoring"""
        if not self.inspection_running:
            self.log("⚠️ Inspection is not running")
            return
        
        try:
            self.inspection_running = False
            
            # Deactivate popup system monitoring
            self.popup_system.set_inspection_active(False)
            
            # Stop mock frame simulation
            self.stop_mock_frame_simulation()
            
            # Update UI
            self.start_inspection_btn.config(state=tk.NORMAL)
            self.stop_inspection_btn.config(state=tk.DISABLED)
            
            self.log("✅ Inspection stopped - frame timeout monitoring deactivated")
            
        except Exception as e:
            self.log(f"❌ Error stopping inspection: {e}")
    
    def start_mock_frame_simulation(self):
        """Start simulating frame capture activity"""
        self.test_monitoring_active = True
        self.test_monitoring_thread = threading.Thread(
            target=self._mock_frame_simulation_loop,
            daemon=True,
            name="MockFrameSimulation"
        )
        self.test_monitoring_thread.start()
        self.log("🎬 Mock frame simulation started")
    
    def stop_mock_frame_simulation(self):
        """Stop mock frame simulation"""
        self.test_monitoring_active = False
        if self.test_monitoring_thread:
            self.test_monitoring_thread.join(timeout=2)
        self.log("🎬 Mock frame simulation stopped")
    
    def _mock_frame_simulation_loop(self):
        """Simulate frame capture activity"""
        bf_active = True
        od_active = True
        frame_count = 0
        
        while self.test_monitoring_active and self.inspection_running:
            try:
                current_time = time.time()
                frame_count += 1
                
                # Update frame times if cameras are "active"
                if bf_active:
                    self.mock_shared_data['bf_last_frame_time'] = current_time
                    self.mock_shared_data['bf_frame_count'] = frame_count
                    # Update popup system
                    self.popup_system.update_frame_capture_time('bf')
                
                if od_active:
                    self.mock_shared_data['od_last_frame_time'] = current_time
                    self.mock_shared_data['od_frame_count'] = frame_count
                    # Update popup system
                    self.popup_system.update_frame_capture_time('od')
                
                # Check for stop commands
                bf_active = self.mock_shared_data.get('bf_active', True)
                od_active = self.mock_shared_data.get('od_active', True)
                
                time.sleep(1)  # Simulate 1 FPS for easy monitoring
                
            except Exception as e:
                self.log(f"❌ Error in mock frame simulation: {e}")
                time.sleep(1)
    
    def stop_bf_frames(self):
        """Stop BigFace frame simulation"""
        self.mock_shared_data['bf_active'] = False
        self.log("🛑 BigFace frame capture stopped (simulated)")
    
    def stop_od_frames(self):
        """Stop OD frame simulation"""
        self.mock_shared_data['od_active'] = False
        self.log("🛑 OD frame capture stopped (simulated)")
    
    def stop_both_frames(self):
        """Stop both frame simulations"""
        self.mock_shared_data['bf_active'] = False
        self.mock_shared_data['od_active'] = False
        self.log("🛑 Both camera frame captures stopped (simulated)")
    
    def resume_all_frames(self):
        """Resume all frame simulations"""
        self.mock_shared_data['bf_active'] = True
        self.mock_shared_data['od_active'] = True
        current_time = time.time()
        self.mock_shared_data['bf_last_frame_time'] = current_time
        self.mock_shared_data['od_last_frame_time'] = current_time
        self.log("✅ All frame captures resumed (simulated)")
    
    def update_state_display(self):
        """Update real-time state display"""
        try:
            current_time = time.time()
            
            state_info = f"FRAME CAPTURE TIMEOUT MONITORING STATUS\n"
            state_info += f"=" * 50 + "\n\n"
            
            state_info += f"Inspection Running: {'YES' if self.inspection_running else 'NO'}\n"
            state_info += f"Popup System Active: {'YES' if self.popup_system.is_inspection_active() else 'NO'}\n"
            state_info += f"Test Simulation Active: {'YES' if self.test_monitoring_active else 'NO'}\n\n"
            
            if self.inspection_running:
                # Get frame capture monitoring states
                monitor = self.popup_system.condition_monitors.get('frame_capture_timeout', {})
                bf_started = monitor.get('bf_frames_started', False)
                od_started = monitor.get('od_frames_started', False)
                monitoring_active = monitor.get('monitoring_active', False)
                
                bf_time = self.mock_shared_data.get('bf_last_frame_time', 0)
                od_time = self.mock_shared_data.get('od_last_frame_time', 0)
                
                bf_elapsed = current_time - bf_time if bf_time else 0
                od_elapsed = current_time - od_time if od_time else 0
                
                bf_active = self.mock_shared_data.get('bf_active', True)
                od_active = self.mock_shared_data.get('od_active', True)
                
                state_info += f"FRAME CAPTURE INITIALIZATION:\n"
                state_info += f"  BigFace frames started: {'YES' if bf_started else 'NO'}\n"
                state_info += f"  OD frames started: {'YES' if od_started else 'NO'}\n"
                state_info += f"  Timeout monitoring active: {'YES' if monitoring_active else 'WAITING FOR INITIAL FRAMES'}\n\n"
                
                state_info += f"BigFace Camera:\n"
                state_info += f"  Status: {'ACTIVE' if bf_active else 'STOPPED'}\n"
                state_info += f"  Time since last frame: {bf_elapsed:.1f}s"
                if monitoring_active and bf_elapsed > 7:
                    state_info += " ⚠️ TIMEOUT!"
                state_info += "\n"
                state_info += f"  Frame count: {self.mock_shared_data.get('bf_frame_count', 0)}\n\n"
                
                state_info += f"OD Camera:\n"
                state_info += f"  Status: {'ACTIVE' if od_active else 'STOPPED'}\n"
                state_info += f"  Time since last frame: {od_elapsed:.1f}s"
                if monitoring_active and od_elapsed > 7:
                    state_info += " ⚠️ TIMEOUT!"
                state_info += "\n"
                state_info += f"  Frame count: {self.mock_shared_data.get('od_frame_count', 0)}\n\n"
                
            else:
                state_info += "Frame Monitoring: N/A (inspection not running)\n\n"
            
            state_info += f"Current Time: {datetime.now().strftime('%H:%M:%S')}\n"
            state_info += f"Timeout Threshold: 7 seconds (after initial capture)\n"
            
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
        self.log("📋 Frame Capture Timeout Monitoring Test Started")
        self.log("📋 This test verifies frame capture timeout functionality:")
        self.log("   • Wait for initial frame capture from both cameras")
        self.log("   • THEN monitor for 7-second timeout after frames start")
        self.log("   • Single combined alert (not separate camera alerts)")
        self.log("   • Only works when inspection is RUNNING")
        self.log("")
        self.log("🎮 Instructions:")
        self.log("   1. Click 'START INSPECTION' to begin monitoring")
        self.log("   2. Wait for both cameras to start capturing frames")
        self.log("   3. Use test buttons to simulate frame capture failures")
        self.log("   4. Watch for popup alert after 7 seconds of no frames")
        self.log("   5. Test different user responses")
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

def main():
    """Main entry point"""
    print("🔄 Starting Frame Capture Timeout Monitoring Test...")
    
    try:
        app = FrameCaptureTimeoutTestApp()
        app.run()
    except Exception as e:
        print(f"❌ Failed to start test application: {e}")
        import traceback
        traceback.print_exc()

if __name__ == "__main__":
    main() 