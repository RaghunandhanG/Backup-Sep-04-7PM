"""
Angle Check Tab - Manual Camera Alignment Tool
Redesigned for visual comparison between reference and live feeds
"""

import tkinter as tk
from tkinter import ttk, messagebox
import cv2
import numpy as np
import threading
import time
from datetime import datetime
import os
from PIL import Image, ImageTk

# Constants
FRAME_SHAPE = (480, 640, 3)  # Height, Width, Channels
UI_COLORS = {
    "PRIMARY": "#2c3e50",
    "SUCCESS": "#27ae60", 
    "DANGER": "#e74c3c",
    "WARNING": "#f39c12",
    "INFO": "#3498db"
}

class AngleCheckTab:
    def __init__(self, parent, app):
        self.parent = parent
        self.app = app
        
        # Initialize camera states
        self.bf_monitoring = False
        self.od_monitoring = False
        
        # Camera feed threads
        self.bf_camera_thread = None
        self.od_camera_thread = None
        
        # Reference frames storage
        self.bf_reference_frame = None
        self.od_reference_frame = None
        
        # Process tracking
        self.bf_capture_process = None
        self.od_capture_process = None
        self._bf_process_started_by_tab = False
        self._od_process_started_by_tab = False
        
        # Frame counter for filename generation
        self.frame_counter = 0
        
        # Create output directories
        self.create_output_directories()
        
        # Create the UI
        self.create_widgets()
        
    def create_output_directories(self):
        """Create directories for saving captured frames"""
        try:
            self.base_dir = "Camera Angle Position"
            self.bf_dir = os.path.join(self.base_dir, "bf")
            self.od_dir = os.path.join(self.base_dir, "od")
            
            os.makedirs(self.bf_dir, exist_ok=True)
            os.makedirs(self.od_dir, exist_ok=True)
            print(f"✅ Created directories: {self.bf_dir}, {self.od_dir}")
        except Exception as e:
            print(f"❌ Error creating directories: {e}")
    
    def create_widgets(self):
        """Create the main UI layout"""
        # Main container
        main_frame = tk.Frame(self.parent, bg="#f0f0f0")
        main_frame.pack(fill=tk.BOTH, expand=True, padx=10, pady=10)
        
        # Title
        title_label = tk.Label(main_frame, text="CAMERA ANGLE CHECK", 
                              font=("Arial", 16, "bold"), bg="#f0f0f0", fg="#2c3e50")
        title_label.pack(pady=(0, 20))
        
        # Create Bigface section
        self.create_camera_section(main_frame, "Bigface", "bf")
        
        # Separator
        separator = tk.Frame(main_frame, height=2, bg="#bdc3c7")
        separator.pack(fill=tk.X, pady=20)
        
        # Create OD section  
        self.create_camera_section(main_frame, "OD", "od")
        
    def create_camera_section(self, parent, camera_name, camera_type):
        """Create a camera section with reference frame, live feed, and controls"""
        # Section frame
        section_frame = tk.LabelFrame(parent, text=f"{camera_name} Camera", 
                                     font=("Arial", 12, "bold"), bg="#f0f0f0", fg="#2c3e50")
        section_frame.pack(fill=tk.BOTH, expand=True, pady=10)
        
        # Camera displays frame
        displays_frame = tk.Frame(section_frame, bg="#f0f0f0")
        displays_frame.pack(fill=tk.BOTH, expand=True, padx=10, pady=10)
        
        # Left side - Reference Frame
        ref_frame = tk.LabelFrame(displays_frame, text="Reference Frame", 
                                 font=("Arial", 10, "bold"), bg="#f0f0f0")
        ref_frame.pack(side=tk.LEFT, fill=tk.BOTH, expand=True, padx=(0, 5))
        
        ref_canvas = tk.Canvas(ref_frame, width=320, height=240, bg="black")
        ref_canvas.pack(padx=5, pady=5)
        ref_canvas.create_text(160, 120, text="No Reference Set", fill="white", font=("Arial", 12))
        
        # Right side - Live Feed
        live_frame = tk.LabelFrame(displays_frame, text="Live Feed", 
                                  font=("Arial", 10, "bold"), bg="#f0f0f0")
        live_frame.pack(side=tk.RIGHT, fill=tk.BOTH, expand=True, padx=(5, 0))
        
        live_canvas = tk.Canvas(live_frame, width=320, height=240, bg="black")
        live_canvas.pack(padx=5, pady=5)
        live_canvas.create_text(160, 120, text="Camera Feed Stopped", fill="white", font=("Arial", 12))
        
        # Controls frame
        controls_frame = tk.Frame(section_frame, bg="#f0f0f0")
        controls_frame.pack(fill=tk.X, padx=10, pady=(0, 10))
        
        # Button styling
        btn_style = {"font": ("Arial", 10, "bold"), "width": 18, "height": 2, "relief": "raised", "bd": 2}
        
        # Start/Stop Monitoring button
        monitor_btn = tk.Button(controls_frame, text="START MONITORING", 
                               bg=UI_COLORS["SUCCESS"], fg="white", **btn_style)
        monitor_btn.pack(side=tk.LEFT, padx=5)
        
        # Refresh button
        refresh_btn = tk.Button(controls_frame, text="REFRESH", 
                               bg=UI_COLORS["INFO"], fg="white", **btn_style)
        refresh_btn.pack(side=tk.LEFT, padx=5)
        
        # Capture Reference Frame button
        capture_btn = tk.Button(controls_frame, text="CAPTURE REFERENCE", 
                               bg=UI_COLORS["WARNING"], fg="white", **btn_style)
        capture_btn.pack(side=tk.LEFT, padx=5)
        
        # Set Reference Frame button
        set_ref_btn = tk.Button(controls_frame, text="SET REFERENCE", 
                               bg=UI_COLORS["PRIMARY"], fg="white", **btn_style)
        set_ref_btn.pack(side=tk.LEFT, padx=5)
        
        # Store references to widgets for each camera
        if camera_type == "bf":
            self.bf_ref_canvas = ref_canvas
            self.bf_live_canvas = live_canvas
            self.bf_monitor_btn = monitor_btn
            self.bf_refresh_btn = refresh_btn
            self.bf_capture_btn = capture_btn
            self.bf_set_ref_btn = set_ref_btn
            
            # Set command handlers
            monitor_btn.config(command=self.toggle_bf_monitoring)
            refresh_btn.config(command=self.refresh_bf_feed)
            capture_btn.config(command=self.capture_bf_reference)
            set_ref_btn.config(command=self.set_bf_reference)
            
        else:  # od
            self.od_ref_canvas = ref_canvas
            self.od_live_canvas = live_canvas
            self.od_monitor_btn = monitor_btn
            self.od_refresh_btn = refresh_btn
            self.od_capture_btn = capture_btn
            self.od_set_ref_btn = set_ref_btn
            
            # Set command handlers
            monitor_btn.config(command=self.toggle_od_monitoring)
            refresh_btn.config(command=self.refresh_od_feed)
            capture_btn.config(command=self.capture_od_reference)
            set_ref_btn.config(command=self.set_od_reference)

    # ===== BIGFACE CAMERA METHODS =====
    
    def toggle_bf_monitoring(self):
        """Toggle Bigface camera monitoring"""
        if self.bf_monitoring:
            self.stop_bf_monitoring()
        else:
            self.start_bf_monitoring()
    
    def start_bf_monitoring(self):
        """Start Bigface camera monitoring"""
        try:
            # Check if Bigface camera shared memory is available
            if not hasattr(self.app, 'shared_frame_bf') or not hasattr(self.app, 'frame_lock_bf'):
                messagebox.showerror("Camera Error", 
                                   "Bigface camera shared memory is not available.\n\n"
                                   "Please restart the application.")
                return
            
            # Start monitoring
            self.bf_monitoring = True
            self.bf_monitor_btn.config(text="STOP MONITORING", bg=UI_COLORS["DANGER"])
            
            # Lock other navigation tabs when angle check starts
            if hasattr(self.app, 'lock_tabs_for_angle_check'):
                self.app.lock_tabs_for_angle_check()
            
            # Start camera feed thread
            self.bf_camera_thread = threading.Thread(target=self.update_bf_camera_feed, daemon=True)
            self.bf_camera_thread.start()
            print("🎥 Bigface monitoring started")
            
        except Exception as e:
            print(f"❌ Error starting Bigface monitoring: {e}")
            messagebox.showerror("Error", f"Failed to start Bigface monitoring: {e}")
    
    def stop_bf_monitoring(self):
        """Stop Bigface camera monitoring"""
        try:
            self.bf_monitoring = False
            self.bf_monitor_btn.config(text="START MONITORING", bg=UI_COLORS["SUCCESS"])
            
            # Clear live feed canvas
            self.bf_live_canvas.delete("all")
            self.bf_live_canvas.create_text(160, 120, text="Camera Feed Stopped", 
                                          fill="white", font=("Arial", 12))
            
            print("🛑 Bigface monitoring stopped")
            
        except Exception as e:
            print(f"❌ Error stopping Bigface monitoring: {e}")
    
    def update_bf_camera_feed(self):
        """Update Bigface camera live feed"""
        while self.bf_monitoring:
            try:
                if hasattr(self.app, 'shared_frame_bf') and hasattr(self.app, 'frame_lock_bf'):
                    with self.app.frame_lock_bf:
                        np_frame = np.frombuffer(self.app.shared_frame_bf.get_obj(), dtype=np.uint8).reshape(FRAME_SHAPE)
                        frame_sum = np.sum(np_frame)
                        
                        if frame_sum > 0:
                            # Resize frame for display
                            display_frame = cv2.resize(np_frame, (320, 240))
                            
                            # Convert to RGB for tkinter
                            rgb_frame = cv2.cvtColor(display_frame, cv2.COLOR_BGR2RGB)
                            pil_image = Image.fromarray(rgb_frame)
                            photo = ImageTk.PhotoImage(pil_image)
                            
                            # Update canvas
                            self.bf_live_canvas.delete("all")
                            self.bf_live_canvas.create_image(160, 120, image=photo)
                            self.bf_live_canvas.image = photo  # Keep reference
                        else:
                            self.bf_live_canvas.delete("all")
                            self.bf_live_canvas.create_text(160, 120, text="Waiting for camera...", 
                                                          fill="white", font=("Arial", 12))
                
                time.sleep(0.033)  # ~30 FPS
                
            except Exception as e:
                print(f"❌ Error updating Bigface feed: {e}")
                time.sleep(0.1)
    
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
            
            # Get current frame
            if hasattr(self.app, 'shared_frame_bf') and hasattr(self.app, 'frame_lock_bf'):
                with self.app.frame_lock_bf:
                    np_frame = np.frombuffer(self.app.shared_frame_bf.get_obj(), dtype=np.uint8).reshape(FRAME_SHAPE)
                    frame_sum = np.sum(np_frame)
                    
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
            
            # Get current frame
            if hasattr(self.app, 'shared_frame_bf') and hasattr(self.app, 'frame_lock_bf'):
                with self.app.frame_lock_bf:
                    np_frame = np.frombuffer(self.app.shared_frame_bf.get_obj(), dtype=np.uint8).reshape(FRAME_SHAPE)
                    frame_sum = np.sum(np_frame)
                    
                    if frame_sum > 0:
                        self.bf_reference_frame = np_frame.copy()
                        
                        # Display reference frame
                        display_frame = cv2.resize(self.bf_reference_frame, (320, 240))
                        rgb_frame = cv2.cvtColor(display_frame, cv2.COLOR_BGR2RGB)
                        pil_image = Image.fromarray(rgb_frame)
                        photo = ImageTk.PhotoImage(pil_image)
                        
                        self.bf_ref_canvas.delete("all")
                        self.bf_ref_canvas.create_image(160, 120, image=photo)
                        self.bf_ref_canvas.image = photo  # Keep reference
                        
                        print(f"✅ Bigface reference frame set")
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
    
    def start_od_monitoring(self):
        """Start OD camera monitoring"""
        try:
            from multiprocessing import Process
            
            # Check if OD camera shared memory is available
            if not hasattr(self.app, 'shared_frame_od') or not hasattr(self.app, 'frame_lock_od'):
                messagebox.showerror("Camera Error", 
                                   "OD camera shared memory is not available.\n\n"
                                   "Please restart the application.")
                return
            
            # Check if camera capture process is running
            camera_available = False
            try:
                with self.app.frame_lock_od:
                    np_frame = np.frombuffer(self.app.shared_frame_od.get_obj(), dtype=np.uint8).reshape(FRAME_SHAPE)
                    frame_sum = np.sum(np_frame)
                    if frame_sum > 0:
                        camera_available = True
                        print(f"🎥 OD camera feed detected (frame sum: {frame_sum})")
            except Exception as e:
                print(f"❌ Error checking OD camera feed: {e}")
            
            # If not available, start the OD camera process
            if not camera_available and not self._od_process_started_by_tab:
                try:
                    from backend import capture_frames_od
                    print("🔄 Starting OD camera capture process from Angle Check tab...")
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
            
            # Start monitoring
            self.od_monitoring = True
            self.od_monitor_btn.config(text="STOP MONITORING", bg=UI_COLORS["DANGER"])
            
            # Lock other navigation tabs when angle check starts
            if hasattr(self.app, 'lock_tabs_for_angle_check'):
                self.app.lock_tabs_for_angle_check()
            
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
            self.od_monitor_btn.config(text="START MONITORING", bg=UI_COLORS["SUCCESS"])
            
            # Clear live feed canvas
            self.od_live_canvas.delete("all")
            self.od_live_canvas.create_text(160, 120, text="Camera Feed Stopped", 
                                          fill="white", font=("Arial", 12))
            
            # If we started the OD process, terminate it
            if self._od_process_started_by_tab and self.od_capture_process is not None:
                try:
                    print("🛑 Terminating OD camera process started by Angle Check tab...")
                    self.od_capture_process.terminate()
                    self.od_capture_process.join(timeout=2)
                    print("✅ OD camera process terminated.")
                except Exception as e:
                    print(f"❌ Error terminating OD camera process: {e}")
                self.od_capture_process = None
                self._od_process_started_by_tab = False
            
            print("🛑 OD monitoring stopped")
            
        except Exception as e:
            print(f"❌ Error stopping OD monitoring: {e}")
    
    def update_od_camera_feed(self):
        """Update OD camera live feed"""
        while self.od_monitoring:
            try:
                if hasattr(self.app, 'shared_frame_od') and hasattr(self.app, 'frame_lock_od'):
                    with self.app.frame_lock_od:
                        np_frame = np.frombuffer(self.app.shared_frame_od.get_obj(), dtype=np.uint8).reshape(FRAME_SHAPE)
                        frame_sum = np.sum(np_frame)
                        
                        if frame_sum > 0:
                            # Resize frame for display
                            display_frame = cv2.resize(np_frame, (320, 240))
                            
                            # Convert to RGB for tkinter
                            rgb_frame = cv2.cvtColor(display_frame, cv2.COLOR_BGR2RGB)
                            pil_image = Image.fromarray(rgb_frame)
                            photo = ImageTk.PhotoImage(pil_image)
                            
                            # Update canvas
                            self.od_live_canvas.delete("all")
                            self.od_live_canvas.create_image(160, 120, image=photo)
                            self.od_live_canvas.image = photo  # Keep reference
                        else:
                            self.od_live_canvas.delete("all")
                            self.od_live_canvas.create_text(160, 120, text="Waiting for camera...", 
                                                          fill="white", font=("Arial", 12))
                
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
            
            # Get current frame
            if hasattr(self.app, 'shared_frame_od') and hasattr(self.app, 'frame_lock_od'):
                with self.app.frame_lock_od:
                    np_frame = np.frombuffer(self.app.shared_frame_od.get_obj(), dtype=np.uint8).reshape(FRAME_SHAPE)
                    frame_sum = np.sum(np_frame)
                    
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
            
            # Get current frame
            if hasattr(self.app, 'shared_frame_od') and hasattr(self.app, 'frame_lock_od'):
                with self.app.frame_lock_od:
                    np_frame = np.frombuffer(self.app.shared_frame_od.get_obj(), dtype=np.uint8).reshape(FRAME_SHAPE)
                    frame_sum = np.sum(np_frame)
                    
                    if frame_sum > 0:
                        self.od_reference_frame = np_frame.copy()
                        
                        # Display reference frame
                        display_frame = cv2.resize(self.od_reference_frame, (320, 240))
                        rgb_frame = cv2.cvtColor(display_frame, cv2.COLOR_BGR2RGB)
                        pil_image = Image.fromarray(rgb_frame)
                        photo = ImageTk.PhotoImage(pil_image)
                        
                        self.od_ref_canvas.delete("all")
                        self.od_ref_canvas.create_image(160, 120, image=photo)
                        self.od_ref_canvas.image = photo  # Keep reference
                        
                        print(f"✅ OD reference frame set")
                        messagebox.showinfo("Success", "Reference frame updated successfully")
                    else:
                        messagebox.showwarning("Warning", "No valid camera data available.")
            
        except Exception as e:
            print(f"❌ Error setting OD reference: {e}")
            messagebox.showerror("Error", f"Failed to set reference frame: {e}")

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
            
        # Unlock other navigation tabs when angle check stops
        if hasattr(self.app, 'unlock_tabs_for_angle_check'):
            self.app.unlock_tabs_for_angle_check()
    
    def cleanup(self):
        """Cleanup when closing the application"""
        try:
            self.stop_monitoring()
            print("✅ Angle Check tab cleanup completed")
        except Exception as e:
            print(f"❌ Error during Angle Check cleanup: {e}")
