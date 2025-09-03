"""
Enhanced Popup Alert System for WelVision Application

This module provides comprehensive alert monitoring during inspection,
including frame capture timeout detection, PLC communication monitoring,
disk space monitoring, image saving failure alerts, database writing failure alerts,
validation checks for models and roller types, and shift end notifications.

Features:
- Frame capture timeout monitoring (7 seconds)
- PLC communication timeout detection
- Consecutive NOT OK roller tracking
- Low confidence warnings
- Brightness monitoring alerts
- Disk space monitoring (10% threshold)
- Image saving failure alerts
- Database writing failure alerts
- Model availability validation
- Roller type availability validation
- Shift end notifications:
  * Shift A ends at 2:30 PM
  * Shift B ends at 11:00 PM  
  * Shift C ends at 6:00 AM
"""

import tkinter as tk
from tkinter import messagebox
import threading
import time
import logging
import os
import shutil
from datetime import datetime
from typing import Dict, Any, Optional, Callable


class PopupAlertSystem:
    """
    Comprehensive popup alert system for WelVision inspection monitoring.
    
    Provides real-time monitoring of critical system conditions and displays
    appropriate popup alerts when thresholds are exceeded during inspection.
    """
    
    def __init__(self, app_instance):
        """
        Initialize the popup alert system.
        
        Args:
            app_instance: Reference to the main application instance
        """
        self.app = app_instance
        self.inspection_active = False
        self.monitoring_thread = None
        self.monitoring_active = False
        
        # Thread safety
        self.lock = threading.RLock()
        
        # Popup display state
        self.current_popup = None
        self.popup_lock = threading.Lock()
        
        # Configure condition monitors
        self.condition_monitors = {
            # Frame Capture Timeout (NEW - 7 seconds)
            'frame_capture_timeout': {
                'timeout': 7,  # 7 seconds as requested
                'bf_last_frame_time': time.time(),
                'od_last_frame_time': time.time(),
                'bf_frames_started': False,  # Track if BF frames have started
                'od_frames_started': False,  # Track if OD frames have started
                'monitoring_active': False,  # Only monitor after initial frames captured
                'check_interval': 1,
                'enabled': True,
                'shown_once': False
            },
            
            # Low Confidence Warning (70%)
            'low_confidence': {
                'threshold': 0.7,  # 70% threshold
                'enabled': True,
                'shown_once': False
            },
            
            # # PLC No Response (5 seconds) - DISABLED
            # 'plc_no_response': {
            #     'timeout': 5,
            #     'last_response': time.time(),
            #     'check_interval': 1,
            #     'enabled': False,  # DISABLED - Remove PLC Communication Check Alarm
            #     'shown_once': False
            # },
            
            # No Roller Detected (15 seconds)
            'no_roller_detected': {
                'timeout': 15,
                'last_detection': time.time(),
                'check_interval': 1,
                'enabled': True,
                'shown_once': False
            },
            
            # Consecutive NOT OK Rollers (10 rollers)
            'consecutive_not_ok': {
                'threshold': 10,
                'current_count': 0,
                'enabled': True,
                'shown_once': False
            },
            
            # Disk Space Monitoring (10% threshold)
            'disk_space_low': {
                'threshold': 0.1,  # 10% threshold
                'check_interval': 30,  # Check every 30 seconds
                'enabled': True,
                'shown_once': False,
                'last_check': time.time()
            },
            
            # Image Saving Failure
            'image_saving_failed': {
                'enabled': True,
                'shown_once': False,
                'failure_count': 0,
                'last_failure_time': None
            },
            
            # Database Writing Failure
            'database_writing_failed': {
                'enabled': True,
                'shown_once': False,
                'failure_count': 0,
                'last_failure_time': None
            },
            
            # Shift A Notification (2:30 PM)
            'shift_a_end': {
                'target_hour': 14,  # 2 PM in 24-hour format
                'target_minute': 30,  # 30 minutes
                'enabled': True,
                'shown_today': False,
                'last_check_date': None
            },
            
            # Shift B Notification (11:00 PM)
            'shift_b_end': {
                'target_hour': 23,  # 11 PM in 24-hour format
                'target_minute': 0,   # 0 minutes
                'enabled': True,
                'shown_today': False,
                'last_check_date': None
            },
            
            # Shift C Notification (6:00 AM)
            'shift_c_end': {
                'target_hour': 6,   # 6 AM in 24-hour format
                'target_minute': 0,  # 0 minutes
                'enabled': True,
                'shown_today': False,
                'last_check_date': None
            }
        }
        
        # Setup logging
        self.setup_logging()
        
        # Start monitoring thread
        self.start_monitoring()
        
        print("🔔 Enhanced Popup Alert System initialized")
    
    def setup_logging(self):
        """Setup logging for popup events"""
        try:
            import os
            os.makedirs('logs', exist_ok=True)
            
            log_filename = f"logs/popup_alerts_{datetime.now().strftime('%Y%m%d')}.log"
            
            self.logger = logging.getLogger('PopupAlertSystem')
            self.logger.setLevel(logging.INFO)
            
            # Avoid duplicate handlers
            if not self.logger.handlers:
                handler = logging.FileHandler(log_filename)
                formatter = logging.Formatter('%(asctime)s - %(name)s - %(levelname)s - %(message)s')
                handler.setFormatter(formatter)
                self.logger.addHandler(handler)
                
        except Exception as e:
            print(f"⚠️ Warning: Could not setup popup logging: {e}")
            self.logger = None
    
    def log_event(self, message: str):
        """Log popup events"""
        try:
            # if self.logger:
                # self.logger.info(message)
            print(f"🔔 PopupAlert: {message}")
        except Exception as e:
            print(f"⚠️ Logging error: {e}")
    
    def set_inspection_active(self, active: bool):
        """
        Set inspection active state.
        
        Args:
            active (bool): True when inspection is running, False when stopped
        """
        with self.lock:
            self.inspection_active = active
            
            if active:
                self.reset_shown_once_flags()
                self.start_monitoring()
                self.log_event("Inspection started - popup monitoring activated")
            else:
                self.stop_monitoring()
                self.log_event("Inspection stopped - popup monitoring deactivated")
    
    def is_inspection_active(self) -> bool:
        """Check if inspection is currently active"""
        return self.inspection_active
    
    def reset_shown_once_flags(self):
        """Reset all shown_once flags when inspection starts (except shift notifications)"""
        for key, monitor in self.condition_monitors.items():
            # Don't reset shift notifications as they are time-based and should only show once per day
            if not key.startswith('shift_'):
                monitor['shown_once'] = False
    
    def start_monitoring(self):
        """Start the monitoring thread"""
        if self.monitoring_active:
            return
        
        self.monitoring_active = True
        self.monitoring_thread = threading.Thread(target=self._monitoring_loop, daemon=True)
        self.monitoring_thread.start()
        self.log_event("Monitoring thread started")
    
    def stop_monitoring(self):
        """Stop the monitoring thread"""
        self.monitoring_active = False
        if self.monitoring_thread and self.monitoring_thread.is_alive():
            self.monitoring_thread.join(timeout=1.0)
        self.log_event("Monitoring thread stopped")
    
    def _monitoring_loop(self):
        """Main monitoring loop"""
        while self.monitoring_active:
            try:
                current_time = time.time()
                
                # Check disk space (every 30 seconds)
                self._check_disk_space(current_time)
                
                # Check shift notifications (every minute)
                self._check_shift_notifications()
                
                # Check frame capture timeout (every second during inspection)
                # if self.inspection_active:
                #     self._check_frame_capture_timeout(current_time)
                
                # Check PLC response timeout (every second during inspection)
                # if self.inspection_active:
                #     self._check_plc_response_timeout(current_time)
                
                # Check roller detection timeout (every second during inspection)
                # if self.inspection_active:
                #     self._check_roller_detection_timeout(current_time)
                
                # Sleep for 1 second
                time.sleep(1)
                
            except Exception as e:
                self.log_event(f"Error in monitoring loop: {e}")
                time.sleep(1)
    
    def _check_disk_space(self, current_time: float):
        """Check available disk space"""
        monitor = self.condition_monitors['disk_space_low']
        
        # Check every 30 seconds
        if current_time - monitor['last_check'] < monitor['check_interval']:
            return
        
        monitor['last_check'] = current_time
        
        try:
            # Get disk usage for the current directory
            total, used, free = shutil.disk_usage('.')
            available_percent = free / total
            # print(f"Available disk space: {available_percent*100:.1f}%")
            if available_percent <= monitor['threshold'] and not monitor['shown_once']:
                message = (
                    f"⚠️ Low Disk Space Alert\n\n"
                    f"Available disk space: {available_percent*100:.1f}%\n"
                    f"Total space: {total / (1024**3):.1f} GB\n"
                    f"Free space: {free / (1024**3):.1f} GB\n\n"
                    f"Please free up some disk space to continue normal operation.\n"
                    f"The system will continue to work but may experience issues."
                )
                
                self._show_popup(
                    title="Low Disk Space Warning",
                    message=message,
                    buttons=["OK"],
                    button_colors=["#ffc107"],
                    popup_type="warning"
                )
                
                self.log_event(f"Low disk space alert: {available_percent*100:.1f}% available")
                monitor['shown_once'] = True
                
        except Exception as e:
            self.log_event(f"Error checking disk space: {e}")
    
    def _check_shift_notifications(self):
        """Check for shift end notifications based on current time"""
        try:
            from datetime import datetime
            current_datetime = datetime.now()
            current_date = current_datetime.date()
            current_hour = current_datetime.hour
            current_minute = current_datetime.minute
            
            # Check each shift
            shifts = [
                ('shift_a_end', 'Shift A'),
                ('shift_b_end', 'Shift B'), 
                ('shift_c_end', 'Shift C')
            ]
            
            for shift_key, shift_name in shifts:
                monitor = self.condition_monitors[shift_key]
                
                if not monitor['enabled']:
                    continue
                
                # Reset notification flag for new day
                if monitor['last_check_date'] != current_date:
                    monitor['shown_today'] = False
                    monitor['last_check_date'] = current_date
                
                # Check if it's time for this shift notification
                if (current_hour == monitor['target_hour'] and 
                    current_minute == monitor['target_minute'] and 
                    not monitor['shown_today']):
                    
                    # Show shift end notification
                    message = f"🕐 {shift_name} has been over\n\nCurrent time: {current_datetime.strftime('%I:%M %p')}"
                    
                    self._show_popup(
                        title=f"{shift_name} End Notification",
                        message=message,
                        buttons=["OK"],
                        button_colors=["#28a745"],
                        popup_type="info"
                    )
                    
                    monitor['shown_today'] = True
                    self.log_event(f"{shift_name} end notification shown at {current_datetime.strftime('%H:%M')}")
                    
        except Exception as e:
            self.log_event(f"Error checking shift notifications: {e}")
    
    def _check_frame_capture_timeout(self, current_time: float):
        """Check frame capture timeout"""
        monitor = self.condition_monitors['frame_capture_timeout']
        
        if not monitor['enabled'] or monitor['shown_once']:
            return
        
        # Get timeout value
        timeout = monitor['timeout']
        
        # Calculate elapsed time since last frames
        bf_elapsed = current_time - monitor['bf_last_frame_time']
        od_elapsed = current_time - monitor['od_last_frame_time']
        max_elapsed = max(bf_elapsed, od_elapsed)
        
        # Only check if monitoring is active (frames have started)
        if not monitor['monitoring_active']:
            return
        
        if max_elapsed > timeout:
            message = (
                f"⚠️ Frame Capture Timeout Alert\n\n"
                f"No frames received for {timeout} seconds after initial capture.\n\n"
                f"Camera status:\n"
                f"• BigFace camera: {bf_elapsed:.1f}s since last frame\n"
                f"• OD camera: {od_elapsed:.1f}s since last frame\n\n"
                f"The capture processes may have stopped working.\n"
                f"Click 'Stop & Restart' to restart the inspection\n"
                f"or 'Continue' to keep waiting."
            )
            
            # Show popup and handle response
            response = self._show_popup(
                title="Frame Capture Timeout",
                message=message,
                buttons=["Stop & Restart", "Continue"],
                button_colors=["#dc3545", "#28a745"],  # Red, Green
                popup_type="warning"
            )
            
            if response == "Stop & Restart":
                self.log_event(f"Frame timeout: User chose to stop and restart (max elapsed: {max_elapsed:.1f}s)")
                # Stop inspection and reset
                self._handle_frame_timeout_restart()
            else:
                self.log_event(f"Frame timeout: User chose to continue waiting (max elapsed: {max_elapsed:.1f}s)")
                # Reset timers to give more time
                monitor['bf_last_frame_time'] = current_time
                monitor['od_last_frame_time'] = current_time
            
            monitor['shown_once'] = True
    
    def _handle_frame_timeout_restart(self):
        """Handle frame timeout restart action"""
        try:
            # Stop inspection
            if hasattr(self.app, 'stop_inference_processes'):
                self.app.stop_inference_processes()
            
            # Reset frame timers
            monitor = self.condition_monitors['frame_capture_timeout']
            current_time = time.time()
            monitor['bf_last_frame_time'] = current_time
            monitor['od_last_frame_time'] = current_time
            monitor['monitoring_active'] = False
            monitor['shown_once'] = False
            
            self.log_event("Frame timeout restart: Inspection stopped and timers reset")
            
        except Exception as e:
            self.log_event(f"Error handling frame timeout restart: {e}")
    
    def update_frame_timers(self, camera_type: str):
        """Update frame timers when new frames are received"""
        monitor = self.condition_monitors['frame_capture_timeout']
        current_time = time.time()
        
        if camera_type.lower() == 'bf':
            monitor['bf_last_frame_time'] = current_time
            monitor['bf_frames_started'] = True
        elif camera_type.lower() == 'od':
            monitor['od_last_frame_time'] = current_time
            monitor['od_frames_started'] = True
        
        # Activate monitoring if both cameras have started
        if monitor['bf_frames_started'] and monitor['od_frames_started']:
            monitor['monitoring_active'] = True
    
    # def _check_plc_response_timeout(self, current_time: float):
    #     """Check PLC response timeout"""
    #     monitor = self.condition_monitors['plc_no_response']
        
    #     if monitor['shown_once']:
    #         return
        
    #     elapsed = current_time - monitor['last_response']
    #     if elapsed > monitor['timeout']:
    #         message = (
    #             f"Error: No response from PLC for over {monitor['timeout']} seconds.\n\n"
    #             f"Do you want to retry PLC communication?"
    #         )
            
    #         response = self._show_popup(
    #             title="PLC Communication Error",
    #             message=message,
    #             buttons=["Yes", "No"],
    #             button_colors=["#28a745", "#dc3545"],
    #             popup_type="error"
    #         )
            
    #         if response == "Yes":
    #             monitor['last_response'] = current_time
    #             self.log_event("PLC timeout: User chose to retry")
    #         else:
    #             self.log_event("PLC timeout: User chose to abort")
    #             # Handle abort logic here
            
    #         monitor['shown_once'] = True
    
    def _check_roller_detection_timeout(self, current_time: float):
        """Check roller detection timeout"""
        monitor = self.condition_monitors['no_roller_detected']
        
        if monitor['shown_once']:
            return
        
        elapsed = current_time - monitor['last_detection']
        if elapsed > monitor['timeout']:
            message = (
                f"Alert: No roller detected for more than {monitor['timeout']} seconds.\n\n"
                f"Do you want to continue waiting?"
            )
            
            response = self._show_popup(
                title="No Roller Detected",
                message=message,
                buttons=["Yes", "No"],
                button_colors=["#28a745", "#dc3545"],
                popup_type="warning"
            )
            
            if response == "Yes":
                monitor['last_detection'] = current_time
                self.log_event("Roller timeout: User chose to continue waiting")
            else:
                self.log_event("Roller timeout: User chose to pause")
                # Handle pause logic here
            
            monitor['shown_once'] = True
    
    def check_condition_1_low_confidence(self, current_confidence: float) -> bool:
        """Check low confidence condition"""
        monitor = self.condition_monitors['low_confidence']
        
        if not monitor['enabled'] or monitor['shown_once']:
            return True
        
        if current_confidence < monitor['threshold']:
            message = (
                f"⚠️ Warning: Model confidence is {current_confidence*100:.1f}% "
                f"(below {monitor['threshold']*100:.0f}%)\n\n"
                f"Low confidence may affect inspection accuracy.\n"
                f"Do you want to continue with current settings?"
            )
            
            response = self._show_popup(
                title="Low Confidence Warning",
                message=message,
                buttons=["Continue", "Stop"],
                button_colors=["#28a745", "#dc3545"],
                popup_type="warning"
            )
            
            self.log_event(f"Low confidence warning: {current_confidence*100:.1f}% - User chose {response}")
            monitor['shown_once'] = True
            
            return response == "Continue"
        
        return True
    
    def track_consecutive_not_ok(self, count: int):
        """Track consecutive NOT OK rollers"""
        monitor = self.condition_monitors['consecutive_not_ok']
        monitor['current_count'] = count
        
        if not monitor['enabled'] or monitor['shown_once']:
            return
        
        if count >= monitor['threshold']:
            message = (
                f"Alert: {count} consecutive NOT OK rollers detected.\n\n"
                f"Please review the system settings and conditions."
            )
            
            response = self._show_popup(
                title="Consecutive Rejects Alert",
                message=message,
                buttons=["OK"],
                button_colors=["#28a745"],
                popup_type="warning"
            )
            
            self.log_event(f"Consecutive NOT OK alert: {count} rollers")
            monitor['shown_once'] = True
    
    def report_image_saving_failure(self, file_path: str, error: str):
        """Report image saving failure"""
        monitor = self.condition_monitors['image_saving_failed']
        
        if not monitor['enabled']:
            return
        
        monitor['failure_count'] += 1
        monitor['last_failure_time'] = time.time()
        
        if not monitor['shown_once']:
            message = (
                f"⚠️ Image Saving Failed\n\n"
                f"Failed to save image to: {file_path}\n"
                f"Error: {error}\n\n"
                f"This may be due to:\n"
                f"• Insufficient disk space\n"
                f"• File permission issues\n"
                f"• Disk corruption\n\n"
                f"Please check your storage and try again."
            )
            
            self._show_popup(
                title="Image Saving Error",
                message=message,
                buttons=["OK"],
                button_colors=["#dc3545"],
                popup_type="error"
            )
            
            self.log_event(f"Image saving failure: {file_path} - {error}")
            monitor['shown_once'] = True
    
    def report_image_saving_success(self):
        """Report successful image saving (clears failure alert)"""
        monitor = self.condition_monitors['image_saving_failed']
        monitor['shown_once'] = False
        monitor['failure_count'] = 0
        self.log_event("Image saving success - failure alert cleared")
    
    def report_database_failure(self, operation: str, error: str):
        """Report database writing failure"""
        monitor = self.condition_monitors['database_writing_failed']
        
        if not monitor['enabled']:
            return
        
        monitor['failure_count'] += 1
        monitor['last_failure_time'] = time.time()
        
        if not monitor['shown_once']:
            message = (
                f"⚠️ Database Writing Failed\n\n"
                f"Failed to write to database during: {operation}\n"
                f"Error: {error}\n\n"
                f"This may be due to:\n"
                f"• Database connection issues\n"
                f"• Database server problems\n"
                f"• Data corruption\n\n"
                f"Please check your database connection and try again."
            )
            
            self._show_popup(
                title="Database Writing Error",
                message=message,
                buttons=["OK"],
                button_colors=["#dc3545"],
                popup_type="error"
            )
            
            self.log_event(f"Database writing failure: {operation} - {error}")
            monitor['shown_once'] = True
    
    def report_database_success(self):
        """Report successful database writing (clears failure alert)"""
        monitor = self.condition_monitors['database_writing_failed']
        monitor['shown_once'] = False
        monitor['failure_count'] = 0
        self.log_event("Database writing success - failure alert cleared")
    
    def validate_models_available(self) -> tuple[bool, str]:
        """Validate that models are available for inspection"""
        try:
            # Check if models are selected using multiple validation methods
            od_model_selected = False
            bf_model_selected = False
            
            # Method 1: Check legacy model variables (for backward compatibility)
            if hasattr(self.app, 'od_model_var') and self.app.od_model_var:
                od_model_value = self.app.od_model_var.get().strip()
                od_model_selected = bool(od_model_value)
            
            if hasattr(self.app, 'bf_model_var') and self.app.bf_model_var:
                bf_model_value = self.app.bf_model_var.get().strip()
                bf_model_selected = bool(bf_model_value)
            
            # Method 2: Check current model objects (current system)
            if not od_model_selected and hasattr(self.app, 'current_od_model') and self.app.current_od_model:
                od_model_selected = bool(self.app.current_od_model.get('model_path'))
            
            if not bf_model_selected and hasattr(self.app, 'current_bf_model') and self.app.current_bf_model:
                bf_model_selected = bool(self.app.current_bf_model.get('model_path'))
            
            # Method 3: Check model paths directly
            if not od_model_selected and hasattr(self.app, 'model_od_path') and self.app.model_od_path:
                od_model_selected = bool(self.app.model_od_path.strip())
                
            if not bf_model_selected and hasattr(self.app, 'model_bigface_path') and self.app.model_bigface_path:
                bf_model_selected = bool(self.app.model_bigface_path.strip())
            
            # Method 4: Check display variables if available
            if not od_model_selected and hasattr(self.app, 'od_model_display_var') and self.app.od_model_display_var:
                display_value = self.app.od_model_display_var.get().strip()
                od_model_selected = bool(display_value and display_value != "No model selected" and display_value != "Error loading model")
                
            if not bf_model_selected and hasattr(self.app, 'bf_model_display_var') and self.app.bf_model_display_var:
                display_value = self.app.bf_model_display_var.get().strip()
                bf_model_selected = bool(display_value and display_value != "No model selected" and display_value != "Error loading model")
            
            if not od_model_selected and not bf_model_selected:
                return False, "No AI Models Selected!\n\nPlease select both OD and BigFace models from the Settings page (Preview Controls section) before starting inspection."
            elif not od_model_selected:
                return False, "OD Model Not Selected!\n\nPlease select an OD (Object Detection) model from the Settings page (Preview Controls section)."
            elif not bf_model_selected:
                return False, "BigFace Model Not Selected!\n\nPlease select a BigFace model from the Settings page (Preview Controls section)."
            
            return True, "Models available"
            
        except Exception as e:
            return False, f"Error validating models: {e}"
    
    def validate_roller_types_available(self) -> tuple[bool, str]:
        """Validate that roller types are available for inspection"""
        try:
            from database import db_manager
            
            # Get roller types from database
            roller_types = db_manager.get_roller_types()
            
            if not roller_types:
                return False, "No Roller Types Available!\n\nPlease add roller types in the Data tab before starting inspection."
            
            # Check if a roller type is selected
            if hasattr(self.app, 'roller_name_var') and self.app.roller_name_var:
                selected_type = self.app.roller_name_var.get().strip()
                if not selected_type:
                    return False, "No Roller Type Selected!\n\nPlease select a roller type from the dropdown before starting inspection."
            
            return True, "Roller types available"
            
        except Exception as e:
            return False, f"Error validating roller types: {e}"
    
    def _show_popup(self, title: str, message: str, buttons: list, 
                   button_colors: list, popup_type: str = "info") -> str:
        """
        Show a popup dialog with custom buttons.
        
        Args:
            title (str): Popup window title
            message (str): Message text
            buttons (list): List of button labels
            button_colors (list): List of button colors
            popup_type (str): Type of popup ('info', 'warning', 'error')
            
        Returns:
            str: The label of the button clicked
        """
        # Thread-safe popup display
        with self.popup_lock:
            if self.current_popup:
                return buttons[-1]  # Return default if popup already showing
            
            try:
                result = {"clicked": buttons[-1]}
                
                def show_on_main_thread():
                    popup = tk.Toplevel()
                    popup.title(title)
                    popup.geometry("400x250")
                    popup.resizable(False, False)
                    popup.grab_set()  # Modal
                    popup.transient(self.app)
                    
                    # Center the popup
                    popup.update_idletasks()
                    x = (popup.winfo_screenwidth() // 2) - (popup.winfo_width() // 2)
                    y = (popup.winfo_screenheight() // 2) - (popup.winfo_height() // 2)
                    popup.geometry(f"+{x}+{y}")
                    
                    # Color scheme based on type
                    bg_color = {"info": "#2c3e50", "warning": "#f39c12", "error": "#e74c3c"}[popup_type]
                    popup.configure(bg=bg_color)
                    
                    # Message frame
                    msg_frame = tk.Frame(popup, bg=bg_color)
                    msg_frame.pack(fill=tk.BOTH, expand=True, padx=20, pady=20)
                    
                    # Message label
                    msg_label = tk.Label(
                        msg_frame, 
                        text=message, 
                        bg=bg_color, 
                        fg="white",
                        font=("Arial", 10),
                        wraplength=350,
                        justify=tk.CENTER
                    )
                    msg_label.pack(expand=True)
                    
                    # Button frame
                    btn_frame = tk.Frame(popup, bg=bg_color)
                    btn_frame.pack(fill=tk.X, padx=20, pady=(0, 20))
                    
                    # Create buttons
                    for i, (btn_text, btn_color) in enumerate(zip(buttons, button_colors)):
                        def make_handler(text):
                            def handler():
                                result["clicked"] = text
                                popup.destroy()
                            return handler
                        
                        btn = tk.Button(
                            btn_frame,
                            text=btn_text,
                            bg=btn_color,
                            fg="white",
                            font=("Arial", 10, "bold"),
                            width=12,
                            command=make_handler(btn_text)
                        )
                        btn.pack(side=tk.LEFT, padx=5, expand=True)
                    
                    # Handle window close
                    def on_close():
                        result["clicked"] = buttons[-1]  # Default to last button
                        popup.destroy()
                    
                    popup.protocol("WM_DELETE_WINDOW", on_close)
                    
                    self.current_popup = popup
                    popup.wait_window()
                    self.current_popup = None
                
                # Show popup on main thread
                self.app.after(0, show_on_main_thread)
                
                # Wait for result (with timeout)
                timeout_count = 0
                while result["clicked"] == buttons[-1] and timeout_count < 30:  # 30 second timeout
                    time.sleep(1)
                    timeout_count += 1
                
                return result["clicked"]
                
            except Exception as e:
                self.log_event(f"Error showing popup: {e}")
                return buttons[-1]  # Return default 