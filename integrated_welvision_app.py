import tkinter as tk
import tkinter.ttk as ttk
import tkinter.messagebox as messagebox
import cv2
import PIL.Image, PIL.ImageTk
import numpy as np
import threading
import time
from multiprocessing import Process, Array, Queue, Lock, Value, Manager
from ultralytics import YOLO
from backend import *
import snap7
from snap7.util import set_bool
from snap7.type import Areas

users = {
    "": {"password": "", "role": "User"},
    "admin@welvision.com": {"password": "admin123", "role": "Admin"},
    "superadmin@welvision.com": {"password": "super123", "role": "Super Admin"}
}

class WelVisionApp(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title("WELVISION")
        self.geometry("1366x768")
        self.configure(bg="#0a2158")
        
        # Center window on screen
        self.center_window()
        
        # Initialize variables
        self.current_user = None
        self.current_role = None
        
        # Statistics variables
        self.od_inspected = 0
        self.od_defective = 0
        self.od_good = 0
        
        self.bf_inspected = 0
        self.bf_defective = 0
        self.bf_good = 0
        
        # Camera variables
        self.camera_running = False
        
        # Inspection status
        self.inspection_running = False
        
        # Process management
        self.processes = []
        self.plc_process = None
        
        # Initialize slider values dictionary
        self.slider_values = {}
        
        # Defect thresholds
        self.od_defect_thresholds = {
            "Rust": 50,
            "Dent": 50,
            "Spherical Mark": 50,
            "Damage": 50,
            "Flat Line": 50,
            "Damage on End": 50,
            "Roller": 50
        }
        
        self.bf_defect_thresholds = {
            "Damage": 50,
            "Rust": 50,
            "Dent": 50,
            "Roller": 50
        }
        
        # Initialize model confidence thresholds
        self.od_conf_threshold = 0.25
        self.bf_conf_threshold = 0.25
        
        # Show login page
        self.show_login_page()

    def center_window(self):
        screen_width = self.winfo_screenwidth()
        screen_height = self.winfo_screenheight()
        x = (screen_width - 1280) // 2
        y = (screen_height - 800) // 2
        self.geometry(f"1280x800+{x}+{y}")
    
    def initialize_system(self):
        """Initialize all system components and shared memory"""
        self.RACK = 0
        self.PLC_IP = "172.17.8.17" 
        self.SLOT = 1
        self.DB_NUMBER = 86
        
        # Initialize database storage (CSV removed)
        initialize_bigface_database()
        initialize_od_database()

        print("Loading YOLO models...")
        # Store model paths for backend processes
        self.model_bigface_path = r"C:\Users\NBC\Downloads\head train 12 - 4 39 PM.pt"
        self.model_od_path = r"C:\Users\NBC\Desktop\WELVISION-Project\FEBRUARY-13-ENDGAME\mainsrc\NewModels\march_20.pt"
        
        # Load models for frontend use (these are not passed to backend)
        self.model_bigface = YOLO(self.model_bigface_path)
        self.model_od = YOLO(self.model_od_path)

        # Move models to GPU
        self.model_bigface.to('cuda')
        self.model_od.to('cuda')

        # Frame shape configuration
        self.frame_shape = (960, 1280, 3)

        # Multiprocessing setup
        self.manager = Manager()
        self.shared_data = self.manager.dict()
        
        # Initialize shared data with confidence thresholds
        self.shared_data['bigface'] = False
        self.shared_data['od'] = False
        self.shared_data['bigface_presence'] = False
        self.shared_data['od_presence'] = False
        self.shared_data['od_conf_threshold'] = self.od_conf_threshold
        self.shared_data['bf_conf_threshold'] = self.bf_conf_threshold
        
        # Initialize inspection counters
        self.shared_data['total_inspected'] = 0
        self.shared_data['bf_accepted'] = 0
        self.shared_data['bf_rejected'] = 0
        self.shared_data['od_accepted'] = 0
        self.shared_data['od_rejected'] = 0

        # Communication queues
        self.command_queue = Queue()
        self.roller_queue_od = Queue()
        self.roller_queue_bigface = Queue()

        # Counters and data structures
        self.proximity_count_od = Value('i', 0)
        self.proximity_count_bigface = Value('i', 0)
        self.roller_data_od = self.manager.dict()
        self.roller_updation_dict = self.manager.dict()
        
        # 🔧 MISSING SHARED DATA STRUCTURES FOR BACKEND PROCESSES
        self.head_bf_shared_data = self.manager.dict()  # For head classification + BF detection
        self.employee_id = "default_user"  # Default employee ID

        # Shared memory for frames
        self.shared_frame_bigface = Array('B', np.zeros(self.frame_shape, dtype=np.uint8).flatten())
        self.shared_frame_od = Array('B', np.zeros(self.frame_shape, dtype=np.uint8).flatten())

        # Shared memory for annotated frames (for display)
        self.shared_annotated_bigface = Array('B', np.zeros(self.frame_shape, dtype=np.uint8).flatten())
        self.shared_annotated_od = Array('B', np.zeros(self.frame_shape, dtype=np.uint8).flatten())

        # Locks for thread safety
        self.frame_lock_bigface = Lock()
        self.frame_lock_od = Lock()
        self.annotated_frame_lock_bigface = Lock()
        self.annotated_frame_lock_od = Lock()
        self.queue_lock = Lock()

        print("✅ System initialization complete")

    def create_processes(self):
        """Create all backend processes but do not start them."""
        # PLC communication process
        self.plc_process = Process(
            target=plc_communication,
            args=(self.PLC_IP, self.RACK, self.SLOT, self.DB_NUMBER, self.shared_data, self.command_queue),
            daemon=False,  # Prevent auto-start
            name="PLC_Communication"
        )

        # Backend processes for camera capture and processing
        # Note: Added names for better identification
        self.processes = [
            Process(target=capture_frames_bigface, 
                   args=(self.shared_frame_bigface, self.frame_lock_bigface, self.frame_shape, self.shared_data), 
                   daemon=False, name="BF_Capture"),
            Process(target=process_rollers_head_classification, 
                   args=(self.head_bf_shared_data, self.shared_frame_bigface, self.frame_lock_bigface, 
                         self.frame_shape, self.shared_data), 
                   daemon=False, name="Head_Classification"),
            Process(target=process_rollers_bigface, 
                   args=(self.head_bf_shared_data, self.shared_frame_bigface, self.frame_lock_bigface, 
                         self.roller_queue_bigface, self.model_bigface_path, self.proximity_count_bigface, 
                         self.roller_updation_dict, self.queue_lock, self.shared_data, self.frame_shape, 
                         self.shared_annotated_bigface, self.annotated_frame_lock_bigface, self.employee_id), 
                   daemon=False, name="BF_Inference"),
            Process(target=handle_slot_control_bigface, 
                   args=(self.roller_queue_bigface, self.shared_data, self.command_queue), 
                   daemon=False, name="BF_SlotControl"),
            Process(target=capture_frames_od, 
                   args=(self.shared_frame_od, self.frame_lock_od, self.frame_shape, self.shared_data), 
                   daemon=False, name="OD_Capture"),
            Process(target=process_frames_od, 
                   args=(self.shared_frame_od, self.frame_lock_od, self.roller_queue_od, self.queue_lock, 
                         self.shared_data, self.frame_shape, self.roller_updation_dict, self.shared_annotated_od, 
                         self.annotated_frame_lock_od, self.employee_id, self.model_od_path), 
                   daemon=False, name="OD_Inference"),
            Process(target=handle_slot_control_od, 
                   args=(self.roller_queue_od, self.shared_data, self.command_queue), 
                   daemon=False, name="OD_SlotControl")
        ]
        print("✅ All processes created (not started).")

    def start_inspection(self):
        """Start the inspection process with all backend components"""
        if self.inspection_running:
            print("Inspection is already running!")
            return

        try:
            print("🚀 Starting inspection...")
            
            # Initialize system if not already done
            if not hasattr(self, 'shared_data'):
                self.initialize_system()
            
            # Create processes if they don't exist
            if not self.processes and self.plc_process is None:
                self.create_processes()
            
            # Start PLC process first
            if self.plc_process and not self.plc_process.is_alive():
                self.plc_process.start()
                print("✅ PLC process started")

            # Start all backend processes
            for process in self.processes:
                if not process.is_alive():
                    process.start()
                    print(f"✅ Process started: {process.name}")

            # Update UI state
            self.inspection_running = True
            if hasattr(self, 'start_button'): self.start_button.config(state=tk.DISABLED)
            if hasattr(self, 'stop_button'): self.stop_button.config(state=tk.NORMAL)
            
            # self.start_camera_feeds() # Keep camera feeds tied to UI button
            
            print("✅ Inspection started successfully")
            
        except Exception as e:
            print(f"❌ Error starting inspection: {e}")
            messagebox.showerror("Error", f"Failed to start inspection: {e}")
            self.stop_inspection()

    def stop_inspection(self):
        """Stop all running processes and cleanup"""
        if not self.inspection_running:
            print("Inspection is not running.")
            return

        try:
            print("🛑 Stopping inspection...")
            
            # Turn off PLC lights
            self.cleanup_plc_lights()
            
            # Stop camera feeds
            self.camera_running = False
            
            # Stop and clean up PLC process
            if self.plc_process and self.plc_process.is_alive():
                self.plc_process.terminate()
                self.plc_process.join(timeout=2)
                if self.plc_process.is_alive():
                    self.plc_process.kill()
                self.plc_process = None
                print("✅ PLC process stopped")

            # Stop and clean up all backend processes
            for i, process in enumerate(self.processes):
                if process.is_alive():
                    process.terminate()
                    process.join(timeout=2)
                    if process.is_alive():
                        process.kill()
                    print(f"✅ Process {i+1} stopped")

            self.processes = []  # Clear the process list

            # Update UI state
            self.inspection_running = False
            if hasattr(self, 'start_button'): self.start_button.config(state=tk.NORMAL)
            if hasattr(self, 'stop_button'): self.stop_button.config(state=tk.DISABLED)
            
            print("✅ Inspection stopped successfully")
            
        except Exception as e:
            print(f"❌ Error stopping inspection: {e}")
            messagebox.showerror("Error", f"Failed to stop inspection properly: {e}")

    def cleanup_plc_lights(self):
        """Turn off PLC lights during shutdown"""
        try:
            plc_client = snap7.client.Client()
            plc_client.connect(self.PLC_IP, self.RACK, self.SLOT)
            
            data = plc_client.read_area(Areas.DB, self.DB_NUMBER, 0, 2)
            set_bool(data, byte_index=1, bool_index=6, value=False)  # Turn off lights
            set_bool(data, byte_index=1, bool_index=7, value=False)  # Turn off ready signal
            plc_client.write_area(Areas.DB, self.DB_NUMBER, 0, data)
            
            plc_client.disconnect()
            print("✅ PLC lights turned off")
            
        except Exception as e:
            print(f"⚠️ Warning: Could not turn off PLC lights: {e}")

    def update_model_confidence(self):
        """Update model confidence thresholds in real-time"""
        if not hasattr(self, 'inspection_running') or not self.inspection_running:
            return
        
        # Update shared data with new confidence values
        if hasattr(self, 'shared_data'):
            self.shared_data['od_conf_threshold'] = self.od_conf_threshold
            self.shared_data['bf_conf_threshold'] = self.bf_conf_threshold
            
        print(f"🔧 Updated model confidence: OD={self.od_conf_threshold:.2f}, BF={self.bf_conf_threshold:.2f}")

    def update_threshold(self, val, value_label, defect, is_od):
        """Update threshold value display and store the value"""
        try:
            int_val = int(float(val))
            value_label.config(text=f"{int_val}%")
            
            # Store the threshold value
            if is_od:
                if defect in self.od_defect_thresholds:
                    self.od_defect_thresholds[defect] = int_val
            else:
                if defect in self.bf_defect_thresholds:
                    self.bf_defect_thresholds[defect] = int_val
                    
        except (ValueError, TypeError) as e:
            print(f"Error updating threshold for {defect}: {e}")

    # [Previous GUI setup methods remain the same]
    def show_login_page(self):
        # Clear any existing widgets
        for widget in self.winfo_children():
            widget.destroy()
        
        # Create login frame with black background
        login_frame = tk.Frame(self, bg="black", width=500, height=600)
        login_frame.place(relx=0.5, rely=0.5, anchor=tk.CENTER)
        
        # Logo
        logo_label = tk.Label(login_frame, text="WELVISION", font=("Arial", 32, "bold"), fg="white", bg="black")
        logo_label.pack(pady=(0, 20))
        
        # Subtitle
        subtitle_label = tk.Label(login_frame, text="Please sign in to continue", font=("Arial", 14), fg="white", bg="black")
        subtitle_label.pack(pady=(0, 30))
        
        # Role selection
        role_frame = tk.Frame(login_frame, bg="black")
        role_frame.pack(pady=(0, 20))
        
        self.role_var = tk.StringVar(value="User")
        
        user_rb = tk.Radiobutton(role_frame, text="User", variable=self.role_var, value="User", 
                                font=("Arial", 12), fg="white", bg="black", selectcolor="black")
        admin_rb = tk.Radiobutton(role_frame, text="Admin", variable=self.role_var, value="Admin", 
                                 font=("Arial", 12), fg="white", bg="black", selectcolor="black")
        super_admin_rb = tk.Radiobutton(role_frame, text="Super Admin", variable=self.role_var, value="Super Admin", 
                                       font=("Arial", 12), fg="white", bg="black", selectcolor="black")
        
        user_rb.pack(side=tk.LEFT, padx=10)
        admin_rb.pack(side=tk.LEFT, padx=10)
        super_admin_rb.pack(side=tk.LEFT, padx=10)
        
        # Email
        email_label = tk.Label(login_frame, text="Email", font=("Arial", 12), fg="white", bg="black", anchor="w")
        email_label.pack(fill="x", pady=(0, 5))
        
        self.email_entry = tk.Entry(login_frame, font=("Arial", 12), width=40)
        self.email_entry.pack(pady=(0, 15), ipady=8)
        
        # Password
        password_label = tk.Label(login_frame, text="Password", font=("Arial", 12), fg="white", bg="black", anchor="w")
        password_label.pack(fill="x", pady=(0, 5))
        
        self.password_entry = tk.Entry(login_frame, font=("Arial", 12), width=40, show="*")
        self.password_entry.pack(pady=(0, 30), ipady=8)
        
        # Sign in button
        sign_in_button = tk.Button(login_frame, text="Sign In", font=("Arial", 12, "bold"), 
                                  bg="#007bff", fg="white", width=20, height=2, 
                                  command=self.authenticate)
        sign_in_button.pack(pady=10)
        
        # Bind Enter key to authenticate
        self.bind("<Return>", lambda event: self.authenticate())
    
    def authenticate(self):
        email = self.email_entry.get().strip()
        password = self.password_entry.get().strip()
        role = self.role_var.get()
        
        if email in users and users[email]["password"] == password and users[email]["role"] == role:
            self.current_user = email
            self.current_role = role
            self.show_main_interface()
        else:
            messagebox.showerror("Login Failed", "Invalid email, password, or role.")

    def show_main_interface(self):
        # Initialize system before showing interface
        self.initialize_system()
        
        # Clear any existing widgets
        for widget in self.winfo_children():
            widget.destroy()
        
        # Create main frame
        main_frame = tk.Frame(self, bg="#0a2158")
        main_frame.pack(fill=tk.BOTH, expand=True)
        
        # Create header
        header_frame = tk.Frame(main_frame, bg="#0a2158", height=50)
        header_frame.pack(fill=tk.X)
        
        # Logo in header
        logo_label = tk.Label(header_frame, text="WELVISION", font=("Arial", 18, "bold"), fg="white", bg="#0a2158")
        logo_label.pack(side=tk.LEFT, padx=20, pady=5)
        
        # User info
        user_label = tk.Label(header_frame, text=f"{self.current_role}: {self.current_user}", 
                             font=("Arial", 12), fg="white", bg="#0a2158")
        user_label.pack(side=tk.RIGHT, padx=20, pady=5)
        
        # Logout button
        logout_button = tk.Button(header_frame, text="Logout", font=("Arial", 10), 
                                 command=self.show_login_page)
        logout_button.pack(side=tk.RIGHT, padx=10, pady=5)
        
        # Create tabs with custom style
        style = ttk.Style()
        style.theme_use('default')
        style.configure('TNotebook.Tab', background="#0a2158", foreground="white", 
                       font=('Arial', 12, 'bold'), padding=[20, 10], borderwidth=0)
        style.map('TNotebook.Tab', background=[('selected', '#1a3168')], 
                 foreground=[('selected', 'white')])
        style.configure('TNotebook', background="#0a2158", borderwidth=0)
        
        tab_control = ttk.Notebook(main_frame)
        
        inference_tab = tk.Frame(tab_control, bg="#0a2158")
        statistics_tab = tk.Frame(tab_control, bg="#0a2158")
        settings_tab = tk.Frame(tab_control, bg="#0a2158")
        
        tab_control.add(inference_tab, text="Inference")
        tab_control.add(statistics_tab, text="Statistics")
        tab_control.add(settings_tab, text="Settings")
        
        tab_control.pack(fill=tk.BOTH, expand=True, padx=10, pady=5)
        
        # Configure tabs
        self.setup_inference_tab(inference_tab)
        self.setup_statistics_tab(statistics_tab)
        self.setup_settings_tab(settings_tab)
        
        # Start updating statistics
        self.update_statistics()

    def setup_inference_tab(self, parent):
        # Create frames for camera feeds
        camera_frame = tk.Frame(parent, bg="#0a2158")
        camera_frame.pack(fill=tk.BOTH, expand=False, padx=5, pady=10)
        
        # OD Camera frame
        od_frame = tk.LabelFrame(camera_frame, text="Camera 1 - OD", font=("Arial", 12, "bold"), 
                                fg="white", bg="#0a2158", bd=2)
        od_frame.grid(row=0, column=0, padx=10, pady=5, sticky="nsew")
        
        self.od_canvas = tk.Canvas(od_frame, bg="black", width=400, height=250)
        self.od_canvas.pack(padx=10, pady=5)
        
        # BIG FACE Camera frame
        bf_frame = tk.LabelFrame(camera_frame, text="Camera 2 - BIG FACE", font=("Arial", 12, "bold"), 
                                fg="white", bg="#0a2158", bd=2)
        bf_frame.grid(row=0, column=1, padx=10, pady=5, sticky="nsew")
        
        self.bf_canvas = tk.Canvas(bf_frame, bg="black", width=400, height=250)
        self.bf_canvas.pack(padx=10, pady=5)
        
        # Configure grid weights
        camera_frame.grid_columnconfigure(0, weight=1)
        camera_frame.grid_columnconfigure(1, weight=1)
        camera_frame.grid_rowconfigure(0, weight=1)
        
        # Control buttons frame
        control_buttons_frame = tk.Frame(parent, bg="#0a2158")
        control_buttons_frame.pack(fill=tk.X, padx=5, pady=15)
        
        self.start_button = tk.Button(control_buttons_frame, text="Start Inspection", font=("Arial", 12, "bold"), 
                                    bg="#28a745", fg="white", width=15, height=2, 
                                    command=self.start_inspection)
        self.start_button.pack(side=tk.LEFT, padx=20, pady=5)
        
        self.stop_button = tk.Button(control_buttons_frame, text="Stop Inspection", font=("Arial", 12, "bold"), 
                                    bg="#dc3545", fg="white", width=15, height=2, 
                                    command=self.stop_inspection, state=tk.DISABLED)
        self.stop_button.pack(side=tk.LEFT, padx=20, pady=5)

    def start_camera_feeds(self):
        """Start camera feed display threads"""
        self.camera_running = True
        
        # Start OD camera display thread
        self.od_thread = threading.Thread(target=self.update_od_camera, daemon=True)
        self.od_thread.start()
        
        # Start BF camera display thread
        self.bf_thread = threading.Thread(target=self.update_bf_camera, daemon=True)
        self.bf_thread.start()
        
        print("✅ Camera feed display started")
    
    def update_od_camera(self):
        """Update OD camera display with processed frames"""
        while self.camera_running and self.inspection_running:
            try:
                # Get annotated frame from shared memory
                with self.annotated_frame_lock_od:
                    np_frame = np.frombuffer(self.shared_annotated_od.get_obj(), dtype=np.uint8).reshape(self.frame_shape)
                    frame = np_frame.copy()

                # Resize frame for display
                resized_frame = cv2.resize(frame, (400, 250))
                
                # Convert to Tkinter format
                img = PIL.Image.fromarray(cv2.cvtColor(resized_frame, cv2.COLOR_BGR2RGB))
                imgtk = PIL.ImageTk.PhotoImage(image=img)

                # Update canvas
                self.od_canvas.delete("all")
                self.od_canvas.create_image(0, 0, anchor=tk.NW, image=imgtk)
                self.od_canvas.image = imgtk  # Keep a reference

            except Exception as e:
                print(f"Error updating OD camera: {e}")
                
            time.sleep(0.03)  # ~30 FPS

    def update_bf_camera(self):
        """Update BigFace camera display with processed frames"""
        while self.camera_running and self.inspection_running:
            try:
                # Get annotated frame from shared memory
                with self.annotated_frame_lock_bigface:
                    np_frame = np.frombuffer(self.shared_annotated_bigface.get_obj(), dtype=np.uint8).reshape(self.frame_shape)
                    frame = np_frame.copy()

                # Resize frame for display
                resized_frame = cv2.resize(frame, (400, 250))
                
                # Convert to Tkinter format
                img = PIL.Image.fromarray(cv2.cvtColor(resized_frame, cv2.COLOR_BGR2RGB))
                imgtk = PIL.ImageTk.PhotoImage(image=img)

                # Update canvas
                self.bf_canvas.delete("all")
                self.bf_canvas.create_image(0, 0, anchor=tk.NW, image=imgtk)
                self.bf_canvas.image = imgtk  # Keep a reference

            except Exception as e:
                print(f"Error updating BF camera: {e}")
                
            time.sleep(0.03)  # ~30 FPS

    def setup_settings_tab(self, parent):
        """Setup settings tab with model confidence controls"""
        settings_container = tk.Frame(parent, bg="#0a2158")
        settings_container.pack(fill=tk.BOTH, expand=True, padx=20, pady=20)
        
        title_label = tk.Label(settings_container, text="Model Confidence Settings", 
                               font=("Arial", 18, "bold"), fg="white", bg="#0a2158")
        title_label.pack(pady=(0, 20))
        
        # Model confidence section
        conf_frame = tk.LabelFrame(settings_container, text="Model Confidence Thresholds", 
                                   font=("Arial", 14, "bold"), fg="white", bg="#0a2158", bd=2)
        conf_frame.pack(fill=tk.X, padx=10, pady=10)
        
        # OD Model Confidence
        od_conf_frame = tk.Frame(conf_frame, bg="#0a2158", pady=10)
        od_conf_frame.pack(fill=tk.X, padx=10)
        
        od_conf_label = tk.Label(od_conf_frame, text="OD Model Confidence", font=("Arial", 12), 
                                 fg="white", bg="#0a2158", width=20, anchor="w")
        od_conf_label.pack(side=tk.LEFT, padx=10)
        
        self.od_conf_slider_value = tk.DoubleVar(value=self.od_conf_threshold * 100)
        od_conf_slider = ttk.Scale(od_conf_frame, from_=1, to=100, orient=tk.HORIZONTAL, 
                                   length=300, variable=self.od_conf_slider_value)
        od_conf_slider.pack(side=tk.LEFT, padx=10, fill=tk.X, expand=True)
        
        self.od_conf_value_label = tk.Label(od_conf_frame, text=f"{int(self.od_conf_threshold * 100)}%", 
                                            font=("Arial", 12), fg="white", bg="#0a2158", width=5)
        self.od_conf_value_label.pack(side=tk.LEFT, padx=10)
        
        def update_od_conf_label(val):
            self.od_conf_value_label.config(text=f"{int(float(val))}%")
            self.od_conf_threshold = float(val) / 100
            if hasattr(self, 'inspection_running') and self.inspection_running:
                self.update_model_confidence()
        
        od_conf_slider.config(command=update_od_conf_label)
        
        # Add click-to-position functionality for OD confidence slider
        def on_od_slider_click(event):
            # Get the slider's actual width and position
            slider_width = od_conf_slider.winfo_width()
            click_x = event.x
            
            # Calculate the percentage based on click position
            # Account for the slider's padding/margins
            padding = 10  # Approximate padding on each side
            effective_width = slider_width - (2 * padding)
            effective_click_x = max(0, min(click_x - padding, effective_width))
            
            # Calculate the new value (1-100 range)
            percentage = effective_click_x / effective_width
            new_value = 1 + (percentage * 99)  # Scale from 1 to 100
            
            # Set the slider to the new value
            self.od_conf_slider_value.set(new_value)
            update_od_conf_label(new_value)
        
        od_conf_slider.bind("<Button-1>", on_od_slider_click)
        
        # BigFace Model Confidence
        bf_conf_frame = tk.Frame(conf_frame, bg="#0a2158", pady=10)
        bf_conf_frame.pack(fill=tk.X, padx=10)
        
        bf_conf_label = tk.Label(bf_conf_frame, text="Bigface Model Confidence", font=("Arial", 12), 
                                 fg="white", bg="#0a2158", width=20, anchor="w")
        bf_conf_label.pack(side=tk.LEFT, padx=10)
        
        self.bf_conf_slider_value = tk.DoubleVar(value=self.bf_conf_threshold * 100)
        bf_conf_slider = ttk.Scale(bf_conf_frame, from_=1, to=100, orient=tk.HORIZONTAL, 
                                   length=300, variable=self.bf_conf_slider_value)
        bf_conf_slider.pack(side=tk.LEFT, padx=10, fill=tk.X, expand=True)
        
        self.bf_conf_value_label = tk.Label(bf_conf_frame, text=f"{int(self.bf_conf_threshold * 100)}%", 
                                            font=("Arial", 12), fg="white", bg="#0a2158", width=5)
        self.bf_conf_value_label.pack(side=tk.LEFT, padx=10)
        
        def update_bf_conf_label(val):
            self.bf_conf_value_label.config(text=f"{int(float(val))}%")
            self.bf_conf_threshold = float(val) / 100
            if hasattr(self, 'inspection_running') and self.inspection_running:
                self.update_model_confidence()
        
        bf_conf_slider.config(command=update_bf_conf_label)
        
        # Add click-to-position functionality for BF confidence slider
        def on_bf_slider_click(event):
            # Get the slider's actual width and position
            slider_width = bf_conf_slider.winfo_width()
            click_x = event.x
            
            # Calculate the percentage based on click position
            # Account for the slider's padding/margins
            padding = 10  # Approximate padding on each side
            effective_width = slider_width - (2 * padding)
            effective_click_x = max(0, min(click_x - padding, effective_width))
            
            # Calculate the new value (1-100 range)
            percentage = effective_click_x / effective_width
            new_value = 1 + (percentage * 99)  # Scale from 1 to 100
            
            # Set the slider to the new value
            self.bf_conf_slider_value.set(new_value)
            update_bf_conf_label(new_value)
        
        bf_conf_slider.bind("<Button-1>", on_bf_slider_click)
        
        # Save button
        save_button = tk.Button(settings_container, text="Save Settings", font=("Arial", 12, "bold"),
                                bg="#28a745", fg="white", command=self.save_thresholds)
        save_button.pack(pady=20)

    def save_thresholds(self):
        """Save current threshold settings"""
        self.od_conf_threshold = float(self.od_conf_slider_value.get()) / 100
        self.bf_conf_threshold = float(self.bf_conf_slider_value.get()) / 100
        
        if hasattr(self, 'shared_data'):
            self.shared_data['od_conf_threshold'] = self.od_conf_threshold
            self.shared_data['bf_conf_threshold'] = self.bf_conf_threshold
        
        if hasattr(self, 'inspection_running') and self.inspection_running:
            self.update_model_confidence()

        messagebox.showinfo("Settings Saved", "Model confidence settings have been saved successfully.")
        print(f"✅ Settings saved: OD={self.od_conf_threshold:.2f}, BF={self.bf_conf_threshold:.2f}")

    def setup_statistics_tab(self, parent):
        """Setup basic statistics display"""
        stats_container = tk.Frame(parent, bg="#0a2158")
        stats_container.pack(fill=tk.BOTH, expand=True, padx=20, pady=20)
        
        title_label = tk.Label(stats_container, text="Inspection Statistics", font=("Arial", 24, "bold"), 
                              fg="white", bg="#0a2158")
        title_label.pack(pady=(0, 30))
        
        # Placeholder for statistics - implement based on your needs
        placeholder_label = tk.Label(stats_container, text="Statistics will be displayed here during inspection", 
                                    font=("Arial", 14), fg="white", bg="#0a2158")
        placeholder_label.pack(pady=50)

    def update_statistics(self):
        """Update statistics display"""
        # Implement statistics updates as needed
        self.after(1000, self.update_statistics)

    def create_slider(self, parent, label_text, min_val, max_val, default_val, row, is_od=True):
        """Create threshold slider"""
        frame = tk.Frame(parent, bg="#0a2158")
        frame.grid(row=row, column=0, sticky="ew", padx=10, pady=5)

        label = tk.Label(frame, text=label_text, font=("Arial", 10), fg="white", bg="#0a2158", width=20, anchor="w")
        label.pack(side=tk.LEFT, padx=5)

        slider = ttk.Scale(frame, from_=min_val, to=max_val, orient=tk.HORIZONTAL, length=200)
        slider.set(default_val)  
        slider.pack(side=tk.LEFT, fill=tk.X, expand=True, padx=5)

        value_label = tk.Label(frame, text=f"{default_val}%", font=("Arial", 10), fg="white", bg="#0a2158", width=5)
        value_label.pack(side=tk.RIGHT, padx=5)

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

    def create_stat_label(self, parent, label_text, var, row):
        """Create statistics label"""
        frame = tk.Frame(parent, bg="#0a2158")
        frame.grid(row=row, column=0, sticky="ew", padx=10, pady=5)
        
        label = tk.Label(frame, text=label_text, font=("Arial", 10), fg="white", bg="#0a2158", width=20, anchor="w")
        label.pack(side=tk.LEFT, padx=5)
        
        value_label = tk.Label(frame, textvariable=var, font=("Arial", 10, "bold"), fg="white", bg="#0a2158", width=10)
        value_label.pack(side=tk.LEFT, padx=5)

    def on_closing(self):
        """Handle application closing"""
        print("🔄 Shutting down application...")
        
        # Stop inspection if running
        if self.inspection_running:
            self.stop_inspection()
        
        # Stop camera feeds
        self.camera_running = False
        
        # Wait a moment for threads to finish
        time.sleep(0.5)
        
        # Destroy the application
        self.destroy()
        print("✅ Application closed")


if __name__ == "__main__":
    app = WelVisionApp()
    app.protocol("WM_DELETE_WINDOW", app.on_closing)
    app.mainloop() 