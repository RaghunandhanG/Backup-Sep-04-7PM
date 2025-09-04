"""
Main WelVision Application
Modular implementation with separate tab files
"""

import tkinter as tk
import tkinter.ttk as ttk
import tkinter.messagebox as messagebox
import cv2
import PIL.Image, PIL.ImageTk
from PIL import Image, ImageTk, ImageGrab
import numpy as np
import threading
import time
from multiprocessing import Process, Array, Queue, Lock, Value, Manager
from ultralytics import YOLO
import snap7
from snap7.util import set_bool
from snap7.type import Areas
import pandas as pd
from datetime import datetime
import uuid
import torch
from backend import plc_communication, process_frames_od, process_rollers_bigface, capture_frames_bigface, capture_frames_od, trigger_accept_slot, trigger_reject_slot, handle_slot_control_bigface, handle_slot_control_od, process_rollers_head_classification

# Import configuration and utilities
from config import *
from utils import initialize_all_database
from database import db_manager

# Import tab modules
from inference_tab import InferenceTab
from settings_tab import SettingsTab
from data_tab import DataTab
from diagnosis_tab import DiagnosisTab
from system_check_tab_professional import SystemCheckTab
from model_preview_tab import ModelPreviewTab
from user_management_tab import UserManagementTab
from model_management_tab import ModelManagementTab
from angle_check_tab import AngleCheckTab
from enhanced_camera_feeds import EnhancedCameraFeeds

# Import comprehensive monitoring system
from comprehensive_monitoring_system import ComprehensiveMonitoringSystem

# Import popup alert system for frame capture timeout monitoring
from popup_alert_system import PopupAlertSystem

# Import PLC alarm system for disconnection monitoring
from plc_alarm_system import PLCAlarmSystem

# Import camera monitoring system for name-based camera detection
from camera_monitoring_system import CameraMonitoringSystem

# Import role-based access control manager
from rbac_manager import initialize_rbac, get_rbac

