"""
Angle Check Tab - Manual Camera Alignment Tool
Redesigned for visual comparison between reference and live feeds
"""

import tkinter as tk
from tkinter import ttk, messagebox, filedialog
import cv2
import numpy as np
import threading
import time
import signal
from datetime import datetime
import os
from PIL import Image, ImageTk
from config import FRAME_SHAPE, UI_COLORS

# UI Color scheme matching main app
UI_COLORS_LOCAL = {
    "PRIMARY": "#2c3e50",
    "SUCCESS": "#27ae60", 
    "DANGER": "#e74c3c",
    "WARNING": "#f39c12",
    "INFO": "#3498db",
    "BACKGROUND": "#0a2158"  # Match main app background color
}

class AngleCheckTab:
    def __init__(self, parent, app):
        self.parent = parent
        self.app = app
        # Initialize camera states
        self.od_monitoring = False
        print(f"🔍 DEBUG: AngleCheckTab initialized - od_monitoring={self.od_monitoring}")
        
        # Force reset monitoring states to ensure clean start
        self.od_monitoring = False
        print(f"🔍 DEBUG: After force reset - od_monitoring={self.od_monitoring}")
        
        # Camera feed threads
        self.od_camera_thread = None
        # Process tracking
        self.od_capture_process = None
        self._od_process_started_by_tab = False
        # Frame counter for filename generation
        self.frame_counter = 0
        # Create output directories
        self.create_output_directories()
        # Reference frames storage
        self.od_reference_frame = None
        self.od_reference_path = os.path.join(self.od_dir, "last_reference.jpg")
        # Create the UI
        self.create_widgets()
        # Load persistent reference frames
        self.load_reference_frames()
        
        # Initialize camera status display
        self.update_camera_status("Not Connected")
        
        # Add stability tracking for match operations
        self.od_last_match_time = 0
        self.od_last_angle = 0.0
        self.od_angle_history = []
        self.match_cooldown = 1.5  # Minimum seconds between matches
        
        # Enhanced stability tracking
        self.od_stable_angle = None  # The last confirmed stable angle
        self.od_angle_variance_history = []  # Track angle variance over time
        self.od_last_frame_hash = None  # Hash of last processed frame to detect identical frames
        self.od_consecutive_stable_matches = 0  # Count of consecutive stable angle measurements
        self.stability_threshold = 1.5  # Maximum allowed angle change for "stable" reading
        self.min_stable_matches = 3  # Minimum consecutive stable matches required
        
        # Dynamic camera index tracking
        self.od_camera_index = 1  # Default to index 1, but will adapt
        self.available_cameras = []  # Store available camera indices
    def load_reference_frames(self):
        """Load last reference frames for OD camera if available and display them"""
        cam, path, canvas, attr = ("od", self.od_reference_path, "od_ref_canvas", "od_reference_frame")
        if os.path.exists(path):
            try:
                img = cv2.imread(path)
                if img is not None:
                    setattr(self, attr, img)
                    # Display on canvas with dynamic sizing
                    canvas_obj = getattr(self, canvas, None)
                    if canvas_obj:
                        # Wait for canvas to be fully initialized
                        canvas_obj.update_idletasks()
                        canvas_width = max(canvas_obj.winfo_width(), 400)
                        canvas_height = max(canvas_obj.winfo_height(), 300)
                        display_img = cv2.resize(img, (canvas_width-40, canvas_height-40))
                        rgb_img = cv2.cvtColor(display_img, cv2.COLOR_BGR2RGB)
                        pil_img = Image.fromarray(rgb_img)
                        photo = ImageTk.PhotoImage(pil_img)
                        center_x, center_y = self.get_canvas_center(canvas_obj)
                        canvas_obj.delete("all")
                        canvas_obj.create_image(center_x, center_y, image=photo)
                        canvas_obj.image = photo
            except Exception as e:
                print(f"Error loading {cam} reference frame: {e}")
        
    def create_output_directories(self):
        """Create directories for saving captured frames"""
        try:
            self.base_dir = "Camera Angle Position"
            self.od_dir = os.path.join(self.base_dir, "od")
            
            os.makedirs(self.od_dir, exist_ok=True)
            print(f"✅ Created directories: {self.od_dir}")
        except Exception as e:
            print(f"❌ Error creating directories: {e}")
    
    def create_widgets(self):
        """Create the main UI layout"""
        # Main container with blue background
        main_frame = tk.Frame(self.parent, bg=UI_COLORS_LOCAL["BACKGROUND"])
        main_frame.pack(fill=tk.BOTH, expand=True, padx=10, pady=10)
        
        # Title
        title_label = tk.Label(main_frame, text="OD CAMERA ANGLE CHECK", 
                              font=("Arial", 16, "bold"), bg=UI_COLORS_LOCAL["BACKGROUND"], fg="white")
        title_label.pack(pady=(0, 20))
        
        # Create OD section  
        self.create_camera_section(main_frame, "OD", "od")
        
    def create_camera_section(self, parent, camera_name, camera_type):
        """Create a camera section with reference frame, live feed, and controls"""
        # Section frame with blue background - full width
        section_frame = tk.LabelFrame(parent, text=f"{camera_name} Camera", 
                                     font=("Arial", 12, "bold"), bg=UI_COLORS_LOCAL["BACKGROUND"], fg="white")
        section_frame.pack(fill=tk.BOTH, expand=True, pady=10, padx=20)

        # Camera displays frame - full width
        displays_frame = tk.Frame(section_frame, bg=UI_COLORS_LOCAL["BACKGROUND"])
        displays_frame.pack(fill=tk.BOTH, expand=True, padx=20, pady=15)

        # Left side - Reference Frame - takes half the width
        ref_frame = tk.LabelFrame(displays_frame, text="Reference Frame", 
                                 font=("Arial", 12, "bold"), bg=UI_COLORS_LOCAL["BACKGROUND"], fg="white")
        ref_frame.pack(side=tk.LEFT, fill=tk.BOTH, expand=True, padx=(0, 10))

        # Make canvas responsive to frame size with minimum height
        ref_canvas = tk.Canvas(ref_frame, bg="black", highlightthickness=0, height=300)
        ref_canvas.pack(fill=tk.BOTH, expand=True, padx=10, pady=10)
        ref_canvas.create_text(200, 150, text="No Reference Set", fill="white", font=("Arial", 14))

        # Right side - Live Feed - takes half the width
        live_frame = tk.LabelFrame(displays_frame, text="Live Feed", 
                                  font=("Arial", 12, "bold"), bg=UI_COLORS_LOCAL["BACKGROUND"], fg="white")
        live_frame.pack(side=tk.RIGHT, fill=tk.BOTH, expand=True, padx=(10, 0))

        # Make canvas responsive to frame size with minimum height
        live_canvas = tk.Canvas(live_frame, bg="black", highlightthickness=0, height=300)
        live_canvas.pack(fill=tk.BOTH, expand=True, padx=10, pady=10)
        
        # Add initial stopped message (will be properly centered later)
        live_canvas.create_text(200, 150, text="Camera Feed Stopped", fill="white", font=("Arial", 14))

        # Controls frame - full width with better spacing
        controls_frame = tk.Frame(section_frame, bg=UI_COLORS_LOCAL["BACKGROUND"])
        controls_frame.pack(fill=tk.X, padx=20, pady=(0, 15))

        # Button styling - Increased width to show full text properly
        btn_style = {"font": ("Arial", 10, "bold"), "width": 18, "height": 2, "relief": "raised", "bd": 2}

        # Create button container for better distribution
        button_container = tk.Frame(controls_frame, bg=UI_COLORS_LOCAL["BACKGROUND"])
        button_container.pack(fill=tk.X, expand=True)

        # Button order: Start Monitoring, Refresh, Capture Reference, Set Reference, Load Reference, Match
        
        # Start/Stop Monitoring button
        monitor_btn = tk.Button(button_container, text="START MONITORING", 
                               bg=UI_COLORS_LOCAL["SUCCESS"], fg="white", **btn_style)
        monitor_btn.pack(side=tk.LEFT, padx=(0, 10), expand=True)

        # Refresh button
        refresh_btn = tk.Button(button_container, text="REFRESH", 
                               bg=UI_COLORS_LOCAL["INFO"], fg="white", **btn_style)
        refresh_btn.pack(side=tk.LEFT, padx=10, expand=True)

        # Capture Reference Frame button
        capture_btn = tk.Button(button_container, text="CAPTURE REFERENCE", 
                               bg=UI_COLORS_LOCAL["WARNING"], fg="white", **btn_style)
        capture_btn.pack(side=tk.LEFT, padx=10, expand=True)

        # Set Reference Frame button
        set_ref_btn = tk.Button(button_container, text="SET REFERENCE", 
                               bg=UI_COLORS_LOCAL["PRIMARY"], fg="white", **btn_style)
        set_ref_btn.pack(side=tk.LEFT, padx=10, expand=True)

        # Load Reference Frame button
        load_ref_btn = tk.Button(button_container, text="LOAD REFERENCE", 
                                bg="#9b59b6", fg="white", **btn_style)
        load_ref_btn.pack(side=tk.LEFT, padx=10, expand=True)

        # Match button
        match_btn = tk.Button(button_container, text="MATCH", bg="#00b894", fg="white", **btn_style)
        match_btn.pack(side=tk.LEFT, padx=(10, 0), expand=True)

        # Camera status display
        status_frame = tk.Frame(controls_frame, bg=UI_COLORS_LOCAL["BACKGROUND"])
        status_frame.pack(fill=tk.X, pady=(10, 0))
        
        self.od_camera_status_label = tk.Label(status_frame, text="Camera: Not Selected", 
                                             font=("Arial", 9), bg=UI_COLORS_LOCAL["BACKGROUND"], 
                                             fg="#7f8c8d")
        self.od_camera_status_label.pack(side=tk.LEFT)
        
        # Refresh cameras button (smaller, on the right)
        refresh_cameras_btn = tk.Button(status_frame, text="🔄 Refresh Cameras", 
                                      font=("Arial", 8), bg="#95a5a6", fg="white",
                                      width=15, height=1, relief="raised", bd=1,
                                      command=self.refresh_camera_list)
        refresh_cameras_btn.pack(side=tk.RIGHT)

        # Store references to widgets for OD camera
        self.od_ref_canvas = ref_canvas
        self.od_live_canvas = live_canvas
        self.od_monitor_btn = monitor_btn
        self.od_refresh_btn = refresh_btn
        self.od_capture_btn = capture_btn
        self.od_set_ref_btn = set_ref_btn
        self.od_load_ref_btn = load_ref_btn
        self.od_match_btn = match_btn
        self.od_refresh_cameras_btn = refresh_cameras_btn
        # Set command handlers
        monitor_btn.config(command=self.toggle_od_monitoring)
        refresh_btn.config(command=self.refresh_od_feed)
        capture_btn.config(command=self.capture_od_reference)
        set_ref_btn.config(command=self.set_od_reference)
        load_ref_btn.config(command=self.load_od_reference)
        match_btn.config(command=self.match_od_to_reference)
        
        # Ensure button state matches monitoring state
        print(f"🔍 DEBUG: Setting OD button state - od_monitoring={self.od_monitoring}")
        if self.od_monitoring:
            monitor_btn.config(text="STOP MONITORING", bg=UI_COLORS_LOCAL["DANGER"])
        else:
            monitor_btn.config(text="START MONITORING", bg=UI_COLORS_LOCAL["SUCCESS"])
            # Also ensure the canvas shows the initial stopped state with dynamic positioning
            live_canvas.delete("all")
            # Wait for canvas to initialize then set proper center position
            live_canvas.after(100, lambda: self._initialize_stopped_canvas(live_canvas))

    # ===== BIGFACE CAMERA METHODS =====
    
    def update_tab_lock_state(self):
        """Update tab lock state based on monitoring status"""
        # Lock tabs if OD camera is monitoring
        # Unlock tabs if OD camera is NOT monitoring
        if self.od_monitoring:
            # OD camera is monitoring - lock other tabs
            if hasattr(self.app, 'lock_tabs_for_angle_check'):
                self.app.lock_tabs_for_angle_check()
                print("🔒 Tabs locked - camera monitoring active")
        else:
            # OD camera is stopped - unlock other tabs
            if hasattr(self.app, 'unlock_tabs_for_angle_check'):
                self.app.unlock_tabs_for_angle_check()
                print("🔓 Tabs unlocked - camera stopped")

    # ===== OD CAMERA METHODS =====
    
    def _initialize_stopped_canvas(self, canvas):
        """Initialize canvas with properly centered stopped message"""
        try:
            canvas.delete("all")
            center_x, center_y = self.get_canvas_center(canvas)
            canvas.create_text(center_x, center_y, text="Camera Feed Stopped", 
                             fill="white", font=("Arial", 14))
            canvas.config(highlightthickness=0, highlightbackground="")
        except Exception as e:
            print(f"❌ Error initializing stopped canvas: {e}")
    
    def get_canvas_center(self, canvas):
        """Get the center coordinates of a canvas dynamically"""
        try:
            canvas.update_idletasks()  # Ensure geometry is updated
            width = canvas.winfo_width()
            height = canvas.winfo_height()
            # Use minimum dimensions if canvas is too small
            center_x = max(width // 2, 200)
            center_y = max(height // 2, 150)
            return center_x, center_y
        except:
            # Fallback to reasonable defaults
            return 300, 200
    
    def toggle_od_monitoring(self):
        """Toggle OD camera monitoring"""
        if self.od_monitoring:
            self.stop_od_monitoring()
        else:
            self.start_od_monitoring()
    
    def test_available_cameras(self):
        """Test which camera indices are available with enhanced detection"""
        available_cameras = []
        print("🔍 Testing camera availability...")
        
        # Test a wider range of camera indices (some systems use higher indices)
        for i in range(6):  # Test indices 0-5
            try:
                cap = cv2.VideoCapture(i)
                if cap.isOpened():
                    # Try to set reasonable resolution to test if camera actually works
                    cap.set(cv2.CAP_PROP_FRAME_WIDTH, 640)
                    cap.set(cv2.CAP_PROP_FRAME_HEIGHT, 480)
                    
                    # Try multiple frame reads to ensure camera is stable
                    success_count = 0
                    for attempt in range(3):
                        ret, frame = cap.read()
                        if ret and frame is not None and frame.size > 0:
                            success_count += 1
                        time.sleep(0.1)  # Small delay between attempts
                    
                    if success_count >= 2:  # At least 2 out of 3 successful reads
                        available_cameras.append(i)
                        width = int(cap.get(cv2.CAP_PROP_FRAME_WIDTH))
                        height = int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT))
                        print(f"✅ Camera {i}: Available ({width}x{height}) - {success_count}/3 reads successful")
                    else:
                        print(f"❌ Camera {i}: Can open but unstable ({success_count}/3 reads successful)")
                else:
                    print(f"❌ Camera {i}: Cannot open")
                cap.release()
            except Exception as e:
                print(f"❌ Camera {i}: Exception during test - {e}")
        
        self.available_cameras = available_cameras
        print(f"📋 Available cameras: {available_cameras}")
        return available_cameras

    def refresh_camera_list(self):
        """Refresh the list of available cameras and update status"""
        try:
            print("🔄 Refreshing camera list...")
            available_cameras = self.test_available_cameras()
            
            if len(available_cameras) == 0:
                self.update_camera_status("No cameras detected")
                messagebox.showwarning("No Cameras", "No cameras detected.\n\nPlease check camera connections.")
            else:
                camera_list = ", ".join(map(str, available_cameras))
                self.update_camera_status(f"Available: [{camera_list}]")
                
                # If currently selected camera is no longer available, warn user
                if hasattr(self, 'od_camera_index') and self.od_camera_index not in available_cameras:
                    messagebox.showwarning("Camera Changed", 
                                         f"Currently selected camera {self.od_camera_index} is no longer available.\n\n"
                                         f"Available cameras: {available_cameras}\n\n"
                                         "Please restart monitoring to select a new camera.")
                else:
                    messagebox.showinfo("Cameras Refreshed", f"Available cameras: {available_cameras}")
        except Exception as e:
            print(f"❌ Error refreshing cameras: {e}")
            messagebox.showerror("Error", f"Failed to refresh cameras: {e}")

    def update_camera_status(self, status_text):
        """Update the camera status display"""
        if hasattr(self, 'od_camera_status_label'):
            self.od_camera_status_label.config(text=f"Camera: {status_text}")
            print(f"📊 Camera status updated: {status_text}")
    
    def start_od_monitoring(self):
        """Start OD camera monitoring with intelligent camera selection"""
        try:
            from multiprocessing import Process
            
            # Test available cameras first
            available_cameras = self.test_available_cameras()
            
            # Intelligent camera selection logic
            selected_camera_index = None
            
            if len(available_cameras) == 0:
                messagebox.showerror("No Cameras", 
                                   "No cameras detected.\n\n"
                                   "Please check camera connections and try again.")
                return
            
            # Check if preferred OD camera (index 1) is available
            if 1 in available_cameras:
                selected_camera_index = 1
                print("✅ Using preferred OD camera (index 1)")
            else:
                # If index 1 not available, provide intelligent fallback
                if len(available_cameras) == 1:
                    # Only one camera available - use it automatically
                    selected_camera_index = available_cameras[0]
                    result = messagebox.askyesno("Camera Selection", 
                                               f"OD camera (index 1) not found.\n\n"
                                               f"Available camera: {available_cameras[0]}\n\n"
                                               f"Use camera {available_cameras[0]} as OD camera?")
                    if not result:
                        return
                    print(f"✅ Using camera {selected_camera_index} as OD camera (user confirmed)")
                else:
                    # Multiple cameras available - let user choose
                    from tkinter import simpledialog
                    
                    camera_options = "\n".join([f"Camera {i}" for i in available_cameras])
                    choice = messagebox.askyesnocancel("Camera Selection", 
                                                     f"OD camera (index 1) not found.\n\n"
                                                     f"Available cameras:\n{camera_options}\n\n"
                                                     f"Use camera {available_cameras[0]} as OD camera?\n\n"
                                                     f"Yes = Use {available_cameras[0]}\n"
                                                     f"No = Choose different camera\n"
                                                     f"Cancel = Abort")
                    
                    if choice is True:
                        # Use first available camera
                        selected_camera_index = available_cameras[0]
                        print(f"✅ Using camera {selected_camera_index} as OD camera (first available)")
                    elif choice is False:
                        # Let user select from available cameras
                        try:
                            choice_str = f"Available cameras: {available_cameras}\nEnter camera index to use:"
                            user_choice = simpledialog.askinteger("Select Camera", choice_str, 
                                                                minvalue=min(available_cameras), 
                                                                maxvalue=max(available_cameras))
                            if user_choice in available_cameras:
                                selected_camera_index = user_choice
                                print(f"✅ Using camera {selected_camera_index} as OD camera (user selected)")
                            else:
                                messagebox.showerror("Invalid Choice", f"Camera {user_choice} not available.")
                                return
                        except:
                            return  # User cancelled
                    else:
                        return  # User cancelled
            
            # Update the camera index for backend process
            self.od_camera_index = selected_camera_index
            print(f"🎯 Selected OD camera index: {self.od_camera_index}")
            
            # Update camera status display
            self.update_camera_status(f"Selected: {self.od_camera_index}")
            
            # Initialize shared memory if not available
            if not hasattr(self.app, 'shared_frame_od') or not hasattr(self.app, 'frame_lock_od'):
                print("📸 Initializing OD camera shared memory...")
                from multiprocessing import Array, Lock
                self.app.shared_frame_od = Array('B', np.zeros(FRAME_SHAPE, dtype=np.uint8).flatten())
                self.app.frame_lock_od = Lock()
                
                # Initialize shared_data if not available
                if not hasattr(self.app, 'shared_data'):
                    from multiprocessing import Manager
                    self.app.shared_data = Manager().dict()
                
                # Set the camera index in shared data for the backend process
                self.app.shared_data['od_camera_index'] = self.od_camera_index
                print(f"📡 Set OD camera index in shared data: {self.od_camera_index}")
                
                # Start camera capture process
                from backend import capture_frames_od
                self.od_capture_process = Process(
                    target=capture_frames_od,
                    args=(self.app.shared_frame_od, self.app.frame_lock_od, FRAME_SHAPE, self.app.shared_data),
                    daemon=True,
                    name="AngleCheck_OD_Capture"
                )
                self.od_capture_process.start()
                print("✅ OD camera capture process started for angle check")
                
                # Longer delay to allow OD camera to initialize
                time.sleep(2)
            
            # Check if camera capture process is running
            camera_available = False
            max_retries = 5
            for attempt in range(max_retries):
                try:
                    with self.app.frame_lock_od:
                        np_frame = np.frombuffer(self.app.shared_frame_od.get_obj(), dtype=np.uint8).reshape(FRAME_SHAPE)
                        frame_sum = np.sum(np_frame)
                        if frame_sum > 0:
                            camera_available = True
                            print(f"🎥 OD camera feed detected (frame sum: {frame_sum})")
                            break
                except Exception as e:
                    print(f"❌ Error checking OD camera feed (attempt {attempt+1}): {e}")
                
                if attempt < max_retries - 1:
                    time.sleep(1)  # Wait before retry
            
            # If camera is still not available, try to start/restart the process
            if not camera_available:
                try:
                    from backend import capture_frames_od
                    print("🔄 Starting/restarting OD camera capture process...")
                    
                    # Ensure shared_data exists and has camera index
                    if not hasattr(self.app, 'shared_data'):
                        from multiprocessing import Manager
                        self.app.shared_data = Manager().dict()
                    
                    # Update camera index in shared data
                    self.app.shared_data['od_camera_index'] = self.od_camera_index
                    print(f"📡 Updated OD camera index in shared data: {self.od_camera_index}")
                    
                    # Terminate existing process if any
                    if hasattr(self, 'od_capture_process') and self.od_capture_process:
                        try:
                            self.od_capture_process.terminate()
                            self.od_capture_process.join(timeout=2)
                        except:
                            pass
                    
                    # Start new process
                    self.od_capture_process = Process(
                        target=capture_frames_od,
                        args=(self.app.shared_frame_od, self.app.frame_lock_od, FRAME_SHAPE, self.app.shared_data),
                        daemon=True,
                        name="OD_Capture_AngleCheck"
                    )
                    self.od_capture_process.start()
                    print("✅ OD camera capture process restarted by Angle Check tab.")
                    
                    # Wait a bit longer for process to initialize
                    time.sleep(3)
                except Exception as e:
                    try:
                        # Fallback: try one more time with explicit shared_data setup
                        if not hasattr(self.app, 'shared_data'):
                            from multiprocessing import Manager
                            self.app.shared_data = Manager().dict()
                        self.app.shared_data['od_camera_index'] = self.od_camera_index
                        
                        self.od_capture_process = Process(
                            target=capture_frames_od,
                            args=(self.app.shared_frame_od, self.app.frame_lock_od, FRAME_SHAPE, self.app.shared_data),
                            name="OD_Capture_AngleCheck"
                        )
                        self.od_capture_process.daemon = True
                        self.od_capture_process.start()
                        self._od_process_started_by_tab = True
                        print("✅ OD camera capture process started by Angle Check tab (fallback).")
                    except Exception as e2:
                        print(f"❌ Failed to start OD camera process: {e2}")
                        messagebox.showerror("Camera Error", f"Failed to start OD camera process: {e2}")
                        return
            
            # Final verification check - ensure camera is actually working
            final_check_attempts = 3
            camera_verified = False
            for attempt in range(final_check_attempts):
                try:
                    with self.app.frame_lock_od:
                        np_frame = np.frombuffer(self.app.shared_frame_od.get_obj(), dtype=np.uint8).reshape(FRAME_SHAPE)
                        frame_sum = np.sum(np_frame)
                        if frame_sum > 1000:  # Higher threshold for verification
                            camera_verified = True
                            print(f"✅ OD camera verified working (frame sum: {frame_sum})")
                            break
                except Exception as e:
                    print(f"❌ OD camera verification attempt {attempt+1} failed: {e}")
                
                if attempt < final_check_attempts - 1:
                    time.sleep(1)
            
            if not camera_verified:
                messagebox.showwarning("Camera Warning", 
                                     f"OD camera (index {self.od_camera_index}) could not be verified.\n\n"
                                     f"Available cameras detected: {self.available_cameras}\n\n"
                                     "Possible issues:\n"
                                     "• Camera disconnected after detection\n"
                                     "• Camera in use by another application\n"
                                     "• Driver issues or permission problems\n"
                                     "• Hardware malfunction\n\n"
                                     "Try:\n"
                                     "• Close other camera applications\n"
                                     "• Reconnect camera\n"
                                     "• Restart the application")
                return
            
            # Start monitoring
            self.od_monitoring = True
            self.od_monitor_btn.config(text="STOP MONITORING", bg=UI_COLORS_LOCAL["DANGER"])
            
            # Update camera status to show it's active
            self.update_camera_status(f"Active: {self.od_camera_index}")
            
            # Update tab lock state based on current monitoring status
            self.update_tab_lock_state()
            
            # Start camera feed thread
            self.od_camera_thread = threading.Thread(target=self.update_od_camera_feed, daemon=True)
            self.od_camera_thread.start()
            print("🎥 OD monitoring started")
            
        except Exception as e:
            print(f"❌ Error starting OD monitoring: {e}")
            messagebox.showerror("Error", f"Failed to start OD monitoring: {e}")
    
    def stop_od_monitoring(self):
        """Stop OD camera monitoring"""
        try:
            self.od_monitoring = False
            self.od_monitor_btn.config(text="START MONITORING", bg=UI_COLORS_LOCAL["SUCCESS"])
            
            # Update camera status to show it's stopped
            if hasattr(self, 'od_camera_index'):
                self.update_camera_status(f"Stopped: {self.od_camera_index}")
            else:
                self.update_camera_status("Stopped")
            
            # Clear live feed canvas and show stopped message
            self.od_live_canvas.delete("all")
            
            # Remove any highlight border that was set during match operations
            self.od_live_canvas.config(highlightthickness=0, highlightbackground="")
            
            # Get dynamic center position for the stopped message
            center_x, center_y = self.get_canvas_center(self.od_live_canvas)
            self.od_live_canvas.create_text(center_x, center_y, text="Camera Feed Stopped", 
                                          fill="white", font=("Arial", 14))
            
            # Force canvas update to ensure message is displayed
            self.od_live_canvas.update()
            
            # Update tab lock state - unlock if both cameras are stopped
            self.update_tab_lock_state()
            
            # If we started the OD process, terminate it
            if hasattr(self, 'od_capture_process') and self.od_capture_process is not None:
                try:
                    print("🛑 Terminating OD camera process started by Angle Check tab...")
                    self.od_capture_process.terminate()
                    self.od_capture_process.join(timeout=2)
                    print("✅ OD camera process terminated.")
                except Exception as e:
                    print(f"❌ Error terminating OD camera process: {e}")
                self.od_capture_process = None
            
            print("🛑 OD monitoring stopped")
            
        except Exception as e:
            print(f"❌ Error stopping OD monitoring: {e}")
    
    def update_od_camera_feed(self):
        """Update OD camera live feed"""
        while self.od_monitoring:
            try:
                if hasattr(self.app, 'shared_frame_od') and hasattr(self.app, 'frame_lock_od'):
                    # Acquire lock only for frame copying
                    with self.app.frame_lock_od:
                        np_frame = np.frombuffer(self.app.shared_frame_od.get_obj(), dtype=np.uint8).reshape(FRAME_SHAPE)
                        frame_sum = np.sum(np_frame)
                        
                        if frame_sum > 0:
                            # Make a copy so we can release the lock immediately
                            np_frame = np_frame.copy()
                    
                    # All image processing and UI updates outside the lock
                    if frame_sum > 0:
                        # Resize frame for display - get dynamic canvas size
                        try:
                            self.od_live_canvas.update_idletasks()
                            canvas_width = max(self.od_live_canvas.winfo_width(), 400)
                            canvas_height = max(self.od_live_canvas.winfo_height(), 300)
                            display_frame = cv2.resize(np_frame, (canvas_width-40, canvas_height-40))
                        except:
                            # Fallback to reasonable size
                            display_frame = cv2.resize(np_frame, (500, 375))
                        
                        # Convert to RGB for tkinter
                        rgb_frame = cv2.cvtColor(display_frame, cv2.COLOR_BGR2RGB)
                        pil_image = Image.fromarray(rgb_frame)
                        photo = ImageTk.PhotoImage(pil_image)
                        
                        # Update canvas with dynamic positioning
                        center_x, center_y = self.get_canvas_center(self.od_live_canvas)
                        self.od_live_canvas.delete("all")
                        self.od_live_canvas.create_image(center_x, center_y, image=photo)
                        self.od_live_canvas.image = photo  # Keep reference
                    else:
                        center_x, center_y = self.get_canvas_center(self.od_live_canvas)
                        self.od_live_canvas.delete("all")
                        self.od_live_canvas.create_text(center_x, center_y, text="Waiting for camera...", 
                                                      fill="white", font=("Arial", 14))
                
                time.sleep(0.033)  # ~30 FPS
                
            except Exception as e:
                print(f"❌ Error updating OD feed: {e}")
                time.sleep(0.1)
    
    def refresh_od_feed(self):
        """Refresh OD camera feed"""
        if self.od_monitoring:
            # Reset frame hash to ensure fresh comparison after refresh
            self.od_last_frame_hash = None
            self.od_live_canvas.delete("all")
            self.od_live_canvas.create_text(160, 120, text="Refreshing...", 
                                          fill="white", font=("Arial", 12))
            self.app.after(1000, lambda: None)
            print("🔄 Camera feed refreshed - frame hash reset")
        else:
            messagebox.showinfo("Info", "Please start monitoring first to refresh the feed.")
    
    def capture_od_reference(self):
        """Capture and save current OD frame"""
        try:
            if not self.od_monitoring:
                messagebox.showwarning("Warning", "Please start monitoring first to capture a frame.")
                return
            
            # Get current frame - acquire lock only for frame copying
            if hasattr(self.app, 'shared_frame_od') and hasattr(self.app, 'frame_lock_od'):
                with self.app.frame_lock_od:
                    np_frame = np.frombuffer(self.app.shared_frame_od.get_obj(), dtype=np.uint8).reshape(FRAME_SHAPE)
                    frame_sum = np.sum(np_frame)
                    
                    if frame_sum > 0:
                        # Make a copy so we can release the lock immediately
                        np_frame = np_frame.copy()
                
                # All file operations outside the lock
                if frame_sum > 0:
                    # Generate filename
                    self.frame_counter += 1
                    now = datetime.now()
                    filename = f"frame_{now.strftime('%Y_%m_%d_%H_%M_%S')}_{now.microsecond//1000:03d}_{self.frame_counter}.jpg"
                    filepath = os.path.join(self.od_dir, filename)
                    
                    # Save frame
                    cv2.imwrite(filepath, np_frame)
                    print(f"✅ OD frame captured: {filepath}")
                    messagebox.showinfo("Success", f"Frame saved to:\n{filepath}")
                else:
                    messagebox.showwarning("Warning", "No valid camera data to capture.")
            
        except Exception as e:
            print(f"❌ Error capturing OD frame: {e}")
            messagebox.showerror("Error", f"Failed to capture frame: {e}")
    
    def set_od_reference(self):
        """Set current OD frame as reference"""
        try:
            if not self.od_monitoring:
                messagebox.showwarning("Warning", "Please start monitoring first to set a reference frame.")
                return

            # Get current frame - acquire lock only for frame copying
            if hasattr(self.app, 'shared_frame_od') and hasattr(self.app, 'frame_lock_od'):
                with self.app.frame_lock_od:
                    np_frame = np.frombuffer(self.app.shared_frame_od.get_obj(), dtype=np.uint8).reshape(FRAME_SHAPE)
                    frame_sum = np.sum(np_frame)

                    if frame_sum > 0:
                        # Make a copy so we can release the lock immediately
                        np_frame = np_frame.copy()
                
                # All image processing and file operations outside the lock
                if frame_sum > 0:
                    self.od_reference_frame = np_frame
                    # Reset angle history and stability tracking when setting new reference
                    self._reset_stability_tracking()
                    # Save reference persistently
                    cv2.imwrite(self.od_reference_path, self.od_reference_frame)
                    # Display reference frame with dynamic sizing
                    center_x, center_y = self.get_canvas_center(self.od_ref_canvas)
                    # Scale image to fit canvas better
                    canvas_width = max(self.od_ref_canvas.winfo_width(), 400)
                    canvas_height = max(self.od_ref_canvas.winfo_height(), 300)
                    display_frame = cv2.resize(self.od_reference_frame, (canvas_width-40, canvas_height-40))
                    rgb_frame = cv2.cvtColor(display_frame, cv2.COLOR_BGR2RGB)
                    pil_image = Image.fromarray(rgb_frame)
                    photo = ImageTk.PhotoImage(pil_image)
                    self.od_ref_canvas.delete("all")
                    self.od_ref_canvas.create_image(center_x, center_y, image=photo)
                    self.od_ref_canvas.image = photo  # Keep reference
                    print(f"✅ OD reference frame set and saved (angle history reset)")
                    messagebox.showinfo("Success", "Reference frame updated successfully")
                else:
                    messagebox.showwarning("Warning", "No valid camera data available.")
        except Exception as e:
            print(f"❌ Error setting OD reference: {e}")
            messagebox.showerror("Error", f"Failed to set reference frame: {e}")

    def load_od_reference(self):
        """Load reference frame from file using file explorer"""
        try:
            # Open file dialog to select image file
            file_path = filedialog.askopenfilename(
                title="Select Reference Image",
                filetypes=[
                    ("Image files", "*.jpg *.jpeg *.png *.bmp *.tiff *.tif"),
                    ("JPEG files", "*.jpg *.jpeg"),
                    ("PNG files", "*.png"),
                    ("All files", "*.*")
                ],
                initialdir=self.od_dir if hasattr(self, 'od_dir') else "."
            )
            
            if file_path:  # User selected a file
                # Load the image
                img = cv2.imread(file_path)
                if img is None:
                    messagebox.showerror("Error", "Could not load the selected image.\nPlease select a valid image file.")
                    return
                
                # Set as reference frame
                self.od_reference_frame = img
                # Reset angle history and stability tracking when loading new reference  
                self._reset_stability_tracking()
                
                # Save reference persistently (copy to our reference path)
                cv2.imwrite(self.od_reference_path, self.od_reference_frame)
                
                # Display reference frame with dynamic sizing
                center_x, center_y = self.get_canvas_center(self.od_ref_canvas)
                # Scale image to fit canvas better
                canvas_width = max(self.od_ref_canvas.winfo_width(), 400)
                canvas_height = max(self.od_ref_canvas.winfo_height(), 300)
                display_frame = cv2.resize(self.od_reference_frame, (canvas_width-40, canvas_height-40))
                rgb_frame = cv2.cvtColor(display_frame, cv2.COLOR_BGR2RGB)
                pil_image = Image.fromarray(rgb_frame)
                photo = ImageTk.PhotoImage(pil_image)
                self.od_ref_canvas.delete("all")
                self.od_ref_canvas.create_image(center_x, center_y, image=photo)
                self.od_ref_canvas.image = photo  # Keep reference
                
                print(f"✅ OD reference frame loaded from: {file_path}")
                messagebox.showinfo("Success", f"Reference frame loaded successfully!\n\nFile: {file_path}")
            else:
                print("📁 No file selected")
                
        except Exception as e:
            print(f"❌ Error loading OD reference: {e}")
            messagebox.showerror("Error", f"Failed to load reference frame: {e}")

    def _reset_stability_tracking(self):
        """Reset all stability tracking variables for fresh start"""
        self.od_angle_history = []
        self.od_last_angle = 0.0
        self.od_stable_angle = None
        self.od_angle_variance_history = []
        self.od_last_frame_hash = None
        self.od_consecutive_stable_matches = 0
        print("🔄 Stability tracking reset - fresh start")

    def _calculate_frame_hash(self, frame):
        """Calculate a hash of the frame to detect identical frames"""
        try:
            # Resize frame to small size for fast hashing
            small_frame = cv2.resize(frame, (64, 64))
            # Convert to grayscale for consistent hashing
            gray = cv2.cvtColor(small_frame, cv2.COLOR_BGR2GRAY) if len(small_frame.shape) == 3 else small_frame
            # Calculate simple hash based on average pixel values
            avg_pixel = np.mean(gray)
            # Create a binary hash based on pixels above/below average
            binary_hash = (gray > avg_pixel).astype(np.uint8)
            # Convert to string hash
            hash_str = ''.join(binary_hash.flatten().astype(str))
            return hash_str[:32]  # Take first 32 characters for efficiency
        except:
            return None

    def _is_angle_stable(self, new_angle):
        """Check if the new angle measurement is stable compared to recent history"""
        if self.od_stable_angle is None:
            return False
        
        angle_diff = abs(new_angle - self.od_stable_angle)
        return angle_diff <= self.stability_threshold

    def _update_stable_angle(self, new_angle):
        """Update the stable angle based on consecutive stable measurements"""
        if self._is_angle_stable(new_angle):
            self.od_consecutive_stable_matches += 1
        else:
            self.od_consecutive_stable_matches = 0
            
        # Update stable angle if we have enough consecutive stable matches
        if self.od_consecutive_stable_matches >= self.min_stable_matches:
            self.od_stable_angle = new_angle
            print(f"🔒 Stable angle updated to: {self.od_stable_angle:.2f}° (after {self.od_consecutive_stable_matches} stable matches)")
        elif self.od_stable_angle is None:
            # Initialize stable angle with first measurement
            self.od_stable_angle = new_angle
            print(f"🔒 Initial stable angle set to: {self.od_stable_angle:.2f}°")

    def match_od_to_reference(self):
        """Match OD camera to reference with loading feedback and cooldown"""
        current_time = time.time()
        
        # Check cooldown to prevent spam clicking
        if current_time - self.od_last_match_time < self.match_cooldown:
            remaining = self.match_cooldown - (current_time - self.od_last_match_time)
            messagebox.showinfo("Cooldown", f"Please wait {remaining:.1f} seconds before matching again.")
            return
            
        self.od_last_match_time = current_time
        
        try:
            # Disable button to prevent multiple clicks
            if hasattr(self, 'od_match_btn'):
                self.od_match_btn.config(state='disabled', text="MATCHING...")
            
            # Show loading feedback
            self.od_live_canvas.config(highlightbackground="#f39c12", highlightthickness=4)
            self.od_live_canvas.update()  # Force UI update
            
            # Run the actual matching
            self._match_camera_to_reference('od')
            
        except Exception as e:
            print(f"❌ Error in OD match: {e}")
            messagebox.showerror("Match Error", f"Failed to match OD camera: {e}")
        finally:
            # Re-enable button
            if hasattr(self, 'od_match_btn'):
                self.od_match_btn.config(state='normal', text="MATCH")

    def _match_camera_to_reference(self, cam):
        """Compare live camera feed with reference frame using ORB feature matching"""
        try:
            # Get live and reference frames for OD camera only
            live_canvas = self.od_live_canvas
            ref_frame = self.od_reference_frame
            shared_frame = getattr(self.app, 'shared_frame_od', None)
            frame_lock = getattr(self.app, 'frame_lock_od', None)
            
            # Validate inputs first
            if ref_frame is None:
                messagebox.showwarning("Reference Missing", "Reference frame is missing. Please set a reference frame first.")
                return
            if shared_frame is None or frame_lock is None:
                messagebox.showerror("Camera Error", "Camera feed is not available. Please check the camera connection.")
                return
            
            # Get current live frame with timeout protection
            np_frame = None
            frame_sum = 0
            
            try:
                # Use threading approach for Windows compatibility
                import threading
                import time
                
                def get_frame():
                    nonlocal np_frame, frame_sum
                    try:
                        with frame_lock:
                            np_frame = np.frombuffer(shared_frame.get_obj(), dtype=np.uint8).reshape(FRAME_SHAPE)
                            frame_sum = np.sum(np_frame)
                            if frame_sum > 0:
                                np_frame = np_frame.copy()
                    except Exception as e:
                        print(f"❌ Error accessing frame: {e}")
                        np_frame = None
                        frame_sum = 0
                
                # Run frame acquisition in a separate thread with timeout
                frame_thread = threading.Thread(target=get_frame, daemon=True)
                frame_thread.start()
                frame_thread.join(timeout=1.5)  # 1.5 second timeout
                
                if frame_thread.is_alive():
                    print("⚠️ Frame acquisition timed out")
                    messagebox.showerror("Timeout Error", "Camera frame acquisition timed out. Please try again.")
                    return
            
            except Exception as e:
                print(f"❌ Error during frame acquisition: {e}")
                messagebox.showerror("Frame Error", f"Failed to acquire camera frame: {e}")
                return
            
            # Check frame validity
            if frame_sum == 0 or np_frame is None:
                messagebox.showerror("Camera Error", "Camera feed is not available. Please check the camera connection.")
                return
            
            # ORB FEATURE MATCHING IMPLEMENTATION
            print(f"🔍 Starting ORB feature matching for {cam.upper()} camera...")
            
            # Step 1: Convert both frames to grayscale for ORB processing
            ref_gray = cv2.cvtColor(ref_frame, cv2.COLOR_BGR2GRAY) if len(ref_frame.shape) == 3 else ref_frame
            live_gray = cv2.cvtColor(np_frame, cv2.COLOR_BGR2GRAY) if len(np_frame.shape) == 3 else np_frame
            
            # Step 2: Initialize ORB detector with optimized parameters
            orb = cv2.ORB_create(
                nfeatures=1000,      # Maximum number of features
                scaleFactor=1.2,     # Pyramid decimation ratio
                nlevels=8,           # Number of pyramid levels
                edgeThreshold=31,    # Size of border where features are not detected
                firstLevel=0,        # Level of pyramid to put source image
                WTA_K=2,            # Number of points for WTA hash
                scoreType=cv2.ORB_HARRIS_SCORE,  # HARRIS_SCORE or FAST_SCORE
                patchSize=31,        # Size of patch used for descriptor
                fastThreshold=20     # FAST threshold
            )
            
            # Step 3: Detect keypoints and compute descriptors for both images
            print("🔍 Step 1-3: Detecting keypoints and computing descriptors...")
            kp1, des1 = orb.detectAndCompute(ref_gray, None)
            kp2, des2 = orb.detectAndCompute(live_gray, None)
            
            # Check if enough keypoints were found
            if des1 is None or des2 is None:
                print("❌ Insufficient keypoints detected")
                live_canvas.config(highlightbackground="#e74c3c", highlightthickness=4)
                self._show_safe_popup("Insufficient features detected. Try with more textured reference image.")
                return
            
            print(f"✅ Found {len(kp1)} keypoints in reference, {len(kp2)} keypoints in live frame")
            
            # Step 4: Match descriptors using Hamming distance (for binary descriptors)
            print("🔍 Step 4-5: Matching features...")
            bf = cv2.BFMatcher(cv2.NORM_HAMMING, crossCheck=True)
            matches = bf.match(des1, des2)
            
            # Sort matches by distance (best matches first)
            matches = sorted(matches, key=lambda x: x.distance)
            
            print(f"✅ Found {len(matches)} initial matches")
            
            # Filter good matches (keep only the best ones)
            good_matches = []
            if len(matches) > 0:
                # Use adaptive threshold based on match quality
                distances = [m.distance for m in matches]
                if len(distances) > 0:
                    avg_distance = np.mean(distances)
                    std_distance = np.std(distances)
                    threshold = min(avg_distance + 0.5 * std_distance, 50)  # Max threshold of 50
                    
                    good_matches = [m for m in matches if m.distance <= threshold]
            
            print(f"✅ {len(good_matches)} good matches after filtering")
            
            # Step 6: Calculate homography if enough good matches
            alignment_angle = 0.0
            is_aligned = False
            
            if len(good_matches) >= 8:  # Minimum points for homography
                print("🔍 Step 6-7: Computing homography and extracting rotation...")
                
                # Extract matched points
                src_pts = np.float32([kp1[m.queryIdx].pt for m in good_matches]).reshape(-1, 1, 2)
                dst_pts = np.float32([kp2[m.trainIdx].pt for m in good_matches]).reshape(-1, 1, 2)
                
                # Find homography using RANSAC
                homography, mask = cv2.findHomography(
                    src_pts, dst_pts, 
                    cv2.RANSAC, 
                    ransacReprojThreshold=5.0,
                    confidence=0.99,
                    maxIters=2000
                )
                
                if homography is not None:
                    # Calculate frame hash to detect identical frames
                    current_frame_hash = self._calculate_frame_hash(np_frame)
                    
                    # Check if this is the same frame as last time
                    if (current_frame_hash is not None and 
                        current_frame_hash == self.od_last_frame_hash and
                        self.od_stable_angle is not None):
                        print("🔄 Identical frame detected - using cached stable angle")
                        alignment_angle = self.od_stable_angle
                        is_aligned = abs(alignment_angle) <= 5.0
                    else:
                        # Extract rotation angle from homography matrix
                        # H = [a -b tx]  where rotation angle θ = atan2(-b, a)
                        #     [b  a ty]
                        #     [0  0  1]
                        a = homography[0, 0]
                        b = homography[1, 0]
                        raw_angle = np.degrees(np.arctan2(b, a))
                        
                        # Enhanced angle filtering with multiple stability checks
                        angle_history = self.od_angle_history
                        angle_history.append(raw_angle)
                        
                        # Keep only last 10 measurements for comprehensive filtering
                        if len(angle_history) > 10:
                            angle_history.pop(0)
                        
                        # Multi-stage filtering process
                        if len(angle_history) >= 5:
                            # Stage 1: Remove statistical outliers
                            angles_array = np.array(angle_history)
                            q1, q3 = np.percentile(angles_array, [25, 75])
                            iqr = q3 - q1
                            lower_bound = q1 - 1.5 * iqr
                            upper_bound = q3 + 1.5 * iqr
                            
                            # Filter out statistical outliers
                            filtered_angles = [a for a in angle_history 
                                             if lower_bound <= a <= upper_bound]
                            
                            # Stage 2: Apply moving average to remaining angles
                            if len(filtered_angles) >= 3:
                                # Use weighted average (more recent angles have higher weight)
                                weights = np.linspace(0.5, 1.0, len(filtered_angles))
                                weights = weights / np.sum(weights)
                                alignment_angle = np.average(filtered_angles, weights=weights)
                            else:
                                alignment_angle = np.mean(filtered_angles) if filtered_angles else raw_angle
                            
                            # Stage 3: Apply temporal stability check
                            if self.od_stable_angle is not None:
                                angle_diff = abs(alignment_angle - self.od_stable_angle)
                                
                                # If angle change is small, use stable angle (likely noise)
                                if angle_diff <= self.stability_threshold:
                                    print(f"📐 Stable: Raw={raw_angle:.2f}°, Filtered={alignment_angle:.2f}°, Using Stable={self.od_stable_angle:.2f}°")
                                    alignment_angle = self.od_stable_angle
                                    self.od_consecutive_stable_matches += 1
                                else:
                                    # Large change detected - verify with multiple checks
                                    variance = np.var(angle_history[-5:]) if len(angle_history) >= 5 else float('inf')
                                    
                                    # If variance is low, the change might be real
                                    if variance < 4.0:  # Low variance indicates consistent readings
                                        print(f"📐 Change detected: Raw={raw_angle:.2f}°, Filtered={alignment_angle:.2f}°, Variance={variance:.2f}")
                                        self.od_consecutive_stable_matches = 0
                                    else:
                                        # High variance indicates noise - stick with stable angle
                                        print(f"📐 Noisy readings: Raw={raw_angle:.2f}°, Variance={variance:.2f}, Using Stable={self.od_stable_angle:.2f}°")
                                        alignment_angle = self.od_stable_angle
                                        self.od_consecutive_stable_matches += 1
                            else:
                                print(f"📐 Initial: Raw={raw_angle:.2f}°, Filtered={alignment_angle:.2f}°")
                                self.od_consecutive_stable_matches = 1
                        else:
                            # Not enough history - use raw angle but don't trust it completely
                            alignment_angle = raw_angle
                            print(f"📐 Insufficient history: Using raw angle {raw_angle:.2f}°")
                            self.od_consecutive_stable_matches = 0
                        
                        # Update stable angle tracking
                        self._update_stable_angle(alignment_angle)
                        
                        # Store frame hash for next comparison
                        self.od_last_frame_hash = current_frame_hash
                    
                    # Store last angle for reference
                    self.od_last_angle = alignment_angle
                    
                    # Step 7: Decision based on rotation angle with improved stability
                    angle_threshold = 3.0  # degrees - tighter threshold for better accuracy
                    
                    # Enhanced decision making based on stability metrics
                    if abs(alignment_angle) <= angle_threshold:
                        is_aligned = True
                        print(f"✅ Camera ALIGNED (angle: {alignment_angle:.2f}° ≤ {angle_threshold}°)")
                    else:
                        # Additional checks for misalignment confirmation
                        angle_history = self.od_angle_history
                        
                        if len(angle_history) >= 5:
                            # Check if recent angles consistently show misalignment
                            recent_angles = angle_history[-5:]
                            recent_variance = np.var(recent_angles)
                            recent_mean = np.mean(recent_angles)
                            
                            # If variance is low and mean is beyond threshold, it's real misalignment
                            if recent_variance < 9.0 and abs(recent_mean) > angle_threshold:
                                is_aligned = False
                                print(f"❌ Camera CONSISTENTLY MISALIGNED (angle: {alignment_angle:.2f}°, variance: {recent_variance:.2f})")
                            else:
                                # High variance or inconsistent readings - likely noise or disc rotation
                                is_aligned = True
                                print(f"🔄 Inconsistent readings detected (variance: {recent_variance:.2f}°) - treating as aligned")
                        else:
                            # Not enough data for confident misalignment detection
                            is_aligned = True
                            print(f"⚠️ Insufficient data for misalignment confirmation - treating as aligned")
                else:
                    print("❌ Failed to compute homography")
            else:
                print(f"❌ Insufficient good matches ({len(good_matches)} < 8) for reliable alignment check")
            
            # Update UI based on alignment result with stability information
            if is_aligned:
                # Aligned - Green border
                live_canvas.config(highlightbackground="#00b894", highlightthickness=4)
                
                # Provide feedback based on stability level
                if self.od_consecutive_stable_matches >= self.min_stable_matches:
                    if abs(alignment_angle) <= 1.0:
                        self._show_safe_popup(f"✅ CAMERA PERFECTLY ALIGNED! (±{alignment_angle:.1f}°) [STABLE]")
                    else:
                        self._show_safe_popup(f"✅ CAMERA ALIGNED (±{alignment_angle:.1f}°) [STABLE]")
                else:
                    if abs(alignment_angle) <= 1.0:
                        self._show_safe_popup(f"✅ CAMERA ALIGNED (±{alignment_angle:.1f}°) [Stabilizing...]")
                    else:
                        self._show_safe_popup(f"✅ CAMERA ALIGNED (±{alignment_angle:.1f}°) [Readings stabilizing...]")
                        
                print(f"✅ {cam.upper()} camera aligned with reference (angle: {alignment_angle:.2f}°, stable_matches: {self.od_consecutive_stable_matches})")
            else:
                # Not aligned - Red border
                live_canvas.config(highlightbackground="#e74c3c", highlightthickness=4)
                
                if len(good_matches) >= 8:
                    # Provide specific misalignment feedback
                    angle_history = self.od_angle_history
                    if len(angle_history) >= 5:
                        variance = np.var(angle_history[-5:])
                        if variance < 9.0:
                            self._show_safe_popup(f"❌ CAMERA MISALIGNED! Adjust by {alignment_angle:.1f}° [CONFIRMED]")
                        else:
                            self._show_safe_popup(f"⚠️ Possible misalignment ({alignment_angle:.1f}°). Click MATCH again for confirmation.")
                    else:
                        self._show_safe_popup(f"⚠️ Potential misalignment detected ({alignment_angle:.1f}°). Gathering more data...")
                    
                    print(f"❌ {cam.upper()} camera misaligned (angle: {alignment_angle:.2f}°)")
                else:
                    self._show_safe_popup(f"⚠️ Insufficient features for reliable check. Try different reference.")
                    print(f"❌ {cam.upper()} camera - insufficient features ({len(good_matches)} matches)")
                
        except Exception as e:
            print(f"❌ Error in ORB feature matching: {e}")
            messagebox.showerror("Match Error", f"Failed to perform ORB feature matching: {e}")
            # Fallback to red border on error
            try:
                if 'live_canvas' in locals():
                    live_canvas.config(highlightbackground="#e74c3c", highlightthickness=4)
            except:
                pass

    def _show_safe_popup(self, message):
        """Show popup with thread safety and error handling"""
        try:
            # Schedule the popup creation in the main thread to avoid threading issues
            def create_popup():
                try:
                    popup = tk.Toplevel(self.parent)
                    popup.title("Alignment Status")
                    popup.geometry("350x80+600+400")
                    popup.configure(bg="#f0f6ff")
                    popup.attributes('-topmost', True)  # Keep on top but don't block
                    
                    label = tk.Label(popup, text=message, font=("Arial", 11, "bold"), 
                                   bg="#f0f6ff", fg="#2c3e50", wraplength=320)
                    label.pack(pady=18, padx=10)
                    
                    # Auto-destroy after 2 seconds
                    popup.after(2000, popup.destroy)
                    
                    # Allow clicking to close immediately
                    popup.bind("<Button-1>", lambda e: popup.destroy())
                    label.bind("<Button-1>", lambda e: popup.destroy())
                    
                except Exception as e:
                    print(f"❌ Error creating popup: {e}")
            
            # Schedule in main thread if we're not already in it
            if hasattr(self.parent, 'after'):
                self.parent.after(0, create_popup)
            else:
                create_popup()
                
        except Exception as e:
            print(f"❌ Error showing popup: {e}")
            # Fallback to console message
            print(f"📢 {message}")

    def _show_nonintrusive_popup(self, message):
        """Legacy method - redirects to safer popup"""
        self._show_safe_popup(message)

    def calculate_camera_angle(self, frame):
        """Calculate the angle/tilt of objects in the camera frame"""
        try:
            # Convert to grayscale for edge detection
            gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
            
            # Apply Gaussian blur to reduce noise
            blurred = cv2.GaussianBlur(gray, (5, 5), 0)
            
            # Use Canny edge detection
            edges = cv2.Canny(blurred, 50, 150, apertureSize=3)
            
            # Use Hough Line Transform to detect lines
            lines = cv2.HoughLines(edges, 1, np.pi/180, threshold=100)
            
            if lines is not None and len(lines) > 0:
                # Calculate the average angle of detected lines
                angles = []
                for line in lines[:10]:  # Use first 10 lines for stability
                    rho, theta = line[0]  # Extract rho and theta from the line array
                    angle = (theta * 180 / np.pi) - 90  # Convert to degrees and normalize
                    # Filter out near-vertical lines (focus on horizontal deviation)
                    if -45 <= angle <= 45:
                        angles.append(angle)
                
                if angles:
                    avg_angle = np.mean(angles)
                    return round(avg_angle, 1)
            
            return 0.0  # Default angle if no lines detected
            
        except Exception as e:
            print(f"❌ Error calculating angle: {e}")
            return 0.0

    def update_angle_display(self, camera_type, angle):
        """Update the angle display for the specified camera (disabled)"""
        # Angle display has been removed - this method is kept for compatibility
        pass

    # ===== CLEANUP METHODS =====
    
    @property
    def is_running(self):
        """Check if OD camera is monitoring (for compatibility with main app)"""
        return self.od_monitoring
    
    def stop_monitoring(self):
        """Stop all monitoring (for compatibility with main app)"""
        if self.od_monitoring:
            self.stop_od_monitoring()
            
        # Tab lock state will be updated by individual stop functions
        # No need to manually unlock here since update_tab_lock_state handles it
    
    def cleanup(self):
        """Cleanup when closing the application"""
        try:
            self.stop_monitoring()
            
            # Clean up camera processes started by this tab
            if hasattr(self, 'od_capture_process') and self.od_capture_process:
                try:
                    self.od_capture_process.terminate()
                    self.od_capture_process.join(timeout=2)
                    print("✅ OD capture process terminated")
                except Exception as e:
                    print(f"❌ Error terminating OD process: {e}")
            
            print("✅ Angle Check tab cleanup completed")
        except Exception as e:
            print(f"❌ Error during Angle Check cleanup: {e}")