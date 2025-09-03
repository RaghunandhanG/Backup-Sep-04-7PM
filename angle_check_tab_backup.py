"""
Camera Alignment Tab - Professional Camera Positioning Tool
Detects rotation (angle) using Hough Line Transform & translation (shift) using ORB feature matching
For BigFace Camera (BF) – DFK 33gp1300e [BF] and OD Camera (OD) – DFK 33gp1300e [OD]
"""

import tkinter as tk
from tkinter import ttk, messagebox
import cv2
import numpy as np
import threading
import time
import signal
from datetime import datetime
import os
from PIL import Image, ImageTk
from config import FRAME_SHAPE, UI_COLORS
import math

# UI Color scheme for Camera Alignment
UI_COLORS_LOCAL = {
    "PRIMARY": "#2c3e50",     # Dark blue-gray
    "SUCCESS": "#27ae60",     # Green for correct alignment  
    "DANGER": "#e74c3c",      # Red for misaligned
    "WARNING": "#f39c12",     # Orange for warnings
    "INFO": "#3498db",        # Blue for info
    "BACKGROUND": "#34495e",  # Darker background
    "CORRECT": "#2ecc71",     # Bright green for correct position
    "MISALIGNED": "#e74c3c"   # Red for misaligned position
}

class CameraAlignmentTab:
    def __init__(self, parent, app):
        self.parent = parent
        self.app = app
        
        # Initialize camera monitoring states
        self.bf_monitoring = False
        self.od_monitoring = False
        
        # Camera feed threads
        self.bf_camera_thread = None
        self.od_camera_thread = None
        
        # Process tracking
        self.bf_capture_process = None
        self.od_capture_process = None
        
        # Frame counter for filename generation
        self.frame_counter = 0
        
        # Alignment tolerances (configurable)
        self.ANGLE_TOLERANCE = 2.0  # ±2° for rotation tolerance
        self.SHIFT_TOLERANCE = 5.0  # ±5 pixels for translation tolerance
        
        # Reference frames for alignment comparison
        self.bf_reference_frame = None
        self.od_reference_frame = None
        
        # Current alignment status
        self.bf_alignment_status = {"angle": 0.0, "shift_x": 0.0, "shift_y": 0.0, "status": "Unknown"}
        self.od_alignment_status = {"angle": 0.0, "shift_x": 0.0, "shift_y": 0.0, "status": "Unknown"}
        
        # ORB detector for feature matching
        self.orb = cv2.ORB_create(nfeatures=500)
        
        # Create output directories for captured frames
        self.create_output_directories()
        
        # Create the UI
        self.create_widgets()
        
        # Load persistent reference frames if available
        self.load_reference_frames()
        
        print("📷 Camera Alignment Tab initialized - Ready for BF & OD camera alignment")
        
    # ===== CAMERA ALIGNMENT DETECTION METHODS =====
    
    def detect_rotation_hough(self, frame):
        """
        Detect camera rotation using Hough Line Transform
        Returns angle in degrees (positive = clockwise, negative = counter-clockwise)
        """
        try:
            # Convert to grayscale
            gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
            
            # Apply Gaussian blur to reduce noise
            blurred = cv2.GaussianBlur(gray, (5, 5), 0)
            
            # Edge detection using Canny
            edges = cv2.Canny(blurred, 50, 150, apertureSize=3)
            
            # Hough Line Transform to detect lines
            lines = cv2.HoughLines(edges, 1, np.pi/180, threshold=100)
            
            if lines is not None and len(lines) > 0:
                # Calculate angles of detected lines
                angles = []
                for line in lines:
                    rho, theta = line[0]
                    # Convert theta from radians to degrees
                    angle = (theta * 180 / np.pi) - 90  # Normalize to -90 to +90
                    angles.append(angle)
                
                # Calculate the dominant angle (median for robustness)
                if len(angles) > 0:
                    median_angle = np.median(angles)
                    return round(median_angle, 2)
            
            return 0.0  # No significant rotation detected
            
        except Exception as e:
            print(f"❌ Error in Hough rotation detection: {e}")
            return 0.0
    
    def detect_translation_orb(self, current_frame, reference_frame):
        """
        Detect camera translation/shift using ORB feature matching
        Returns (shift_x, shift_y) in pixels
        """
        try:
            if reference_frame is None:
                return 0.0, 0.0
            
            # Convert frames to grayscale
            gray_current = cv2.cvtColor(current_frame, cv2.COLOR_BGR2GRAY)
            gray_reference = cv2.cvtColor(reference_frame, cv2.COLOR_BGR2GRAY)
            
            # Detect keypoints and descriptors using ORB
            kp1, des1 = self.orb.detectAndCompute(gray_reference, None)
            kp2, des2 = self.orb.detectAndCompute(gray_current, None)
            
            if des1 is not None and des2 is not None and len(des1) > 10 and len(des2) > 10:
                # Match descriptors using Hamming distance
                bf = cv2.BFMatcher(cv2.NORM_HAMMING, crossCheck=True)
                matches = bf.match(des1, des2)
                
                # Sort matches by distance (best matches first)
                matches = sorted(matches, key=lambda x: x.distance)
                
                if len(matches) > 20:  # Need sufficient matches for reliable calculation
                    # Extract matched keypoint coordinates
                    ref_pts = np.float32([kp1[m.queryIdx].pt for m in matches[:50]]).reshape(-1, 1, 2)
                    cur_pts = np.float32([kp2[m.trainIdx].pt for m in matches[:50]]).reshape(-1, 1, 2)
                    
                    # Calculate average displacement
                    displacement = cur_pts - ref_pts
                    avg_displacement = np.mean(displacement, axis=0)[0]
                    
                    shift_x = round(avg_displacement[0], 2)
                    shift_y = round(avg_displacement[1], 2)
                    
                    return shift_x, shift_y
            
            return 0.0, 0.0  # No reliable matches found
            
        except Exception as e:
            print(f"❌ Error in ORB translation detection: {e}")
            return 0.0, 0.0
    
    def evaluate_alignment_status(self, angle, shift_x, shift_y):
        """
        Evaluate overall alignment status based on tolerances
        Returns status string and color
        """
        angle_ok = abs(angle) <= self.ANGLE_TOLERANCE
        shift_ok = (abs(shift_x) <= self.SHIFT_TOLERANCE and 
                   abs(shift_y) <= self.SHIFT_TOLERANCE)
        
        if angle_ok and shift_ok:
            return "✅ Correct Position", UI_COLORS_LOCAL["CORRECT"]
        elif not angle_ok and not shift_ok:
            return "⚠ Misaligned (Tilt + Shift)", UI_COLORS_LOCAL["MISALIGNED"] 
        elif not angle_ok:
            return "⚠ Misaligned (Tilted)", UI_COLORS_LOCAL["MISALIGNED"]
        elif not shift_ok:
            return "⚠ Misaligned (Shifted)", UI_COLORS_LOCAL["MISALIGNED"]
        else:
            return "Unknown", "#ffff00"
    
    def create_processed_frame(self, frame, angle, shift_x, shift_y, reference_frame=None):
        """
        Create processed frame with Hough lines and ORB keypoints overlay
        """
        try:
            processed = frame.copy()
            
            # Add Hough lines overlay for angle detection
            gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
            blurred = cv2.GaussianBlur(gray, (5, 5), 0)
            edges = cv2.Canny(blurred, 50, 150, apertureSize=3)
            lines = cv2.HoughLines(edges, 1, np.pi/180, threshold=100)
            
            if lines is not None:
                for line in lines[:10]:  # Show top 10 lines
                    rho, theta = line[0]
                    a = np.cos(theta)
                    b = np.sin(theta)
                    x0 = a * rho
                    y0 = b * rho
                    x1 = int(x0 + 1000 * (-b))
                    y1 = int(y0 + 1000 * (a))
                    x2 = int(x0 - 1000 * (-b))
                    y2 = int(y0 - 1000 * (a))
                    cv2.line(processed, (x1, y1), (x2, y2), (0, 255, 0), 1)
            
            # Add ORB keypoints if reference frame available
            if reference_frame is not None:
                gray_current = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
                kp, _ = self.orb.detectAndCompute(gray_current, None)
                if kp:
                    # Draw keypoints
                    for point in kp[:50]:  # Show top 50 keypoints
                        x, y = point.pt
                        cv2.circle(processed, (int(x), int(y)), 3, (255, 0, 0), 1)
            
            return processed
            
        except Exception as e:
            print(f"❌ Error creating processed frame: {e}")
            return frame
            
    def load_reference_frames(self):
        """Load reference frames for both cameras if available"""
        for cam, path, attr in [
            ("bf", self.bf_reference_path, "bf_reference_frame"),
            ("od", self.od_reference_path, "od_reference_frame")
        ]:
            if os.path.exists(path):
                try:
                    img = cv2.imread(path)
                    if img is not None:
                        setattr(self, attr, img)
                        print(f"✅ Loaded {cam.upper()} reference frame from {path}")
                except Exception as e:
                    print(f"❌ Error loading {cam} reference frame: {e}")
        
    # ===== CAMERA MONITORING METHODS =====
    
    def update_tab_lock_state(self):
        """Update tab lock state based on monitoring status"""
        if self.bf_monitoring or self.od_monitoring:
            if hasattr(self.app, 'lock_tabs_for_angle_check'):
                self.app.lock_tabs_for_angle_check()
                print("🔒 Tabs locked - camera alignment in progress")
        else:
            if hasattr(self.app, 'unlock_tabs_for_angle_check'):
                self.app.unlock_tabs_for_angle_check()
                print("🔓 Tabs unlocked - camera alignment stopped")
        
    def create_output_directories(self):
        """Create directories for saving captured frames according to design specification"""
        try:
            # Create main Camera Alignment directory
            self.base_dir = "Camera Alignment"
            self.bf_dir = os.path.join(self.base_dir, "bf")
            self.od_dir = os.path.join(self.base_dir, "od")
            
            # Create directories
            os.makedirs(self.bf_dir, exist_ok=True)
            os.makedirs(self.od_dir, exist_ok=True)
            
            # Reference frame paths
            self.bf_reference_path = os.path.join(self.bf_dir, "reference_frame.jpg")
            self.od_reference_path = os.path.join(self.od_dir, "reference_frame.jpg")
            
            print(f"✅ Camera Alignment directories created: {self.bf_dir}, {self.od_dir}")
        except Exception as e:
            print(f"❌ Error creating Camera Alignment directories: {e}")
    
    def create_widgets(self):
        """Create the Camera Alignment UI layout"""
        # Main container with dark background
        main_frame = tk.Frame(self.parent, bg=UI_COLORS_LOCAL["BACKGROUND"])
        main_frame.pack(fill=tk.BOTH, expand=True, padx=15, pady=15)
        
        # Title section
        title_frame = tk.Frame(main_frame, bg=UI_COLORS_LOCAL["BACKGROUND"])
        title_frame.pack(fill=tk.X, pady=(0, 20))
        
        title_label = tk.Label(title_frame, text="📷 CAMERA ALIGNMENT", 
                              font=("Arial", 18, "bold"), 
                              bg=UI_COLORS_LOCAL["BACKGROUND"], 
                              fg="white")
        title_label.pack()
        
        subtitle_label = tk.Label(title_frame, 
                                 text="Real-time rotation (Hough) & translation (ORB) detection for BF & OD cameras",
                                 font=("Arial", 10, "italic"), 
                                 bg=UI_COLORS_LOCAL["BACKGROUND"], 
                                 fg="#bdc3c7")
        subtitle_label.pack()
        
        # Camera sections container
        cameras_frame = tk.Frame(main_frame, bg=UI_COLORS_LOCAL["BACKGROUND"])
        cameras_frame.pack(fill=tk.BOTH, expand=True)
        
        # BigFace Camera Section
        self.create_camera_alignment_section(cameras_frame, "BigFace", "bf", 0)
        
        # Separator
        separator = tk.Frame(cameras_frame, height=3, bg="#7f8c8d")
        separator.pack(fill=tk.X, pady=25)
        
        # OD Camera Section  
        self.create_camera_alignment_section(cameras_frame, "OD", "od", 1)
        
    def create_camera_alignment_section(self, parent, camera_name, camera_type, camera_index):
        """Create a comprehensive camera alignment section with live feed and status overlay"""
        # Main section frame
        section_frame = tk.LabelFrame(parent, 
                                     text=f"{camera_name} Camera (DFK 33gp1300e [{camera_type.upper()}])", 
                                     font=("Arial", 14, "bold"), 
                                     bg=UI_COLORS_LOCAL["BACKGROUND"], 
                                     fg="white",
                                     bd=2, relief="groove")
        section_frame.pack(fill=tk.BOTH, expand=True, pady=15, padx=10)

        # Live feed container
        feed_frame = tk.Frame(section_frame, bg=UI_COLORS_LOCAL["BACKGROUND"])
        feed_frame.pack(fill=tk.BOTH, expand=True, padx=20, pady=15)

        # Live camera feed canvas
        live_canvas = tk.Canvas(feed_frame, 
                               bg="black", 
                               highlightthickness=2, 
                               highlightbackground="#7f8c8d",
                               height=400, width=640)
        live_canvas.pack(fill=tk.BOTH, expand=True)
        live_canvas.create_text(320, 200, text=f"{camera_name} Camera Feed Stopped", 
                              fill="white", font=("Arial", 16))

        # Status overlay frame (positioned on top-right of live feed)
        status_frame = tk.Frame(feed_frame, bg="#2c3e50", relief="solid", bd=2)
        status_frame.place(relx=0.98, rely=0.02, anchor="ne")
        
        # Alignment status display
        angle_label = tk.Label(status_frame, text="Angle: --°", 
                              font=("Arial", 10, "bold"), 
                              bg="#2c3e50", fg="#00ff00", padx=8, pady=2)
        angle_label.pack()
        
        shift_label = tk.Label(status_frame, text="Shift: X-- Y--", 
                              font=("Arial", 10, "bold"), 
                              bg="#2c3e50", fg="#00ff00", padx=8, pady=2)
        shift_label.pack()
        
        status_label = tk.Label(status_frame, text="Status: Unknown", 
                               font=("Arial", 10, "bold"), 
                               bg="#2c3e50", fg="#ffff00", padx=8, pady=2)
        status_label.pack()

        # Control buttons frame
        controls_frame = tk.Frame(section_frame, bg=UI_COLORS_LOCAL["BACKGROUND"])
        controls_frame.pack(fill=tk.X, padx=20, pady=(10, 20))

        # Button styling
        btn_style = {"font": ("Arial", 10, "bold"), "width": 15, "height": 2, "relief": "raised", "bd": 2}

        # Buttons container
        buttons_container = tk.Frame(controls_frame, bg=UI_COLORS_LOCAL["BACKGROUND"])
        buttons_container.pack(fill=tk.X)

        # Start/Stop Monitoring button
        monitor_btn = tk.Button(buttons_container, text="START MONITORING", 
                               bg=UI_COLORS_LOCAL["SUCCESS"], fg="white", **btn_style)
        monitor_btn.pack(side=tk.LEFT, padx=(0, 10))

        # Refresh button
        refresh_btn = tk.Button(buttons_container, text="REFRESH", 
                               bg=UI_COLORS_LOCAL["INFO"], fg="white", **btn_style)
        refresh_btn.pack(side=tk.LEFT, padx=10)

        # Capture Frame button (saves both raw and processed)
        capture_btn = tk.Button(buttons_container, text="CAPTURE FRAME", 
                               bg=UI_COLORS_LOCAL["WARNING"], fg="white", **btn_style)
        capture_btn.pack(side=tk.LEFT, padx=10)

        # Store widget references for each camera
        if camera_type == "bf":
            self.bf_live_canvas = live_canvas
            self.bf_angle_label = angle_label
            self.bf_shift_label = shift_label
            self.bf_status_label = status_label
            self.bf_monitor_btn = monitor_btn
            self.bf_refresh_btn = refresh_btn
            self.bf_capture_btn = capture_btn
            
            # Set command handlers for BF camera
            monitor_btn.config(command=self.toggle_bf_monitoring)
            refresh_btn.config(command=self.refresh_bf_feed)
            capture_btn.config(command=self.capture_bf_frame)
            
        else:  # od camera
            self.od_live_canvas = live_canvas
            self.od_angle_label = angle_label
            self.od_shift_label = shift_label
            self.od_status_label = status_label
            self.od_monitor_btn = monitor_btn
            self.od_refresh_btn = refresh_btn
            self.od_capture_btn = capture_btn
            
            # Set command handlers for OD camera
            monitor_btn.config(command=self.toggle_od_monitoring)
            refresh_btn.config(command=self.refresh_od_feed)
            capture_btn.config(command=self.capture_od_frame)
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
        live_canvas.create_text(200, 150, text="Camera Feed Stopped", fill="white", font=("Arial", 14))

        # Add angle display in the top-right corner of live feed
        angle_label = tk.Label(live_frame, text="Angle: --°", font=("Arial", 12, "bold"), 
                              bg="#2c3e50", fg="#00ff00", relief="solid", bd=2)
        angle_label.place(relx=0.8, y=15)  # Use relative positioning

        # Controls frame - full width with better spacing
        controls_frame = tk.Frame(section_frame, bg=UI_COLORS_LOCAL["BACKGROUND"])
        controls_frame.pack(fill=tk.X, padx=20, pady=(0, 15))

        # Button styling - Larger buttons for full-width layout
        btn_style = {"font": ("Arial", 11, "bold"), "width": 16, "height": 2, "relief": "raised", "bd": 2}

        # Create button container for better distribution
        button_container = tk.Frame(controls_frame, bg=UI_COLORS_LOCAL["BACKGROUND"])
        button_container.pack(fill=tk.X, expand=True)

        # Match button
        match_btn = tk.Button(button_container, text="MATCH", bg="#00b894", fg="white", **btn_style)
        match_btn.pack(side=tk.LEFT, padx=(0, 15), expand=True)

        # Start/Stop Monitoring button
        monitor_btn = tk.Button(button_container, text="START MONITORING", 
                               bg=UI_COLORS_LOCAL["SUCCESS"], fg="white", **btn_style)
        monitor_btn.pack(side=tk.LEFT, padx=15, expand=True)

        # Refresh button
        refresh_btn = tk.Button(button_container, text="REFRESH", 
                               bg=UI_COLORS_LOCAL["INFO"], fg="white", **btn_style)
        refresh_btn.pack(side=tk.LEFT, padx=15, expand=True)

        # Capture Reference Frame button
        capture_btn = tk.Button(button_container, text="CAPTURE REFERENCE", 
                               bg=UI_COLORS_LOCAL["WARNING"], fg="white", **btn_style)
        capture_btn.pack(side=tk.LEFT, padx=15, expand=True)

        # Set Reference Frame button
        set_ref_btn = tk.Button(button_container, text="SET REFERENCE", 
                               bg=UI_COLORS_LOCAL["PRIMARY"], fg="white", **btn_style)
        set_ref_btn.pack(side=tk.LEFT, padx=(15, 0), expand=True)

        # Store references to widgets for each camera
        if camera_type == "bf":
            self.bf_ref_canvas = ref_canvas
            self.bf_live_canvas = live_canvas
            self.bf_angle_label = angle_label
            self.bf_monitor_btn = monitor_btn
            self.bf_refresh_btn = refresh_btn
            self.bf_capture_btn = capture_btn
            self.bf_set_ref_btn = set_ref_btn
            self.bf_match_btn = match_btn
            # Set command handlers
            monitor_btn.config(command=self.toggle_bf_monitoring)
            refresh_btn.config(command=self.refresh_bf_feed)
            capture_btn.config(command=self.capture_bf_reference)
            set_ref_btn.config(command=self.set_bf_reference)
            match_btn.config(command=self.match_bf_to_reference)
            
            # Ensure button state matches monitoring state
            print(f"🔍 DEBUG: Setting BF button state - bf_monitoring={self.bf_monitoring}")
            if self.bf_monitoring:
                monitor_btn.config(text="STOP MONITORING", bg=UI_COLORS_LOCAL["DANGER"])
            else:
                monitor_btn.config(text="START MONITORING", bg=UI_COLORS_LOCAL["SUCCESS"])
                # Also ensure the canvas shows the initial stopped state
                live_canvas.delete("all")
                live_canvas.create_text(160, 120, text="Camera Feed Stopped", 
                                      fill="white", font=("Arial", 12))
        else:  # od
            self.od_ref_canvas = ref_canvas
            self.od_live_canvas = live_canvas
            self.od_angle_label = angle_label
            self.od_monitor_btn = monitor_btn
            self.od_refresh_btn = refresh_btn
            self.od_capture_btn = capture_btn
            self.od_set_ref_btn = set_ref_btn
            self.od_match_btn = match_btn
            # Set command handlers
            monitor_btn.config(command=self.toggle_od_monitoring)
            refresh_btn.config(command=self.refresh_od_feed)
            capture_btn.config(command=self.capture_od_reference)
            set_ref_btn.config(command=self.set_od_reference)
            match_btn.config(command=self.match_od_to_reference)
            
            # Ensure button state matches monitoring state
            print(f"🔍 DEBUG: Setting OD button state - od_monitoring={self.od_monitoring}")
            if self.od_monitoring:
                monitor_btn.config(text="STOP MONITORING", bg=UI_COLORS_LOCAL["DANGER"])
            else:
                monitor_btn.config(text="START MONITORING", bg=UI_COLORS_LOCAL["SUCCESS"])
                # Also ensure the canvas shows the initial stopped state
                live_canvas.delete("all")
                live_canvas.create_text(160, 120, text="Camera Feed Stopped", 
                                      fill="white", font=("Arial", 12))

    # ===== BIGFACE CAMERA METHODS =====
    
    def update_tab_lock_state(self):
        """Update tab lock state based on monitoring status"""
        # Lock tabs if ANY camera is monitoring
        # Unlock tabs only if BOTH cameras are NOT monitoring
        if self.bf_monitoring or self.od_monitoring:
            # At least one camera is monitoring - lock other tabs
            if hasattr(self.app, 'lock_tabs_for_angle_check'):
                self.app.lock_tabs_for_angle_check()
                print("🔒 Tabs locked - camera monitoring active")
        else:
            # Both cameras are stopped - unlock other tabs
            if hasattr(self.app, 'unlock_tabs_for_angle_check'):
                self.app.unlock_tabs_for_angle_check()
                print("🔓 Tabs unlocked - both cameras stopped")

    def toggle_bf_monitoring(self):
        """Toggle BigFace camera monitoring for alignment"""
        if self.bf_monitoring:
            self.stop_bf_monitoring()
        else:
            self.start_bf_monitoring()
    
    def start_bf_monitoring(self):
        """Start Bigface camera monitoring"""
        try:
            print("🔍 DEBUG: start_bf_monitoring() called")
            
            # Test available cameras first
            available_cameras = self.test_available_cameras()
            
            # Check if Bigface camera (index 0) is available
            if 0 not in available_cameras:
                messagebox.showerror("Bigface Camera Missing", 
                                   f"Bigface camera (index 0) not found.\n\n"
                                   f"Available cameras: {available_cameras}\n\n"
                                   "Check Bigface camera connection.")
                return
            
            print("✅ Bigface camera (index 0) confirmed available")
            
            # Initialize shared memory if not available
            if not hasattr(self.app, 'shared_frame_bigface') or not hasattr(self.app, 'frame_lock_bigface'):
                print("📸 Initializing Bigface camera shared memory...")
                from multiprocessing import Array, Lock
                self.app.shared_frame_bigface = Array('B', np.zeros(FRAME_SHAPE, dtype=np.uint8).flatten())
                self.app.frame_lock_bigface = Lock()
                
                # Initialize shared_data if not available
                if not hasattr(self.app, 'shared_data'):
                    from multiprocessing import Manager
                    self.app.shared_data = Manager().dict()
                
                # Start camera capture process
                from multiprocessing import Process
                from backend import capture_frames_bigface
                self.bf_capture_process = Process(
                    target=capture_frames_bigface,
                    args=(self.app.shared_frame_bigface, self.app.frame_lock_bigface, FRAME_SHAPE, self.app.shared_data),
                    daemon=True,
                    name="AngleCheck_BF_Capture"
                )
                self.bf_capture_process.start()
                print("✅ Bigface camera capture process started for angle check")
                
                # Wait longer for camera to initialize
                time.sleep(3)
            else:
                print("🔍 DEBUG: Shared memory already available, checking if capture process is running...")
                
                # Check if there's existing data in shared memory
                try:
                    with self.app.frame_lock_bigface:
                        test_frame = np.frombuffer(self.app.shared_frame_bigface.get_obj(), dtype=np.uint8).reshape(FRAME_SHAPE)
                        test_sum = np.sum(test_frame)
                        print(f"🔍 DEBUG: Current shared memory frame sum: {test_sum}")
                        
                        if test_sum == 0:
                            print("⚠️ Shared memory has no data, restarting capture process...")
                            from multiprocessing import Process
                            from backend import capture_frames_bigface
                            
                            # Start/restart capture process
                            self.bf_capture_process = Process(
                                target=capture_frames_bigface,
                                args=(self.app.shared_frame_bigface, self.app.frame_lock_bigface, FRAME_SHAPE, self.app.shared_data),
                                daemon=True,
                                name="AngleCheck_BF_Capture_Restart"
                            )
                            self.bf_capture_process.start()
                            print("✅ Bigface camera capture process restarted")
                            time.sleep(3)
                except Exception as e:
                    print(f"❌ Error checking shared memory: {e}")
            
            # Verify camera data is flowing
            camera_verified = False
            for attempt in range(5):
                try:
                    with self.app.frame_lock_bigface:
                        verify_frame = np.frombuffer(self.app.shared_frame_bigface.get_obj(), dtype=np.uint8).reshape(FRAME_SHAPE)
                        verify_sum = np.sum(verify_frame)
                        print(f"🔍 DEBUG: Verification attempt {attempt+1}: frame sum = {verify_sum}")
                        
                        if verify_sum > 1000:  # Reasonable threshold for actual camera data
                            camera_verified = True
                            print(f"✅ Bigface camera data verified (frame sum: {verify_sum})")
                            break
                except Exception as e:
                    print(f"❌ Verification attempt {attempt+1} failed: {e}")
                
                if attempt < 4:
                    time.sleep(1)
            
            if not camera_verified:
                print("⚠️ WARNING: Bigface camera data could not be verified")
                # Don't return here, let the monitoring start anyway and show "waiting" message
            
            # Start monitoring
            self.bf_monitoring = True
            self.bf_monitor_btn.config(text="STOP MONITORING", bg=UI_COLORS_LOCAL["DANGER"])
            
            print("🔍 DEBUG: bf_monitoring set to True, checking if it stays True...")
            print(f"🔍 DEBUG: self.bf_monitoring = {self.bf_monitoring}")
            
            # Update tab lock state based on current monitoring status
            self.update_tab_lock_state()
            
            # Start camera feed thread
            self.bf_camera_thread = threading.Thread(target=self.update_bf_camera_feed, daemon=True)
            self.bf_camera_thread.start()
            print("🎥 Bigface monitoring started")
            
            # Quick verification that monitoring is still true
            time.sleep(0.1)
            print(f"🔍 DEBUG: After 0.1s, self.bf_monitoring = {self.bf_monitoring}")
            
        except Exception as e:
            print(f"❌ Error starting Bigface monitoring: {e}")
            messagebox.showerror("Error", f"Failed to start Bigface monitoring: {e}")
    
    def stop_bf_monitoring(self):
        """Stop Bigface camera monitoring"""
        try:
            print("🔍 DEBUG: stop_bf_monitoring() called")
            
            self.bf_monitoring = False
            self.bf_monitor_btn.config(text="START MONITORING", bg=UI_COLORS_LOCAL["SUCCESS"])
            
            # Clear live feed canvas and show stopped message
            self.bf_live_canvas.delete("all")
            self.bf_live_canvas.create_text(160, 120, text="Camera Feed Stopped", 
                                          fill="white", font=("Arial", 12))
            
            # Hide/clear angle display when stopped
            if hasattr(self, 'bf_angle_label'):
                self.bf_angle_label.config(text="", fg="white")  # Empty text to hide angle
            
            # Update tab lock state - unlock if both cameras are stopped
            self.update_tab_lock_state()
            
            print("🛑 Bigface monitoring stopped")
            
        except Exception as e:
            print(f"❌ Error stopping Bigface monitoring: {e}")
    
    def update_bf_camera_feed(self):
        """Update Bigface camera live feed"""
        print("🔍 DEBUG: update_bf_camera_feed thread started")
        while self.bf_monitoring:
            try:
                frame_sum = 0  # Initialize frame_sum
                np_frame = None
                
                if hasattr(self.app, 'shared_frame_bigface') and hasattr(self.app, 'frame_lock_bigface'):
                    # Acquire lock only for frame copying
                    with self.app.frame_lock_bigface:
                        np_frame = np.frombuffer(self.app.shared_frame_bigface.get_obj(), dtype=np.uint8).reshape(FRAME_SHAPE)
                        frame_sum = np.sum(np_frame)
                        
                        if frame_sum > 0:
                            # Make a copy so we can release the lock immediately
                            np_frame = np_frame.copy()
                    
                    # All image processing and UI updates outside the lock
                    if frame_sum > 0 and np_frame is not None:
                        # Calculate angle from the original frame
                        angle = self.calculate_camera_angle(np_frame)
                        self.update_angle_display("bf", angle)
                        
                        # Resize frame for display - get dynamic canvas size
                        try:
                            self.bf_live_canvas.update_idletasks()
                            canvas_width = max(self.bf_live_canvas.winfo_width(), 400)
                            canvas_height = max(self.bf_live_canvas.winfo_height(), 300)
                            display_frame = cv2.resize(np_frame, (canvas_width-40, canvas_height-40))
                        except:
                            # Fallback to reasonable size
                            display_frame = cv2.resize(np_frame, (500, 375))
                        
                        # Convert to RGB for tkinter
                        rgb_frame = cv2.cvtColor(display_frame, cv2.COLOR_BGR2RGB)
                        pil_image = Image.fromarray(rgb_frame)
                        photo = ImageTk.PhotoImage(pil_image)
                        
                        # Update canvas on main thread
                        self.app.after(0, self._update_bf_canvas, photo)
                    else:
                        # Update canvas on main thread with waiting message
                        self.app.after(0, self._update_bf_canvas_waiting)
                else:
                    print("🔍 DEBUG: Shared memory not available for BF camera")
                    self.app.after(0, self._update_bf_canvas_waiting)
                
                time.sleep(0.033)  # ~30 FPS
                
            except Exception as e:
                print(f"❌ Error updating Bigface feed: {e}")
                time.sleep(0.1)
        
        print("🔍 DEBUG: update_bf_camera_feed thread ended")
    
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
    
    def _update_bf_canvas(self, photo):
        """Update BF canvas on main thread"""
        try:
            self.bf_live_canvas.delete("all")
            center_x, center_y = self.get_canvas_center(self.bf_live_canvas)
            self.bf_live_canvas.create_image(center_x, center_y, image=photo)
            self.bf_live_canvas.image = photo  # Keep reference
        except Exception as e:
            print(f"❌ Error updating BF canvas: {e}")
    
    def _update_bf_canvas_waiting(self):
        """Update BF canvas with waiting message on main thread"""
        try:
            self.bf_live_canvas.delete("all")
            center_x, center_y = self.get_canvas_center(self.bf_live_canvas)
            self.bf_live_canvas.create_text(center_x, center_y, text="Waiting for camera...", 
                                          fill="white", font=("Arial", 14))
            # Hide angle display when waiting for camera
            if hasattr(self, 'bf_angle_label'):
                self.bf_angle_label.config(text="", fg="white")
        except Exception as e:
            print(f"❌ Error updating BF canvas waiting: {e}")
    
    def refresh_bf_feed(self):
        """Refresh Bigface camera feed"""
        if self.bf_monitoring:
            self.bf_live_canvas.delete("all")
            self.bf_live_canvas.create_text(160, 120, text="Refreshing...", 
                                          fill="white", font=("Arial", 12))
            self.app.after(1000, lambda: None)
        else:
            messagebox.showinfo("Info", "Please start monitoring first to refresh the feed.")
    
    def capture_bf_reference(self):
        """Capture and save current Bigface frame"""
        try:
            if not self.bf_monitoring:
                messagebox.showwarning("Warning", "Please start monitoring first to capture a frame.")
                return
            
            # Get current frame - acquire lock only for frame copying
            if hasattr(self.app, 'shared_frame_bigface') and hasattr(self.app, 'frame_lock_bigface'):
                with self.app.frame_lock_bigface:
                    np_frame = np.frombuffer(self.app.shared_frame_bigface.get_obj(), dtype=np.uint8).reshape(FRAME_SHAPE)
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
                    filepath = os.path.join(self.bf_dir, filename)
                    
                    # Save frame
                    cv2.imwrite(filepath, np_frame)
                    print(f"✅ Bigface frame captured: {filepath}")
                    messagebox.showinfo("Success", f"Frame saved to:\n{filepath}")
                else:
                    messagebox.showwarning("Warning", "No valid camera data to capture.")
            
        except Exception as e:
            print(f"❌ Error capturing Bigface frame: {e}")
            messagebox.showerror("Error", f"Failed to capture frame: {e}")
    
    def set_bf_reference(self):
        """Set current Bigface frame as reference"""
        try:
            if not self.bf_monitoring:
                messagebox.showwarning("Warning", "Please start monitoring first to set a reference frame.")
                return
            
            # Get current frame - acquire lock only for frame copying
            if hasattr(self.app, 'shared_frame_bigface') and hasattr(self.app, 'frame_lock_bigface'):
                with self.app.frame_lock_bigface:
                    np_frame = np.frombuffer(self.app.shared_frame_bigface.get_obj(), dtype=np.uint8).reshape(FRAME_SHAPE)
                    frame_sum = np.sum(np_frame)
                    
                    if frame_sum > 0:
                        # Make a copy so we can release the lock immediately
                        np_frame = np_frame.copy()
                
                # All image processing and file operations outside the lock
                if frame_sum > 0:
                    self.bf_reference_frame = np_frame
                    # Reset angle history when setting new reference
                    self.bf_angle_history = []
                    self.bf_last_angle = 0.0
                    # Save reference persistently
                    cv2.imwrite(self.bf_reference_path, self.bf_reference_frame)
                    # Display reference frame with dynamic sizing
                    center_x, center_y = self.get_canvas_center(self.bf_ref_canvas)
                    # Scale image to fit canvas better
                    canvas_width = max(self.bf_ref_canvas.winfo_width(), 400)
                    canvas_height = max(self.bf_ref_canvas.winfo_height(), 300)
                    display_frame = cv2.resize(self.bf_reference_frame, (canvas_width-40, canvas_height-40))
                    rgb_frame = cv2.cvtColor(display_frame, cv2.COLOR_BGR2RGB)
                    pil_image = Image.fromarray(rgb_frame)
                    photo = ImageTk.PhotoImage(pil_image)
                    self.bf_ref_canvas.delete("all")
                    self.bf_ref_canvas.create_image(center_x, center_y, image=photo)
                    self.bf_ref_canvas.image = photo  # Keep reference
                    print(f"✅ Bigface reference frame set and saved (angle history reset)")
                    messagebox.showinfo("Success", "Reference frame updated successfully")
                else:
                    messagebox.showwarning("Warning", "No valid camera data available.")
            
        except Exception as e:
            print(f"❌ Error setting Bigface reference: {e}")
            messagebox.showerror("Error", f"Failed to set reference frame: {e}")

    # ===== OD CAMERA METHODS =====
    
    def toggle_od_monitoring(self):
        """Toggle OD camera monitoring"""
        if self.od_monitoring:
            self.stop_od_monitoring()
        else:
            self.start_od_monitoring()
    
    def test_available_cameras(self):
        """Test which camera indices are available"""
        available_cameras = []
        print("🔍 Testing camera availability...")
        
        for i in range(4):  # Test indices 0-3
            cap = cv2.VideoCapture(i)
            if cap.isOpened():
                ret, frame = cap.read()
                if ret and frame is not None:
                    available_cameras.append(i)
                    print(f"✅ Camera {i}: Available ({frame.shape})")
                else:
                    print(f"❌ Camera {i}: Can open but no frame")
            else:
                print(f"❌ Camera {i}: Cannot open")
            cap.release()
        
        print(f"📋 Available cameras: {available_cameras}")
        return available_cameras
    
    def start_od_monitoring(self):
        """Start OD camera monitoring"""
        try:
            from multiprocessing import Process
            
            # Test available cameras first
            available_cameras = self.test_available_cameras()
            
            # Check if OD camera (index 1) is available
            if 1 not in available_cameras:
                if len(available_cameras) == 0:
                    messagebox.showerror("No Cameras", 
                                       "No cameras detected.\n\n"
                                       "Please check camera connections.")
                else:
                    messagebox.showerror("OD Camera Missing", 
                                       f"OD camera (index 1) not found.\n\n"
                                       f"Available cameras: {available_cameras}\n\n"
                                       "Check OD camera connection.")
                return
            
            print("✅ OD camera (index 1) confirmed available")
            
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
                        args=(self.app.shared_frame_od, self.app.frame_lock_od, FRAME_SHAPE, getattr(self.app, 'shared_data', None)),
                        daemon=True,
                        name="OD_Capture_AngleCheck"
                    )
                    self.od_capture_process.start()
                    print("✅ OD camera capture process restarted by Angle Check tab.")
                    
                    # Wait a bit longer for process to initialize
                    time.sleep(3)
                except Exception as e:
                    self.od_capture_process = Process(
                        target=capture_frames_od,
                        args=(self.app.shared_frame_od, self.app.frame_lock_od, FRAME_SHAPE, getattr(self.app, 'shared_data', None)),
                        name="OD_Capture_AngleCheck"
                    )
                    self.od_capture_process.daemon = True
                    self.od_capture_process.start()
                    self._od_process_started_by_tab = True
                    print("✅ OD camera capture process started by Angle Check tab.")
                except Exception as e:
                    print(f"❌ Failed to start OD camera process: {e}")
                    messagebox.showerror("Camera Error", f"Failed to start OD camera process: {e}")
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
                                     "OD camera (index 1) could not be verified.\n\n"
                                     "Possible issues:\n"
                                     "• Camera not connected\n"
                                     "• Camera in use by another app\n"
                                     "• Driver issues\n"
                                     "• Permission problems\n\n"
                                     "Check connections and try again.")
                return
            
            # Start monitoring
            self.od_monitoring = True
            self.od_monitor_btn.config(text="STOP MONITORING", bg=UI_COLORS_LOCAL["DANGER"])
            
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
            
            # Clear live feed canvas and show stopped message
            self.od_live_canvas.delete("all")
            self.od_live_canvas.create_text(160, 120, text="Camera Feed Stopped", 
                                          fill="white", font=("Arial", 12))
            
            # Hide/clear angle display when stopped
            if hasattr(self, 'od_angle_label'):
                self.od_angle_label.config(text="", fg="white")  # Empty text to hide angle
            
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
                        # Calculate angle from the original frame
                        angle = self.calculate_camera_angle(np_frame)
                        self.update_angle_display("od", angle)
                        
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
                        # Hide angle display when waiting for camera
                        if hasattr(self, 'od_angle_label'):
                            self.od_angle_label.config(text="", fg="white")
                
                time.sleep(0.033)  # ~30 FPS
                
            except Exception as e:
                print(f"❌ Error updating OD feed: {e}")
                time.sleep(0.1)
    
    def refresh_od_feed(self):
        """Refresh OD camera feed"""
        if self.od_monitoring:
            self.od_live_canvas.delete("all")
            self.od_live_canvas.create_text(160, 120, text="Refreshing...", 
                                          fill="white", font=("Arial", 12))
            self.app.after(1000, lambda: None)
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
                    # Reset angle history when setting new reference
                    self.od_angle_history = []
                    self.od_last_angle = 0.0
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
    def match_bf_to_reference(self):
        """Match Bigface camera to reference with loading feedback and cooldown"""
        current_time = time.time()
        
        # Check cooldown to prevent spam clicking
        if current_time - self.bf_last_match_time < self.match_cooldown:
            remaining = self.match_cooldown - (current_time - self.bf_last_match_time)
            messagebox.showinfo("Cooldown", f"Please wait {remaining:.1f} seconds before matching again.")
            return
            
        self.bf_last_match_time = current_time
        
        try:
            # Disable button to prevent multiple clicks
            if hasattr(self, 'bf_match_btn'):
                self.bf_match_btn.config(state='disabled', text="MATCHING...")
            
            # Show loading feedback
            self.bf_live_canvas.config(highlightbackground="#f39c12", highlightthickness=4)
            self.bf_live_canvas.update()  # Force UI update
            
            # Run the actual matching
            self._match_camera_to_reference('bf')
            
        except Exception as e:
            print(f"❌ Error in BF match: {e}")
            messagebox.showerror("Match Error", f"Failed to match Bigface camera: {e}")
        finally:
            # Re-enable button
            if hasattr(self, 'bf_match_btn'):
                self.bf_match_btn.config(state='normal', text="MATCH")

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
            # Get live and reference frames
            if cam == 'bf':
                live_canvas = self.bf_live_canvas
                ref_frame = self.bf_reference_frame
                shared_frame = getattr(self.app, 'shared_frame_bigface', None)
                frame_lock = getattr(self.app, 'frame_lock_bigface', None)
            else:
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
                    # Extract rotation angle from homography matrix
                    # H = [a -b tx]  where rotation angle θ = atan2(-b, a)
                    #     [b  a ty]
                    #     [0  0  1]
                    a = homography[0, 0]
                    b = homography[1, 0]
                    raw_angle = np.degrees(np.arctan2(b, a))
                    
                    # Apply angle filtering and history tracking for stability
                    angle_history = self.bf_angle_history if cam == 'bf' else self.od_angle_history
                    angle_history.append(raw_angle)
                    
                    # Keep only last 5 measurements for rolling average
                    if len(angle_history) > 5:
                        angle_history.pop(0)
                    
                    # Use filtered angle (moving average) for more stability
                    if len(angle_history) >= 3:
                        # Remove outliers (angles that differ significantly from median)
                        median_angle = np.median(angle_history)
                        filtered_angles = [a for a in angle_history if abs(a - median_angle) <= 10.0]
                        alignment_angle = np.mean(filtered_angles) if filtered_angles else raw_angle
                    else:
                        alignment_angle = raw_angle
                    
                    print(f"📐 Raw angle: {raw_angle:.2f}°, Filtered angle: {alignment_angle:.2f}°")
                    
                    # Store last angle for reference
                    if cam == 'bf':
                        self.bf_last_angle = alignment_angle
                    else:
                        self.od_last_angle = alignment_angle
                    
                    # Step 7: Decision based on rotation angle with improved threshold
                    # Increased threshold to account for disc rotation vs camera movement
                    angle_threshold = 5.0  # degrees - more tolerant for disc rotation
                    
                    # Additional check: ensure consistent misalignment over time
                    consecutive_threshold = 3  # Need 3 consecutive measurements for misalignment
                    
                    if abs(alignment_angle) <= angle_threshold:
                        is_aligned = True
                        print(f"✅ Camera ALIGNED (angle: {alignment_angle:.2f}° ≤ {angle_threshold}°)")
                    else:
                        # Check if misalignment is consistent
                        recent_angles = angle_history[-consecutive_threshold:] if len(angle_history) >= consecutive_threshold else angle_history
                        consistent_misalignment = all(abs(a) > angle_threshold for a in recent_angles)
                        
                        if consistent_misalignment and len(recent_angles) >= consecutive_threshold:
                            print(f"❌ Camera CONSISTENTLY MISALIGNED (angle: {alignment_angle:.2f}° > {angle_threshold}°)")
                        else:
                            # Treat as aligned if not consistently misaligned (likely disc rotation)
                            is_aligned = True
                            print(f"🔄 Likely disc rotation, not camera misalignment (angle: {alignment_angle:.2f}°)")
                else:
                    print("❌ Failed to compute homography")
            else:
                print(f"❌ Insufficient good matches ({len(good_matches)} < 8) for reliable alignment check")
            
            # Update UI based on alignment result with improved messages
            if is_aligned:
                # Aligned - Green border
                live_canvas.config(highlightbackground="#00b894", highlightthickness=4)
                if abs(alignment_angle) <= 2.0:
                    self._show_safe_popup(f"✅ CAMERA PERFECTLY ALIGNED! (±{alignment_angle:.1f}°)")
                else:
                    self._show_safe_popup(f"✅ CAMERA ALIGNED (Disc rotation detected: {alignment_angle:.1f}°)")
                print(f"✅ {cam.upper()} camera aligned with reference (angle: {alignment_angle:.2f}°)")
            else:
                # Not aligned - Red border
                live_canvas.config(highlightbackground="#e74c3c", highlightthickness=4)
                if len(good_matches) >= 8:
                    # Check if this is the first misalignment or consistent
                    angle_history = self.bf_angle_history if cam == 'bf' else self.od_angle_history
                    recent_angles = angle_history[-3:] if len(angle_history) >= 3 else angle_history
                    
                    if len(recent_angles) >= 3 and all(abs(a) > 5.0 for a in recent_angles):
                        self._show_safe_popup(f"❌ CAMERA MISALIGNED! Adjust by {alignment_angle:.1f}°")
                    else:
                        self._show_safe_popup(f"⚠️ Possible misalignment detected. Click MATCH again to confirm.")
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
        """Update the angle display for the specified camera"""
        try:
            angle_text = f"Angle: {angle:+.1f}°"
            
            # Choose color based on angle magnitude
            if abs(angle) <= 1.0:
                color = "#00ff00"  # Green for good alignment
            elif abs(angle) <= 3.0:
                color = "#ffff00"  # Yellow for moderate misalignment
            else:
                color = "#ff0000"  # Red for significant misalignment
            
            if camera_type == "bf" and hasattr(self, 'bf_angle_label'):
                self.bf_angle_label.config(text=angle_text, fg=color)
            elif camera_type == "od" and hasattr(self, 'od_angle_label'):
                self.od_angle_label.config(text=angle_text, fg=color)
                
        except Exception as e:
            print(f"❌ Error updating angle display: {e}")

    # ===== CLEANUP METHODS =====
    
    @property
    def is_running(self):
        """Check if any camera is monitoring (for compatibility with main app)"""
        return self.bf_monitoring or self.od_monitoring
    
    def stop_monitoring(self):
        """Stop all monitoring (for compatibility with main app)"""
        if self.bf_monitoring:
            self.stop_bf_monitoring()
        if self.od_monitoring:
            self.stop_od_monitoring()
            
        # Tab lock state will be updated by individual stop functions
        # No need to manually unlock here since update_tab_lock_state handles it
    
    def cleanup(self):
        """Cleanup when closing the application"""
        try:
            self.stop_monitoring()
            
            # Clean up camera processes started by this tab
            if hasattr(self, 'bf_capture_process') and self.bf_capture_process:
                try:
                    self.bf_capture_process.terminate()
                    self.bf_capture_process.join(timeout=2)
                    print("✅ Bigface capture process terminated")
                except Exception as e:
                    print(f"❌ Error terminating BF process: {e}")
            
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