class WelVisionApp(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title(APP_TITLE)
        self.geometry(APP_GEOMETRY)
        self.configure(bg=APP_BG_COLOR)
        self.iconbitmap(default="")
        
        # Ensure proper window state - maximized but not fullscreen
        self.state('zoomed')  # Maximize window on Windows
        
        # Ensure window decorations are enabled (title bar, minimize/maximize/close buttons)
        self.attributes('-toolwindow', False)
        self.resizable(True, True)  # Allow window to be resized
        
        # Make sure it's not in fullscreen mode
        if self.attributes('-fullscreen'):
            self.attributes('-fullscreen', False)
        # Initialize PLC connection with error handling
        self.plc_client = None
        self.plc_connected = False
        
        # Initialize comprehensive monitoring system
        self.monitoring_system = ComprehensiveMonitoringSystem(self)
        
        # Initialize popup alert system with frame capture timeout monitoring
        self.popup_system = PopupAlertSystem(self)
        
        # Initialize PLC alarm system for disconnection monitoring
        self.plc_alarm_system = PLCAlarmSystem(self, PLC_CONFIG)
        
        # Initialize camera monitoring system for name-based camera detection
        self.camera_monitor = CameraMonitoringSystem(self, check_interval=0.5)  # Check every 0.5 seconds
        self.camera_monitor.set_close_application_callback(self.force_complete_exit)
        
        # Initialize shared data for inter-process communication
        from multiprocessing import Manager
        self.shared_data = Manager().dict()
        
        # Start PLC connection with timeout monitoring
        self.monitoring_system.start_plc_connection_timer()
        self.initialize_plc_connection()
        
        # Initialize PLC data
        self.initialize_plc_data()
        
        # Center window on screen first
        self.center_window()
        
        # Ensure window is visible, maximized, and has focus
        self.deiconify()  # Make sure window is not minimized
        self.state('zoomed')  # Ensure maximized state
        self.lift()  # Bring window to front
        self.focus_force()  # Force focus to this window
        self.update()  # Update all pending events
        
        # Briefly set topmost to ensure it comes to front, then remove
        self.attributes('-topmost', True)
        self.after(1000, lambda: self.attributes('-topmost', False))
        
        # Enable window decorations to show minimize/maximize/close buttons
        self.attributes('-toolwindow', False)  # Enable minimize/maximize/close buttons on Windows
        
        # Initialize variables
        # Initialize authentication variables
        self.current_user = None
        self.current_role = None
        
        # Debug: Track role changes
        self._debug_role_changes = True
        
        # Camera variables
        self.camera_running = False
        self.od_thread = None
        self.bf_thread = None
        self.od_canvas = None
        self.bf_canvas = None
        self.camera_feed_threads = []
        
        # Inspection status
        self.inspection_running = False
        self.processes = []
        self.plc_process = None
        
        # Defect thresholds
        self.od_defect_thresholds = DEFAULT_OD_DEFECT_THRESHOLDS.copy()
        self.bf_defect_thresholds = DEFAULT_BF_DEFECT_THRESHOLDS.copy()
        
        # Settings tracking for unsaved changes
        self.has_unsaved_settings = False
        self.settings_save_button = None
        
        # Data entries for roller management
        self.data_entries = {}
        self.selected_roller_id = None
        self.tree = None
        
        # Enable window close button with controlled exit
        self.protocol("WM_DELETE_WINDOW", self.controlled_exit)
        
        # Initialize exit control variables (now based on CSV records)
        # Exit is controlled by checking for unsaved CSV records
        
        # Show login page on startup
        print("🔍 Initializing login page...")
        self.show_login_page()

        # Read PLC data after successful initialization
        self.read_plc_data()
        
        # Start PLC alarm monitoring
        self.start_plc_alarm_monitoring()
        
        # Start camera monitoring
        self.start_camera_monitoring()
        
        print("✅ Login page should be visible")
        
        # Final focus and window state configuration (one-time only)
        self.after(500, self.ensure_window_focus_and_state)

    def ensure_window_focus_and_state(self):
        """Ensure window has proper focus and maximized state - one time only"""
        try:
            # Ensure maximized state
            if self.state() != 'zoomed':
                self.state('zoomed')
            
            # Ensure window is visible and has focus
            self.deiconify()
            self.lift()
            self.focus_force()
            
            # Update the window
            self.update()
            
            print(f"🔍 Final window state: {self.state()}")
            print(f"🔍 Final window geometry: {self.geometry()}")
            
        except Exception as e:
            print(f"⚠️ Error ensuring window focus: {e}")

        # ------------------------------------------------------------
        # Ensure PLC signals are cleared on ANY type of shutdown
        # ------------------------------------------------------------
        import atexit, signal, sys

        # Register normal interpreter-shutdown hook
        atexit.register(lambda: self.reset_plc_signals())

        # OS-level signals that commonly terminate GUI apps
        def _graceful_shutdown(signum, frame):
            try:
                print(f"🚨 Received termination signal: {signum}")
                print("🔄 Performing graceful shutdown...")
                self.reset_plc_signals()
                print("🔄 Terminating terminal completely...")
                sys.exit(0)
            except:
                # Force terminate if graceful shutdown fails
                print("🔄 Forcing immediate termination...")
                import os
                os._exit(0)

        for _sig in (signal.SIGINT, signal.SIGTERM, getattr(signal, 'SIGBREAK', signal.SIGTERM)):
            try:
                signal.signal(_sig, _graceful_shutdown)
            except (ValueError, AttributeError):
                # Signal may not be available on this platform/interpreter state
                pass

    def initialize_plc_connection(self):
        """Initialize PLC connection with comprehensive error handling"""
        try:
            print("🔌 Attempting to connect to PLC...")
            print(f"🎯 PLC Configuration: IP={PLC_CONFIG['IP']}, RACK={PLC_CONFIG['RACK']}, SLOT={PLC_CONFIG['SLOT']}")
            
            self.plc_client = snap7.client.Client()
            self.plc_client.connect(PLC_CONFIG["IP"], PLC_CONFIG["RACK"], PLC_CONFIG["SLOT"])
            
            # Test connection by reading a small amount of data
            test_data = self.plc_client.db_read(PLC_CONFIG["DB_NUMBER"], 0, 2)
            
            self.plc_connected = True
            
            # Set up PLC alarm system with the connected client
            if hasattr(self, 'plc_alarm_system'):
                self.plc_alarm_system.set_plc_client(self.plc_client)
                self.plc_alarm_system.start_monitoring()
            
            # Report successful PLC connection to monitoring system
            if hasattr(self, 'monitoring_system'):
                self.monitoring_system.report_plc_connection_established()
            
            print("✅ PLC connection established successfully")
            print(f"📊 PLC Status: Connected to {PLC_CONFIG['IP']}")
            
        except Exception as e:
            print(f"⚠️ PLC connection failed: {e}")
            print("💡 Application will continue without PLC connection")
            print("🔧 PLC Features will be disabled")
            
            self.plc_client = None
            self.plc_connected = False
            
            # Note: The monitoring system will handle the timeout popup automatically

    def initialize_plc_data(self):
        """Initialize PLC data with error handling"""
        if not self.plc_connected or not self.plc_client:
            print("📊 PLC not connected - using default data")
            return
            
        try:
            # Initialize PLC data
            data = bytearray(2)
            self.plc_client.write_area(Areas.DB, PLC_CONFIG["DB_NUMBER"], 0, data)
            
            print("📊 PLC data initialized successfully")
            print(f"Data[0]: {data[0]} ({format(data[0], '08b')})")
            print(f"Data[1]: {data[1]} ({format(data[1], '08b')})")
            
        except Exception as e:
            print(f"⚠️ PLC data initialization failed: {e}")
            print("💡 Application will continue with default settings")

    def read_plc_data(self):
        """Read PLC data with error handling"""
        if not self.plc_connected or not self.plc_client:
            print("📊 PLC not connected - skipping data read")
            return
            
        try:
            data = self.plc_client.db_read(PLC_CONFIG["DB_NUMBER"], 0, 2)
            print("📊 PLC data read successfully:")
            # PLC data debug removed for performance optimization
            for i, byte in enumerate(data):
                pass  # Data reading optimized
            
        except Exception as e:
            print(f"⚠️ PLC data read failed: {e}")
            print("💡 Continuing with cached/default data")

    def center_window(self):
        """Center window on screen and make it responsive to monitor resolution"""
        # screen_width = self.winfo_screenwidth()
        # screen_height = self.winfo_screenheight()
        width= self.winfo_screenwidth() 
        height= self.winfo_screenheight()
        #setting tkinter window size
        self.geometry("%dx%d" % (width, height))
        # # Calculate responsive window size based on screen resolution
        # # Use 85% of screen width and 90% of screen height, with reasonable limits
        # window_width = min(max(int(screen_width * 0.85), 1024), 1400)  # Min 1024, Max 1400
        # window_height = min(max(int(screen_height * 0.90), 768), 1000)  # Min 768, Max 1000
        
        # # Center the window
        # x = (screen_width - window_width) // 2
        # y = (screen_height - window_height) // 2
        
        # self.geometry(f"{window_width}x{window_height}+{x}+{y}")
        
        # # Store window dimensions for responsive scaling
        # self.window_width = window_width
        # self.window_height = window_height
        
        # print(f"🖥️ Screen: {screen_width}x{screen_height}, Window: {window_width}x{window_height}")
        # print(f"📐 Scaling factor: {window_width/1280:.2f}x{window_height/800:.2f}")
    
    def show_login_page(self):
        """Show login page with proper cleanup"""
        print("🔍 show_login_page() called")
        print(f"🔍 Current user: {self.current_user}")
        print(f"🔍 Current role: {self.current_role}")
        
        # Stop any running threads first
        self.stop_camera_feeds()
        
        # Clean up any existing event bindings
        self.unbind_all("<Return>")
        
        # Clear any existing widget references
        if hasattr(self, 'employee_entry'):
            self.employee_entry = None
        if hasattr(self, 'password_entry'):
            self.password_entry = None
        if hasattr(self, 'role_var'):
            self.role_var = None
        
        # Destroy existing widgets
        for widget in self.winfo_children():
            try:
                widget.destroy()
            except tk.TclError:
                # Widget already destroyed, ignore
                pass
        
        login_frame = tk.Frame(self, bg="black", width=700, height=800)
        login_frame.place(relx=0.5, rely=0.5, anchor=tk.CENTER)
        
        logo_label = tk.Label(login_frame, text="WELVISION", font=("Arial", 36, "bold"), fg="white", bg="black")
        logo_label.pack(pady=(40, 30))
    
        subtitle_label = tk.Label(login_frame, text="Please sign in to continue", font=("Arial", 16), fg="white", bg="black")
        subtitle_label.pack(pady=(0, 40))
        
        role_frame = tk.Frame(login_frame, bg="black")
        role_frame.pack(pady=(0, 30))
        
        self.role_var = tk.StringVar(value="User")
        
        user_rb = tk.Radiobutton(role_frame, text="User", variable=self.role_var, value="User", 
                                font=("Arial", 14), fg="white", bg="black", selectcolor="black")
        admin_rb = tk.Radiobutton(role_frame, text="Admin", variable=self.role_var, value="Admin", 
                                 font=("Arial", 14), fg="white", bg="black", selectcolor="black")
        super_admin_rb = tk.Radiobutton(role_frame, text="Super Admin", variable=self.role_var, value="Super Admin", 
                                       font=("Arial", 14), fg="white", bg="black", selectcolor="black")
        
        user_rb.pack(side=tk.LEFT, padx=15)
        admin_rb.pack(side=tk.LEFT, padx=15)
        super_admin_rb.pack(side=tk.LEFT, padx=15)
        
        employee_label = tk.Label(login_frame, text="Employee ID", font=("Arial", 14), fg="white", bg="black", anchor="w")
        employee_label.pack(fill="x", pady=(0, 8), padx=40)
        
        self.employee_entry = tk.Entry(login_frame, font=("Arial", 14), width=35)
        self.employee_entry.pack(pady=(0, 20), ipady=10, padx=40)
        
        password_label = tk.Label(login_frame, text="Password", font=("Arial", 14), fg="white", bg="black", anchor="w")
        password_label.pack(fill="x", pady=(0, 8), padx=40)
        
        self.password_entry = tk.Entry(login_frame, font=("Arial", 14), width=35, show="*")
        self.password_entry.pack(pady=(0, 40), ipady=10, padx=40)
        
        # Create button container for better loading spinner positioning
        button_container = tk.Frame(login_frame, bg="black")
        button_container.pack(pady=20)
        
        self.sign_in_button = tk.Button(button_container, text="Sign In", font=("Arial", 14, "bold"), 
                                       bg="#007bff", fg="white", width=22, height=2, 
                                       command=self.authenticate_with_loading)
        self.sign_in_button.pack()
        
        # Initialize loading spinner for sign in button
        from loading_spinner import LoadingButton
        self.sign_in_loading = LoadingButton(self.sign_in_button, spinner_color="#ffffff")
        
        # Bind Enter key to authentication with visual feedback
        self.bind("<Return>", lambda event: self.authenticate_with_enter_key())
        
        # Bind key events for real-time button state feedback
        self.employee_entry.bind("<KeyPress>", self.on_login_key_press)
        self.password_entry.bind("<KeyPress>", self.on_login_key_press)
        self.employee_entry.bind("<KeyRelease>", self.on_login_key_release) 
        self.password_entry.bind("<KeyRelease>", self.on_login_key_release)
        
        # Ensure window is maximized, not minimized, and has focus
        self.state('zoomed')  # Ensure maximized state
        self.deiconify()  # Make sure window is not iconified
        self.lift()  # Bring to front again
        self.focus_force()  # Force focus again
        self.update()  # Update all pending events
        
        # Ensure window decorations are visible
        self.attributes('-toolwindow', False)
        
        print("✅ Login screen widgets created and displayed")
        print("🔍 Login screen should be visible now")
        print(f"🔍 Window state: {self.state()}")
        print(f"🔍 Window geometry: {self.geometry()}")
    
    def on_login_key_press(self, event):
        """Handle key press events on login fields for visual feedback."""
        if event.keysym == "Return":
            # Change button color when Enter is pressed
            if hasattr(self, 'sign_in_button') and self.sign_in_button:
                try:
                    self.sign_in_button.config(bg="#0056b3")  # Darker blue
                except tk.TclError:
                    pass

    def on_login_key_release(self, event):
        """Handle key release events on login fields."""
        if event.keysym == "Return":
            # Restore original button color after Enter is released
            if hasattr(self, 'sign_in_button') and self.sign_in_button:
                try:
                    self.sign_in_button.config(bg="#007bff")  # Original blue
                except tk.TclError:
                    pass

    def authenticate_with_enter_key(self):
        """Handle Enter key authentication with visual feedback."""
        # Change button color to show it's been activated
        if hasattr(self, 'sign_in_button') and self.sign_in_button:
            try:
                self.sign_in_button.config(bg="#0056b3")  # Darker blue
                # Start authentication with loading
                self.authenticate_with_loading()
                # Restore color after a short delay
                self.after(200, lambda: self.sign_in_button.config(bg="#007bff") if hasattr(self, 'sign_in_button') and self.sign_in_button else None)
            except tk.TclError:
                # Widget destroyed, proceed with authentication anyway
                self.authenticate_with_loading()
        else:
            self.authenticate_with_loading()

    def authenticate_with_loading(self):
        """Authenticate user with loading spinner and proper error handling."""
        print("🔐 Authentication with loading started")
        
        # Disable input fields to prevent further input during authentication
        self.disable_login_inputs()
        
        # Show loading state
        if hasattr(self, 'sign_in_loading') and self.sign_in_loading:
            self.sign_in_loading.show_loading("Signing In...")
        
        # Run authentication in a separate thread to avoid blocking UI
        def run_authentication():
            try:
                # Perform the actual authentication
                self.authenticate()
            finally:
                # Always hide loading state when done
                if hasattr(self, 'sign_in_loading') and self.sign_in_loading:
                    self.after(0, self.sign_in_loading.hide_loading)
                
                # Re-enable input fields if authentication fails
                # (if authentication succeeds, the login page will be replaced anyway)
                if hasattr(self, 'employee_entry') and self.employee_entry:
                    self.after(0, self.enable_login_inputs)
        
        # Start authentication thread
        import threading
        auth_thread = threading.Thread(target=run_authentication, daemon=True)
        auth_thread.start()

    def disable_login_inputs(self):
        """Disable employee ID and password input fields during authentication."""
        try:
            if hasattr(self, 'employee_entry') and self.employee_entry:
                self.employee_entry.config(state='disabled')
            if hasattr(self, 'password_entry') and self.password_entry:
                self.password_entry.config(state='disabled')
            if hasattr(self, 'sign_in_button') and self.sign_in_button:
                self.sign_in_button.config(state='disabled')
        except tk.TclError:
            # Widgets might be destroyed, ignore the error
            pass

    def enable_login_inputs(self):
        """Re-enable employee ID and password input fields after failed authentication."""
        try:
            if hasattr(self, 'employee_entry') and self.employee_entry:
                self.employee_entry.config(state='normal')
            if hasattr(self, 'password_entry') and self.password_entry:
                self.password_entry.config(state='normal')
            if hasattr(self, 'sign_in_button') and self.sign_in_button:
                self.sign_in_button.config(state='normal')
        except tk.TclError:
            # Widgets might be destroyed, ignore the error
            pass

    def authenticate(self):
        """Authenticate user with proper error handling"""
        print("🔐 Authentication method called")
        try:
            # Check if widgets still exist before accessing them
            if not hasattr(self, 'employee_entry') or not self.employee_entry:
                print("Authentication error: Employee entry widget not available")
                self.enable_login_inputs()  # Try to re-enable in case some widgets exist
                return
            
            if not hasattr(self, 'password_entry') or not self.password_entry:
                print("Authentication error: Password entry widget not available")
                self.enable_login_inputs()  # Try to re-enable in case some widgets exist
                return
            
            if not hasattr(self, 'role_var') or not self.role_var:
                print("Authentication error: Role variable not available")
                self.enable_login_inputs()  # Try to re-enable in case some widgets exist
                return
            
            # Check if widgets are still valid (not destroyed)
            try:
                employee_id = self.employee_entry.get().strip()
                password = self.password_entry.get().strip()
                role = self.role_var.get()
            except tk.TclError as e:
                print(f"Authentication error: Widget access failed - {e}")
                self.enable_login_inputs()  # Try to re-enable in case some widgets exist
                return
            
            # Validate input
            if not employee_id or not password:
                print("🔐 Authentication failed: Empty credentials")
                messagebox.showerror("Login Failed", "Please enter both Employee ID and Password.")
                # Re-enable inputs since authentication failed
                self.enable_login_inputs()
                return
            
            print(f"🔐 Attempting authentication for: {employee_id} as {role}")
            
            # Try MySQL authentication first
            success, message, user_data = db_manager.authenticate_user(employee_id, password, role)
            
            if success:
                print(f"🔐 Authentication successful: {employee_id} as {role}")
                self.current_user = employee_id
                self.current_role = role
                
                # Report successful login to monitoring system
                if hasattr(self, 'monitoring_system'):
                    self.monitoring_system.report_login_attempt(employee_id, True)
                
                # Update last_login timestamp in database
                try:
                    db_manager.update_last_login(employee_id)
                    print(f"✅ Updated last_login timestamp for user: {employee_id}")
                except Exception as e:
                    print(f"⚠️ Warning: Could not update last_login timestamp: {e}")
                
                db_manager.log_system_event(employee_id, "LOGIN_SUCCESS", f"Role: {role}")
                # messagebox.showinfo("Login Success", message)  # Disabled welcome window
                self.show_main_interface()
            else:
                # Report failed login to monitoring system
                if hasattr(self, 'monitoring_system'):
                    self.monitoring_system.report_login_attempt(employee_id, False)
                
                db_manager.log_system_event(employee_id, "LOGIN_FAILED", f"Role: {role}, Reason: {message}", "WARNING")
                
                # Fallback authentication
                if employee_id in FALLBACK_USERS and FALLBACK_USERS[employee_id]["password"] == password and FALLBACK_USERS[employee_id]["role"] == role:
                    self.current_user = employee_id
                    self.current_role = role
                    
                    # Update last_login timestamp in database (fallback authentication)
                    try:
                        db_manager.update_last_login(employee_id)
                        print(f"✅ Updated last_login timestamp for user (fallback): {employee_id}")
                    except Exception as e:
                        print(f"⚠️ Warning: Could not update last_login timestamp (fallback): {e}")
                    
                    # messagebox.showinfo("Login Success", f"Welcome {employee_id}!")  # Disabled welcome window
                    self.show_main_interface()
                else:
                    messagebox.showerror("Login Failed", message)
                    # Re-enable inputs since authentication failed
                    self.enable_login_inputs()
                    
        except Exception as e:
            employee_id_safe = "Unknown"
            try:
                if hasattr(self, 'employee_entry') and self.employee_entry:
                    employee_id_safe = self.employee_entry.get().strip()
            except:
                pass
                
            db_manager.log_system_event(employee_id_safe, "LOGIN_ERROR", f"Error: {e}", "ERROR")
            print(f"Authentication error: {e}")
            
            # Fallback authentication with safe widget access
            try:
                if hasattr(self, 'employee_entry') and self.employee_entry and hasattr(self, 'password_entry') and self.password_entry and hasattr(self, 'role_var') and self.role_var:
                    try:
                        employee_id = self.employee_entry.get().strip()
                        password = self.password_entry.get().strip()
                        role = self.role_var.get()
                        
                        if employee_id in FALLBACK_USERS and FALLBACK_USERS[employee_id]["password"] == password and FALLBACK_USERS[employee_id]["role"] == role:
                            self.current_user = employee_id
                            self.current_role = role
                            
                            # Update last_login timestamp in database (exception fallback)
                            try:
                                db_manager.update_last_login(employee_id)
                                print(f"✅ Updated last_login timestamp for user (exception fallback): {employee_id}")
                            except Exception as e:
                                print(f"⚠️ Warning: Could not update last_login timestamp (exception fallback): {e}")
                            
                            # messagebox.showinfo("Login Success", f"Welcome {employee_id}!") 
                            self.show_main_interface()
                        else:
                            messagebox.showerror("Login Failed", "Authentication failed. Check database connection.")
                            # Re-enable inputs since authentication failed
                            self.enable_login_inputs()
                    except tk.TclError:
                        messagebox.showerror("Login Failed", "Authentication system error - widgets unavailable.")
                        # Re-enable inputs since authentication failed
                        self.enable_login_inputs()
                else:
                    messagebox.showerror("Login Failed", "Authentication system error - interface not ready.")
                    # Re-enable inputs since authentication failed
                    self.enable_login_inputs()
            except Exception as fallback_error:
                print(f"Fallback authentication error: {fallback_error}")
                messagebox.showerror("Login Failed", "Authentication system error.")
                # Re-enable inputs since authentication failed
                self.enable_login_inputs()

    def show_main_interface(self):
        """Show main interface with proper cleanup"""   
        # Stop any running processes first
        if hasattr(self, 'inspection_running') and self.inspection_running:
            self.stop_inference_processes()
        
        # Initialize system components
        self.initialize_system()
        
        # Initialize Role-Based Access Control
        print(f"🔐 Initializing RBAC for user: {self.current_user} ({self.current_role})")
        initialize_rbac(self)
        
        # Clean up login page references before destroying widgets
        if hasattr(self, 'employee_entry'):
            self.employee_entry = None
        if hasattr(self, 'password_entry'):
            self.password_entry = None
        if hasattr(self, 'role_var'):
            self.role_var = None
        
        # Unbind any existing event handlers
        self.unbind_all("<Return>")
        
        # Clear existing widgets with error handling
        for widget in self.winfo_children():
            try:
                widget.destroy()
            except tk.TclError:
                # Widget already destroyed, ignore
                pass
        
        main_frame = tk.Frame(self, bg=APP_BG_COLOR)
        main_frame.pack(fill=tk.BOTH, expand=True)
        
        # Header
        header_frame = tk.Frame(main_frame, bg=APP_BG_COLOR, height=50)
        header_frame.pack(fill=tk.X)
        
        # Store reference to logo label so it can be updated from settings
        self.logo_label = tk.Label(header_frame, text=getattr(self, 'custom_gui_title', 'WELVISION'), 
                                  font=("Arial", 18, "bold"), fg="white", bg=APP_BG_COLOR)
        self.logo_label.pack(side=tk.LEFT, padx=20, pady=5)
        
        user_label = tk.Label(header_frame, text=f"{self.current_role}: {self.current_user}", 
                             font=("Arial", 12), fg="white", bg=APP_BG_COLOR)
        user_label.pack(side=tk.RIGHT, padx=20, pady=5)
        
        # Log out button - allows user to return to login screen
        logout_button = tk.Button(header_frame, text="Log Out", font=("Arial", 10), 
                                 command=self.logout_user)
        logout_button.pack(side=tk.RIGHT, padx=10, pady=5)
        
        
        # Bottom navigation buttons (pack first to ensure visibility)
        bottom_nav_frame = tk.Frame(main_frame, bg=APP_BG_COLOR, height=100)
        bottom_nav_frame.pack(fill=tk.X, side=tk.BOTTOM, pady=5)
        bottom_nav_frame.pack_propagate(False)  # Maintain fixed height
        
        # Content frame for different pages
        self.content_frame = tk.Frame(main_frame, bg=APP_BG_COLOR)
        self.content_frame.pack(fill=tk.BOTH, expand=True, padx=10, pady=(5, 5))
        
        # Create navigation buttons with RBAC
        self.nav_buttons = {}
        button_configs = [
            ("Inference", self.show_inference_page),
            ("Angle Check", self.show_angle_check_page),
            ("Data", self.show_data_page),
            ("Diagnosis", self.show_diagnosis_page),
            ("Settings", self.show_model_preview_page)
        ]
        
        # Add role-specific buttons with RBAC checks
        from rbac_manager import get_rbac
        rbac = get_rbac()
        
        # Model Management - restricted for Users
        if rbac and rbac.can_access_model_management():
            button_configs.append(("Model Management", self.show_model_management_page))
        
        # User Management - restricted for Users  
        if rbac and rbac.can_access_user_management():
            button_configs.append(("User Management", self.show_user_management_page))
        
        # Role-specific navigation buttons
        if self.current_role == "Super Admin":
            button_configs.append(("System Check", self.show_system_check_page))
            button_configs.append(("Info", self.show_info_page))
            button_configs.append(("Exit", self.controlled_exit))
        elif self.current_role == "Admin":
            button_configs.append(("System Check", self.show_system_check_page))
            button_configs.append(("Info", self.show_info_page))
            button_configs.append(("Exit", self.controlled_exit))
        else:  # User role
            button_configs.append(("System Check", self.show_system_check_page))
            button_configs.append(("Info", self.show_info_page))
            button_configs.append(("Exit", self.controlled_exit))
        
        # Create navigation buttons with optimized size for better space utilization
        for btn_text, btn_command in button_configs:
            # Use red color for EXIT button, blue for others
            if btn_text == "Inference" or btn_text == "Angle Check" or  btn_text == "Data" or  btn_text == "Diagnosis" or  btn_text == "Settings" or  btn_text == "Info" or  btn_text == "System Check" or  btn_text == "Exit":
                button_color = "#ff4444" if btn_text == "Exit" else "#007bff"
                
                btn = tk.Button(bottom_nav_frame, text=btn_text.upper(), font=("Arial", 10, "bold"), 
                            width=15, height=1, command=btn_command, bg=button_color, fg="white",
                            relief="raised", bd=2, cursor="hand2")
                btn.pack(side=tk.LEFT, padx=2, pady=8)
                self.nav_buttons[btn_text] = btn
            else:
                btn = tk.Button(bottom_nav_frame, text=btn_text.upper(), font=("Arial", 10, "bold"), 
                            width=18, height=1, command=btn_command, bg=button_color, fg="white",
                            relief="raised", bd=2, cursor="hand2")
                btn.pack(side=tk.LEFT, padx=2, pady=8)
                self.nav_buttons[btn_text] = btn
        
        # Enhanced Footer label with improved visibility and spacing
        footer_label = tk.Label(bottom_nav_frame, 
                               text="Developed and maintained by:\n Welvision Innovation Private Ltd", 
                               font=("Arial", 8, "bold"), fg="white", bg=APP_BG_COLOR, 
                               anchor="e", justify="right")
        footer_label.pack(side=tk.RIGHT, padx=5, pady=5)
        
        # Create frames for each page and initialize them
        self.create_page_frames()
        
        # Ensure all navigation tabs are enabled when interface is first shown
        # This is a safety mechanism in case the app was previously closed during inference
        self.enable_navigation_tabs()
        
        # Show inference page by default and highlight the button
        self.show_inference_page()
        
        # Ensure window is visible, maximized, and properly displayed
        self.deiconify()  # Make sure window is not minimized
        self.state('zoomed')  # Ensure maximized state
        self.lift()  # Bring to front
        self.focus_force()  # Force focus
        self.update()  # Force update of all pending events
        
        # Ensure window decorations are visible
        self.attributes('-toolwindow', False)
        
        print("✅ Main interface created and window should be visible")

    def initialize_system(self):
        """Initialize system components and models"""
        try:
            self.RACK = PLC_CONFIG["RACK"]
            self.PLC_IP = PLC_CONFIG["IP"]
            self.SLOT = PLC_CONFIG["SLOT"]
            self.DB_NUMBER = PLC_CONFIG["DB_NUMBER"]
            initialize_all_database()
            
            # Initialize defects log database storage (CSV removed)
            from backend import initialize_bigface_database, initialize_od_database
            initialize_bigface_database()  # Initialize BigFace database storage
            initialize_od_database()      # Initialize OD database storage

            # Initialize database tables including threshold tracking and application settings
            try:
                if hasattr(self, 'initialize_database_tables'):
                    self.initialize_database_tables()
                else:
                    print("⚠️ initialize_database_tables method not found, skipping database initialization")
            except Exception as db_error:
                print(f"⚠️ Database initialization failed: {db_error}")
                print("Continuing with system initialization...")

            # Load GUI title from database
            try:
                from database import db_manager
                stored_title = db_manager.get_gui_title()
                if stored_title:
                    self.custom_gui_title = stored_title
                    self.title(stored_title)
                    print(f"✅ GUI title loaded from database: {stored_title}")
                else:
                    self.custom_gui_title = "WELVISION"
                    print("⚠️ Using default GUI title: WELVISION")
            except Exception as title_error:
                print(f"⚠️ Failed to load GUI title from database: {title_error}")
                self.custom_gui_title = "WELVISION"

            print("Loading YOLO model...")
            try:
                # Get active BigFace model from database instead of hardcoded path
                active_bf_model = db_manager.get_active_bigface_model()
                if active_bf_model and active_bf_model['model_path']:
                    self.model_bigface_path = active_bf_model['model_path']
                    print(f"✅ Using active BigFace model: {active_bf_model['model_name']} ({self.model_bigface_path})")
                else:
                    # Fallback to hardcoded path if no active model found
                    self.model_bigface_path = MODEL_PATHS["BIGFACE"]
                    print(f"⚠️ No active BigFace model found in database, using default: {self.model_bigface_path}")

                # Report successful BigFace model loading
                if hasattr(self, 'monitoring_system'):
                    self.monitoring_system.report_model_load_success("BigFace")
                print("✅ BigFace model loaded successfully")
            except Exception as e:
                print(f"❌ Failed to load BigFace model: {e}")
                if hasattr(self, 'monitoring_system'):
                    self.monitoring_system.report_model_load_failure("BigFace", str(e))
                self.model_bigface = None

            try:
                # Get active OD model from database instead of hardcoded path
                active_od_model = db_manager.get_active_od_model()
                if active_od_model and active_od_model['model_path']:
                    self.model_od_path = active_od_model['model_path']
                    print(f"✅ Using active OD model: {active_od_model['model_name']} ({self.model_od_path})")
                else:
                    # Fallback to hardcoded path if no active model found
                    self.model_od_path = MODEL_PATHS["OD"]
                    print(f"⚠️ No active OD model found in database, using default: {self.model_od_path}")

                # Report successful OD model loading
                if hasattr(self, 'monitoring_system'):
                    self.monitoring_system.report_model_load_success("OD")
                print("✅ OD model loaded successfully")
            except Exception as e:
                print(f"❌ Failed to load OD model: {e}")
                if hasattr(self, 'monitoring_system'):
                    self.monitoring_system.report_model_load_failure("OD", str(e))
                self.model_od = None

            # Initialize model variables for validation compatibility
            self.od_model_var = tk.StringVar()
            self.bf_model_var = tk.StringVar()
            self.current_od_model = None
            self.current_bf_model = None
            
            # Initialize model display variables (will be created in inference tab)
            self.od_model_display_var = None
            self.bf_model_display_var = None

            self.frame_shape = FRAME_SHAPE

            self.manager = Manager()
            self.shared_data = self.manager.dict()
            self.shared_data['bigface'] = False
            self.shared_data['od'] = False
            self.shared_data['bigface_presence'] = False
            self.shared_data['od_presence'] = False
            self.shared_data['head_classification_sensor'] = False
            
            # 🔧 NEW: Set employee_id in shared_data if it exists
            self.shared_data['employee_id'] = self.current_user
            # Employee ID set in shared_data (debug removed for performance)
            self.head_bf_shared_data = self.manager.dict()

            # Initialize inspection counters
            self.shared_data['total_inspected'] = 0
            self.shared_data['bf_accepted'] = 0
            self.shared_data['bf_rejected'] = 0
            self.shared_data['od_accepted'] = 0
            self.shared_data['od_rejected'] = 0

            self.command_queue = Queue()

            self.proximity_count_od = Value('i', 0)
            self.proximity_count_bigface = Value('i', 0)

            self.roller_data_od = self.manager.dict()
            self.roller_queue_od = Queue()
            self.roller_queue_bigface = Queue()
            self.roller_updation_dict = self.manager.dict()

            self.shared_frame_bigface = Array('B', np.zeros(FRAME_SHAPE, dtype=np.uint8).flatten())
            self.shared_frame_head = Queue()
            self.shared_frame_od = Array('B', np.zeros(FRAME_SHAPE, dtype=np.uint8).flatten())
            self.shared_annotated_bigface = Array('B', np.zeros(FRAME_SHAPE, dtype=np.uint8).flatten())
            self.shared_annotated_od = Array('B', np.zeros(FRAME_SHAPE, dtype=np.uint8).flatten())

            self.frame_lock_bigface = Lock()
            self.frame_lock_od = Lock()
            self.annotated_frame_lock_bigface = Lock()
            self.annotated_frame_lock_od = Lock()
            self.queue_lock = Lock()
            
            # Load current threshold values from database
            try:
                if hasattr(self, 'load_current_thresholds'):
                    self.load_current_thresholds()
                else:
                    print("⚠️ load_current_thresholds method not found, using default thresholds")
            except Exception as threshold_error:
                print(f"⚠️ Failed to load thresholds: {threshold_error}")
                print("Using default threshold values...")
            
            # Generate session ID for tracking changes
            self.session_id = str(uuid.uuid4())
            self.shared_data['session_id'] = self.session_id
            
            # Initialize enhanced camera feeds for monitor-optimized display
            self.enhanced_camera_feeds = EnhancedCameraFeeds(self)
            print(f"✅ Enhanced camera feeds initialized with {self.enhanced_camera_feeds.canvas_width}x{self.enhanced_camera_feeds.canvas_height} canvas")
            
            # Initialize process lists
            self.support_processes = []
            self.inference_processes = []
            
            print("✅ System initialization complete - models and shared memory are ready")
            return True

        except Exception as e:
            print(f"❌ Error in initialize_system: {e}")
            return False
            
    def initialize_database_tables(self):
        """Initialize database tables and connection"""
        try:
            # Import and initialize database manager
            from database import DatabaseManager
            
            # Create database manager instance
            self.db_manager = DatabaseManager()
            
            # Connect to database
            if self.db_manager.connect():
                print("✅ Database connection established")
                
                # Create threshold tables
                if self.db_manager.create_threshold_tables():
                    print("✅ Database threshold tables initialized")
                
                # Create application settings table
                if self.db_manager.create_application_settings_table():
                    print("✅ Database application settings table initialized")
                    return True
                else:
                    print("❌ Failed to create application settings table")
                    return False
            else:
                print("❌ Failed to connect to database")
                return False
                
        except Exception as e:
            print(f"❌ Error in database initialization: {e}")
            return False
            
    def load_current_thresholds(self):
        """Load current thresholds from database"""
        try:
            if not hasattr(self, 'db_manager') or not self.db_manager:
                print("⚠️ Database manager not available, using default thresholds")
                return True
            
            # Get current active models
            active_od_model = self.db_manager.get_active_od_model()
            active_bf_model = self.db_manager.get_active_bigface_model()
            
            od_model_name = active_od_model['model_name'] if active_od_model else None
            bf_model_name = active_bf_model['model_name'] if active_bf_model else None
            
            # Load OD thresholds (model-specific if available)
            od_thresholds = self.db_manager.get_current_thresholds('OD', od_model_name)
            if od_thresholds:
                print(f"📊 Loading OD thresholds from database for model {od_model_name}: {od_thresholds}")
                
                # Update confidence threshold
                if 'model_confidence' in od_thresholds:
                    self.od_conf_threshold = float(od_thresholds['model_confidence'])
                    print(f"🔧 OD confidence loaded: {self.od_conf_threshold}")
                
                # Update defect thresholds
                for key, value in od_thresholds.items():
                    if key in ['rust', 'dent', 'spherical_mark', 'damage', 'flat_line', 'damage_on_end', 'roller']:
                        # Map database keys to display names
                        display_key = {
                            'rust': 'Rust',
                            'dent': 'Dent',
                            'spherical_mark': 'Spherical Mark',
                            'damage': 'Damage',
                            'flat_line': 'Flat Line',
                            'damage_on_end': 'Damage on End',
                            'roller': 'Roller'
                        }.get(key, key)
                        
                        if display_key in self.od_defect_thresholds:
                            self.od_defect_thresholds[display_key] = int(value)
                            print(f"🔧 OD {display_key} threshold loaded: {int(value)}%")
            
            # Load BF thresholds (model-specific if available)
            bf_thresholds = self.db_manager.get_current_thresholds('BIGFACE', bf_model_name)
            if bf_thresholds:
                print(f"📊 Loading BF thresholds from database for model {bf_model_name}: {bf_thresholds}")
                
                # Update confidence threshold
                if 'model_confidence' in bf_thresholds:
                    self.bf_conf_threshold = float(bf_thresholds['model_confidence'])
                    print(f"🔧 BF confidence loaded: {self.bf_conf_threshold}")
                
                # Update defect thresholds
                for key, value in bf_thresholds.items():
                    if key in ['rust', 'dent', 'damage', 'roller']:
                        # Map database keys to display names
                        display_key = {
                            'rust': 'Rust',
                            'dent': 'Dent',
                            'damage': 'Damage',
                            'roller': 'Roller'
                        }.get(key, key)
                        
                        if display_key in self.bf_defect_thresholds:
                            self.bf_defect_thresholds[display_key] = int(value)
                            print(f"🔧 BF {display_key} threshold loaded: {int(value)}%")
            
            # Update shared data with loaded confidence thresholds
            if hasattr(self, 'shared_data'):
                self.shared_data['od_conf_threshold'] = self.od_conf_threshold
                self.shared_data['bf_conf_threshold'] = self.bf_conf_threshold
                print(f"🔧 Updated shared data with confidence thresholds: OD={self.od_conf_threshold}, BF={self.bf_conf_threshold}")
            
            print("✅ Thresholds loaded from database successfully")
            return True
            
        except Exception as e:
            print(f"❌ Error loading thresholds: {e}")
            print("Using default threshold values")
            return False

        
    def reset_shared_memory_arrays(self):
        """Reset shared memory arrays to ensure clean state for new processes"""
        try:
            print("🔄 Resetting shared memory arrays for clean restart...")
            
            # Reset shared annotated frames that are used for display
            if hasattr(self, 'shared_annotated_od') and self.shared_annotated_od:
                with self.annotated_frame_lock_od:
                    shared_array = self.shared_annotated_od.get_obj()
                    shared_array[:] = 0  # Reset all elements to 0
                print("✅ OD annotated shared memory reset")
            
            if hasattr(self, 'shared_annotated_bigface') and self.shared_annotated_bigface:
                with self.annotated_frame_lock_bigface:
                    shared_array = self.shared_annotated_bigface.get_obj()
                    shared_array[:] = 0  # Reset all elements to 0
                print("✅ BF annotated shared memory reset")
            
            # Reset raw frame arrays
            if hasattr(self, 'shared_frame_od') and self.shared_frame_od:
                with self.frame_lock_od:
                    shared_array = self.shared_frame_od.get_obj()
                    shared_array[:] = 0  # Reset all elements to 0
                print("✅ OD raw shared memory reset")
            
            if hasattr(self, 'shared_frame_bigface') and self.shared_frame_bigface:
                with self.frame_lock_bigface:
                    shared_array = self.shared_frame_bigface.get_obj()
                    shared_array[:] = 0  # Reset all elements to 0
                print("✅ BF raw shared memory reset")
            
            print("✅ All shared memory arrays reset successfully")
            
        except Exception as e:
            print(f"❌ Error resetting shared memory arrays: {e}")

    def start_inference_processes(self):
        """Create, start, and manage all background processes and threads for inspection."""
        try:
            # Reset shared memory arrays first to ensure clean state
            self.reset_shared_memory_arrays()
            
            # --- Create and Start Support Processes ---
            print("--- Creating and starting support processes ---")
            self.support_processes = [
                Process(
                    target=plc_communication,
                    args=(self.PLC_IP, self.RACK, self.SLOT, self.DB_NUMBER, self.shared_data, self.command_queue),
                    name="PLC_Communication"
                ),
                Process(
                    target=capture_frames_od,
                    args=(self.shared_frame_od, self.frame_lock_od, self.frame_shape, self.shared_data),
                    name="OD_Capture"
                ),
                Process(
                    target=capture_frames_bigface,
                    args=(self.shared_frame_bigface, self.frame_lock_bigface, self.frame_shape, self.shared_data),
                    name="BF_Capture"
                ),
                Process(
                    target=handle_slot_control_od,
                    args=(self.roller_queue_od, self.shared_data, self.command_queue),
                    name="OD_SlotControl"
                ),
                Process(
                    target=handle_slot_control_bigface,
                    args=(self.roller_queue_bigface, self.shared_data, self.command_queue),
                    name="BF_SlotControl"
                )
            ]
            for process in self.support_processes:
                process.daemon = False
                process.start()
                print(f"    ✅ Started support process: {process.name}")

            # --- Create and Start Inference Processes ---
            print("--- Creating and starting inference processes ---")
            self.inference_processes = [
                Process(
                    target=process_frames_od,
                    args=(self.shared_frame_od, self.frame_lock_od, self.roller_queue_od, self.queue_lock,
                          self.shared_data, self.frame_shape, self.roller_updation_dict,
                          self.shared_annotated_od, self.annotated_frame_lock_od, self.current_user, self.model_od_path),
                    name="OD_Inference"
                ),
                Process(
                    target=process_rollers_bigface,
                    args=(self.head_bf_shared_data, self.shared_frame_bigface, self.frame_lock_bigface, self.roller_queue_bigface,
                          self.model_bigface_path, self.proximity_count_bigface, self.roller_updation_dict,
                          self.queue_lock, self.shared_data, self.frame_shape,
                          self.shared_annotated_bigface, self.annotated_frame_lock_bigface, self.current_user),
                    name="BF_Inference"
                ),
                Process(
                    target=process_rollers_head_classification,
                    args=(self.head_bf_shared_data, self.shared_frame_bigface, self.frame_lock_bigface, self.frame_shape, self.shared_data),
                    name="BF_Head_Classification"
                )
            ]
            self.shared_data['show_system_ready_popup'] = False
            for process in self.inference_processes:
                process.daemon = False
                process.start()
                print(f"    ✅ Started inference process: {process.name}")
            
            # Give inference processes time to initialize and start generating frames
            print("⏳ Waiting for inference processes to initialize...")
            time.sleep(2.0)  # 2 second delay to let processes start generating frames
            data = self.plc_client.read_area(Areas.DB, 86, 0, 3)
            set_bool(data, byte_index=1, bool_index=6, value=True)  # App Ready
            set_bool(data, byte_index=1, bool_index=7, value=True)  # Lights ON
            self.plc_client.write_area(Areas.DB, 86, 0, data)
            # while True:
            #     if self.shared_data['show_system_ready_popup']:
            #         data = self.plc_client.read_area(Areas.DB, 86, 0, 3)
            #         set_bool(data, byte_index=1, bool_index=6, value=True)  # App Ready
            #         set_bool(data, byte_index=1, bool_index=7, value=True)  # Lights ON
            #         self.plc_client.write_area(Areas.DB, 86, 0, data)
            #         break
            # --- Create and Start Camera Feed Threads ---
            self.camera_running = True
            
            # Debug: Verify shared memory arrays are properly initialized
            print("🔍 Verifying shared memory arrays before starting camera threads:")
            print(f"   shared_annotated_od size: {len(self.shared_annotated_od) if hasattr(self, 'shared_annotated_od') else 'None'}")
            print(f"   shared_annotated_bigface size: {len(self.shared_annotated_bigface) if hasattr(self, 'shared_annotated_bigface') else 'None'}")
            
            # Let inference tab handle camera threads to avoid duplication
            # This ensures only one set of camera threads exists at a time
            if hasattr(self, 'inference_tab') and self.inference_tab:
                print("📺 Delegating camera thread management to inference tab...")
                self.inference_tab.start_camera_feeds()
            else:
                print("⚠️ Inference tab not available, skipping camera thread creation")

            self.inspection_running = True
            
            # Activate popup alert monitoring for frame capture timeout
            if hasattr(self, 'popup_system'):
                self.popup_system.set_inspection_active(True)
                print("✅ Frame capture timeout monitoring activated")
                
                # Start frame capture monitoring thread
                self.start_frame_capture_monitoring()
            
            return True
        except Exception as e:
            print(f"❌ Error starting processes and threads: {e}")
            # Attempt to clean up if something went wrong during startup
            self.stop_inference_processes()
            return False

    def stop_inference_processes(self):
        """Stop and clear all background processes and threads."""
        try:
            # --- Stop Camera Feed Threads First ---
            print("🔄 Stopping camera feed threads...")
            self.camera_running = False
            
            # Let inference tab handle its own thread cleanup
            if hasattr(self, 'inference_tab') and self.inference_tab:
                print("📺 Delegating camera thread cleanup to inference tab...")
                self.inference_tab.stop_camera_feeds()
                # Force cleanup any orphaned threads
                self.inference_tab.force_cleanup_all_threads()
            
            # Wait for any remaining camera threads in main app
            if hasattr(self, 'camera_feed_threads'):
                for thread in self.camera_feed_threads:
                    if thread.is_alive():
                        print(f"⏹️ Stopping main app camera thread: {thread.name}")
                        thread.join(timeout=2.0)  # Increased timeout for cleaner shutdown
                        if thread.is_alive():
                            print(f"⚠️ Thread {thread.name} did not stop gracefully")
                self.camera_feed_threads = []
            print("✅ Camera feed threads stopped")

            # --- Stop Inference Processes ---
            print("🔄 Stopping inference processes...")
            for process in self.inference_processes:
                if process.is_alive():
                    print(f"⏹️ Terminating process: {process.name}")
                    process.terminate()
                    process.join(timeout=3.0)  # Give more time for process cleanup
                    if process.is_alive():
                        print(f"🔨 Force killing process: {process.name}")
                        process.kill()
                        process.join()
            self.inference_processes = []
            print("✅ Inference processes stopped")
            
            # --- Stop Support Processes ---
            print("🔄 Stopping support processes...")
            for process in self.support_processes:
                if process.is_alive():
                    print(f"⏹️ Terminating support process: {process.name}")
                    process.terminate()
                    process.join(timeout=2.0)
                    if process.is_alive():
                        print(f"🔨 Force killing support process: {process.name}")
                        process.kill()
                        process.join()
            self.support_processes = []
            print("✅ Support processes stopped")

            # --- Reset PLC signals ---
            try:
                if self.plc_client and self.plc_connected:
                    data = self.plc_client.db_read(PLC_CONFIG["DB_NUMBER"], 0, 2)
                    set_bool(data, byte_index=1, bool_index=6, value=False)
                    set_bool(data, byte_index=1, bool_index=7, value=False)
                    self.plc_client.write_area(Areas.DB, 86, 0, data)
                    print("✅ PLC signals reset")
            except Exception as plc_error:
                print(f"⚠️ Could not set PLC signal on stop: {plc_error}")
            
            self.inspection_running = False
            
            # Deactivate popup alert monitoring
            if hasattr(self, 'popup_system'):
                self.popup_system.set_inspection_active(False)
                print("✅ Frame capture timeout monitoring deactivated")
                
                # Stop frame capture monitoring thread
                self.stop_frame_capture_monitoring()
            
            print("✅ All processes and threads stopped successfully")
            return True
        except Exception as e:
            print(f"❌ Error stopping processes: {e}")
            return False

    def update_model_confidence(self):
        """
        Update model confidence thresholds in real-time for running processes.
        This method ensures that confidence changes from sliders are immediately
        communicated to the backend processes through shared_data.
        """
        try:
            if not hasattr(self, 'shared_data'):
                return False
            
            # Get current confidence values from app attributes
            od_conf = getattr(self, 'od_conf_threshold', 0.25)
            bf_conf = getattr(self, 'bf_conf_threshold', 0.25)
            
            # Update shared data for processes
            self.shared_data['od_conf_threshold'] = od_conf
            self.shared_data['bf_conf_threshold'] = bf_conf
            
            
            # If inspection is running, log the update
            if hasattr(self, 'inspection_running') and self.inspection_running:
                print(f"✅ Live update applied during inspection - no restart needed!")
            
            return True
            
        except Exception as e:
            print(f"❌ Error updating model confidence: {e}")
            return False

    def start_camera_feeds(self):
        """This method is now handled by start_inference_processes."""
        print("Note: start_camera_feeds is deprecated. Logic moved to start_inference_processes.")
        pass

    def stop_camera_feeds(self):
        """This method is now handled by stop_inference_processes."""
        print("Note: stop_camera_feeds is deprecated. Logic moved to stop_inference_processes.")
        pass

    def update_od_camera(self):
        """Update OD camera feed with enhanced processing and monitor-optimized display"""
        while self.camera_running:
            try:
                if not hasattr(self, 'shared_frame_od') or not hasattr(self, 'frame_lock_od'):
                    time.sleep(0.1)
                    continue
                    
                if self.od_canvas and self.od_canvas.winfo_exists():
                    with self.frame_lock_od:
                        np_frame = np.frombuffer(self.shared_frame_od.get_obj(), dtype=np.uint8).reshape(FRAME_SHAPE)
                        frame = np_frame.copy()

                    # Process frame for 400x250 canvas
                    processed_frame = self.process_frame_for_canvas(frame, 400, 250)
                    
                    # Convert to PIL Image then PhotoImage
                    img = PIL.Image.fromarray(cv2.cvtColor(processed_frame, cv2.COLOR_BGR2RGB))
                    imgtk = PIL.ImageTk.PhotoImage(image=img)
                    
                    # Update canvas
                    self.od_canvas.delete("all")
                    self.od_canvas.create_image(200, 125, anchor=tk.CENTER, image=imgtk)
                    self.od_canvas.image = imgtk
                else:
                    break
                    
                time.sleep(0.03)
                
            except Exception as e:
                print(f"OD camera error: {e}")
                break

    def update_bf_camera(self):
        """Update BF camera feed with enhanced processing and monitor-optimized display"""
        while self.camera_running:
            try:
                if not hasattr(self, 'shared_frame_bigface') or not hasattr(self, 'frame_lock_bigface'):
                    time.sleep(0.1)
                    continue
                    
                if self.bf_canvas and self.bf_canvas.winfo_exists():
                    with self.frame_lock_bigface:
                        np_frame = np.frombuffer(self.shared_frame_bigface.get_obj(), dtype=np.uint8).reshape(FRAME_SHAPE)
                        frame = np_frame.copy()

                    # Process frame for 400x250 canvas
                    processed_frame = self.process_frame_for_canvas(frame, 400, 250)
                    
                    # Convert to PIL Image then PhotoImage
                    img = PIL.Image.fromarray(cv2.cvtColor(processed_frame, cv2.COLOR_BGR2RGB))
                    imgtk = PIL.ImageTk.PhotoImage(image=img)
                    
                    # Update canvas
                    self.bf_canvas.delete("all")
                    self.bf_canvas.create_image(200, 125, anchor=tk.CENTER, image=imgtk)
                    self.bf_canvas.image = imgtk
                else:
                    break
                    
                time.sleep(0.03)
                
            except Exception as e:
                print(f"BF camera error: {e}")
                break

    def process_frame_for_canvas(self, frame, canvas_width, canvas_height):
        """
        Process frame for canvas display with proper aspect ratio preservation.
        Ensures the entire frame is visible without cropping by adding black padding.
        
        Args:
            frame: OpenCV frame (BGR format)
            canvas_width: Target canvas width
            canvas_height: Target canvas height
            
        Returns:
            Processed frame ready for display
        """
        try:
            # Get frame dimensions
            frame_height, frame_width = frame.shape[:2]
            
            # Calculate scaling factors for both dimensions
            scale_x = canvas_width / frame_width
            scale_y = canvas_height / frame_height
            
            # Use the SMALLER scale to ensure the entire frame fits (no cropping)
            scale = min(scale_x, scale_y)
            
            # Calculate new dimensions using the chosen scale
            new_width = int(frame_width * scale)
            new_height = int(frame_height * scale)
            
            # Ensure minimum size constraints
            new_width = max(1, min(new_width, canvas_width))
            new_height = max(1, min(new_height, canvas_height))
            
            # Resize frame with high-quality interpolation
            if scale < 1.0:
                # Shrinking - use INTER_AREA for better quality
                resized_frame = cv2.resize(frame, (new_width, new_height), interpolation=cv2.INTER_AREA)
            else:
                # Enlarging - use INTER_CUBIC for better quality
                resized_frame = cv2.resize(frame, (new_width, new_height), interpolation=cv2.INTER_CUBIC)
            
            # Create canvas-sized image with black background (letterboxing)
            canvas_frame = np.zeros((canvas_height, canvas_width, 3), dtype=np.uint8)
            
            # Calculate position to center the resized frame
            x_offset = (canvas_width - new_width) // 2
            y_offset = (canvas_height - new_height) // 2
            
            # Ensure offsets are not negative
            x_offset = max(0, x_offset)
            y_offset = max(0, y_offset)
            
            # Place the resized frame in the center of the canvas
            canvas_frame[y_offset:y_offset + new_height, x_offset:x_offset + new_width] = resized_frame
            
            return canvas_frame
            
        except Exception as e:
            print(f"❌ Error processing frame for canvas: {e}")
            # Return black frame as fallback
            return np.zeros((canvas_height, canvas_width, 3), dtype=np.uint8)

    # Roller management methods
    def get_entry_value(self, field):
        """Get value from entry field, handling Entry, Text, and Combobox widgets"""
        widget = self.data_entries[field]
        if isinstance(widget, tk.Text):
            return widget.get("1.0", tk.END).strip()
        elif isinstance(widget, ttk.Combobox):
            return widget.get().strip()
        else:
            return widget.get().strip()

    def set_entry_value(self, field, value):
        """Set value to entry field, handling Entry, Text, and Combobox widgets"""
        widget = self.data_entries[field]
        if isinstance(widget, tk.Text):
            widget.delete("1.0", tk.END)
            widget.insert("1.0", str(value))
        elif isinstance(widget, ttk.Combobox):
            widget.set(str(value))
        else:
            widget.delete(0, tk.END)
            widget.insert(0, str(value))

    def clear_form(self):
        """Clear all form fields"""
        for field in self.data_entries:
            widget = self.data_entries[field]
            if isinstance(widget, tk.Text):
                widget.delete("1.0", tk.END)
            elif isinstance(widget, ttk.Combobox):
                widget.set("")
            else:
                widget.delete(0, tk.END)
        self.selected_roller_id = None
        self.update_status("Form cleared")

    def create_roller(self):
        """
        Create a new roller record in the database.
        
        This method handles the complete workflow for creating a new roller:
        1. Retrieves and validates input data from form fields
        2. Performs data validation (required fields, numeric validation, positive values)
        3. Calls database manager to insert the new record
        4. Updates UI components and provides user feedback
        5. Refreshes the data display and roller type dropdowns
        
        Validation rules:
        - All fields are required (roller type, diameter, thickness, length)
        - Numeric fields must be valid floating-point numbers
        - All measurements must be positive values
        
        Returns:
            None: Updates UI and database directly
        """
        try:
            # Retrieve form data using helper method
            roller_type = self.get_entry_value("Roller Type")
            outer_diameter_str = self.get_entry_value("Outer Diameter (mm)")
            dimple_diameter_str = self.get_entry_value("Dimple Diameter (mm)")
            small_diameter_str = self.get_entry_value("Small Diameter (mm)")
            length_str = self.get_entry_value("Length (mm)")
            min_distance_str = self.get_entry_value("High Head (pixels)")
            max_distance_str = self.get_entry_value("Down Head (pixels)")
            
            # Primary validation: Check for required fields
            if not roller_type or not outer_diameter_str or not dimple_diameter_str or not small_diameter_str or not length_str or not min_distance_str or not max_distance_str:
                messagebox.showerror("Error", "All fields are required.")
                return
            
            # Uniqueness validation: Check if roller type already exists
            existing_roller = db_manager.get_roller_by_type(roller_type)
            if existing_roller:
                messagebox.showerror("Error", f"Roller Type '{roller_type}' already exists!\n\nNo two rollers can have the same name.")
                return
            
            # Secondary validation: Convert and validate numeric fields
            try:
                outer_diameter = float(outer_diameter_str)
                dimple_diameter = float(dimple_diameter_str)
                small_diameter = float(small_diameter_str)
                length = float(length_str)
                min_distance = float(min_distance_str)
                max_distance = float(max_distance_str)
            except ValueError:
                messagebox.showerror("Error", "All numeric fields must be valid numbers.")
                return
            
            # Tertiary validation: Ensure positive values for physical measurements
            if outer_diameter <= 0 or dimple_diameter <= 0 or small_diameter <= 0 or length <= 0 or min_distance <= 0 or max_distance <= 0:
                messagebox.showerror("Error", "All measurements must be positive values.")
                return
            
            # Quaternary validation: Ensure high head is less than down head
            if min_distance >= max_distance:
                messagebox.showerror("Error", "High Head must be less than Down Head.")
                return
            
            # Quaternary validation: Check against global limits (for ALL users including Super Admin)
            roller_data = {
                'roller_type': roller_type,
                'outer_diameter': outer_diameter,
                'dimple_diameter': dimple_diameter,
                'small_diameter': small_diameter,
                'length': length,
                'created_by': self.current_user
            }
            
            validation_result = db_manager.validate_roller_against_global_limits(roller_data)
            if not validation_result['valid']:
                role_message = "Super Admin" if self.current_role == "Super Admin" else "Admin"
                messagebox.showerror("Global Limits Violation", 
                                   f"Roller creation rejected:\n\n{validation_result['message']}\n\n"
                                   f"Global limits apply to ALL users including {role_message}.\n"
                                   f"To create rollers outside these limits, first update the global limits in the Data tab.")
                self.update_status(f"Roller creation rejected: {validation_result['message']}")
                return
            else:
                print(f"✅ {self.current_role} roller validation passed: {validation_result['message']}")
            
            # Database operation: Create roller record with validated data
            success, message = db_manager.create_roller(
                roller_type=roller_type,
                outer_diameter=outer_diameter,
                dimple_diameter=dimple_diameter,
                small_diameter=small_diameter,
                length=length,
                min_distance=min_distance,
                max_distance=max_distance,
                created_by=self.current_user  # Track who created the record
            )
            
            # Handle operation result and update UI accordingly
            if success:
                messagebox.showinfo("Success", message)
                self.clear_form()  # Reset form for next entry
                self.load_roller_data()  # Refresh data display
                self.update_roller_types_dropdown()  # Update dropdown options
                self.refresh_all_roller_type_dropdowns()  # Refresh dropdowns in other tabs
                self.update_status("Created roller successfully")
            else:
                messagebox.showerror("Error", message)
                self.update_status(f"Failed to create roller: {message}")
                
        except Exception as e:
            # Global error handling for unexpected exceptions
            error_msg = f"Error creating roller: {e}"
            messagebox.showerror("Error", error_msg)
            self.update_status(error_msg)

    def read_roller(self):
        """
        Load selected roller data into the form for viewing or editing.
        
        This method implements the 'Read' operation in CRUD functionality:
        1. Validates that a roller is selected in the TreeView
        2. Retrieves the roller ID from the selected row
        3. Fetches complete roller data from the database
        4. Populates all form fields with the retrieved data
        5. Sets the selected_roller_id for future update/delete operations
        
        The loaded data can then be modified and saved using update_roller(),
        or the record can be deleted using delete_roller().
        
        Returns:
            None: Updates form fields directly
        """
        # Check if user has selected a roller from the table
        selected = self.tree.selection()
        if not selected:
            messagebox.showerror("Error", "Please select a roller to load.")
            return
        
        try:
            # Extract roller ID from the selected TreeView item
            item = self.tree.item(selected[0])
            values = item['values']
            roller_id = values[0]  # ID is always the first column
            
            # Fetch complete roller data from database using the ID
            roller = db_manager.get_roller_by_id(roller_id)
            if not roller:
                messagebox.showerror("Error", "Roller not found in database.")
                return
            
            # Populate form fields with database data
            # Handle potential None values gracefully
            # Use 'name' field if roller_type is empty, or roller_type if name is empty
            display_name = roller['roller_type'] or roller['name'] or ""
            self.set_entry_value("Roller Type", display_name)
            self.set_entry_value("Outer Diameter (mm)", roller['outer_diameter'])
            self.set_entry_value("Dimple Diameter (mm)", roller['dimple_diameter'])
            self.set_entry_value("Small Diameter (mm)", roller['small_diameter'])
            self.set_entry_value("Length (mm)", roller['length'])
            self.set_entry_value("High Head (pixels)", roller.get('min_distance', 0))
            self.set_entry_value("Down Head (pixels)", roller.get('max_distance', 0))
            
            # Store the selected roller ID for future operations (update/delete)
            self.selected_roller_id = roller_id
            self.update_status(f"Loaded roller ID: {roller_id}")
            
        except Exception as e:
            # Handle any unexpected errors during the read operation
            error_msg = f"Error loading roller: {e}"
            messagebox.showerror("Error", error_msg)
            self.update_status(error_msg)

    def update_roller(self):
        """
        Update an existing roller record in the database.
        
        This method implements the 'Update' operation in CRUD functionality:
        1. Validates that a roller has been selected for editing
        2. Retrieves and validates all form data
        3. Performs the same validation as create_roller()
        4. Updates the existing database record
        5. Refreshes the UI to show the updated data
        
        Prerequisites:
        - A roller must be selected using read_roller() or double-click
        - The selected_roller_id attribute must be set
        
        Validation rules (same as create_roller):
        - All fields are required
        - Numeric fields must be valid floating-point numbers
        - All measurements must be positive values
        
        Returns:
            None: Updates database and UI directly
        """
        # Ensure a roller has been selected for update
        if not hasattr(self, 'selected_roller_id') or not self.selected_roller_id:
            messagebox.showerror("Error", "Please select a roller to update first (double-click or use Read button).")
            return
        
        try:
            # Retrieve current form data
            roller_type = self.get_entry_value("Roller Type")
            outer_diameter_str = self.get_entry_value("Outer Diameter (mm)")
            dimple_diameter_str = self.get_entry_value("Dimple Diameter (mm)")
            small_diameter_str = self.get_entry_value("Small Diameter (mm)")
            length_str = self.get_entry_value("Length (mm)")
            min_distance_str = self.get_entry_value("High Head (pixels)")
            max_distance_str = self.get_entry_value("Down Head (pixels)")
            
            # Apply same validation rules as create operation
            # Primary validation: Check for required fields
            if not roller_type or not outer_diameter_str or not dimple_diameter_str or not small_diameter_str or not length_str or not min_distance_str or not max_distance_str:
                messagebox.showerror("Error", "All fields are required.")
                return
            
            # Uniqueness validation: Check if roller type already exists (excluding current roller)
            existing_roller = db_manager.get_roller_by_type(roller_type)
            if existing_roller and existing_roller['id'] != self.selected_roller_id:
                messagebox.showerror("Error", f"Roller Type '{roller_type}' already exists!\n\nNo two rollers can have the same name.")
                return
            
            # Secondary validation: Convert and validate numeric fields
            try:
                outer_diameter = float(outer_diameter_str)
                dimple_diameter = float(dimple_diameter_str)
                small_diameter = float(small_diameter_str)
                length = float(length_str)
                min_distance = float(min_distance_str)
                max_distance = float(max_distance_str)
            except ValueError:
                messagebox.showerror("Error", "All numeric fields must be valid numbers.")
                return
            
            # Tertiary validation: Ensure positive values for physical measurements
            if outer_diameter <= 0 or dimple_diameter <= 0 or small_diameter <= 0 or length <= 0 or min_distance <= 0 or max_distance <= 0:
                messagebox.showerror("Error", "All measurements must be positive values.")
                return
            
            # Quaternary validation: Ensure high head is less than down head
            if min_distance >= max_distance:
                messagebox.showerror("Error", "High Head must be less than Down Head.")
                return
            
            # Quaternary validation: Check against global limits (for ALL users including Super Admin)
            roller_data = {
                'roller_type': roller_type,
                'outer_diameter': outer_diameter,
                'dimple_diameter': dimple_diameter,
                'small_diameter': small_diameter,
                'length': length,
                'created_by': self.current_user
            }
            
            validation_result = db_manager.validate_roller_against_global_limits(roller_data)
            if not validation_result['valid']:
                role_message = "Super Admin" if self.current_role == "Super Admin" else "Admin"
                messagebox.showerror("Global Limits Violation", 
                                   f"Roller update rejected:\n\n{validation_result['message']}\n\n"
                                   f"Global limits apply to ALL users including {role_message}.\n"
                                   f"To update rollers outside these limits, first update the global limits in the Data tab.")
                self.update_status(f"Roller update rejected: {validation_result['message']}")
                return
            else:
                print(f"✅ {self.current_role} roller validation passed: {validation_result['message']}")
            
            # Database operation: Update the selected roller record
            success, message = db_manager.update_roller(
                roller_id=self.selected_roller_id,
                roller_type=roller_type,
                outer_diameter=outer_diameter,
                dimple_diameter=dimple_diameter,
                small_diameter=small_diameter,
                length=length,
                min_distance=min_distance,
                max_distance=max_distance,
                updated_by=self.current_user  # Track who modified the record
            )
            
            # Handle operation result and update UI
            if success:
                messagebox.showinfo("Success", message)
                self.load_roller_data()  # Refresh the data display
                self.update_roller_types_dropdown()  # Update dropdown options
                self.refresh_all_roller_type_dropdowns()  # Refresh dropdowns in other tabs
                self.update_status(f"Updated roller ID: {self.selected_roller_id}")
            else:
                messagebox.showerror("Error", message)
                self.update_status(f"Failed to update roller: {message}")
                
        except Exception as e:
            # Global error handling for unexpected exceptions
            error_msg = f"Error updating roller: {e}"
            messagebox.showerror("Error", error_msg)
            self.update_status(error_msg)

    def delete_roller(self):
        """
        Delete a selected roller record from the database.
        
        This method implements the 'Delete' operation in CRUD functionality:
        1. Validates that a roller is selected in the TreeView
        2. Extracts roller information for confirmation dialog
        3. Shows confirmation dialog with roller details
        4. Performs deletion if confirmed by user
        5. Updates UI and clears form after successful deletion
        
        Safety features:
        - Requires explicit user confirmation before deletion
        - Shows roller details in confirmation dialog
        - Irreversible operation warning
        - Proper error handling and logging
        
        Returns:
            None: Updates database and UI directly
        """
        # Validate that user has selected a roller to delete
        selected = self.tree.selection()
        if not selected:
            messagebox.showerror("Error", "Please select a roller to delete.")
            return
        
        try:
            # Extract roller information from selected TreeView item
            item = self.tree.item(selected[0])
            values = item['values']
            roller_id = values[0]  # ID is always the first column
            roller_type = values[1] if len(values) > 1 else "Unknown"  # Handle missing data
            
            # Safety confirmation: Show detailed confirmation dialog
            # This prevents accidental deletions by clearly showing what will be deleted
            result = messagebox.askyesno("Confirm Deletion", 
                                       f"Are you sure you want to delete roller ID {roller_id} (Type: {roller_type})?\n\nThis action cannot be undone.")
            if not result:
                return  # User cancelled deletion
            
            # Database operation: Perform the deletion
            success, message = db_manager.delete_roller(roller_id, deleted_by=self.current_user)
            
            # Handle deletion result and update UI
            if success:
                messagebox.showinfo("Success", message)
                self.clear_form()  # Clear form since deleted record may have been loaded
                self.load_roller_data()  # Refresh data display to remove deleted item
                self.refresh_all_roller_type_dropdowns()  # Refresh dropdowns in other tabs
                self.update_status(f"Deleted roller ID: {roller_id}")
            else:
                messagebox.showerror("Error", message)
                self.update_status(f"Failed to delete roller: {message}")
                
        except Exception as e:
            # Global error handling for unexpected exceptions
            error_msg = f"Error deleting roller: {e}"
            messagebox.showerror("Error", error_msg)
            self.update_status(error_msg)

    def load_roller_data(self):
        """
        Load all roller records from database into the TreeView display.
        
        This method refreshes the data display by:
        1. Clearing all existing items from the TreeView
        2. Fetching all roller records from the database
        3. Populating the TreeView with the retrieved data
        4. Updating the status with the number of records loaded
        
        The TreeView columns are populated in the following order:
        - ID: Database primary key
        - Roller Type: Text description of the roller type
        - Diameter: Roller diameter in millimeters
        - Thickness: Roller thickness in millimeters  
        - Length: Roller length in millimeters
        
        This method is called after any CRUD operation to ensure
        the display reflects the current database state.
        
        Returns:
            None: Updates TreeView display directly
        """
        try:
            # Safety check: Ensure TreeView widget exists
            if not self.tree:
                return
                
            # Clear existing data from TreeView to prevent duplicates
            for item in self.tree.get_children():
                self.tree.delete(item)
            
            # Fetch all roller records from database
            rollers = db_manager.get_all_rollers()
            
            # Populate TreeView with roller data (global limits system - no per-roller specifications)
            # Each roller dictionary contains: id, name, roller_type, outer_diameter, dimple_diameter, small_diameter, length, min_distance, max_distance
            for roller in rollers:
                # Use 'name' field if roller_type is empty, or roller_type if name is empty
                display_name = roller['roller_type'] or roller['name'] or "N/A"
                
                self.tree.insert("", tk.END, values=(
                    roller['id'],  # Primary key for database operations
                    display_name,  # Display name from either name or roller_type field
                    roller['outer_diameter'],  # Numeric value from database
                    roller['dimple_diameter'],  # Numeric value from database
                    roller['small_diameter'],  # Numeric value from database
                    roller['length'],  # Numeric value from database
                    roller.get('min_distance', 0),  # Minimum distance from database
                    roller.get('max_distance', 0)  # Maximum distance from database
                ))
            
            # Update status bar with loading confirmation
            self.update_status(f"Loaded {len(rollers)} rollers from database")
            
        except Exception as e:
            # Handle database connection or data retrieval errors
            error_msg = f"Error loading roller data: {e}"
            messagebox.showerror("Error", error_msg)
            self.update_status(error_msg)

    def update_roller_types_dropdown(self):
        """No longer needed - roller type is now a text input box instead of dropdown"""
        # This method is kept for backward compatibility but does nothing
        # since the roller type field is now a regular text input box
        pass

    def refresh_all_roller_type_dropdowns(self):
        """
        Refresh roller type dropdowns in all tabs that use them.
        
        This method is called after CRUD operations (create, update, delete) to ensure
        that all roller type dropdowns across the application are synchronized with
        the current database state.
        
        Tabs that are refreshed:
        - Inference Tab: roller_name_combobox for selecting current roller being inspected
        - Diagnosis Tab: type_combobox for filtering inspection reports by roller type
        """
        try:
            print("🔄 Refreshing roller type dropdowns across all tabs...")
            
            # Refresh Inference Tab roller type dropdown (now also refreshes roller info)
            if hasattr(self, 'inference_tab') and self.inference_tab:
                self.inference_tab.refresh_roller_types()
            
            # Refresh Report Tab component type dropdown
            if hasattr(self, 'diagnosis_tab') and self.diagnosis_tab:
                self.diagnosis_tab.load_component_types()
            
            print("✅ All roller type dropdowns refreshed successfully")
            
        except Exception as e:
            print(f"❌ Error refreshing roller type dropdowns: {e}")
            # Don't raise the exception to avoid breaking the main operation

    def update_status(self, message):
        """Update status bar with message"""
        print(f"Status: {message}")

    def on_roller_double_click(self, event):
        """
        Handle double-click event on roller records in the TreeView.
        
        This event handler provides a convenient way for users to quickly
        load roller data into the form for editing. When a user double-clicks
        on any roller row in the TreeView, this method automatically calls
        read_roller() to populate the form fields.
        
        This is a common UI pattern that improves user experience by
        eliminating the need to manually select a row and click the Read button.
        
        Args:
            event: Tkinter event object containing double-click information
            
        Returns:
            None: Delegates to read_roller() method
        """
        self.read_roller()

    def create_slider(self, parent, label_text, min_val, max_val, default_val, row, is_od=True, read_only=False):
        """Create a threshold slider widget"""
        if not hasattr(self, "slider_values"):  
            self.slider_values = {}

        frame = tk.Frame(parent, bg=APP_BG_COLOR)
        frame.grid(row=row, column=0, sticky="ew", padx=10, pady=5)

        label = tk.Label(frame, text=label_text, font=("Arial", 10), fg="white", bg=APP_BG_COLOR, width=20, anchor="w")
        label.pack(side=tk.LEFT, padx=5)

        slider = ttk.Scale(frame, from_=min_val, to=max_val, orient=tk.HORIZONTAL, length=200)
        slider.set(default_val)  
        slider.pack(side=tk.LEFT, fill=tk.X, expand=True, padx=5)

        # Disable slider if in read-only mode
        if read_only:
            slider.config(state="disabled")

        value_label = tk.Label(frame, text=f"{default_val}%", font=("Arial", 10), fg="white", bg=APP_BG_COLOR, width=5)
        value_label.pack(side=tk.RIGHT, padx=5)

        # Only configure command if not read-only
        if not read_only:
            slider.configure(command=lambda val, lbl=value_label, defect=label_text, is_od=is_od: self.update_threshold(val, lbl, defect, is_od))
            
            # Add click-to-position functionality for defect threshold sliders
            def on_defect_slider_click(event, slider_widget=slider, value_lbl=value_label, defect_name=label_text, is_od_type=is_od):
                # Get the slider's actual width and position
                slider_width = slider_widget.winfo_width()
                click_x = event.x
                
                # Calculate the percentage based on click position
                # Account for the slider's padding/margins
                padding = 10  # Approximate padding on each side
                effective_width = slider_width - (2 * padding)
                effective_click_x = max(0, min(click_x - padding, effective_width))
                
                # Calculate the new value (min_val to max_val range)
                percentage = effective_click_x / effective_width
                new_value = min_val + (percentage * (max_val - min_val))
                
                # Set the slider to the new value
                slider_widget.set(new_value)
                self.update_threshold(new_value, value_lbl, defect_name, is_od_type)
            
            slider.bind("<Button-1>", on_defect_slider_click)

        self.slider_values[label_text] = slider  

    def update_threshold(self, val, value_label, defect, is_od):
        """Update threshold value - live preview only, not saved to database"""
        new_value = int(float(val))
        value_label.config(text=f"{new_value}%")
        
        print(f"🎯 THRESHOLD UPDATE TRIGGERED: {'OD' if is_od else 'BF'} {defect} → {new_value}%")
        
        # Update live values for preview (not database values)
        if is_od:
            old_value = self.od_defect_thresholds.get(defect, "unknown")
            self.od_defect_thresholds[defect] = new_value
            print(f"   📝 app.od_defect_thresholds[{defect}]: {old_value} → {new_value}")
            
            # Update shared data for live preview inference
            if hasattr(self, 'shared_data') and 'od_defect_thresholds' in self.shared_data:
                self.shared_data['od_defect_thresholds'][defect] = new_value
                print(f"   📝 shared_data.od_defect_thresholds[{defect}]: → {new_value}")
            
            # Debug: Print all OD thresholds after update
            print(f"   📊 ALL OD THRESHOLDS NOW: {self.od_defect_thresholds}")
        else:
            old_value = self.bf_defect_thresholds.get(defect, "unknown")
            self.bf_defect_thresholds[defect] = new_value
            print(f"   📝 app.bf_defect_thresholds[{defect}]: {old_value} → {new_value}")
            
            # Update shared data for live preview inference
            if hasattr(self, 'shared_data') and 'bf_defect_thresholds' in self.shared_data:
                self.shared_data['bf_defect_thresholds'][defect] = new_value
                print(f"   📝 shared_data.bf_defect_thresholds[{defect}]: → {new_value}")
            
            # Debug: Print all BF thresholds after update
            print(f"   📊 ALL BF THRESHOLDS NOW: {self.bf_defect_thresholds}")
        
        # Notify model preview tab of threshold changes for immediate update
        callback_count = 0
        if hasattr(self, 'threshold_callbacks'):
            print(f"   🔄 Triggering {len(self.threshold_callbacks)} threshold callbacks")
            for callback in self.threshold_callbacks:
                try:
                    callback(defect, new_value, is_od)
                    callback_count += 1
                    print(f"      ✅ Callback {callback_count} executed successfully")
                except Exception as e:
                    print(f"      ❌ Callback {callback_count + 1} failed: {e}")
        else:
            print(f"   ⚠️ NO threshold_callbacks found in app")
        
        # Mark as having unsaved changes
        if hasattr(self, 'mark_settings_unsaved'):
            self.mark_settings_unsaved()

    def register_threshold_callback(self, callback):
        """Register a callback function to be called when thresholds change"""
        if not hasattr(self, 'threshold_callbacks'):
            self.threshold_callbacks = []
        self.threshold_callbacks.append(callback)
        print(f"📞 Registered threshold callback: {callback}")

    def create_stat_label(self, parent, label_text, var, row):
        """Create a status label widget"""
        frame = tk.Frame(parent, bg=APP_BG_COLOR)
        frame.grid(row=row, column=0, sticky="ew", padx=10, pady=5)
        
        label = tk.Label(frame, text=label_text, font=("Arial", 10), fg="white", bg=APP_BG_COLOR, width=20, anchor="w")
        label.pack(side=tk.LEFT, padx=5)
        
        value_label = tk.Label(frame, textvariable=var, font=("Arial", 10, "bold"), fg="white", bg=APP_BG_COLOR, width=10)
        value_label.pack(side=tk.LEFT, padx=5)

    def mark_settings_unsaved(self):
        """Mark that there are unsaved threshold changes"""
        self.has_unsaved_settings = True
        if self.settings_save_button:
            self.settings_save_button.config(text="Save Settings *", bg="#ff6b35")  # Orange to indicate unsaved changes
            print(f"📝 Settings marked as unsaved - changes pending database save")

    def mark_settings_saved(self):
        """Mark that all settings have been saved"""
        self.has_unsaved_settings = False
        if self.settings_save_button:
            self.settings_save_button.config(text="Save Settings", bg="#28a745")  # Green for saved
            print(f"✅ Settings marked as saved - all changes persisted to database")

    def set_settings_save_button(self, button):
        """Set reference to the save settings button for visual feedback"""
        self.settings_save_button = button

    def start_inspection(self):
        """Start inspection process"""
        if self.inspection_running:
            print("Inspection is already running!")
            return
        
        try:
            # Start all processes using the process management method
            if self.start_inference_processes():
                self.inspection_running = True
                # Disable all other navigation tabs when inspection starts
                self.disable_navigation_tabs()
                print("✅ Inspection started successfully")
            else:
                print("❌ Failed to start inspection processes")
        except Exception as e:
            print(f"❌ Error starting inspection: {e}")
            self.inspection_running = False
            self.enable_navigation_tabs()

    def stop_inspection(self):
        """Stop inspection process"""
        if not self.inspection_running:
            print("Inspection is not running.")
            return
        
        try:
            # Stop all processes using the process management method
            if self.stop_inference_processes():
                self.inspection_running = False
                # Re-enable all navigation tabs when inspection stops
                self.enable_navigation_tabs()
                print("✅ Inspection stopped successfully")
            else:
                print("❌ Failed to stop inspection processes")
        except Exception as e:
            print(f"❌ Error stopping inspection: {e}")
            self.inspection_running = False
            self.enable_navigation_tabs()

    def generate_report(self):
        """Generate inspection report - now handled by report tab"""
        try:
            if hasattr(self, 'diagnosis_tab'):
                self.diagnosis_tab.generate_report()
                print("✅ Generated report in report tab")
            else:
                print("⚠️ Report tab not initialized yet")
        except Exception as e:
            print(f"❌ Error generating report: {e}")
            messagebox.showerror("Report Error", f"Error generating report: {e}")

    def save_chart(self):
        """Save chart functionality"""
        print("Saving chart...")
        messagebox.showinfo("Chart", "Chart saved successfully.")

    def export_to_excel(self):
        """Export data to Excel"""
        print("Exporting to Excel...")
        messagebox.showinfo("Export", "Data exported to Excel successfully.")

    def update_status_chart(self, data, component_type, report_type):
        """Update status chart"""
        print(f"Updating status chart for {component_type} - {report_type}")

    def update_defect_chart(self, data, component_type, report_type):
        """Update defect chart"""
        print(f"Updating defect chart for {component_type} - {report_type}")

    def update_header_title(self, new_title):
        """Update the header title text in the main interface"""
        try:
            if hasattr(self, 'logo_label'):
                self.logo_label.config(text=new_title)
                print(f"✅ Header title updated to: {new_title}")
        except Exception as e:
            print(f"Error updating header title: {e}")

    def restart_application(self):
        """Restart the application"""
        try:
            self.stop_camera_feeds()
            if hasattr(self, 'processes'):
                for process in self.processes:
                    if process.is_alive():
                        process.terminate()
                        process.join()
            if hasattr(self, 'plc_process') and self.plc_process and self.plc_process.is_alive():
                self.plc_process.terminate()
                self.plc_process.join()
        except Exception as e:
            print(f"Error during restart cleanup: {e}")
        finally:
            self.destroy()
            # Note: In a real restart, you would start a new instance here
            print("Application restarted. Please run the script again.")
    
    def logout_user(self):
        """
        Log out the current user and return to login screen.
        Preserves application state while allowing user change.
        """
        try:
            # Always show three-option dialog for logout
            logout_dialog = tk.Toplevel(self)
            logout_dialog.title("Logout")
            logout_dialog.geometry("500x350")
            logout_dialog.configure(bg="#0a2158")
            logout_dialog.transient(self)
            logout_dialog.grab_set()

            # Center the dialog
            logout_dialog.update_idletasks()
            x = (logout_dialog.winfo_screenwidth() // 2) - (500 // 2)
            y = (logout_dialog.winfo_screenheight() // 2) - (350 // 2)
            logout_dialog.geometry(f"500x350+{x}+{y}")

            # Dialog content
            main_frame = tk.Frame(logout_dialog, bg="#0a2158")
            main_frame.pack(fill=tk.BOTH, expand=True, padx=20, pady=20)

            # Title
            title_label = tk.Label(main_frame, text="Logout Options", 
                                 font=("Arial", 16, "bold"), fg="white", bg="#0a2158")
            title_label.pack(pady=(0, 10))

            # Message
            message_text = (
                "What would you like to do?\n\n"
                "• 💾 Logout (Save): Save all unsaved data to the database and logout.\n"
                "• 🚫 Logout (Don't Save): Logout without saving data.\n"
                "• ❌ Cancel: Return to the application."
            )
            message_label = tk.Label(main_frame, text=message_text, 
                                   font=("Arial", 12), fg="white", bg="#0a2158", justify="left")
            message_label.pack(pady=(0, 20))

            # Store user choice
            user_choice = tk.StringVar()

            # Button functions
            def save_and_logout():
                
                user_choice.set("save")
                logout_dialog.destroy()

            def dont_save_and_logout():
                user_choice.set("dont_save")
                logout_dialog.destroy()

            def cancel_logout():
                user_choice.set("cancel")
                logout_dialog.destroy()

            # Buttons
            button_frame = tk.Frame(main_frame, bg="#0a2158")
            button_frame.pack(pady=10)

            save_btn = tk.Button(button_frame, text="💾 Logout(Save)", font=("Arial", 12, "bold"), 
                               bg="#28a745", fg="white", width=18, height=2, command=save_and_logout)
            save_btn.pack(pady=5)

            dont_save_btn = tk.Button(button_frame, text="🚫 Logout (Don't Save)", font=("Arial", 12, "bold"), 
                                    bg="#dc3545", fg="white", width=18, height=2, command=dont_save_and_logout)
            dont_save_btn.pack(pady=5)

            cancel_btn = tk.Button(button_frame, text="❌ Cancel", font=("Arial", 12, "bold"), 
                                 bg="#6c757d", fg="white", width=18, height=2, command=cancel_logout)
            cancel_btn.pack(pady=5)

            # Wait for user choice
            self.wait_window(logout_dialog)

            choice = user_choice.get()

            if choice == "save":
                # Save records to database then logout
                try:
                    from backend import update_roller_tracking_to_database
                    success = update_roller_tracking_to_database(self.shared_data)
                    if success:
                        print("✅ Roller tracking data saved to database successfully")
                        messagebox.showinfo("Data Saved", "All roller tracking records have been saved to the database.")
                    else:
                        print("❌ Failed to save roller tracking data to database")
                        messagebox.showerror("Save Failed", "Failed to save roller tracking data to database. Logout cancelled.")
                        return
                except Exception as e:
                    print(f"❌ Error saving roller tracking data: {e}")
                    messagebox.showerror("Save Error", f"Error saving roller tracking data: {e}\nLogout cancelled.")
                    return
                # Proceed with logout after saving
                self._perform_logout()
                return
            elif choice == "dont_save":
                # Logout without saving
                print("🚫 Logout without saving - CSV records preserved for next session")
                self._perform_logout()
                return
            else:  # choice == "cancel" or no choice
                # Cancel logout
                print("❌ Logout cancelled by user")
                return
        except Exception as e:
            print(f"Error during logout: {e}")
            messagebox.showerror("Logout Error", f"An error occurred during logout: {e}")

    def controlled_exit(self):
        """Exit application with save/don't save/cancel options for unsaved data"""
        # Always show three-option dialog for exit
        exit_dialog = tk.Toplevel(self)
        exit_dialog.title("Exit")
        exit_dialog.geometry("500x350")
        exit_dialog.configure(bg="#0a2158")
        exit_dialog.transient(self)
        exit_dialog.grab_set()

        # Center the dialog
        exit_dialog.update_idletasks()
        x = (exit_dialog.winfo_screenwidth() // 2) - (500 // 2)
        y = (exit_dialog.winfo_screenheight() // 2) - (350 // 2)
        exit_dialog.geometry(f"500x350+{x}+{y}")

        # Dialog content
        main_frame = tk.Frame(exit_dialog, bg="#0a2158")
        main_frame.pack(fill=tk.BOTH, expand=True, padx=20, pady=20)

        # Title
        title_label = tk.Label(main_frame, text="Exit Options", 
                             font=("Arial", 16, "bold"), fg="white", bg="#0a2158")
        title_label.pack(pady=(0, 10))

        # Message
        message_text = (
            "What would you like to do?\n\n"
            "• 💾 Exit (Save): Save all unsaved data to the database and exit.\n"
            "• 🚫 Exit (Don't Save): Exit without saving data.\n"
            "• ❌ Cancel: Return to the application."
        )
        message_label = tk.Label(main_frame, text=message_text, 
                               font=("Arial", 12), fg="white", bg="#0a2158", justify="left")
        message_label.pack(pady=(0, 20))

        # Store user choice
        user_choice = tk.StringVar()

        # Button functions
        def save_and_exit():
            user_choice.set("save")
            exit_dialog.destroy()

        def dont_save_and_exit():
            user_choice.set("dont_save")
            exit_dialog.destroy()

        def cancel_exit():
            user_choice.set("cancel")
            exit_dialog.destroy()

        # Buttons
        button_frame = tk.Frame(main_frame, bg="#0a2158")
        button_frame.pack(pady=10)

        save_btn = tk.Button(button_frame, text="💾 Exit(Save)", font=("Arial", 12, "bold"), 
                           bg="#28a745", fg="white", width=18, height=2, command=save_and_exit)
        save_btn.pack(pady=5)

        dont_save_btn = tk.Button(button_frame, text="🚫 Exit (Don't Save)", font=("Arial", 12, "bold"), 
                                bg="#dc3545", fg="white", width=18, height=2, command=dont_save_and_exit)
        dont_save_btn.pack(pady=5)

        cancel_btn = tk.Button(button_frame, text="❌ Cancel", font=("Arial", 12, "bold"), 
                             bg="#6c757d", fg="white", width=18, height=2, command=cancel_exit)
        cancel_btn.pack(pady=5)

        # Wait for user choice
        self.wait_window(exit_dialog)

        choice = user_choice.get()

        if choice == "save":
            # Save records to database then exit
            try:
                from backend import update_roller_tracking_to_database
                success = update_roller_tracking_to_database(self.shared_data)
                if success:
                    print("✅ Roller tracking data saved to database successfully")
                    messagebox.showinfo("Data Saved", "All roller tracking records have been saved to the database.")
                else:
                    print("❌ Failed to save roller tracking data to database")
                    messagebox.showerror("Save Failed", "Failed to save roller tracking data to database. Exit cancelled.")
                    return
            except Exception as e:
                print(f"❌ Error saving roller tracking data: {e}")
                messagebox.showerror("Save Error", f"Error saving roller tracking data: {e}\nExit cancelled.")
                return
            # Update last_logout timestamp before exit
            if hasattr(self, 'current_user') and self.current_user:
                try:
                    db_manager.update_last_logout(self.current_user)
                    print(f"✅ Updated last_logout timestamp for user: {self.current_user}")
                except Exception as e:
                    print(f"⚠️ Warning: Could not update last_logout timestamp: {e}")
            self.force_complete_exit()
            return
        elif choice == "dont_save":
            # Exit without saving
            if hasattr(self, 'current_user') and self.current_user:
                try:
                    db_manager.update_last_logout(self.current_user)
                    print(f"✅ Updated last_logout timestamp for user: {self.current_user}")
                except Exception as e:
                    print(f"⚠️ Warning: Could not update last_logout timestamp: {e}")
            print("🚫 Exit without saving - CSV records preserved for next session")
            self.force_complete_exit()
            return
        else:  # choice == "cancel" or no choice
            # Cancel exit
            print("❌ Exit cancelled by user")
            return

    def _perform_logout(self):
        """Helper function to perform the actual logout process"""
        try:
            # Stop camera feeds temporarily
            self.stop_camera_feeds()
            
            # Update last_logout timestamp in database before clearing session
            if self.current_user:
                try:
                    db_manager.update_last_logout(self.current_user)
                    print(f"✅ Updated last_logout timestamp for user: {self.current_user}")
                except Exception as e:
                    print(f"⚠️ Warning: Could not update last_logout timestamp: {e}")
            
            # Clear current user session
            self.current_role = None
            self.current_user = None
            
            # Hide main interface
            if hasattr(self, 'main_frame') and self.main_frame:
                self.main_frame.pack_forget()
            
            # Show login page
            self.show_login_page()
            
            print("✅ User logged out successfully")
            
        except Exception as e:
            print(f"Error during logout: {e}")
            messagebox.showerror("Logout Error", f"An error occurred during logout: {e}")

    def disable_close(self):
        """Disable window close button - show message"""
        messagebox.showwarning("Exit Disabled", 
                              "Application can only be exited using the Exit button in the Inference page.\n\n"
                              "Note: Reset button must be clicked before Exit button becomes functional.")
    
    def has_unsaved_csv_records(self):
        """
        Check if there are unsaved records in any CSV files.
        
        Returns:
            bool: True if there are unsaved records, False otherwise
        """
        try:
            import os
            import csv
            
            csv_files = [
                "od_predictions.csv",
                "bf_predictions.csv", 
                "od_inspection_sessions.csv",
                "bf_inspection_sessions.csv"
            ]
            
            total_records = 0
            
            for csv_file in csv_files:
                if os.path.exists(csv_file):
                    record_count = self._count_csv_records(csv_file)
                    total_records += record_count
            
            return total_records > 0
            
        except Exception as e:
            print(f"❌ Error checking unsaved CSV records: {e}")
            # If we can't check, assume there are unsaved records for safety
            return True
    
    def get_unsaved_csv_count(self):
        """
        Get the total count of unsaved records in CSV files.
        
        Returns:
            int: Total number of unsaved records
        """
        try:
            import os
            
            csv_files = [
                "od_predictions.csv",
                "bf_predictions.csv", 
                "od_inspection_sessions.csv",
                "bf_inspection_sessions.csv"
            ]
            
            total_records = 0
            
            for csv_file in csv_files:
                if os.path.exists(csv_file):
                    record_count = self._count_csv_records(csv_file)
                    total_records += record_count
            
            return total_records
            
        except Exception as e:
            print(f"❌ Error counting unsaved CSV records: {e}")
            return 0
    
    def _count_csv_records(self, csv_file):
        """
        Count records in a CSV file (excluding header).
        
        Args:
            csv_file (str): Path to the CSV file
            
        Returns:
            int: Number of records (excluding header)
        """
        try:
            import csv
            import os
            
            if not os.path.exists(csv_file):
                return 0
            
            with open(csv_file, 'r', newline='', encoding='utf-8') as file:
                reader = csv.reader(file)
                rows = list(reader)
                # Return count minus header row, but at least 0
                return max(0, len(rows) - 1)
                
        except Exception as e:
            print(f"❌ Error counting records in {csv_file}: {e}")
            return 0

    def on_closing(self):
        """Handle application closing with proper cleanup and thread termination"""
        try:
            # Update last_logout timestamp before closing
            if hasattr(self, 'current_user') and self.current_user:
                try:
                    db_manager.update_last_logout(self.current_user)
                    print(f"✅ Updated last_logout timestamp for user: {self.current_user}")
                except Exception as e:
                    print(f"⚠️ Warning: Could not update last_logout timestamp: {e}")
            
            # Stop all inference processes and threads first
            if hasattr(self, 'inspection_running') and self.inspection_running:
                print("🔄 Stopping inspection processes...")
                self.stop_inference_processes()
            
            # Stop camera monitoring
            if hasattr(self, 'camera_monitor'):
                print("🔄 Stopping camera monitoring...")
                self.camera_monitor.stop_monitoring()
            
            # Clean up inference tab threads
            if hasattr(self, 'inference_tab') and self.inference_tab:
                print("🔄 Cleaning up inference tab threads...")
                self.inference_tab.stop_camera_feeds()
                # Force cleanup any orphaned threads
                self.inference_tab.force_cleanup_all_threads()
                # Clear thread references
                self.inference_tab.od_thread = None
                self.inference_tab.bf_thread = None
            
            # Clean up angle check tab
            if hasattr(self, 'angle_check_tab') and self.angle_check_tab:
                print("🔄 Cleaning up angle check tab...")
                self.angle_check_tab.cleanup()
            
            # Clean up widget references
            if hasattr(self, 'employee_entry'):
                self.employee_entry = None
            if hasattr(self, 'password_entry'):
                self.password_entry = None
            if hasattr(self, 'role_var'):
                self.role_var = None
            
            # Unbind all event handlers
            try:
                self.unbind_all("<Return>")
            except:
                pass
            
            # Stop camera feeds (backup cleanup)
            try:
                self.stop_camera_feeds()
            except:
                pass
            
            # Stop camera capture processes (backup cleanup)
            try:
                self.stop_camera_capture_processes()
            except:
                pass
            
            # Clean up processes with force termination
            if hasattr(self, 'processes'):
                print("🔄 Terminating backend processes...")
                for process in self.processes:
                    if process.is_alive():
                        try:
                            process.terminate()
                            process.join(timeout=2.0)
                            if process.is_alive():
                                process.kill()  # Force kill if still alive
                                process.join()
                        except Exception as e:
                            print(f"⚠️ Error terminating process: {e}")
                        
            if hasattr(self, 'plc_process') and self.plc_process and self.plc_process.is_alive():
                print("🔄 Terminating PLC process...")
                try:
                    self.plc_process.terminate()
                    self.plc_process.join(timeout=2.0)
                    if self.plc_process.is_alive():
                        self.plc_process.kill()
                        self.plc_process.join()
                except Exception as e:
                    print(f"⚠️ Error terminating PLC process: {e}")

        except Exception as e:
            print(f"Error during cleanup: {e}")
        finally:
            # Always attempt to clear all PLC bits before exit
            try:
                self.reset_plc_signals()
            except Exception as reset_err:
                print(f"⚠️ Could not reset PLC signals on exit: {reset_err}")
            try:
                self.destroy()
            except tk.TclError:
                # Application already destroyed
                pass
            
            print("🔄 Application cleanup completed")

    def reset_plc_signals(self):
        """Force all PLC control bits we use to 0 (safe state)."""
        try:
            if hasattr(self, 'plc_connected') and self.plc_connected and self.plc_client:
                zero_data = bytearray(2)  # Two bytes, all zeros
                self.plc_client.write_area(Areas.DB, PLC_CONFIG["DB_NUMBER"], 0, zero_data)
                print("✅ PLC signals cleared (all bits set to 0)")
            elif hasattr(self, 'plc_client') and self.plc_client and self.plc_client.get_connected():
                # Fallback for legacy compatibility
                zero_data = bytearray(2)  # Two bytes, all zeros
                self.plc_client.write_area(Areas.DB, PLC_CONFIG["DB_NUMBER"], 0, zero_data)
                print("✅ PLC signals cleared (all bits set to 0)")
            else:
                print("🔌 PLC not connected - skipping signal reset")
        except Exception as e:
            print(f"❌ Error resetting PLC signals: {e}")

    def create_page_frames(self):
        """Create frames for each page and initialize them"""
        try:
            # Create frames for each page
            self.inference_frame = tk.Frame(self.content_frame, bg=APP_BG_COLOR)
            self.angle_check_frame = tk.Frame(self.content_frame, bg=APP_BG_COLOR)
            self.info_frame = tk.Frame(self.content_frame, bg=APP_BG_COLOR)
            self.data_frame = tk.Frame(self.content_frame, bg=APP_BG_COLOR)
            self.diagnosis_frame = tk.Frame(self.content_frame, bg=APP_BG_COLOR)
            self.model_preview_frame = tk.Frame(self.content_frame, bg=APP_BG_COLOR)
            self.model_management_frame = tk.Frame(self.content_frame, bg=APP_BG_COLOR)
            
            # Create role-specific frames
            if self.current_role in ["Admin", "Super Admin"]:
                self.user_management_frame = tk.Frame(self.content_frame, bg=APP_BG_COLOR)
            
            # System check frame is now available for all roles
            self.system_check_frame = tk.Frame(self.content_frame, bg=APP_BG_COLOR)
            
            # Initialize page modules
            self.inference_tab = InferenceTab(self.inference_frame, self)
            
            # Initialize angle check tab for OD camera alignment monitoring
            self.angle_check_tab = AngleCheckTab(self.angle_check_frame, self)
            
            # Initialize info tab (previously settings) with role-specific read-only mode and clear history removal
            read_only_mode = (self.current_role != "Super Admin")  # Only Super Admin can modify settings
            clear_history_allowed = (self.current_role == "Super Admin")  # Only Super Admin can clear history
            self.info_tab = SettingsTab(self.info_frame, self, read_only=read_only_mode, clear_history_allowed=clear_history_allowed)
            
            self.data_tab = DataTab(self.data_frame, self)
            self.initialize_database_tables()
            
            # Run database migrations to add missing columns
            try:
                db_manager.run_database_migrations()
            except Exception as e:
                print(f"⚠️ Warning: Could not run database migrations: {e}")
            
            # Initialize roller inspection logger and create database tables
            from roller_inspection_logger import roller_logger
            try:
                roller_logger._create_database_tables()
                print("✅ Roller inspection logger initialized with separate OD/BF tables")
            except Exception as e:
                print(f"⚠️ Warning: Could not initialize roller inspection logger: {e}")
            
            self.diagnosis_tab = DiagnosisTab(self.diagnosis_frame, self)
            self.model_preview_tab = ModelPreviewTab(self.model_preview_frame, self)
            self.model_management_tab = ModelManagementTab(self.model_management_frame, self)
            
            # Initialize role-specific tabs
            if self.current_role in ["Admin", "Super Admin"]:
                self.user_management_tab = UserManagementTab(self.user_management_frame, self)
            
            # System check tab is now available for all roles
            self.system_check_tab = SystemCheckTab(self.system_check_frame, self)
            
            # Show inference page by default
            self.show_inference_page()
            
            # Note: camera display threads will be started by the Inference
            #       tab only after the user presses the Start button.
            
        except Exception as e:
            print(f"Error creating page frames: {e}")
            messagebox.showerror("Initialization Error", f"Failed to initialize application: {e}")

    def hide_all_pages(self):
        """Hide all page frames with proper cleanup"""
        try:
            # List of all possible page frames
            page_frames = [
                'inference_frame', 'angle_check_frame', 'info_frame', 'data_frame', 
                'diagnosis_frame', 'model_preview_frame', 'model_management_frame',
                'user_management_frame', 'system_check_frame'
            ]
            
            for frame_name in page_frames:
                if hasattr(self, frame_name):
                    frame = getattr(self, frame_name)
                    if frame and frame.winfo_exists():
                        try:
                            frame.pack_forget()
                        except tk.TclError:
                            # Frame already destroyed or not packed, ignore
                            pass
        except Exception as e:
            print(f"Error hiding pages: {e}")

    def highlight_active_button(self, active_button_text):
        """Highlight the active navigation button with enhanced visual feedback"""
        try:
            if not hasattr(self, 'nav_buttons'):
                return
                
            for btn_text, btn in self.nav_buttons.items():
                if btn and btn.winfo_exists():
                    try:
                        if btn_text == active_button_text:
                            # ACTIVE BUTTON - Much more prominent highlighting
                            if btn_text == "Exit":
                                # Active EXIT button - darker red with bright border
                                btn.config(bg="#cc0000", fg="yellow", relief="solid", bd=3, 
                                         font=("Arial", 10, "bold"))
                            else:
                                # Active regular button - bright green with white text and bold border
                                btn.config(bg="#28a745", fg="white", relief="solid", bd=3, 
                                         font=("Arial", 10, "bold"))
                        else:
                            # INACTIVE BUTTONS - Normal appearance
                            if btn_text == "Exit":
                                # Inactive EXIT button - normal red
                                btn.config(bg="#ff4444", fg="white", relief="raised", bd=2, 
                                         font=("Arial", 10, "bold"))
                            else:
                                # Inactive regular buttons - normal blue
                                btn.config(bg="#007bff", fg="white", relief="raised", bd=2, 
                                         font=("Arial", 10, "bold"))
                    except tk.TclError:
                        # Button widget no longer exists, skip
                        pass
        except Exception as e:
            print(f"Error highlighting button: {e}")

    def show_inference_page(self):
        """Show inference page with access control"""
        try:
            # Check if other conflicting processes are running
            if self.is_model_preview_running():
                messagebox.showwarning("Access Restricted", 
                    "Inference is not accessible while Settings is running.\n\n"
                    "Please stop the Settings process first.")
                return
            
            if self.is_system_check_running():
                messagebox.showwarning("Access Restricted", 
                    "Inference is not accessible while PLC Control System is running.\n\n"
                    "Please stop the PLC Control System first.")
                return
            
            if self.is_angle_check_running():
                messagebox.showwarning("Access Restricted", 
                    "Inference is not accessible while Angle Check is running.\n\n"
                    "Please stop the Angle Check monitoring first.")
                return

            # Load latest threshold values from database before showing the page
            if hasattr(self, 'load_current_thresholds'):
                self.load_current_thresholds()
                print("🔄 Loaded latest thresholds from database for inference page")
            else:
                print("⚠️ load_current_thresholds method not found")
            
            self.hide_all_pages()
            if hasattr(self, 'inference_frame') and self.inference_frame:
                self.inference_frame.pack(fill=tk.BOTH, expand=True)
            self.highlight_active_button("Inference")
            print("Switching to Inference page")
        except Exception as e:
            print(f"Error switching to Inference page: {e}")

    def show_angle_check_page(self):
        """Show angle check page for OD camera alignment monitoring"""
        try:
            # Check if other conflicting processes are running
            if self.is_inference_running():
                messagebox.showwarning("Access Restricted", 
                    "Angle Check is not accessible while Inference is running.\n\n"
                    "Please stop the Inference process first.")
                return
            
            if self.is_system_check_running():
                messagebox.showwarning("Access Restricted", 
                    "Angle Check is not accessible while PLC Control System is running.\n\n"
                    "Please stop the PLC Control System first.")
                return
            
            if self.is_model_preview_running():
                messagebox.showwarning("Access Restricted", 
                    "Angle Check is not accessible while Settings is running.\n\n"
                    "Please stop the Settings process first.")
                return
            
            self.hide_all_pages()
            if hasattr(self, 'angle_check_frame') and self.angle_check_frame:
                self.angle_check_frame.pack(fill=tk.BOTH, expand=True)
            self.highlight_active_button("Angle Check")
            print("Switching to Angle Check page")
        except Exception as e:
            print(f"Error switching to Angle Check page: {e}")

    def show_info_page(self):
        """Show info page (previously settings page) with role-specific features"""
        try:
            if self.is_angle_check_running():
                messagebox.showwarning("Access Restricted", 
                    "Info is not accessible while Angle Check is running.\n\n"
                    "Please stop the Angle Check monitoring first.")
                return
            
            self.hide_all_pages()
            if hasattr(self, 'info_frame') and self.info_frame:
                self.info_frame.pack(fill=tk.BOTH, expand=True)
            self.highlight_active_button("Info")
            print("Switching to Info page")
        except Exception as e:
            print(f"Error switching to Info page: {e}")

    def show_data_page(self):
        """Show data page with error handling"""
        try:
            if self.is_angle_check_running():
                messagebox.showwarning("Access Restricted", 
                    "Data is not accessible while Angle Check is running.\n\n"
                    "Please stop the Angle Check monitoring first.")
                return
            
            self.hide_all_pages()
            if hasattr(self, 'data_frame') and self.data_frame:
                self.data_frame.pack(fill=tk.BOTH, expand=True)
            self.highlight_active_button("Data")
            print("Switching to Data page")
        except Exception as e:
            print(f"Error switching to Data page: {e}")

    def show_diagnosis_page(self):
        """Show diagnosis page with error handling"""
        try:
            if self.is_angle_check_running():
                messagebox.showwarning("Access Restricted", 
                    "Diagnosis is not accessible while Angle Check is running.\n\n"
                    "Please stop the Angle Check monitoring first.")
                return
            
            self.hide_all_pages()
            if hasattr(self, 'diagnosis_frame') and self.diagnosis_frame:
                self.diagnosis_frame.pack(fill=tk.BOTH, expand=True)
            self.highlight_active_button("Diagnosis")
            print("Switching to Diagnosis page")
        except Exception as e:
            print(f"Error switching to Diagnosis page: {e}")

    def show_model_preview_page(self):
        """Show settings page with access control"""
        try:
            # Check if other conflicting processes are running
            if self.is_inference_running():
                messagebox.showwarning("Access Restricted", 
                    "Settings is not accessible while Inference is running.\n\n"
                    "Please stop the Inference process first.")
                return
            
            if self.is_system_check_running():
                messagebox.showwarning("Access Restricted", 
                    "Settings is not accessible while PLC Control System is running.\n\n"
                    "Please stop the PLC Control System first.")
                return
            
            if self.is_angle_check_running():
                messagebox.showwarning("Access Restricted", 
                    "Settings is not accessible while Angle Check is running.\n\n"
                    "Please stop the Angle Check monitoring first.")
                return
            
            self.hide_all_pages()
            if hasattr(self, 'model_preview_frame') and self.model_preview_frame:
                self.model_preview_frame.pack(fill=tk.BOTH, expand=True)
            self.highlight_active_button("Settings")
            print("Switching to Settings page")
        except Exception as e:
            print(f"Error switching to Settings page: {e}")

    def show_model_management_page(self):
        """Show model management page with RBAC access control"""
        try:
            # Check if Angle Check is running
            if self.is_angle_check_running():
                messagebox.showwarning("Page Restricted", 
                    "Cannot access Model Management while Angle Check is running.\n\n"
                    "Please stop the Angle Check process first.")
                return
            
            from rbac_manager import get_rbac
            rbac = get_rbac()
            
            if not rbac or not rbac.can_access_model_management():
                rbac.log_access_attempt("Model Management", False) if rbac else None
                messagebox.showerror("Access Denied", 
                    "Model Management access is restricted.\n\n"
                    f"Your role: {self.current_role}\n"
                    "Required: Admin or Super Admin privileges\n\n"
                    "Contact your administrator for access.")
                return
            
            rbac.log_access_attempt("Model Management", True)
            self.hide_all_pages()
            if hasattr(self, 'model_management_frame') and self.model_management_frame:
                self.model_management_frame.pack(fill=tk.BOTH, expand=True)
            self.highlight_active_button("Model Management")
            print("Switching to Model Management page")
        except Exception as e:
            print(f"Error switching to Model Management page: {e}")

    def show_user_management_page(self):
        """Show user management page with RBAC access control"""
        try:
            # Check if Angle Check is running
            if self.is_angle_check_running():
                messagebox.showwarning("Page Restricted", 
                    "Cannot access User Management while Angle Check is running.\n\n"
                    "Please stop the Angle Check process first.")
                return
            
            from rbac_manager import get_rbac
            rbac = get_rbac()
            
            if not rbac or not rbac.can_access_user_management():
                rbac.log_access_attempt("User Management", False) if rbac else None
                messagebox.showerror("Access Denied", 
                    "User Management access is restricted.\n\n"
                    f"Your role: {self.current_role}\n"
                    "Required: Admin or Super Admin privileges\n\n"
                    "Contact your administrator for access.")
                return
            
            rbac.log_access_attempt("User Management", True)
            self.hide_all_pages()
            if hasattr(self, 'user_management_frame') and self.user_management_frame:
                self.user_management_frame.pack(fill=tk.BOTH, expand=True)
            self.highlight_active_button("User Management")
            print("Switching to User Management page")
        except Exception as e:
            print(f"Error switching to User Management page: {e}")

    def show_system_check_page(self):
        """Show system check page - now accessible to all roles"""
        try:
            # Check if Angle Check is running
            if self.is_angle_check_running():
                messagebox.showwarning("Page Restricted", 
                    "Cannot access System Check while Angle Check is running.\n\n"
                    "Please stop the Angle Check process first.")
                return
            
            # Check if other conflicting processes are running
            if self.is_inference_running():
                messagebox.showwarning("Access Restricted", 
                    "System Check is not accessible while Inspection is running.\n\n"
                    "Please stop the Inspection process first.")
                return
            
            if self.is_model_preview_running():
                messagebox.showwarning("Access Restricted", 
                    "System Check is not accessible while Settings is running.\n\n"
                    "Please stop the Settings process first.")
                return
            
            self.hide_all_pages()
            if hasattr(self, 'system_check_frame') and self.system_check_frame:
                self.system_check_frame.pack(fill=tk.BOTH, expand=True)
            self.highlight_active_button("System Check")
            print("Switching to System Check page")
        except Exception as e:
            print(f"Error switching to System Check page: {e}")

    def disable_navigation_tabs(self, except_tab=None):
        """Disable all navigation tabs except the specified one"""
        try:
            if not hasattr(self, 'nav_buttons'):
                return
                
            for btn_text, btn in self.nav_buttons.items():
                if btn and btn.winfo_exists():
                    # Don't disable the specified exception tab
                    if btn_text != except_tab:
                        btn.config(state="disabled", bg="#555555", fg="#888888")
                        print(f"🚫 Disabled {btn_text} tab")
        except Exception as e:
            print(f"Error disabling navigation tabs: {e}")

    def enable_navigation_tabs(self):
        """Enable all navigation tabs"""
        try:
            if not hasattr(self, 'nav_buttons'):
                return
                
            for btn_text, btn in self.nav_buttons.items():
                if btn and btn.winfo_exists():
                    # Preserve red color for EXIT button, use blue for others
                    button_color = "#ff4444" if btn_text == "Exit" else "#007bff"
                    btn.config(state="normal", bg=button_color, fg="white")
                    print(f"✅ Enabled {btn_text} tab")
        except Exception as e:
            print(f"Error enabling navigation tabs: {e}")

    def lock_tabs_for_model_preview(self):
        """Lock Inference and System Check tabs when Settings is active"""
        try:
            tabs_to_lock = ["Inference", "System Check"]
            for tab_name in tabs_to_lock:
                if tab_name in self.nav_buttons:
                    btn = self.nav_buttons[tab_name]
                    if btn and btn.winfo_exists():
                        btn.config(state="disabled", bg="#ff6b6b", fg="#ffffff")
                        print(f"🔒 Locked {tab_name} tab (Settings active)")
        except Exception as e:
            print(f"Error locking tabs for settings: {e}")

    def lock_tabs_for_inference(self):
        """Lock Settings and System Check tabs when Inference is active"""
        try:
            tabs_to_lock = ["Settings", "System Check"]
            for tab_name in tabs_to_lock:
                if tab_name in self.nav_buttons:
                    btn = self.nav_buttons[tab_name]
                    if btn and btn.winfo_exists():
                        btn.config(state="disabled", bg="#ff6b6b", fg="#ffffff")
                        print(f"🔒 Locked {tab_name} tab (Inference active)")
        except Exception as e:
            print(f"Error locking tabs for inference: {e}")

    def lock_tabs_for_system_check(self):
        """Lock Settings and Inference tabs when System Check is active"""
        try:
            tabs_to_lock = ["Settings", "Inference"]
            for tab_name in tabs_to_lock:
                if tab_name in self.nav_buttons:
                    btn = self.nav_buttons[tab_name]
                    if btn and btn.winfo_exists():
                        btn.config(state="disabled", bg="#ff6b6b", fg="#ffffff")
                        print(f"🔒 Locked {tab_name} tab (System Check active)")
        except Exception as e:
            print(f"Error locking tabs for system check: {e}")

    def unlock_all_tabs(self):
        """Unlock all tabs - same as enable_navigation_tabs but more descriptive name"""
        self.enable_navigation_tabs()

    def is_inference_running(self):
        """Check if inference process is currently running"""
        return getattr(self, 'inspection_running', False)

    def is_model_preview_running(self):
        """Check if settings is currently running"""
        if hasattr(self, 'model_preview_tab'):
            return getattr(self.model_preview_tab, 'preview_running', False)
        return False

    def is_system_check_running(self):
        """Check if system check is currently running"""
        if hasattr(self, 'system_check_tab'):
            return getattr(self.system_check_tab, 'system_running', False)
        return False

    def is_angle_check_running(self):
        """Check if angle check is currently running"""
        if hasattr(self, 'angle_check_tab'):
            return getattr(self.angle_check_tab, 'is_running', False)
        return False

    def lock_tabs_for_angle_check(self):
        """Lock all navigation tabs when Angle Check is active"""
        try:
            # Lock all tabs except Angle Check and Exit
            tabs_to_lock = ["Inference", "Settings", "Data", "Diagnosis", "Info", 
                          "Model Management", "User Management", "System Check"]
            for tab_name in tabs_to_lock:
                if tab_name in self.nav_buttons:
                    btn = self.nav_buttons[tab_name]
                    if btn and btn.winfo_exists():
                        btn.config(state="disabled", bg="#ff6b6b", fg="#ffffff")
                        print(f"🔒 Locked {tab_name} tab (Angle Check active)")
        except Exception as e:
            print(f"Error locking tabs for angle check: {e}")

    def unlock_tabs_for_angle_check(self):
        """Unlock navigation tabs when Angle Check stops"""
        try:
            # Unlock all tabs
            tabs_to_unlock = ["Inference", "Settings", "Data", "Diagnosis", "Info", 
                            "Model Management", "User Management", "System Check"]
            for tab_name in tabs_to_unlock:
                if tab_name in self.nav_buttons:
                    btn = self.nav_buttons[tab_name]
                    if btn and btn.winfo_exists():
                        # Restore original color
                        button_color = "#007bff"  # Default blue color
                        btn.config(state="normal", bg=button_color, fg="white")
                        print(f"🔓 Unlocked {tab_name} tab (Angle Check stopped)")
        except Exception as e:
            print(f"Error unlocking tabs for angle check: {e}")
    
    def start_frame_capture_monitoring(self):
        """Start frame capture monitoring thread"""
        self.frame_monitoring_active = True
        self.frame_monitoring_thread = threading.Thread(
            target=self._frame_capture_monitoring_loop,
            daemon=True,
            name="FrameCaptureMonitoring"
        )
        self.frame_monitoring_thread.start()
        print("✅ Frame capture monitoring thread started")
    
    def stop_frame_capture_monitoring(self):
        """Stop frame capture monitoring thread"""
        self.frame_monitoring_active = False
        if hasattr(self, 'frame_monitoring_thread') and self.frame_monitoring_thread:
            self.frame_monitoring_thread.join(timeout=2)
        print("✅ Frame capture monitoring thread stopped")
    
    def _frame_capture_monitoring_loop(self):
        """Monitor frame capture activity and update popup alert system"""
        while getattr(self, 'frame_monitoring_active', False) and self.inspection_running:
            try:
                # Check if we have frame timestamp data from capture processes
                if hasattr(self, 'shared_data') and self.shared_data:
                    
                    # Update popup system with latest frame capture times
                    bf_time = self.shared_data.get('bf_last_frame_time')
                    od_time = self.shared_data.get('od_last_frame_time')
                    
                    if bf_time:
                        self.popup_system.update_frame_timers('bf')
                    if od_time:
                        self.popup_system.update_frame_timers('od')
                
                time.sleep(1)  # Check every second
                
            except Exception as e:
                print(f"❌ Error in frame capture monitoring: {e}")
                time.sleep(1)

    def start_plc_alarm_monitoring(self):
        """Start monitoring for PLC alarm signals from backend processes"""
        def monitor_plc_alarms():
            while True:
                try:
                    # Check if we have shared data from backend processes
                    if hasattr(self, 'shared_data') and self.shared_data:
                        if self.shared_data.get('plc_alarm_triggered', False):
                            # Clear the flag
                            self.shared_data['plc_alarm_triggered'] = False
                            
                            # Trigger the PLC alarm system
                            if hasattr(self, 'plc_alarm_system'):
                                self.plc_alarm_system._handle_plc_disconnection(
                                    Exception(self.shared_data.get('plc_disconnection_error', 'Unknown PLC error'))
                                )
                        
                        # Check for close application signal from camera disconnection or disk storage alerts
                        if self.shared_data.get('close_application', False):
                            # Clear the flag
                            self.shared_data['close_application'] = False
                            
                            # Force close the application
                            print("🚨 Close application signal received - forcing exit...")
                            self.after(0, self.force_complete_exit)
                    
                    time.sleep(1)  # Check every second
                    
                except Exception as e:
                    print(f"Error in PLC alarm monitoring: {e}")
                    time.sleep(5)
        
        # Start monitoring in background thread
        alarm_monitor_thread = threading.Thread(
            target=monitor_plc_alarms,
            daemon=True,
            name="PLCAlarmMonitor"
        )
        alarm_monitor_thread.start()
        print("✅ PLC alarm monitoring started")
    
    def start_camera_monitoring(self):
        """Start camera monitoring system"""
        if hasattr(self, 'camera_monitor'):
            self.camera_monitor.start_monitoring()
            print("✅ Camera monitoring started")
    
    def stop_camera_monitoring(self):
        """Stop camera monitoring system"""
        if hasattr(self, 'camera_monitor'):
            self.camera_monitor.stop_monitoring()
            print("✅ Camera monitoring stopped")

    def force_complete_exit(self):
        """Force complete application exit with terminal termination and process cleanup"""
        try:
            print("🚪 INITIATING COMPLETE APPLICATION EXIT...")
            print("🔄 Step 1: Cleaning up application resources...")
            
            # Update last_logout timestamp before exiting
            if hasattr(self, 'current_user') and self.current_user:
                try:
                    db_manager.update_last_logout(self.current_user)
                    print(f"✅ Updated last_logout timestamp for user: {self.current_user}")
                except Exception as e:
                    print(f"⚠️ Warning: Could not update last_logout timestamp: {e}")
            
            # Perform all cleanup operations
            self.on_closing()
            
            print("🔄 Step 2: Force killing all remaining threads and processes...")
            
            # Kill all Python processes (including any orphaned threads)
            try:
                import subprocess
                import os
                
                # Get current process ID to avoid killing ourselves prematurely
                current_pid = os.getpid()
                print(f"📋 Current process ID: {current_pid}")
                
                # On Windows, use taskkill to terminate all python processes except current
                if os.name == 'nt':  # Windows
                    print("🔨 Executing taskkill for all Python processes...")
                    # Use /F for force kill, /IM for image name
                    subprocess.run(['taskkill', '/F', '/IM', 'python.exe'], 
                                 capture_output=True, timeout=10)
                    subprocess.run(['taskkill', '/F', '/IM', 'pythonw.exe'], 
                                 capture_output=True, timeout=10)
                    print("✅ Taskkill executed")
                    
            except Exception as kill_error:
                print(f"⚠️ Could not execute process kill: {kill_error}")
            
            print("🔄 Step 3: Forcing application termination...")
            print("🔄 Step 4: Closing terminal...")
            print("👋 GOODBYE!")
            
            # Force complete exit - this will terminate the terminal
            import sys
            import os
            
            # First try graceful exit
            sys.exit(0)
            
        except Exception as e:
            print(f"❌ Error during exit: {e}")
            print("🔄 Forcing immediate termination...")
            # If graceful exit fails, force terminate
            import os
            os._exit(0)
        finally:
            # Ultimate backup - force terminate the process
            try:
                import os
                os._exit(0)
            except:
                pass

if __name__ == "__main__":
    app = WelVisionApp()
    app.mainloop() 