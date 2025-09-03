"""
Camera Monitoring System with Name-Based Detection and Alarm Functionality

This system continuously monitors camera connectivity using device names instead of indices,
and provides alarm functionality when cameras are disconnected.

Camera Names:
- BF: "DFK 33GP1300e [BF]"
- OD: "DFK 33GP1300e [OD]"
"""

import threading
import time
import tkinter as tk
from tkinter import messagebox
from typing import Dict, Optional, Callable
import warnings
import os

# Import the existing name-based camera detector
from pure_name_camera_detector import PureNameCameraDetector
# Import GigE camera detector for Ethernet cameras
from gige_camera_detector import GigECameraDetector

class CameraMonitoringSystem:
    """
    Continuous camera monitoring system with name-based detection and alarm functionality.
    """
    
    def __init__(self, app_instance=None, check_interval=1.0):
        """
        Initialize the camera monitoring system.
        
        Args:
            app_instance: Reference to the main application instance (optional)
            check_interval: Interval between camera checks in seconds (default: 1.0)
        """
        self.app = app_instance
        self.monitoring_active = False
        self.monitoring_thread = None
        self.check_interval = check_interval  # Check interval in seconds
        self.consecutive_failures_threshold = 3  # Number of consecutive failures before alarm
        
        # Camera status tracking
        self.camera_status = {
            'BF': {
                'connected': False,
                'last_check': 0,
                'consecutive_failures': 0,
                'alarm_shown': False,
                'device_name': "DFK 33GP1300e [BF]"
            },
            'OD': {
                'connected': False,
                'last_check': 0,
                'consecutive_failures': 0,
                'alarm_shown': False,
                'device_name': "DFK 33GP1300e [OD]"
            }
        }
        
        # Initialize the name-based camera detector
        self.camera_detector = PureNameCameraDetector()
        
        # Initialize GigE camera detector for Ethernet cameras
        self.gige_detector = GigECameraDetector()
        
        # Thread safety
        self.lock = threading.RLock()
        
        # Callback for application closure
        self.close_application_callback = None
        
        print("✅ Camera Monitoring System initialized")
    
    def set_close_application_callback(self, callback: Callable):
        """
        Set callback function to close the application.
        
        Args:
            callback: Function to call when application should be closed
        """
        self.close_application_callback = callback
    
    def start_monitoring(self):
        """Start continuous camera monitoring"""
        if not self.monitoring_active:
            self.monitoring_active = True
            self.monitoring_thread = threading.Thread(
                target=self._monitoring_loop,
                daemon=True,
                name="CameraMonitoring"
            )
            self.monitoring_thread.start()
            print("✅ Camera monitoring started")
    
    def stop_monitoring(self):
        """Stop continuous camera monitoring"""
        self.monitoring_active = False
        if self.monitoring_thread and self.monitoring_thread.is_alive():
            self.monitoring_thread.join(timeout=2)
            print("✅ Camera monitoring stopped")
    
    def _monitoring_loop(self):
        """Main monitoring loop that runs in background thread"""
        while self.monitoring_active:
            try:
                current_time = time.time()
                
                # Check if enough time has passed since last check
                if current_time - self.camera_status['BF']['last_check'] >= self.check_interval:
                    self._check_camera_connectivity()
                
                time.sleep(0.5)  # Check every 0.5 seconds
                
            except Exception as e:
                print(f"❌ Error in camera monitoring loop: {e}")
                time.sleep(5)  # Wait longer on error
    
    def _check_camera_connectivity(self):
        """
        Check connectivity of both cameras using name-based detection.
        """
        try:
            # First try the original name-based detector
            detection_result = self.camera_detector.find_target_cameras()
            
            # If cameras not found with name-based detection, try GigE detection
            if not detection_result['bf_camera']['connected'] or not detection_result['od_camera']['connected']:
                print("📡 Trying GigE camera detection...")
                gige_result = self.gige_detector.find_target_cameras()
                
                # Use GigE results if they found cameras
                if gige_result['bf_camera']['connected']:
                    detection_result['bf_camera'] = gige_result['bf_camera']
                if gige_result['od_camera']['connected']:
                    detection_result['od_camera'] = gige_result['od_camera']
            
            current_time = time.time()
            
            # Update BF camera status
            bf_connected = detection_result['bf_camera']['connected']
            self._update_camera_status('BF', bf_connected, current_time)
            
            # Update OD camera status
            od_connected = detection_result['od_camera']['connected']
            self._update_camera_status('OD', od_connected, current_time)
            
            # Log status changes
            self._log_status_changes()
            
        except Exception as e:
            print(f"❌ Error checking camera connectivity: {e}")
            # Mark both cameras as disconnected on error
            current_time = time.time()
            self._update_camera_status('BF', False, current_time)
            self._update_camera_status('OD', False, current_time)
    
    def _update_camera_status(self, camera_type: str, connected: bool, current_time: float):
        """
        Update status for a specific camera type.
        
        Args:
            camera_type: 'BF' or 'OD'
            connected: Whether the camera is currently connected
            current_time: Current timestamp
        """
        with self.lock:
            camera = self.camera_status[camera_type]
            camera['last_check'] = current_time
            
            if connected:
                # Camera is connected - reset failure counter and alarm flag
                if not camera['connected']:
                    print(f"✅ {camera_type} Camera reconnected")
                camera['connected'] = True
                camera['consecutive_failures'] = 0
                camera['alarm_shown'] = False
            else:
                # Camera is disconnected
                if camera['connected']:
                    print(f"❌ {camera_type} Camera disconnected")
                camera['connected'] = False
                camera['consecutive_failures'] += 1
                
                # Check if we should show alarm
                if (camera['consecutive_failures'] >= self.consecutive_failures_threshold and 
                    not camera['alarm_shown']):
                    self._show_camera_disconnection_alarm(camera_type)
    
    def _show_camera_disconnection_alarm(self, camera_type: str):
        """
        Show camera disconnection alarm popup.
        
        Args:
            camera_type: 'BF' or 'OD'
        """
        try:
            camera = self.camera_status[camera_type]
            camera['alarm_shown'] = True
            
            print(f"🚨 {camera_type} Camera disconnection alarm triggered")
            
            # Show popup in main thread
            if self.app:
                self.app.after(0, lambda: self._show_popup(camera_type))
            else:
                # Fallback: show popup directly
                self._show_popup(camera_type)
                
        except Exception as e:
            print(f"❌ Error showing camera disconnection alarm: {e}")
    
    def _show_popup(self, camera_type: str):
        """
        Show camera disconnection popup dialog.
        
        Args:
            camera_type: 'BF' or 'OD'
        """
        try:
            # Create popup window
            popup = tk.Toplevel()
            popup.title(f"Camera Disconnection Alert - {camera_type}")
            popup.geometry("400x200")
            popup.resizable(False, False)
            popup.grab_set()  # Modal
            popup.attributes('-topmost', True)
            
            # Center the popup
            popup.update_idletasks()
            x = (popup.winfo_screenwidth() // 2) - (popup.winfo_width() // 2)
            y = (popup.winfo_screenheight() // 2) - (popup.winfo_height() // 2)
            popup.geometry(f"+{x}+{y}")
            
            # Configure popup appearance
            popup.configure(bg="#f39c12")  # Orange background for warning
            
            # Message frame
            msg_frame = tk.Frame(popup, bg="#f39c12")
            msg_frame.pack(fill=tk.BOTH, expand=True, padx=20, pady=20)
            
            # Message label
            message = f"{camera_type} Camera is disconnected!\n\n"
            message += f"Device: {self.camera_status[camera_type]['device_name']}\n\n"
            message += "Would you like to check again?"
            
            msg_label = tk.Label(
                msg_frame, 
                text=message, 
                bg="#f39c12", 
                fg="white",
                font=("Arial", 12, "bold"),
                wraplength=350,
                justify=tk.CENTER
            )
            msg_label.pack(expand=True)
            
            # Button frame
            btn_frame = tk.Frame(popup, bg="#f39c12")
            btn_frame.pack(fill=tk.X, padx=20, pady=(0, 20))
            
            result = {"choice": None}
            
            def on_check_again():
                result["choice"] = "check_again"
                popup.destroy()
            
            def on_close():
                result["choice"] = "close"
                popup.destroy()
            
            # Check Again button
            check_btn = tk.Button(
                btn_frame,
                text="Check Again",
                bg="#28a745",
                fg="white",
                font=("Arial", 10, "bold"),
                width=12,
                command=on_check_again
            )
            check_btn.pack(side=tk.LEFT, padx=5, expand=True)
            
            # Close button
            close_btn = tk.Button(
                btn_frame,
                text="Close",
                bg="#dc3545",
                fg="white",
                font=("Arial", 10, "bold"),
                width=12,
                command=on_close
            )
            close_btn.pack(side=tk.LEFT, padx=5, expand=True)
            
            # Handle window close
            def on_popup_close():
                result["choice"] = "close"
                popup.destroy()
            
            popup.protocol("WM_DELETE_WINDOW", on_popup_close)
            
            # Wait for user response
            popup.wait_window()
            
            # Handle user choice
            if result["choice"] == "check_again":
                print(f"🔄 User chose to check {camera_type} camera again")
                # Reset alarm flag to allow future alarms
                with self.lock:
                    self.camera_status[camera_type]['alarm_shown'] = False
                    self.camera_status[camera_type]['consecutive_failures'] = 0
                
                # Force immediate recheck
                self._check_camera_connectivity()
                
            elif result["choice"] == "close":
                print(f"🛑 User chose to close application due to {camera_type} camera disconnection")
                if self.close_application_callback:
                    self.close_application_callback()
                else:
                    print("⚠️ No close application callback set")
            
        except Exception as e:
            print(f"❌ Error in popup dialog: {e}")
    
    def _log_status_changes(self):
        """Log camera status changes"""
        with self.lock:
            for camera_type, status in self.camera_status.items():
                if status['consecutive_failures'] > 0:
                    print(f"⚠️ {camera_type} Camera: {status['consecutive_failures']} consecutive failures")
    
    def get_camera_status(self) -> Dict[str, Dict]:
        """
        Get current camera status.
        
        Returns:
            Dictionary with camera status information
        """
        with self.lock:
            return self.camera_status.copy()
    
    def is_camera_connected(self, camera_type: str) -> bool:
        """
        Check if a specific camera is connected.
        
        Args:
            camera_type: 'BF' or 'OD'
            
        Returns:
            True if camera is connected, False otherwise
        """
        with self.lock:
            return self.camera_status.get(camera_type, {}).get('connected', False)
    
    def are_all_cameras_connected(self) -> bool:
        """
        Check if all cameras are connected.
        
        Returns:
            True if all cameras are connected, False otherwise
        """
        with self.lock:
            return all(status['connected'] for status in self.camera_status.values())
    
    def get_disconnected_cameras(self) -> list:
        """
        Get list of disconnected cameras.
        
        Returns:
            List of camera types that are disconnected
        """
        with self.lock:
            return [camera_type for camera_type, status in self.camera_status.items() 
                   if not status['connected']]
    
    def reset_alarm_flags(self):
        """Reset alarm flags for all cameras"""
        with self.lock:
            for camera_type in self.camera_status:
                self.camera_status[camera_type]['alarm_shown'] = False
                self.camera_status[camera_type]['consecutive_failures'] = 0
            print("✅ Camera alarm flags reset")
    
    def set_check_interval(self, interval_seconds):
        """
        Set the camera check interval.
        
        Args:
            interval_seconds: Interval between camera checks in seconds
        """
        with self.lock:
            self.check_interval = interval_seconds
            print(f"✅ Camera check interval set to {interval_seconds} seconds")
    
    def get_check_interval(self):
        """
        Get the current camera check interval.
        
        Returns:
            Current check interval in seconds
        """
        with self.lock:
            return self.check_interval

# Global instance for use throughout the application
camera_monitor = CameraMonitoringSystem() 