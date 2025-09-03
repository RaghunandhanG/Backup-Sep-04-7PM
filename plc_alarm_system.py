"""
PLC Alarm System for WelVision Application

This module provides comprehensive PLC disconnection monitoring and alarm handling.
It detects "unreachable peer" errors and provides user interaction for reconnection attempts.

Features:
- PLC disconnection detection
- Popup dialog with Yes/No options
- 5-second retry logic
- Application closure on user choice or continued failure
"""

import tkinter as tk
import tkinter.ttk as ttk
from tkinter import messagebox
import threading
import time
import logging
from datetime import datetime
from typing import Optional, Callable
import snap7
from snap7.util import set_bool
from snap7.type import Areas


class PLCAlarmSystem:
    """
    PLC Alarm System for handling disconnection events and user interaction.
    
    Monitors PLC communication and provides popup alerts when "unreachable peer"
    errors occur, allowing users to choose reconnection or application closure.
    """
    
    def __init__(self, app_instance, plc_config: dict):
        """
        Initialize the PLC alarm system.
        
        Args:
            app_instance: Reference to the main application instance
            plc_config: PLC configuration dictionary with IP, RACK, SLOT, DB_NUMBER
        """
        self.app = app_instance
        self.plc_config = plc_config
        self.monitoring_active = False
        self.monitoring_thread = None
        self.current_popup = None
        self.popup_lock = threading.Lock()
        
        # Thread safety
        self.lock = threading.RLock()
        
        # PLC connection state
        self.plc_client = None
        self.plc_connected = False
        self.last_connection_check = time.time()
        self.connection_check_interval = 2.0  # Check every 2 seconds
        
        # Alarm state
        self.alarm_triggered = False
        self.retry_count = 0
        self.max_retries = 3
        
        # Setup logging
        self.setup_logging()
        
        print("✅ PLC Alarm System initialized")
    
    def setup_logging(self):
        """Setup logging for PLC alarm events"""
        try:
            import os
            os.makedirs('logs', exist_ok=True)
            
            log_filename = f"logs/plc_alarms_{datetime.now().strftime('%Y%m%d')}.log"
            
            self.logger = logging.getLogger('PLCAlarmSystem')
            self.logger.setLevel(logging.INFO)
            
            # Avoid duplicate handlers
            if not self.logger.handlers:
                handler = logging.FileHandler(log_filename)
                formatter = logging.Formatter('%(asctime)s - %(name)s - %(levelname)s - %(message)s')
                handler.setFormatter(formatter)
                self.logger.addHandler(handler)
                
        except Exception as e:
            print(f"⚠️ Warning: Could not setup PLC alarm logging: {e}")
            self.logger = None
    
    def log_event(self, message: str):
        """Log PLC alarm events"""
        try:
            if self.logger:
                self.logger.info(message)
            print(f"🚨 PLCAlarm: {message}")
        except Exception as e:
            print(f"⚠️ Logging error: {e}")
    
    def start_monitoring(self):
        """Start PLC connection monitoring"""
        if not self.monitoring_active:
            self.monitoring_active = True
            self.monitoring_thread = threading.Thread(
                target=self._monitoring_loop,
                daemon=True,
                name="PLCAlarmMonitoring"
            )
            self.monitoring_thread.start()
            self.log_event("PLC connection monitoring started")
    
    def stop_monitoring(self):
        """Stop PLC connection monitoring"""
        self.monitoring_active = False
        self.log_event("PLC connection monitoring stopped")
    
    def _monitoring_loop(self):
        """Main monitoring loop for PLC connection status"""
        while self.monitoring_active:
            try:
                current_time = time.time()
                
                # Check connection status periodically
                if current_time - self.last_connection_check >= self.connection_check_interval:
                    self._check_plc_connection()
                    self.last_connection_check = current_time
                
                time.sleep(1)  # Check every second
                
            except Exception as e:
                self.log_event(f"Error in monitoring loop: {e}")
                time.sleep(5)  # Wait longer on error
    
    def _check_plc_connection(self):
        """Check if PLC connection is still active"""
        try:
            if not self.plc_client or not self.plc_connected:
                return
            
            # Try to read a small amount of data to test connection
            test_data = self.plc_client.db_read(self.plc_config["DB_NUMBER"], 0, 1)
            
            # If we get here, connection is still good
            if self.alarm_triggered:
                self.log_event("PLC connection restored - clearing alarm state")
                self.alarm_triggered = False
                self.retry_count = 0
            
        except Exception as e:
            error_message = str(e).lower()
            
            # Check for "unreachable peer" or similar connection errors
            if any(keyword in error_message for keyword in [
                "unreachable peer", "connection", "timeout", "network", 
                "socket", "host unreachable", "connection refused"
            ]):
                self._handle_plc_disconnection(e)
    
    def _handle_plc_disconnection(self, error: Exception):
        """Handle PLC disconnection event"""
        if self.alarm_triggered:
            return  # Already handling an alarm
        
        self.alarm_triggered = True
        self.log_event(f"PLC disconnection detected: {error}")
        
        # Show popup on main thread
        self.app.after(0, self._show_disconnection_popup)
    
    def _show_disconnection_popup(self):
        """Show disconnection alert and immediately close the app"""
        with self.popup_lock:
            if self.current_popup:
                return  # Already showing a popup
            
            self.current_popup = True
        
        try:
            message = (
                "PLC Communication Error Detected!\n\n"
                "The application has lost connection to the PLC.\n"
                "This may be due to:\n"
                "• Network connectivity issues\n"
                "• PLC power failure\n"
                "• Communication timeout\n\n"
                "The application will now close for safety.\n"
                "Please check your PLC connection and restart the application."
            )
            
            # Show alert popup with only OK button
            self._show_alert_popup(
                title="PLC Communication Error",
                message=message
            )
            
            # Immediately close the application
            self._handle_application_closure()
                
        finally:
            with self.popup_lock:
                self.current_popup = False
    
    def _show_popup_dialog(self, title: str, message: str, buttons: list, button_colors: list) -> str:
        """Show a custom popup dialog with buttons"""
        result = {"response": None}
        
        def show_on_main_thread():
            try:
                # Create popup window
                popup = tk.Toplevel(self.app)
                popup.title(title)
                popup.geometry("500x300")
                popup.configure(bg="#0a2158")
                popup.resizable(False, False)
                
                # Center popup on screen first
                popup.update_idletasks()
                x = (popup.winfo_screenwidth() // 2) - (popup.winfo_width() // 2)
                y = (popup.winfo_screenheight() // 2) - (popup.winfo_height() // 2)
                popup.geometry(f"+{x}+{y}")
                
                # Make popup modal
                popup.transient(self.app)
                popup.grab_set()
                popup.focus_set()
                
                # Create main frame
                main_frame = tk.Frame(popup, bg="#0a2158", padx=20, pady=20)
                main_frame.pack(fill=tk.BOTH, expand=True)
                
                # Title label
                title_label = tk.Label(
                    main_frame,
                    text=title,
                    font=("Arial", 16, "bold"),
                    fg="white",
                    bg="#0a2158"
                )
                title_label.pack(pady=(0, 20))
                
                # Message label
                message_label = tk.Label(
                    main_frame,
                    text=message,
                    font=("Arial", 11),
                    fg="white",
                    bg="#0a2158",
                    wraplength=450,
                    justify=tk.LEFT
                )
                message_label.pack(pady=(0, 30))
                
                # Button frame
                button_frame = tk.Frame(main_frame, bg="#0a2158")
                button_frame.pack()
                
                def make_handler(button_text):
                    def handler():
                        result["response"] = button_text
                        popup.destroy()
                    return handler
                
                # Create buttons
                for i, (button_text, color) in enumerate(zip(buttons, button_colors)):
                    button = tk.Button(
                        button_frame,
                        text=button_text,
                        font=("Arial", 12, "bold"),
                        bg=color,
                        fg="white",
                        width=10,
                        height=2,
                        relief=tk.RAISED,
                        command=make_handler(button_text)
                    )
                    button.pack(side=tk.LEFT, padx=10)
                
                # Handle window close button
                def on_close():
                    result["response"] = "No"  # Default to No if window is closed
                    popup.destroy()
                
                popup.protocol("WM_DELETE_WINDOW", on_close)
                
                # Wait for user response
                popup.wait_window()
                
            except Exception as e:
                self.log_event(f"Error showing popup: {e}")
                result["response"] = "No"  # Default to No on error
        
        # Run on main thread
        if threading.current_thread() == threading.main_thread():
            show_on_main_thread()
        else:
            self.app.after(0, show_on_main_thread)
        
        # Wait for response
        while result["response"] is None:
            time.sleep(0.1)
        
        return result["response"]
    
    def _show_alert_popup(self, title: str, message: str):
        """Show a simple alert popup with OK button"""
        def show_on_main_thread():
            try:
                # Create popup window
                popup = tk.Toplevel(self.app)
                popup.title(title)
                popup.geometry("500x350")
                popup.configure(bg="#0a2158")
                popup.resizable(False, False)
                
                # Center popup on screen first
                popup.update_idletasks()
                x = (popup.winfo_screenwidth() // 2) - (popup.winfo_width() // 2)
                y = (popup.winfo_screenheight() // 2) - (popup.winfo_height() // 2)
                popup.geometry(f"+{x}+{y}")
                
                # Make popup modal
                popup.transient(self.app)
                popup.grab_set()
                popup.focus_set()
                
                # Create main frame
                main_frame = tk.Frame(popup, bg="#0a2158", padx=20, pady=20)
                main_frame.pack(fill=tk.BOTH, expand=True)
                
                # Warning icon (text-based)
                warning_label = tk.Label(
                    main_frame,
                    text="⚠️",
                    font=("Arial", 48),
                    fg="#ffc107",
                    bg="#0a2158"
                )
                warning_label.pack(pady=(0, 20))
                
                # Title label
                title_label = tk.Label(
                    main_frame,
                    text=title,
                    font=("Arial", 16, "bold"),
                    fg="white",
                    bg="#0a2158"
                )
                title_label.pack(pady=(0, 20))
                
                # Message label
                message_label = tk.Label(
                    main_frame,
                    text=message,
                    font=("Arial", 11),
                    fg="white",
                    bg="#0a2158",
                    wraplength=450,
                    justify=tk.LEFT
                )
                message_label.pack(pady=(0, 30))
                
                # OK button
                ok_button = tk.Button(
                    main_frame,
                    text="OK",
                    font=("Arial", 12, "bold"),
                    bg="#dc3545",
                    fg="white",
                    width=10,
                    height=2,
                    relief=tk.RAISED,
                    command=popup.destroy
                )
                ok_button.pack()
                
                # Handle window close button
                def on_close():
                    popup.destroy()
                
                popup.protocol("WM_DELETE_WINDOW", on_close)
                
                # Wait for user response
                popup.wait_window()
                
            except Exception as e:
                self.log_event(f"Error showing alert popup: {e}")
        
        # Run on main thread
        if threading.current_thread() == threading.main_thread():
            show_on_main_thread()
        else:
            self.app.after(0, show_on_main_thread)
    

    
    def _handle_application_closure(self):
        """Handle application closure due to PLC communication error"""
        self.log_event("PLC communication error detected - closing application")
        
        # Stop monitoring
        self.stop_monitoring()
        
        # Close application
        self.app.after(0, self._force_close_application)
    
    def _force_close_application(self):
        """Force close the application"""
        try:
            self.log_event("Forcing application closure")
            
            # Reset PLC signals before closing
            self._reset_plc_signals()
            
            # Close the application
            self.app.quit()
            self.app.destroy()
            
        except Exception as e:
            self.log_event(f"Error during application closure: {e}")
            # Force exit
            import os
            os._exit(0)
    
    def _reset_plc_signals(self):
        """Reset PLC signals before closing"""
        try:
            if self.plc_client and self.plc_connected:
                # Turn off Lights & Application Ready signal
                data = self.plc_client.db_read(self.plc_config["DB_NUMBER"], 0, 3)
                set_bool(data, 1, 6, False)  # App Ready
                set_bool(data, 1, 7, False)  # Lights ON
                self.plc_client.db_write(self.plc_config["DB_NUMBER"], 0, data)
                
                self.plc_client.disconnect()
                self.log_event("PLC signals reset and disconnected")
                
        except Exception as e:
            self.log_event(f"Error resetting PLC signals: {e}")
    
    def set_plc_client(self, plc_client):
        """Set the PLC client reference"""
        self.plc_client = plc_client
        self.plc_connected = plc_client is not None
    
    def is_alarm_active(self) -> bool:
        """Check if an alarm is currently active"""
        return self.alarm_triggered
    
    def get_connection_status(self) -> bool:
        """Get current PLC connection status"""
        return self.plc_connected 