import tkinter as tk
import tkinter.ttk as ttk
import numpy as np
import cv2
import PIL.Image, PIL.ImageTk
from PIL import ImageDraw, ImageFont
import threading
import time
from ultralytics import YOLO
import os
import random
import glob
import tkinter.messagebox as messagebox
from multiprocessing import Process, Array, Lock
from backend import capture_frames_od, capture_frames_bigface, filter_detections, annotate_detections  # late import to avoid circular issues
from config import FRAME_SHAPE
from snap7.util import set_bool
from snap7.type import Areas
from config import *
from datetime import datetime
import tkinter.messagebox as messagebox


class ModelPreviewTab:
    def __init__(self, parent, app_instance):
        self.parent = parent
        self.app = app_instance
        
        # === DESKTOP ROOT PATH CONFIGURATION ===
        # Set up root path for all saving operations
        self.desktop_root_path = self.get_desktop_root_path()
        print(f"📁 Desktop root path configured: {self.desktop_root_path}")
        
        # Initialize capture directories using folder structure manager
        try:
            from folder_structure_manager import FolderStructureManager
            folder_manager = FolderStructureManager(self.desktop_root_path)
            folder_manager.create_all_folders()
            
            # Use structured folder paths for model preview
            self.capture_bf_folder = folder_manager.get_folder_path('model_preview', 'bf_preview')
            self.capture_od_folder = folder_manager.get_folder_path('model_preview', 'od_preview')
            print(f"📁 Using structured model preview folders:")
            print(f"   BF: {self.capture_bf_folder}")
            print(f"   OD: {self.capture_od_folder}")
        except ImportError:
            # Fallback to original folder names if folder structure manager not available
            self.capture_bf_folder = os.path.join(self.desktop_root_path, "model_preview_bf")
            self.capture_od_folder = os.path.join(self.desktop_root_path, "model_preview_od")
            self.create_capture_directories()
        except Exception as e:
            print(f"⚠️ Error setting up structured folders: {e}")
            # Fallback to original folder names with desktop root
            self.capture_bf_folder = os.path.join(self.desktop_root_path, "model_preview_bf")
            self.capture_od_folder = os.path.join(self.desktop_root_path, "model_preview_od")
            self.create_capture_directories()
        
        # Current frame storage for capture (multiple formats for reliability)
        self.current_bf_frame = None          # OpenCV format (BGR)
        self.current_od_frame = None          # OpenCV format (BGR) 
        self.current_bf_pil_image = None      # PIL format (RGB)
        self.current_od_pil_image = None      # PIL format (RGB)
        
        self.preview_running = False
        
        # Initialize webcam variables
        self.bf_camera = None
        self.od_camera = None
        self.available_cameras = []
        
        # Camera selection checkboxes
        self.od_camera_enabled = tk.BooleanVar(value=True)  # Default OD enabled
        self.bf_camera_enabled = tk.BooleanVar(value=True)  # Default BF enabled
        self.both_cameras_enabled = tk.BooleanVar(value=False)  # Default both disabled
        
        # Preview model variables
        self.loaded_preview_od_model = None
        self.loaded_preview_bf_model = None
        self.current_preview_od_model_path = None
        self.current_preview_bf_model_path = None
        
        # === ENHANCED FRAME RESIZING CONFIGURATION ===
        # Configuration options for frame processing behavior
        self.preserve_aspect_ratio = False  # Changed to False for direct resize (zoomed-out effect)
        self.use_high_quality_interpolation = True  # High quality vs fast interpolation
        self.debug_frame_processing = False  # Enable debug output for frame processing
        
        # === MULTIPLE FRAME SIZING MODES ===
        # Available sizing modes for optimal canvas utilization
        self.frame_sizing_mode = "direct_resize"  # Default mode
        self.available_sizing_modes = {
            "direct_resize": "Direct Resize (100% canvas fill)",
            "aspect_ratio": "Aspect Ratio Preserving (with padding)",
            "fit_width": "Fit Width (fill width, maintain aspect)",
            "fit_height": "Fit Height (fill height, maintain aspect)", 
            "center_crop": "Center Crop (fill canvas, crop edges)",
            "zoom_150": "Zoom 150% (1.5x magnification)",
            "zoom_125": "Zoom 125% (1.25x magnification)",
            "zoom_75": "Zoom 75% (0.75x reduction)",
            "custom_scale": "Custom Scale (configurable factor)"
        }
        self.custom_scale_factor = 1.0  # For custom scaling mode
        
        # Frame compression settings
        self.compression_mode = "smart_fit"  # "smart_fit", "fill_canvas", "preserve_quality"
        self.compression_quality = "high"    # "high", "medium", "fast"
        
        # Frame processing counters
        self._frame_count = 0
        
        self.detect_available_cameras()
        
        # Initialize model variables
        self.loaded_od_model = None
        self.loaded_bf_model = None
        self.current_od_model_path = None
        self.current_bf_model_path = None
        
        # Get optimal canvas dimensions based on monitor resolution
        self.canvas_width, self.canvas_height = self.get_optimal_canvas_dimensions()
        print(f"🖥️ Monitor-optimized canvas dimensions: {self.canvas_width}x{self.canvas_height}")
        
        self.setup_tab()
        
        # Initialize thresholds for the selected models on startup
        self.initialize_model_thresholds_on_startup()
        
        # List tracking processes spawned specifically for the preview session
        self.preview_spawned_processes = []
        
        # Initialize process and thread tracking
        self.preview_processes = []
        self.preview_threads = []
        
        # === Shared memory and synchronization primitives for preview processes ===
        frame_size = int(np.prod(FRAME_SHAPE))  # total number of elements per frame
        
        # Initialize shared memory arrays with zero values (avoids need for reset)
        self.shared_frame_bf_preview = Array('B', [0] * frame_size)  # Pre-initialized to zero
        self.frame_lock_bf_preview = Lock()
        self.shared_frame_od_preview = Array('B', [0] * frame_size)  # Pre-initialized to zero
        self.frame_lock_od_preview = Lock()
        
        print(f"📦 DEBUG: Shared memory initialized with {frame_size} bytes per frame (pre-zeroed)")
        
        # Debug tracking
        self.debug_preview = True
        self.start_count = 0
        self.stop_count = 0
        
        # === DEADLOCK PREVENTION ===
        # Operation lock to prevent simultaneous start/stop operations
        self._operation_in_progress = False
        
        # === CLICK DEBOUNCING ===
        # Prevent rapid clicking issues
        self._last_click_time = 0
        self._click_debounce_delay = 0.5  # 500ms minimum between clicks
        
        # Add threshold change tracking for live updates
        self.last_bf_thresholds = {}
        self.last_od_thresholds = {}
        self.threshold_update_flag = threading.Event()
        
        # === ENHANCED THRESHOLD BACKUP SYSTEM ===
        # Initialize the enhanced threshold backup and restore system
        try:
            from threshold_backup_system import ThresholdBackupSystem
            self.threshold_backup_system = ThresholdBackupSystem(self.app)
            print("✅ Enhanced threshold backup system initialized")
        except ImportError:
            print("⚠️ Enhanced threshold backup system not available, using legacy method")
            self.threshold_backup_system = None
            
        # === LEGACY THRESHOLD BACKUP SYSTEM (for fallback) ===
        # Store original threshold values when preview starts to allow restoration
        self.original_od_defect_thresholds = {}
        self.original_bf_defect_thresholds = {}
        self.original_od_conf_threshold = None
        self.original_bf_conf_threshold = None
        
        # Register this preview tab with the main app for threshold updates
        if hasattr(self.app, 'register_threshold_callback'):
            self.app.register_threshold_callback(self.on_threshold_changed)
        else:
            # Create the callback registration method if it doesn't exist
            if not hasattr(self.app, 'threshold_callbacks'):
                self.app.threshold_callbacks = []
            self.app.threshold_callbacks.append(self.on_threshold_changed)
    
    def setup_tab(self):
        # Create main container with scrollable capability
        main_container = tk.Frame(self.parent, bg="#0a2158")
        main_container.pack(fill=tk.BOTH, expand=True)
        
        # Create canvas and scrollbar for scrolling
        self.canvas = tk.Canvas(main_container, bg="#0a2158", highlightthickness=0)
        scrollbar = ttk.Scrollbar(main_container, orient="vertical", command=self.canvas.yview)
        scrollable_frame = tk.Frame(self.canvas, bg="#0a2158")
        
        # Configure scrollable frame to expand to canvas width
        def configure_scroll_region(event):
            self.canvas.configure(scrollregion=self.canvas.bbox("all"))
            canvas_width = event.width
            self.canvas.itemconfig(canvas_window, width=canvas_width)
        
        def configure_canvas(event):
            self.canvas.configure(scrollregion=self.canvas.bbox("all"))
        
        scrollable_frame.bind("<Configure>", configure_canvas)
        self.canvas.bind("<Configure>", configure_scroll_region)
        
        # Create window in canvas and store reference
        canvas_window = self.canvas.create_window((0, 0), window=scrollable_frame, anchor="nw")
        self.canvas.configure(yscrollcommand=scrollbar.set)
        
        # Pack canvas and scrollbar
        self.canvas.pack(side="left", fill="both", expand=True)
        scrollbar.pack(side="right", fill="y")
        
        # Enable mouse wheel scrolling
        def _on_mousewheel(event):
            self.canvas.yview_scroll(int(-1*(event.delta/120)), "units")
        
        def _bind_to_mousewheel(event):
            self.canvas.bind_all("<MouseWheel>", _on_mousewheel)
        
        def _unbind_from_mousewheel(event):
            self.canvas.unbind_all("<MouseWheel>")
        
        # Bind mouse wheel events when mouse enters/leaves the canvas
        self.canvas.bind('<Enter>', _bind_to_mousewheel)
        self.canvas.bind('<Leave>', _unbind_from_mousewheel)
        
        # Use scrollable_frame as the preview_container
        preview_container = scrollable_frame
        
        # Title Section
        title_frame = tk.Frame(preview_container, bg="#0a2158")
        title_frame.pack(fill=tk.X, padx=5, pady=(5, 15))
        
        title_label = tk.Label(title_frame, text="Settings - Real-time Inference", 
                              font=("Arial", 18, "bold"), fg="white", bg="#0a2158")
        title_label.pack()
        
        subtitle_label = tk.Label(title_frame, text="Live model predictions with shared camera feeds", 
                                 font=("Arial", 12), fg="lightgray", bg="#0a2158")
        subtitle_label.pack()
        
        # Control Panel
        control_frame = tk.LabelFrame(preview_container, text="Preview Controls", 
                                     font=("Arial", 12, "bold"), fg="white", bg="#0a2158", bd=2)
        control_frame.pack(fill=tk.X, padx=5, pady=(0, 15))
        
        # Model Selection Section
        model_selection_frame = tk.Frame(control_frame, bg="#0a2158")
        model_selection_frame.pack(pady=10, padx=10, fill=tk.X)
        
        # Create two columns for model selection
        model_selection_frame.grid_columnconfigure(0, weight=1)
        model_selection_frame.grid_columnconfigure(1, weight=1)
        
        # BigFace Model Selection (moved to first position)
        bf_model_frame = tk.LabelFrame(model_selection_frame, text="BigFace Model", 
                                      font=("Arial", 10, "bold"), fg="white", bg="#0a2158", bd=2)
        bf_model_frame.grid(row=0, column=0, padx=5, pady=5, sticky="ew")
        
        self.preview_bf_model_var = tk.StringVar()
        self.preview_bf_model_combo = ttk.Combobox(bf_model_frame, textvariable=self.preview_bf_model_var,
                                                  font=("Arial", 10), state="readonly", width=30)
        self.preview_bf_model_combo.pack(padx=10, pady=8)
        self.preview_bf_model_combo.bind("<<ComboboxSelected>>", self.on_preview_bf_model_changed)
        
        # OD Model Selection (moved to second position)
        od_model_frame = tk.LabelFrame(model_selection_frame, text="OD Model", 
                                      font=("Arial", 10, "bold"), fg="white", bg="#0a2158", bd=2)
        od_model_frame.grid(row=0, column=1, padx=5, pady=5, sticky="ew")
        
        self.preview_od_model_var = tk.StringVar()
        self.preview_od_model_combo = ttk.Combobox(od_model_frame, textvariable=self.preview_od_model_var,
                                                  font=("Arial", 10), state="readonly", width=30)
        self.preview_od_model_combo.pack(padx=10, pady=8)
        self.preview_od_model_combo.bind("<<ComboboxSelected>>", self.on_preview_od_model_changed)
        
        # Load available models into dropdowns
        self.load_preview_model_dropdowns()
        
        # Status and Info Section
        status_frame = tk.Frame(control_frame, bg="#0a2158")
        status_frame.pack(pady=5, padx=10, fill=tk.X)
        
        info_label = tk.Label(status_frame, text="ℹ️ Using shared frames from camera capture processes", 
                             font=("Arial", 10), fg="lightblue", bg="#0a2158")
        info_label.pack(side=tk.LEFT)
        
        # Refresh models button
        refresh_models_btn = tk.Button(status_frame, text="🔄 Refresh Models", 
                                     font=("Arial", 9), bg="#17a2b8", fg="white",
                                     relief="flat", padx=10, pady=3,
                                     command=self.load_preview_model_dropdowns)
        refresh_models_btn.pack(side=tk.RIGHT, padx=5)
        
        button_frame = tk.Frame(control_frame, bg="#0a2158")
        button_frame.pack(pady=10)
        
        self.start_preview_btn = tk.Button(button_frame, text="▶ Start Preview", 
                                          font=("Arial", 12, "bold"), bg="#28a745", fg="white",
                                          relief="flat", padx=20, pady=8,
                                          command=self.start_preview_with_loading)
        self.start_preview_btn.pack(side=tk.LEFT, padx=10)
        
        # Initialize loading functionality for start preview button
        from loading_spinner import LoadingButton
        self.start_preview_loading = LoadingButton(self.start_preview_btn, spinner_color="#ffffff")
        
        self.stop_preview_btn = tk.Button(button_frame, text="⏹ Stop Preview", 
                                         font=("Arial", 12, "bold"), bg="#dc3545", fg="white",
                                         relief="flat", padx=20, pady=8, state="disabled",
                                         command=self.stop_preview)
        self.stop_preview_btn.pack(side=tk.LEFT, padx=10)
        
        # Capture buttons
        self.capture_bf_btn = tk.Button(button_frame, text="📸 Capture BF", 
                                       font=("Arial", 12, "bold"), bg="#17a2b8", fg="white",
                                       relief="flat", padx=20, pady=8, state="disabled",
                                       command=self.capture_bf_frame)
        self.capture_bf_btn.pack(side=tk.LEFT, padx=10)
        
        self.capture_od_btn = tk.Button(button_frame, text="📸 Capture OD", 
                                       font=("Arial", 12, "bold"), bg="#17a2b8", fg="white",
                                       relief="flat", padx=20, pady=8, state="disabled",
                                       command=self.capture_od_frame)
        self.capture_od_btn.pack(side=tk.LEFT, padx=10)
        
        # Main content area: Camera Feeds with Predictions
        main_content = tk.Frame(preview_container, bg="#0a2158")
        main_content.pack(fill=tk.BOTH, expand=True, padx=5, pady=5)
        
        main_content.grid_rowconfigure(0, weight=1)
        main_content.grid_columnconfigure(0, weight=1)
        main_content.grid_columnconfigure(1, weight=1)
        
        # BF Feed with Predictions
        bf_container = tk.Frame(main_content, bg="#0a2158")
        bf_container.grid(row=0, column=0, padx=(0, 8), pady=5, sticky="nsew")
        
        # BF Prediction Status
        bf_status_frame = tk.Frame(bf_container, bg="#0a2158", height=40)
        bf_status_frame.pack(fill=tk.X, pady=(0, 3))
        bf_status_frame.pack_propagate(False)
        
        self.bf_prediction_status = tk.Label(bf_status_frame, text="● READY", 
                                            font=("Arial", 14, "bold"), fg="#ffc107", bg="#0a2158",
                                            relief="solid", bd=1, padx=15, pady=5)
        self.bf_prediction_status.pack()
        
        bf_feed_frame = tk.LabelFrame(bf_container, text="BF Feed - Live Predictions", 
                                     font=("Arial", 14, "bold"), fg="white", bg="#0a2158", 
                                     width=self.canvas_width + 20, height=self.canvas_height + 50)
        bf_feed_frame.pack(fill=tk.BOTH, expand=True)
        bf_feed_frame.pack_propagate(False)
        
        self.bf_preview_canvas = tk.Canvas(bf_feed_frame, width=self.canvas_width, height=self.canvas_height, bg="black", highlightthickness=0)
        self.bf_preview_canvas.pack(padx=1, pady=1, fill=tk.BOTH, expand=True)
        
        # OD Feed with Predictions
        od_container = tk.Frame(main_content, bg="#0a2158")
        od_container.grid(row=0, column=1, padx=(8, 8), pady=5, sticky="nsew")
        
        # OD Prediction Status
        od_status_frame = tk.Frame(od_container, bg="#0a2158", height=40)
        od_status_frame.pack(fill=tk.X, pady=(0, 3))
        od_status_frame.pack_propagate(False)
        
        self.od_prediction_status = tk.Label(od_status_frame, text="● READY", 
                                            font=("Arial", 14, "bold"), fg="#ffc107", bg="#0a2158",
                                            relief="solid", bd=1, padx=15, pady=5)
        self.od_prediction_status.pack()
        
        od_feed_frame = tk.LabelFrame(od_container, text="OD Feed - Live Predictions", 
                                     font=("Arial", 14, "bold"), fg="white", bg="#0a2158", 
                                     width=self.canvas_width + 20, height=self.canvas_height + 50)
        od_feed_frame.pack(fill=tk.BOTH, expand=True)
        od_feed_frame.pack_propagate(False)
        
        self.od_preview_canvas = tk.Canvas(od_feed_frame, width=self.canvas_width, height=self.canvas_height, bg="black", highlightthickness=0)
        self.od_preview_canvas.pack(padx=1, pady=1, fill=tk.BOTH, expand=True)
        
        # Threshold Settings Section
        threshold_frame = tk.LabelFrame(preview_container, text="Threshold Settings", 
                                      font=("Arial", 14, "bold"), fg="white", bg="#0a2158", bd=2)
        threshold_frame.pack(fill=tk.X, padx=5, pady=15)
        
        # Split into two columns for OD and BigFace Defect Thresholds
        top_frame = tk.Frame(threshold_frame, bg="#0a2158")
        top_frame.pack(fill=tk.BOTH, expand=True, pady=(0, 15))
        
        # Left Column: BigFace Defect Thresholds
        left_column = tk.Frame(top_frame, bg="#0a2158")
        left_column.pack(side=tk.LEFT, fill=tk.BOTH, expand=True, padx=(0, 2))
        
        bf_defect_frame = tk.LabelFrame(left_column, text="Big Face Defect Thresholds", 
                                      font=("Arial", 14, "bold"), fg="white", bg="#0a2158", bd=2)
        bf_defect_frame.pack(fill=tk.BOTH, expand=True, pady=5)
        
        # Store reference to BF defect frame for dynamic updates
        self.bf_defect_frame = bf_defect_frame
        
        # BigFace defect types
        bf_defect_types = ["Rust", "Dent", "Damage", "Roller"]
        for idx, defect in enumerate(bf_defect_types):
            current_value = self.app.bf_defect_thresholds.get(defect, 50)
            self.app.create_slider(bf_defect_frame, defect, 0, 100, current_value, row=idx, is_od=False)
        
        # Right Column: OD Defect Thresholds
        right_column = tk.Frame(top_frame, bg="#0a2158")
        right_column.pack(side=tk.RIGHT, fill=tk.BOTH, expand=True, padx=(2, 0))
        
        od_defect_frame = tk.LabelFrame(right_column, text="OD Defect Thresholds", 
                                      font=("Arial", 14, "bold"), fg="white", bg="#0a2158", bd=2)
        od_defect_frame.pack(fill=tk.BOTH, expand=True, pady=5)
        
        # Store reference to OD defect frame for dynamic updates
        self.od_defect_frame = od_defect_frame
        
        # OD defect types
        od_defect_types = ["Rust", "Dent", "Spherical Mark", "Damage", "Flat Line", "Damage on End", "Roller"]
        for idx, defect in enumerate(od_defect_types):
            current_value = self.app.od_defect_thresholds.get(defect, 50)
            self.app.create_slider(od_defect_frame, defect, 0, 100, current_value, row=idx, is_od=True)
        
        # Model Confidence Thresholds
        conf_frame = tk.LabelFrame(threshold_frame, text="Model Confidence Thresholds", 
                                 font=("Arial", 14, "bold"), fg="white", bg="#0a2158", bd=2)
        conf_frame.pack(fill=tk.X, pady=10)
        
        # BigFace Model Confidence
        bf_conf_frame = tk.Frame(conf_frame, bg="#0a2158", pady=8)
        bf_conf_frame.pack(fill=tk.X, padx=5)
        
        bf_conf_label = tk.Label(bf_conf_frame, text="BigFace Model Confidence", font=("Arial", 12), 
                               fg="white", bg="#0a2158", width=22, anchor="w")
        bf_conf_label.pack(side=tk.LEFT, padx=(5, 15))
        
        if not hasattr(self.app, 'bf_conf_threshold'):
            self.app.bf_conf_threshold = 0.25
        self.app.bf_conf_slider_value = tk.DoubleVar(value=self.app.bf_conf_threshold * 100)
        
        bf_conf_slider = ttk.Scale(bf_conf_frame, from_=1, to=100, orient=tk.HORIZONTAL, 
                                 length=400, variable=self.app.bf_conf_slider_value)
        bf_conf_slider.pack(side=tk.LEFT, padx=5, fill=tk.X, expand=True)
        
        self.app.bf_conf_value_label = tk.Label(bf_conf_frame, text=f"{int(self.app.bf_conf_threshold * 100)}%", 
                                            font=("Arial", 12, "bold"), fg="#ffc107", bg="#0a2158", width=6)
        self.app.bf_conf_value_label.pack(side=tk.LEFT, padx=(15, 5))
        
        def update_bf_conf_label(val):
            self.app.bf_conf_value_label.config(text=f"{int(float(val))}%")
            self.app.bf_conf_threshold = float(val) / 100
            
            # Update shared data for live preview inference (not database)
            if hasattr(self.app, 'shared_data'):
                self.app.shared_data['bf_conf_threshold'] = self.app.bf_conf_threshold
                print(f"🔧 ✅ LIVE PREVIEW UPDATE: BF confidence → {self.app.bf_conf_threshold:.3f} ({int(float(val))}%)")
                print(f"🚀 Preview feeds will use this value immediately!")
            
            # Update model confidence for preview if running
            if hasattr(self.app, 'inspection_running') and self.app.inspection_running:
                if hasattr(self.app, 'update_model_confidence'):
                    self.app.update_model_confidence()
            
            # Mark as having unsaved changes
            if hasattr(self.app, 'mark_settings_unsaved'):
                self.app.mark_settings_unsaved()
        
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
            self.app.bf_conf_slider_value.set(new_value)
            update_bf_conf_label(new_value)
        
        bf_conf_slider.bind("<Button-1>", on_bf_slider_click)
        
        # OD Model Confidence
        od_conf_frame = tk.Frame(conf_frame, bg="#0a2158", pady=8)
        od_conf_frame.pack(fill=tk.X, padx=5)
        
        od_conf_label = tk.Label(od_conf_frame, text="OD Model Confidence", font=("Arial", 12), 
                               fg="white", bg="#0a2158", width=22, anchor="w")
        od_conf_label.pack(side=tk.LEFT, padx=(5, 15))
        
        if not hasattr(self.app, 'od_conf_threshold'):
            self.app.od_conf_threshold = 0.25
        self.app.od_conf_slider_value = tk.DoubleVar(value=self.app.od_conf_threshold * 100)
        
        od_conf_slider = ttk.Scale(od_conf_frame, from_=1, to=100, orient=tk.HORIZONTAL, 
                                 length=400, variable=self.app.od_conf_slider_value)
        od_conf_slider.pack(side=tk.LEFT, padx=5, fill=tk.X, expand=True)
        
        self.app.od_conf_value_label = tk.Label(od_conf_frame, text=f"{int(self.app.od_conf_threshold * 100)}%", 
                                            font=("Arial", 12, "bold"), fg="#ffc107", bg="#0a2158", width=6)
        self.app.od_conf_value_label.pack(side=tk.LEFT, padx=(15, 5))
        
        def update_od_conf_label(val):
            self.app.od_conf_value_label.config(text=f"{int(float(val))}%")
            self.app.od_conf_threshold = float(val) / 100
            
            # Update shared data for live preview inference (not database)
            if hasattr(self.app, 'shared_data'):
                self.app.shared_data['od_conf_threshold'] = self.app.od_conf_threshold
                print(f"🔧 ✅ LIVE PREVIEW UPDATE: OD confidence → {self.app.od_conf_threshold:.3f} ({int(float(val))}%)")
                print(f"🚀 Preview feeds will use this value immediately!")
            
            # Update model confidence for preview if running
            if hasattr(self.app, 'inspection_running') and self.app.inspection_running:
                if hasattr(self.app, 'update_model_confidence'):
                    self.app.update_model_confidence()
            
            # Mark as having unsaved changes
            if hasattr(self.app, 'mark_settings_unsaved'):
                self.app.mark_settings_unsaved()
        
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
            self.app.od_conf_slider_value.set(new_value)
            update_od_conf_label(new_value)
        
        od_conf_slider.bind("<Button-1>", on_od_slider_click)
        
        # Save Button
        self.save_button = tk.Button(threshold_frame, text="Save Settings", font=("Arial", 12, "bold"),
                              bg="#28a745", fg="white", command=self.save_model_preview_settings)
        self.save_button.pack(pady=20)
        
        # Register the save button with the main app for visual feedback
        if hasattr(self.app, 'set_settings_save_button'):
            self.app.set_settings_save_button(self.save_button)
        
        # Unsaved changes tracking (now handled by main app)
        self.has_unsaved_changes = False
        
        # Initialize
        self.setup_preview_placeholders()
        
        # Load current threshold values
        if hasattr(self.app, 'od_defect_thresholds'):
            for defect, value in self.app.od_defect_thresholds.items():
                if hasattr(self.app, f'od_{defect.lower().replace(" ", "_")}_slider'):
                    slider = getattr(self.app, f'od_{defect.lower().replace(" ", "_")}_slider')
                    slider.set(value)
        
        if hasattr(self.app, 'bf_defect_thresholds'):
            for defect, value in self.app.bf_defect_thresholds.items():
                if hasattr(self.app, f'bf_{defect.lower().replace(" ", "_")}_slider'):
                    slider = getattr(self.app, f'bf_{defect.lower().replace(" ", "_")}_slider')
                    slider.set(value)
        
        print(f"🔧 Model Preview confidence sliders initialized - OD: {int(self.app.od_conf_threshold * 100)}%, BF: {int(self.app.bf_conf_threshold * 100)}%")
        
        # Load and apply saved confidence values to sliders
        self.load_saved_confidence_values()
        
        # Load thresholds from database
        self.load_thresholds_from_database()
    
    def create_compact_stat_label(self, parent, text, var, row):
        label = tk.Label(parent, text=text, font=("Arial", 9), fg="white", bg="#0a2158", anchor="w")
        label.grid(row=row, column=0, sticky="w", padx=5, pady=1)
        value_label = tk.Label(parent, textvariable=var, font=("Arial", 9, "bold"), fg="white", bg="#0a2158")
        value_label.grid(row=row, column=1, sticky="e", padx=5, pady=1)
        parent.grid_columnconfigure(0, weight=1)
        parent.grid_columnconfigure(1, weight=1)
    
    def setup_preview_placeholders(self):
        def update_bf_placeholder():
            # Only show placeholder if preview is not running and no existing image
            if not self.preview_running and (not hasattr(self, "_bf_prev_img_id") or self._bf_prev_img_id is None):
                self.bf_preview_canvas.delete("bf_placeholder")
                canvas_width = self.bf_preview_canvas.winfo_width()
                canvas_height = self.bf_preview_canvas.winfo_height()
                if canvas_width > 1 and canvas_height > 1:
                    self.bf_preview_canvas.create_rectangle(10, 10, canvas_width-10, canvas_height-10, 
                                                           outline="gray", width=2, fill="black", tags="bf_placeholder")
                    self.bf_preview_canvas.create_text(canvas_width//2, canvas_height//2, 
                                                      text="BF Model Preview\n\nStart Preview to see\nlive predictions", 
                                                      fill="white", font=("Arial", 11), 
                                                      justify=tk.CENTER, tags="bf_placeholder")
        
        def update_od_placeholder():
            # Only show placeholder if preview is not running and no existing image
            if not self.preview_running and (not hasattr(self, "_od_prev_img_id") or self._od_prev_img_id is None):
                self.od_preview_canvas.delete("od_placeholder")
                canvas_width = self.od_preview_canvas.winfo_width()
                canvas_height = self.od_preview_canvas.winfo_height()
                if canvas_width > 1 and canvas_height > 1:
                    self.od_preview_canvas.create_rectangle(10, 10, canvas_width-10, canvas_height-10, 
                                                           outline="gray", width=2, fill="black", tags="od_placeholder")
                    self.od_preview_canvas.create_text(canvas_width//2, canvas_height//2, 
                                                      text="OD Model Preview\n\nStart Preview to see\nlive predictions", 
                                                      fill="white", font=("Arial", 11), 
                                                      justify=tk.CENTER, tags="od_placeholder")
        
        # Store placeholder update functions for later use
        self._update_bf_placeholder = update_bf_placeholder
        self._update_od_placeholder = update_od_placeholder
        
        self.bf_preview_canvas.bind("<Configure>", lambda e: update_bf_placeholder())
        self.od_preview_canvas.bind("<Configure>", lambda e: update_od_placeholder())
        
        self.parent.after(100, update_bf_placeholder)
        self.parent.after(100, update_od_placeholder)
    
    def get_selected_models_from_inference(self):
        """
        Get the currently selected models from the inference tab.
        
        Returns:
            tuple: (od_model_info, bf_model_info) or (None, None) if not available
        """
        try:
            od_model_info = getattr(self.app, 'current_od_model', None)
            bf_model_info = getattr(self.app, 'current_bf_model', None)
            
            return od_model_info, bf_model_info
            
        except Exception as e:
            print(f"❌ Error getting selected models from inference tab: {e}")
            return None, None
    
    def load_selected_models(self):
        """
        Load the YOLO models based on the selection from the inference tab.
        
        This method:
        1. Gets the selected model info from the inference tab
        2. Loads the actual YOLO models from the file paths
        3. Caches the loaded models to avoid reloading
        4. Falls back to default models if selection is not available
        """
        try:
            od_model_info, bf_model_info = self.get_selected_models_from_inference()
            
            # Load OD Model
            if od_model_info and 'model_path' in od_model_info:
                od_path = od_model_info['model_path']
                
                # Only reload if path has changed
                if od_path != self.current_od_model_path:
                    if os.path.exists(od_path):
                        print(f"🔄 Loading OD model: {od_model_info['model_name']} from {od_path}")
                        self.loaded_od_model = YOLO(od_path)
                        self.loaded_od_model.to('cpu')  # Ensure CPU usage for preview
                        self.current_od_model_path = od_path
                        print(f"✅ OD model loaded successfully")
                    else:
                        print(f"❌ OD model file not found: {od_path}")
                        self.loaded_od_model = None
                        self.current_od_model_path = None
            else:
                # Fall back to default model if available
                if hasattr(self.app, 'model_od') and self.app.model_od:
                    print("🔄 Using default OD model from main app")
                    self.loaded_od_model = self.app.model_od
                    self.current_od_model_path = "default"
                else:
                    print("⚠️ No OD model selected or available")
                    self.loaded_od_model = None
                    self.current_od_model_path = None
            
            # Load BF Model
            if bf_model_info and 'model_path' in bf_model_info:
                bf_path = bf_model_info['model_path']
                
                # Only reload if path has changed
                if bf_path != self.current_bf_model_path:
                    if os.path.exists(bf_path):
                        print(f"🔄 Loading BF model: {bf_model_info['model_name']} from {bf_path}")
                        self.loaded_bf_model = YOLO(bf_path)
                        self.loaded_bf_model.to('cpu')  # Ensure CPU usage for preview
                        self.current_bf_model_path = bf_path
                        print(f"✅ BF model loaded successfully")
                    else:
                        print(f"❌ BF model file not found: {bf_path}")
                        self.loaded_bf_model = None
                        self.current_bf_model_path = None
            else:
                # Fall back to default model if available
                if hasattr(self.app, 'model_bigface') and self.app.model_bigface:
                    print("🔄 Using default BF model from main app")
                    self.loaded_bf_model = self.app.model_bigface
                    self.current_bf_model_path = "default"
                else:
                    print("⚠️ No BF model selected or available")
                    self.loaded_bf_model = None
                    self.current_bf_model_path = None
            
            return True
            
        except Exception as e:
            print(f"❌ Error loading selected models: {e}")
            return False
    
    def refresh_models_from_inference(self):
        """
        Refresh the loaded models when the inference tab selection changes.
        This method can be called when models are changed in the inference tab.
        """
        if self.preview_running:
            print("🔄 Refreshing models during preview...")
            self.load_selected_models()
        else:
            print("🔄 Models will be refreshed when preview starts")
    
    def detect_available_cameras(self):
        """
        Detect available cameras using pure name-based detection (no index scanning).
        This prevents crashes that occur with index-based camera detection.
        """
        print("🔍 Detecting available cameras using pure name-based detection...")
        
        from pure_name_camera_detector import pure_camera_detector
        
        try:
            # Use pure name-based detection - no index scanning
            success, camera_status = pure_camera_detector.detect_cameras_safe()
            
            # Extract available camera information
            available_cameras = []
            
            if camera_status.get('bf_camera_connected', False):
                available_cameras.append("BF")
                print("✅ BF Camera detected")
            
            if camera_status.get('od_camera_connected', False):
                available_cameras.append("OD")
                print("✅ OD Camera detected")
            
            # Store results
            self.available_cameras = available_cameras
            self.camera_status = camera_status
            
            print(f"📊 Camera detection complete: {len(available_cameras)} camera(s) available")
            if available_cameras:
                print(f"📋 Camera types: {available_cameras}")
            
            return available_cameras
            
        except Exception as e:
            print(f"🛡️ Pure name-based camera detection failed safely: {e}")
            self.available_cameras = []
            self.camera_status = {
                'bf_camera_connected': False,
                'bf_camera_error': f"Detection error: {str(e)}",
                'od_camera_connected': False,
                'od_camera_error': f"Detection error: {str(e)}"
            }
            return []
    
    def _initialize_camera_with_fallback(self, camera_index, camera_type):
        """
        Initialize camera with multiple backend fallbacks and comprehensive error handling.
        
        Args:
            camera_index (int): Camera index to initialize
            camera_type (str): Type of camera ("OD" or "BF") for logging
            
        Returns:
            cv2.VideoCapture or None: Initialized camera object or None if failed
        """
        import os
        import warnings
        import time
        
        # Suppress OpenCV warnings during initialization  
        os.environ['OPENCV_LOG_LEVEL'] = 'FATAL'
        warnings.filterwarnings("ignore", category=UserWarning)
        
        # Backend initialization strategies with reduced timeouts for faster startup
        init_strategies = [
            # Strategy 1: Auto-detect with minimal settings
            {
                'backends': [(cv2.CAP_ANY, "AUTO")],
                'timeout': 1000,  # Reduced from 2000 to 1000
                'description': "Auto-detect"
            },
            # Strategy 2: Windows native backends
            {
                'backends': [(cv2.CAP_MSMF, "MSMF"), (cv2.CAP_DSHOW, "DSHOW")],
                'timeout': 1500,  # Reduced from 3000 to 1500
                'description': "Windows Native"
            },
            # Strategy 3: Alternative backends
            {
                'backends': [(cv2.CAP_V4L2, "V4L2"), (cv2.CAP_GSTREAMER, "GSTREAMER")],
                'timeout': 1200,  # Reduced from 2500 to 1200
                'description': "Alternative"
            }
        ]
        
        for strategy_idx, strategy in enumerate(init_strategies):
            print(f"   Initializing Camera {camera_index} ({camera_type}) - {strategy['description']}...")
            
            for backend_id, backend_name in strategy['backends']:
                cap = None
                try:
                    # Create VideoCapture with specific backend
                    cap = cv2.VideoCapture(camera_index, backend_id)
                    
                    # Set timeouts
                    cap.set(cv2.CAP_PROP_OPEN_TIMEOUT_MSEC, strategy['timeout'])
                    cap.set(cv2.CAP_PROP_READ_TIMEOUT_MSEC, strategy['timeout'])
                    
                    if cap.isOpened():
                        # Test frame reading capability
                        ret, frame = cap.read()
                        if ret and frame is not None and frame.size > 0:
                            
                            # Configure camera properties for optimal performance
                            try:
                                # Set resolution optimized for maximum field of view while maintaining good performance
                                # Using 640x480 for better detail and field of view, then scaling down for display
                                cap.set(cv2.CAP_PROP_FRAME_WIDTH, 640)
                                cap.set(cv2.CAP_PROP_FRAME_HEIGHT, 480)
                                
                                # Verify actual resolution
                                actual_width = int(cap.get(cv2.CAP_PROP_FRAME_WIDTH))
                                actual_height = int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT))
                                
                                # Set other properties for optimal performance
                                cap.set(cv2.CAP_PROP_FPS, 30)
                                cap.set(cv2.CAP_PROP_BUFFERSIZE, 1)  # Reduce latency
                                
                                # Try to optimize camera settings for better field of view
                                try:
                                    cap.set(cv2.CAP_PROP_AUTO_EXPOSURE, 0.25)  # Manual exposure
                                    cap.set(cv2.CAP_PROP_AUTOFOCUS, 0)  # Disable autofocus for stability
                                    cap.set(cv2.CAP_PROP_ZOOM, 1)  # Ensure no digital zoom
                                except:
                                    pass  # Ignore if not supported
                                
                                print(f"✅ Camera {camera_index} ({camera_type}) ready: {actual_width}x{actual_height} @ {backend_name}")
                                
                                # Restore environment
                                try:
                                    os.environ.pop('OPENCV_LOG_LEVEL', None)
                                    warnings.resetwarnings()
                                except:
                                    pass
                                
                                return cap
                                
                            except Exception as config_error:
                                print(f"⚠️ Camera {camera_index} config warning: {config_error}")
                                # Still return camera even if some settings failed
                                return cap
                        else:
                            cap.release()
                    else:
                        cap.release()
                        
                except Exception as e:
                    # Silent cleanup
                    if cap:
                        try:
                            cap.release()
                        except:
                            pass
                    continue
                
                # Brief delay between backend attempts (reduced for faster startup)
                time.sleep(0.05)  # Reduced from 0.1 to 0.05
        
        # Restore environment settings
        try:
            os.environ.pop('OPENCV_LOG_LEVEL', None)
            warnings.resetwarnings()
        except:
            pass
        
        print(f"❌ Camera {camera_index} ({camera_type}) failed to initialize with all strategies")
        return None
    
    def setup_camera_selection_controls(self):
        """Setup checkboxes for camera selection"""
        for widget in self.camera_checkbox_frame.winfo_children():
            widget.destroy()
        
        # Individual camera checkboxes with specific camera assignments
        if len(self.available_cameras) >= 1:
            # OD Camera Checkbox (now uses Camera 1)
            od_available = len(self.available_cameras) >= 2
            od_text = "OD Camera (1)" if od_available else "OD Camera (1) - Not Available"
            od_color = "white" if od_available else "gray"
            
            self.od_checkbox = tk.Checkbutton(self.camera_checkbox_frame, 
                                            text=od_text, 
                                            variable=self.od_camera_enabled,
                                            font=("Arial", 10), fg=od_color, bg="#0a2158",
                                            selectcolor="#0a2158", activebackground="#0a2158",
                                            activeforeground=od_color,
                                            state="normal" if od_available else "disabled",
                                            command=self.on_camera_selection_change)
            self.od_checkbox.pack(side=tk.LEFT, padx=5)
            
            # BigFace Camera Checkbox (now uses Camera 0)
            bf_text = "BigFace Camera (0)"
            bf_color = "white"
            
            self.bf_checkbox = tk.Checkbutton(self.camera_checkbox_frame, 
                                            text=bf_text, 
                                            variable=self.bf_camera_enabled,
                                            font=("Arial", 10), fg=bf_color, bg="#0a2158",
                                            selectcolor="#0a2158", activebackground="#0a2158",
                                            activeforeground=bf_color,
                                            command=self.on_camera_selection_change)
            self.bf_checkbox.pack(side=tk.LEFT, padx=5)
            
            # Both Cameras Checkbox (only if both cameras available)
            if len(self.available_cameras) >= 2:
                self.both_checkbox = tk.Checkbutton(self.camera_checkbox_frame, 
                                                  text="Both Cameras (BF:0 & OD:1)", 
                                                  variable=self.both_cameras_enabled,
                                                  font=("Arial", 10), fg="white", bg="#0a2158",
                                                  selectcolor="#0a2158", activebackground="#0a2158",
                                                  activeforeground="white",
                                                  command=self.on_camera_selection_change)
                self.both_checkbox.pack(side=tk.LEFT, padx=5)
            else:
                # Show disabled "Both Cameras" option with warning
                disabled_both = tk.Checkbutton(self.camera_checkbox_frame, 
                                              text="Both Cameras - Need 2 Cameras", 
                                              variable=self.both_cameras_enabled,
                                              font=("Arial", 10), fg="gray", bg="#0a2158",
                                              selectcolor="#0a2158", activebackground="#0a2158",
                                              activeforeground="gray",
                                              state="disabled")
                disabled_both.pack(side=tk.LEFT, padx=5)
        
        # Camera status display and refresh button
        status_frame = tk.Frame(self.camera_checkbox_frame, bg="#0a2158")
        status_frame.pack(side=tk.RIGHT, padx=10)
        
        status_text = f"Available: {len(self.available_cameras)} camera(s) detected"
        self.camera_status_label = tk.Label(status_frame, 
                                           text=status_text,
                                           font=("Arial", 9), fg="lightgray", bg="#0a2158")
        self.camera_status_label.pack(side=tk.LEFT)
        
        refresh_btn = tk.Button(status_frame, text="🔄", 
                               font=("Arial", 8), bg="#17a2b8", fg="white",
                               relief="flat", padx=5, pady=1,
                               command=self.refresh_cameras)
        refresh_btn.pack(side=tk.LEFT, padx=(5, 0))
    
    def on_camera_selection_change(self):
        """Handle camera selection checkbox changes with validation"""
        # Check for camera availability and show warnings
        od_enabled = self.od_camera_enabled.get()
        
        if od_enabled and len(self.available_cameras) < 2:
            self.od_camera_enabled.set(False)  # Disable if camera not available
            print("⚠️ OD Camera (1) not available - only 1 camera detected")
    
    def refresh_cameras(self):
        """Refresh the list of available cameras"""
        if self.preview_running:
            print("⚠️ Stop preview before refreshing cameras")
            return
        
        print("🔄 Refreshing camera list...")
        self.detect_available_cameras()
        self.setup_camera_selection_controls()
        print(f"✅ Found {len(self.available_cameras)} camera(s)")
    
    def _backup_current_thresholds(self):
        """
        Backup current threshold values before starting preview.
        This allows restoration if user chooses "Don't save and Stop preview".
        """
        try:
            print("💾 DEBUG: Backing up current threshold values...")
            
            # Backup OD defect thresholds
            if hasattr(self.app, 'od_defect_thresholds'):
                self.original_od_defect_thresholds = self.app.od_defect_thresholds.copy()
                print(f"   OD defect thresholds backed up: {self.original_od_defect_thresholds}")
            
            # Backup BF defect thresholds
            if hasattr(self.app, 'bf_defect_thresholds'):
                self.original_bf_defect_thresholds = self.app.bf_defect_thresholds.copy()
                print(f"   BF defect thresholds backed up: {self.original_bf_defect_thresholds}")
            
            # Backup OD confidence threshold
            if hasattr(self.app, 'od_conf_threshold'):
                self.original_od_conf_threshold = self.app.od_conf_threshold
                print(f"   OD confidence threshold backed up: {self.original_od_conf_threshold}")
            
            # Backup BF confidence threshold  
            if hasattr(self.app, 'bf_conf_threshold'):
                self.original_bf_conf_threshold = self.app.bf_conf_threshold
                print(f"   BF confidence threshold backed up: {self.original_bf_conf_threshold}")
                
            print("✅ DEBUG: Threshold backup completed successfully")
            
        except Exception as e:
            print(f"❌ ERROR: Failed to backup thresholds: {e}")
            # Initialize empty backups to prevent errors
            self.original_od_defect_thresholds = {}
            self.original_bf_defect_thresholds = {}
            self.original_od_conf_threshold = None
            self.original_bf_conf_threshold = None

    def _restore_original_thresholds(self):
        """
        Restore threshold values to their state before preview was started.
        This is called when user chooses "Don't save and Stop preview".
        """
        try:
            print("🔄 DEBUG: Restoring original threshold values...")
            
            # Check if backups exist - if not, load from database as fallback
            has_any_backup = (self.original_od_defect_thresholds or 
                            self.original_bf_defect_thresholds or
                            self.original_od_conf_threshold is not None or
                            self.original_bf_conf_threshold is not None)
            
            if not has_any_backup:
                print("⚠️ DEBUG: No backup values found - loading from database as fallback")
                self.load_thresholds_from_database()
                return
            
            # Restore OD defect thresholds
            if self.original_od_defect_thresholds:
                print(f"   Restoring OD defect thresholds: {self.original_od_defect_thresholds}")
                
                # Update app threshold dictionary
                if hasattr(self.app, 'od_defect_thresholds'):
                    self.app.od_defect_thresholds.update(self.original_od_defect_thresholds)
                
                # Update sliders
                for defect_name, original_value in self.original_od_defect_thresholds.items():
                    if hasattr(self.app, 'slider_values') and defect_name in self.app.slider_values:
                        self.app.slider_values[defect_name].set(original_value)
                        print(f"     Restored {defect_name} slider to {original_value}")
            
            # Restore BF defect thresholds
            if self.original_bf_defect_thresholds:
                print(f"   Restoring BF defect thresholds: {self.original_bf_defect_thresholds}")
                
                # Update app threshold dictionary
                if hasattr(self.app, 'bf_defect_thresholds'):
                    self.app.bf_defect_thresholds.update(self.original_bf_defect_thresholds)
                
                # Update sliders
                for defect_name, original_value in self.original_bf_defect_thresholds.items():
                    if hasattr(self.app, 'slider_values') and defect_name in self.app.slider_values:
                        self.app.slider_values[defect_name].set(original_value)
                        print(f"     Restored {defect_name} slider to {original_value}")
            
            # Restore OD confidence threshold
            if self.original_od_conf_threshold is not None:
                print(f"   Restoring OD confidence threshold: {self.original_od_conf_threshold}")
                
                # Update app threshold value
                if hasattr(self.app, 'od_conf_threshold'):
                    self.app.od_conf_threshold = self.original_od_conf_threshold
                
                # Update slider and label
                if hasattr(self.app, 'od_conf_slider_value'):
                    self.app.od_conf_slider_value.set(self.original_od_conf_threshold * 100)
                
                if hasattr(self.app, 'od_conf_value_label'):
                    self.app.od_conf_value_label.config(text=f"{int(self.original_od_conf_threshold * 100)}%")
            
            # Restore BF confidence threshold
            if self.original_bf_conf_threshold is not None:
                print(f"   Restoring BF confidence threshold: {self.original_bf_conf_threshold}")
                
                # Update app threshold value
                if hasattr(self.app, 'bf_conf_threshold'):
                    self.app.bf_conf_threshold = self.original_bf_conf_threshold
                
                # Update slider and label
                if hasattr(self.app, 'bf_conf_slider_value'):
                    self.app.bf_conf_slider_value.set(self.original_bf_conf_threshold * 100)
                
                if hasattr(self.app, 'bf_conf_value_label'):
                    self.app.bf_conf_value_label.config(text=f"{int(self.original_bf_conf_threshold * 100)}%")
            
            # Clear the backup values after successful restoration
            self.original_od_defect_thresholds = {}
            self.original_bf_defect_thresholds = {}
            self.original_od_conf_threshold = None
            self.original_bf_conf_threshold = None
            
            print("✅ DEBUG: Threshold restoration completed successfully")
            
        except Exception as e:
            print(f"❌ ERROR: Failed to restore original thresholds: {e}")
            # Load from database as fallback
            try:
                print("🔄 DEBUG: Attempting fallback - loading thresholds from database")
                self.load_thresholds_from_database()
            except Exception as fallback_error:
                print(f"❌ ERROR: Fallback also failed: {fallback_error}")

    def debug_threshold_backup_status(self):
        """
        Debug method to check the current status of threshold backup system.
        Useful for troubleshooting backup/restore functionality.
        """
        print("🔍 DEBUG: Threshold Backup System Status")
        print("=" * 50)
        
        # Check backup variables
        print("📦 Backup Status:")
        print(f"   OD defect thresholds backed up: {bool(self.original_od_defect_thresholds)}")
        if self.original_od_defect_thresholds:
            print(f"      Values: {self.original_od_defect_thresholds}")
        
        print(f"   BF defect thresholds backed up: {bool(self.original_bf_defect_thresholds)}")
        if self.original_bf_defect_thresholds:
            print(f"      Values: {self.original_bf_defect_thresholds}")
        
        print(f"   OD confidence backed up: {self.original_od_conf_threshold is not None}")
        if self.original_od_conf_threshold is not None:
            print(f"      Value: {self.original_od_conf_threshold}")
        
        print(f"   BF confidence backed up: {self.original_bf_conf_threshold is not None}")
        if self.original_bf_conf_threshold is not None:
            print(f"      Value: {self.original_bf_conf_threshold}")
        
        # Check current values
        print("\n🎯 Current Values:")
        if hasattr(self.app, 'od_defect_thresholds'):
            print(f"   Current OD defect thresholds: {self.app.od_defect_thresholds}")
        if hasattr(self.app, 'bf_defect_thresholds'):
            print(f"   Current BF defect thresholds: {self.app.bf_defect_thresholds}")
        if hasattr(self.app, 'od_conf_threshold'):
            print(f"   Current OD confidence: {self.app.od_conf_threshold}")
        if hasattr(self.app, 'bf_conf_threshold'):
            print(f"   Current BF confidence: {self.app.bf_conf_threshold}")
        
        print("=" * 50)

    def get_desktop_root_path(self):
        """
        Get the desktop root path for storing all frames and Excel sheets.
        Returns: C:\\Users\\{username}\\Desktop
        """
        try:
            import os
            username = os.getlogin()
            desktop_path = f"C:\\Users\\{username}\\Desktop"
            
            # Verify the path exists
            if os.path.exists(desktop_path):
                print(f"✅ Desktop path verified: {desktop_path}")
                return desktop_path
            else:
                print(f"⚠️ Desktop path not found: {desktop_path}")
                # Fallback to current directory
                fallback_path = os.getcwd()
                print(f"📁 Using fallback path: {fallback_path}")
                return fallback_path
                
        except Exception as e:
            print(f"❌ Error getting desktop path: {e}")
            # Fallback to current directory
            fallback_path = os.getcwd()
            print(f"📁 Using fallback path: {fallback_path}")
            return fallback_path

    def start_preview_with_loading(self):
        """Start model preview with loading spinner."""
        print("🚀 Start preview with loading initiated")
        
        # === CLICK DEBOUNCING ===
        import time
        current_time = time.time()
        if current_time - self._last_click_time < self._click_debounce_delay:
            print(f"⚠️ DEBUG: Click ignored - debounce protection ({self._click_debounce_delay}s)")
            return
        self._last_click_time = current_time
        
        # === DEADLOCK PREVENTION: Check if operation is already in progress ===
        if hasattr(self, '_operation_in_progress') and self._operation_in_progress:
            print("⚠️ DEBUG: Start/Stop operation already in progress - ignoring click")
            return
            
        if self.preview_running:
            print("⚠️ DEBUG: Preview already running - ignoring start request")
            return
            
        # Set operation lock to prevent multiple simultaneous operations
        self._operation_in_progress = True
        
        # Show loading state
        if hasattr(self, 'start_preview_loading') and self.start_preview_loading:
            self.start_preview_loading.show_loading("Starting...")
        
        # Run preview start in a separate thread to avoid blocking UI
        def run_start_preview():
            try:
                # Perform the actual preview start
                self.start_preview()
            except Exception as e:
                print(f"❌ DEBUG: Error in start_preview: {e}")
                # Reset UI state on error
                self.parent.after(0, lambda: self._reset_ui_on_error())
            finally:
                # Always release operation lock and hide loading state when done
                self._operation_in_progress = False
                if hasattr(self, 'start_preview_loading') and self.start_preview_loading:
                    # Check if preview actually started
                    preview_started = hasattr(self, 'preview_running') and self.preview_running
                    # Disable button if process started, enable if cancelled
                    self.parent.after(0, lambda: self.start_preview_loading.hide_loading(keep_disabled=preview_started))
        
        # Start preview thread
        import threading
        preview_thread = threading.Thread(target=run_start_preview, daemon=True)
        preview_thread.start()
        
    def _reset_ui_on_error(self):
        """Reset UI state after an error in start_preview"""
        self.preview_running = False
        self.start_preview_btn.config(state="normal", text="▶ Start Preview")
        self.stop_preview_btn.config(state="disabled")
        self.capture_bf_btn.config(state="disabled")
        self.capture_od_btn.config(state="disabled")
        self.bf_prediction_status.config(text="● ERROR", fg="#dc3545")
        self.od_prediction_status.config(text="● ERROR", fg="#dc3545")

    def start_preview(self):
        """Start the model preview: create dedicated capture processes and display threads."""
        
        # === IMMEDIATE UI FEEDBACK ===
        # Update UI immediately for instant responsiveness
        self.start_preview_btn.config(state="disabled", text="⏳ Starting...")
        self.bf_prediction_status.config(text="● STARTING", fg="#ffc107")
        self.od_prediction_status.config(text="● STARTING", fg="#ffc107")
        
        data = self.app.plc_client.read_area(Areas.DB, PLC_CONFIG["DB_NUMBER"], 0, 2)
        set_bool(data, byte_index=1, bool_index=7, value=True)  # Lights ON
        self.app.plc_client.write_area(Areas.DB, PLC_CONFIG["DB_NUMBER"], 0, data)
        self.start_count += 1
        print(f"🚀 DEBUG: Starting preview (attempt #{self.start_count})")
        print(f"🔍 DEBUG: Current preview_running state: {self.preview_running}")
        print(f"🔍 DEBUG: Existing processes: {len(self.preview_processes)}")
        print(f"🔍 DEBUG: Existing threads: {len(self.preview_threads)}")

        if self.preview_running:
            print("⚠️ DEBUG: Preview already running, returning early")
            # Restore button state
            self.start_preview_btn.config(state="normal", text="▶ Start Preview")
            return

        # === FORCE CLEANUP OF ANY LINGERING RESOURCES ===
        print("🧹 DEBUG: Force cleaning up any lingering resources before start")
        self._force_cleanup_lingering_resources()

        try:
            # === STARTUP TIMEOUT PROTECTION ===
            import time
            startup_start_time = time.time()
            max_startup_time = 10.0  # Maximum 10 seconds for startup
            
            def check_startup_timeout():
                if time.time() - startup_start_time > max_startup_time:
                    print(f"⚠️ TIMEOUT: Preview startup exceeded {max_startup_time} seconds")
                    return True
                return False
            
            # === ENHANCED BACKUP CURRENT THRESHOLD VALUES BEFORE STARTING ===
            # This allows restoration if user chooses "Don't save and Stop preview"
            print("💾 DEBUG: Backing up current threshold values before starting preview")
            
            if self.threshold_backup_system:
                # Use enhanced backup system
                backup_success = self.threshold_backup_system.backup_current_state()
                if not backup_success:
                    print("⚠️ Enhanced backup failed, falling back to legacy method")
                    self._backup_current_thresholds()
            else:
                # Use legacy backup method
                self._backup_current_thresholds()
            
            if check_startup_timeout():
                raise Exception("Startup timeout during threshold backup")
            
            # Ensure clean state before starting
            print("🧹 DEBUG: Cleaning up any residual processes/threads")
            self._cleanup_preview_resources()
            
            if check_startup_timeout():
                raise Exception("Startup timeout during cleanup")
            
            # Clear placeholders immediately on preview start
            print("🧹 DEBUG: Clearing placeholders and canvas items")
            self._clear_canvas_placeholders()
            
            from multiprocessing import Process
            import time

            # 1. Load selected models first
            print("📥 DEBUG: Loading preview models")
            self.load_preview_od_model()
            self.load_preview_bf_model()

            if check_startup_timeout():
                raise Exception("Startup timeout during model loading")

            if not self.loaded_preview_od_model or not self.loaded_preview_bf_model:
                print("❌ DEBUG: Models not loaded properly")
                messagebox.showerror("Model Error", "Please select valid OD and BigFace models before starting preview.")
                return

            print("✅ DEBUG: Models loaded successfully")

            # 2. Skip shared memory reset during startup to prevent deadlocks
            print("🔄 DEBUG: Skipping shared memory reset during startup (deadlock prevention)")
            # self._reset_shared_memory()  # Commented out - causes deadlocks with new processes

            if check_startup_timeout():
                raise Exception("Startup timeout after model loading")

            # 3. Create dedicated capture processes that fill the preview-specific shared frames
            print("🏗️ DEBUG: Creating capture processes")
            bf_proc = Process(target=capture_frames_bigface,
                              args=(self.shared_frame_bf_preview, self.frame_lock_bf_preview, FRAME_SHAPE),
                              name=f"BF_Preview_Capture_{self.start_count}")
            od_proc = Process(target=capture_frames_od,
                              args=(self.shared_frame_od_preview, self.frame_lock_od_preview, FRAME_SHAPE),
                              name=f"OD_Preview_Capture_{self.start_count}")

            # 4. Create display threads
            print("🧵 DEBUG: Creating display threads")
            # Create inference processing threads (read raw frames, run inference, write annotated frames)
            self.bf_thread = threading.Thread(target=self.run_shared_bf_preview, daemon=True, name=f"BF_Inference_Thread_{self.start_count}")
            self.od_thread = threading.Thread(target=self.run_shared_od_preview, daemon=True, name=f"OD_Inference_Thread_{self.start_count}")
            
            self.preview_threads = [self.bf_thread, self.od_thread]
            self.preview_processes = [bf_proc, od_proc]

            print(f"🔍 DEBUG: Created {len(self.preview_processes)} processes and {len(self.preview_threads)} threads")

            # 5. Set running flag BEFORE starting processes
            self.preview_running = True
            print(f"🏃 DEBUG: Set preview_running = {self.preview_running}")

            # 5.5. Check for potential lock issues before starting processes
            print("🔍 DEBUG: Checking for potential deadlock conditions...")
            self._check_lock_status()

            # 6. Start capture processes with improved monitoring
            print("⚡ DEBUG: Starting capture processes with health monitoring")
            startup_failed = False
            failed_process_idx = -1
            
            for i, proc in enumerate(self.preview_processes):
                try:
                    print(f"⚡ DEBUG: Starting process {i}: {proc.name}")
                    proc.start()
                    print(f"✅ DEBUG: Process {i} started, PID: {proc.pid}")
                    
                    # Enhanced stability check
                    time.sleep(0.1)  # Allow process to initialize
                    if not proc.is_alive():
                        print(f"❌ DEBUG: Process {i} died immediately after start")
                        startup_failed = True
                        failed_process_idx = i
                        break
                    
                    print(f"✅ DEBUG: Process {i} health check passed")
                    
                except Exception as proc_error:
                    print(f"❌ DEBUG: Failed to start process {i}: {proc_error}")
                    startup_failed = True
                    failed_process_idx = i
                    break
            
            # Handle startup failure
            if startup_failed:
                print(f"❌ DEBUG: Process startup failed at index {failed_process_idx}")
                # Clean up any processes that did start
                for cleanup_idx, cleanup_proc in enumerate(self.preview_processes):
                    if cleanup_proc and cleanup_proc.is_alive():
                        print(f"🧹 DEBUG: Cleaning up process {cleanup_idx}")
                        try:
                            cleanup_proc.terminate()
                            cleanup_proc.join(timeout=1)
                            if cleanup_proc.is_alive():
                                cleanup_proc.kill()
                        except Exception as cleanup_error:
                            print(f"⚠️ DEBUG: Error cleaning up process {cleanup_idx}: {cleanup_error}")
                
                # Reset state and raise error
                self.preview_running = False
                self.preview_processes = []
                raise Exception(f"Failed to start capture process {failed_process_idx}")
            
            print("✅ DEBUG: All processes started successfully")

            # 7. Start display threads immediately after processes
            print("🧵 DEBUG: Starting display threads")
            self.od_thread.start()
            self.bf_thread.start()
            
            # 8. Update UI immediately (non-blocking)
            print("🎨 DEBUG: Updating UI elements and locking tabs")
            self.start_preview_btn.config(state="disabled", text="▶ Start Preview")
            self.stop_preview_btn.config(state="normal")
            self.capture_bf_btn.config(state="normal")
            self.capture_od_btn.config(state="normal")
            self.bf_prediction_status.config(text="● STARTING", fg="#ffc107")  # Yellow for starting
            self.od_prediction_status.config(text="● STARTING", fg="#ffc107")  # Yellow for starting
            
            # Freeze model selection dropdowns when preview starts
            self.preview_od_model_combo.config(state="disabled")
            self.preview_bf_model_combo.config(state="disabled")
            print("🔒 Model selection dropdowns frozen during preview")
            
            # Lock Inference and System Check tabs
            if hasattr(self.app, 'lock_tabs_for_model_preview'):
                self.app.lock_tabs_for_model_preview()

            print("✅ DEBUG: Preview started successfully")
            print(f"📊 DEBUG: Final state - Processes: {[p.pid for p in self.preview_processes if p.is_alive()]}")
            print(f"📊 DEBUG: Final state - Threads: {[t.name for t in self.preview_threads if t.is_alive()]}")
            
            # Schedule asynchronous validation instead of blocking wait
            # This provides instant UI feedback while validation happens in background
            self.parent.after(100, self._quick_status_check)  # Quick check after 100ms
            self.parent.after(1000, self._validate_preview_startup)  # Full validation after 1 second

        except Exception as e:
            print(f"❌ DEBUG: Error starting preview: {e}")
            print(f"🔍 DEBUG: Exception type: {type(e)}")
            import traceback
            print(f"🔍 DEBUG: Traceback: {traceback.format_exc()}")
            
            # Clean up on error
            self.preview_running = False
            self._cleanup_preview_resources()
            
            messagebox.showerror("Preview Start Error", str(e))
            # Reset button states and text
            self.start_preview_btn.config(state="normal", text="▶ Start Preview")
            self.stop_preview_btn.config(state="disabled")
            self.capture_bf_btn.config(state="disabled")
            self.capture_od_btn.config(state="disabled")
            # Reset status indicators
            self.bf_prediction_status.config(text="● READY", fg="#ffc107")
            self.od_prediction_status.config(text="● READY", fg="#ffc107")
    
    def stop_preview(self):
        """Stop the model preview and release cameras with save confirmation"""
        
        # === CLICK DEBOUNCING ===
        import time
        current_time = time.time()
        if current_time - self._last_click_time < self._click_debounce_delay:
            print(f"⚠️ DEBUG: Click ignored - debounce protection ({self._click_debounce_delay}s)")
            return
        self._last_click_time = current_time
        
        # === DEADLOCK PREVENTION: Check if operation is already in progress ===
        if hasattr(self, '_operation_in_progress') and self._operation_in_progress:
            print("⚠️ DEBUG: Start/Stop operation already in progress - ignoring stop click")
            return
            
        if not self.preview_running:
            print("⚠️ DEBUG: Preview not running - ignoring stop request")
            return
            
        # Set operation lock to prevent multiple simultaneous operations
        self._operation_in_progress = True
        
        # === IMMEDIATE UI FEEDBACK ===
        # Show that stop button was clicked immediately
        self.stop_preview_btn.config(text="⏳ Stopping...", state="disabled")
        self.bf_prediction_status.config(text="● STOPPING", fg="#ffc107")
        self.od_prediction_status.config(text="● STOPPING", fg="#ffc107")
        
        # Check if there are unsaved changes and show confirmation dialog
        has_unsaved = False
        
        # Use enhanced backup system if available
        if self.threshold_backup_system:
            has_unsaved = self.threshold_backup_system.has_unsaved_changes()
            print(f"🔍 Enhanced backup system reports unsaved changes: {has_unsaved}")
        else:
            # Fallback to legacy detection
            if hasattr(self.app, 'has_unsaved_changes'):
                has_unsaved = self.app.has_unsaved_changes
            elif hasattr(self, 'has_unsaved_changes'):
                has_unsaved = self.has_unsaved_changes
            print(f"🔍 Legacy unsaved changes detection: {has_unsaved}")
        
        # TEMPORARY FIX: Always show dialog for testing - remove this in production
        if not has_unsaved:
            has_unsaved = True  # Force dialog to show for testing
        
        # Show confirmation dialog if there are unsaved changes
        if has_unsaved:
            # Import standard tkinter components
            import tkinter as tk
            from tkinter import messagebox
            from tkinter import simpledialog
            
            # Create a custom dialog using tkinter.Toplevel (following official documentation)
            dialog = tk.Toplevel(self.parent)
            dialog.title("⚠️ Unsaved Threshold Settings")
            dialog.geometry("520x350")
            dialog.resizable(False, False)
            dialog.transient(self.parent)  # Make dialog modal to parent
            dialog.grab_set()  # Make dialog modal
            
            # Configure dialog window properties
            dialog.configure(bg='#f0f0f0')  # Light gray background (standard tkinter color)
            dialog.protocol("WM_DELETE_WINDOW", lambda: None)  # Disable close button
            
            # Center the dialog on screen
            dialog.update_idletasks()
            x = (dialog.winfo_screenwidth() // 2) - (dialog.winfo_width() // 2)
            y = (dialog.winfo_screenheight() // 2) - (dialog.winfo_height() // 2)
            dialog.geometry(f"+{x}+{y}")
            
            # Create main container frame
            main_frame = tk.Frame(dialog, bg='#f0f0f0', padx=20, pady=20)
            main_frame.pack(fill='both', expand=True)
            
            # Header frame with icon and title
            header_frame = tk.Frame(main_frame, bg='#f0f0f0')
            header_frame.pack(fill='x', pady=(0, 15))
            
            # Warning icon and title (following tkinter standard styling)
            title_label = tk.Label(header_frame, 
                                 text="⚠️ Unsaved Threshold Settings", 
                                 font=('Segoe UI', 14, 'bold'),  # Windows standard font
                                 fg='#d32f2f',  # Red warning color
                                 bg='#f0f0f0')
            title_label.pack()
            
            # Subtitle
            subtitle_label = tk.Label(header_frame, 
                                    text="Changes will be lost if not saved!", 
                                    font=('Segoe UI', 10, 'italic'), 
                                    fg='#d32f2f', 
                                    bg='#f0f0f0')
            subtitle_label.pack(pady=(5, 0))
            
            # Message content frame
            content_frame = tk.Frame(main_frame, bg='#f0f0f0')
            content_frame.pack(fill='both', expand=True, pady=(0, 20))
            
            # Main message
            message_text = (
                "You have made changes to threshold settings that haven't been saved.\n\n"
                "These settings control defect detection sensitivity:\n"
                "• Confidence thresholds for BigFace and OD models\n"
                "• Individual defect type thresholds (Damage, Rust, Dent, etc.)\n\n"
                "What would you like to do before stopping the preview?"
            )
            
            message_label = tk.Label(content_frame, 
                                   text=message_text, 
                                   font=('Segoe UI', 10), 
                                   bg='#f0f0f0', 
                                   fg='#212529',  # Standard dark text
                                   justify='left',
                                   wraplength=480)
            message_label.pack(fill='both', expand=True)
            
            # Button frame (following tkinter standard layout)
            button_frame = tk.Frame(main_frame, bg='#f0f0f0')
            button_frame.pack(fill='x', side='bottom')
            
            # Result variable to store user choice
            user_choice = tk.StringVar()
            
            # Button callback functions
            def save_and_stop():
                user_choice.set("save")
                dialog.destroy()
            
            def dont_save_stop():
                user_choice.set("dont_save")
                dialog.destroy()
            
            def cancel_stop():
                user_choice.set("cancel")
                dialog.destroy()
            
            # Create buttons with standard tkinter styling
            # Save button (green - success color)
            save_btn = tk.Button(button_frame, 
                               text="💾 Save Settings and Stop Preview", 
                               command=save_and_stop,
                               font=('Segoe UI', 10, 'bold'),
                               bg='#28a745',  # Bootstrap success green
                               fg='white',
                               activebackground='#218838',
                               activeforeground='white',
                               padx=10, pady=8,
                               relief='solid',
                               bd=1,
                               cursor='hand2')
            save_btn.pack(side='left', padx=(0, 5))
            
            # Don't Save button (warning orange)
            no_save_btn = tk.Button(button_frame, 
                                  text="🗑️ Don't Save and Stop Preview", 
                                  command=dont_save_stop,
                                  font=('Segoe UI', 10, 'bold'),
                                  bg='#ffc107',  # Bootstrap warning yellow
                                  fg='#212529',
                                  activebackground='#e0a800',
                                  activeforeground='#212529',
                                  padx=10, pady=8,
                                  relief='solid',
                                  bd=1,
                                  cursor='hand2')
            no_save_btn.pack(side='left', padx=5)
            
            # Cancel button (secondary gray)
            cancel_btn = tk.Button(button_frame, 
                                 text="❌ Cancel (Continue Preview)", 
                                 command=cancel_stop,
                                 font=('Segoe UI', 10),
                                 bg='#6c757d',  # Bootstrap secondary gray
                                 fg='white',
                                 activebackground='#5a6268',
                                 activeforeground='white',
                                 padx=10, pady=8,
                                 relief='solid',
                                 bd=1,
                                 cursor='hand2')
            cancel_btn.pack(side='right')
            
            # Add keyboard bindings (following tkinter standards)
            def handle_keypress(event):
                if event.keysym == 'Return':
                    save_and_stop()
                elif event.keysym == 'Escape':
                    cancel_stop()
                elif event.char.lower() == 's':
                    save_and_stop()
                elif event.char.lower() == 'd':
                    dont_save_stop()
                elif event.char.lower() == 'c':
                    cancel_stop()
            
            dialog.bind('<KeyPress>', handle_keypress)
            dialog.focus_set()  # Set focus to dialog for keyboard events
            
            # Show dialog and wait for user response
            dialog.wait_window()
            choice = user_choice.get()
            
            if choice == "cancel":
                print("⏹️ DEBUG: User cancelled stop preview - continuing with preview")
                # Restore button state since user cancelled
                self.stop_preview_btn.config(text="⏹ Stop Preview", state="normal")
                self.bf_prediction_status.config(text="● RUNNING", fg="#00ff00")
                self.od_prediction_status.config(text="● RUNNING", fg="#00ff00")
                return
            elif choice == "save":
                print("⏹️ DEBUG: User chose 'Save and Stop' - saving settings before stopping")
                try:
                    # Use enhanced backup system if available
                    if self.threshold_backup_system:
                        save_success = self.threshold_backup_system.save_current_and_restore(
                            lambda: self.save_model_preview_settings()
                        )
                        if save_success:
                            # Update backup system with saved state
                            self.threshold_backup_system.backup_last_saved_state()
                        else:
                            raise Exception("Enhanced save and restore failed")
                    else:
                        # Legacy save method
                        self.save_model_preview_settings()
                    
                    print("✅ Settings saved successfully before stopping preview")
                except Exception as e:
                    print(f"❌ Error saving settings before stopping: {e}")
                    # Show error dialog
                    error_result = messagebox.askyesno(
                        "Save Failed",
                        f"Failed to save settings:\n{e}\n\nDo you want to stop preview anyway?",
                        icon='error'
                    )
                    if not error_result:
                        print(f"⚠️ DEBUG: User cancelled stop after save failure")
                        # Restore button state since user cancelled
                        self.stop_preview_btn.config(text="⏹ Stop Preview", state="normal")
                        self.bf_prediction_status.config(text="● RUNNING", fg="#00ff00")
                        self.od_prediction_status.config(text="● RUNNING", fg="#00ff00")
                        return
            elif choice == "dont_save":
                print("⏹️ DEBUG: User chose 'Don't Save and Stop' - stopping without saving")
                
                # Use enhanced backup system for restoration
                if self.threshold_backup_system:
                    print("🔄 DEBUG: Using enhanced threshold restoration system")
                    
                    # Check if settings were saved during preview
                    if self.threshold_backup_system.has_saved_during_preview:
                        print("🔄 DEBUG: Restoring to last saved state (settings were saved during preview)")
                        restore_success = self.threshold_backup_system.restore_to_last_saved_state()
                    else:
                        print("🔄 DEBUG: Restoring to original state (no saves during preview)")
                        restore_success = self.threshold_backup_system.restore_to_original_state()
                    
                    if not restore_success:
                        print("⚠️ Enhanced restoration failed, falling back to legacy method")
                        self._restore_original_thresholds()
                else:
                    # Use legacy restoration method
                    print("🔄 DEBUG: Using legacy threshold restoration")
                    self._restore_original_thresholds()
                
                # Mark as having no unsaved changes since we restored values
                if hasattr(self.app, 'has_unsaved_changes'):
                    self.app.has_unsaved_changes = False
                if hasattr(self, 'has_unsaved_changes'):
                    self.has_unsaved_changes = False
            else:  # If dialog was closed without selection, cancel
                # Restore button state since dialog was cancelled
                print("⚠️ DEBUG: Dialog closed without selection - cancelling stop")
                self.stop_preview_btn.config(text="⏹ Stop Preview", state="normal")
                self.bf_prediction_status.config(text="● RUNNING", fg="#00ff00")
                self.od_prediction_status.config(text="● RUNNING", fg="#00ff00")
                return
        else:
            print("⏹️ DEBUG: No unsaved changes detected - proceeding with stop")

        # Proceed with actual stop preview logic
        try:
            self._execute_stop_preview()
        finally:
            # Always release operation lock
            self._operation_in_progress = False
    
    def _execute_stop_preview(self):
        """Execute the actual stop preview logic (extracted from original stop_preview)"""

    def _execute_stop_preview(self):
        """Execute the actual stop preview logic (extracted from original stop_preview)"""

        data = self.app.plc_client.read_area(Areas.DB, PLC_CONFIG["DB_NUMBER"], 0, 2)
        set_bool(data, byte_index=1, bool_index=7, value=False)  # Lights OFF
        self.app.plc_client.write_area(Areas.DB, PLC_CONFIG["DB_NUMBER"], 0, data)
        
        self.stop_count += 1
        print(f"⏹️ DEBUG: Stopping preview (attempt #{self.stop_count})")
        print(f"🔍 DEBUG: Current preview_running state: {self.preview_running}")
        print(f"🔍 DEBUG: Active processes: {len([p for p in self.preview_processes if p and p.is_alive()])}")
        print(f"🔍 DEBUG: Active threads: {len([t for t in self.preview_threads if t and t.is_alive()])}")
        
        # Set running flag to False first
        self.preview_running = False
        print(f"🛑 DEBUG: Set preview_running = {self.preview_running}")
        
        # Start immediate UI updates (non-blocking)
        self.start_preview_btn.config(state="normal", text="▶ Start Preview")
        self.stop_preview_btn.config(state="disabled", text="⏹ Stop Preview")
        self.bf_prediction_status.config(text="● STOPPING", fg="#ffc107")
        self.od_prediction_status.config(text="● STOPPING", fg="#ffc107")
        
        # Schedule asynchronous cleanup to avoid blocking UI
        # This makes the stop button respond immediately
        def async_cleanup():
            try:
                self._perform_cleanup_operations()
            except Exception as e:
                print(f"❌ DEBUG: Error in async cleanup: {e}")
                
        # Start cleanup in separate thread to avoid blocking UI
        cleanup_thread = threading.Thread(target=async_cleanup, daemon=True, name="PreviewCleanup")
        cleanup_thread.start()
        
        print("✅ DEBUG: Stop preview initiated - cleanup running asynchronously")

    def _execute_stop_preview(self):
        """Execute the actual stop preview logic (extracted from original stop_preview)"""
        # Set flag immediately
        self.preview_running = False
        print(f"🛑 DEBUG: Set preview_running = {self.preview_running}")
        
        # Start immediate UI updates (non-blocking)
        self.start_preview_btn.config(state="normal", text="▶ Start Preview")
        self.stop_preview_btn.config(state="disabled", text="⏹ Stop Preview")
        self.bf_prediction_status.config(text="● STOPPING", fg="#ffc107")
        self.od_prediction_status.config(text="● STOPPING", fg="#ffc107")
        
        # Schedule asynchronous cleanup to avoid blocking UI
        # This makes the stop button respond immediately
        def async_cleanup():
            try:
                self._perform_cleanup_operations()
            except Exception as e:
                print(f"❌ DEBUG: Error in async cleanup: {e}")
                # Ensure UI gets updated even if cleanup fails
                self.parent.after(0, self._ensure_ui_reset_on_cleanup_failure)
                
        # Start cleanup in separate thread to avoid blocking UI
        cleanup_thread = threading.Thread(target=async_cleanup, daemon=True, name="PreviewCleanup")
        cleanup_thread.start()
        
        print("✅ DEBUG: Stop preview initiated - cleanup running asynchronously")
        
    def _ensure_ui_reset_on_cleanup_failure(self):
        """Ensure UI is reset properly even if cleanup fails"""
        try:
            self.bf_prediction_status.config(text="● ERROR", fg="#dc3545")
            self.od_prediction_status.config(text="● ERROR", fg="#dc3545")
            self.start_preview_btn.config(state="normal", text="▶ Start Preview")
            self.stop_preview_btn.config(state="disabled", text="⏹ Stop Preview")
            
            # Unfreeze dropdowns
            self.preview_od_model_combo.config(state="readonly")
            self.preview_bf_model_combo.config(state="readonly")
            
            # Unlock tabs
            if hasattr(self.app, 'unlock_all_tabs'):
                self.app.unlock_all_tabs()
                
            print("🔄 DEBUG: UI reset completed after cleanup failure")
        except Exception as e:
            print(f"❌ DEBUG: Error in UI reset after cleanup failure: {e}")

    def _perform_cleanup_operations(self):
        """
        Perform the actual cleanup operations asynchronously to avoid blocking UI.
        This method runs in a separate thread.
        """
        import time
        
        print("🧹 DEBUG: Starting asynchronous cleanup operations")
        
        # Brief pause to let threads see the flag change
        time.sleep(0.05)  # Reduced from 0.2 to 0.05
        
        # Terminate processes with timeouts
        print("🔄 DEBUG: Terminating capture processes")
        for i, proc in enumerate(self.preview_processes):
            try:
                if proc and proc.is_alive():
                    print(f"🔄 DEBUG: Terminating process {i}: {proc.name} (PID: {proc.pid})")
                    proc.terminate()
                    
                    # Wait for graceful termination with timeout
                    proc.join(timeout=0.5)  # Reduced timeout from unlimited to 0.5s
                    
                    # Force kill if still alive
                    if proc.is_alive():
                        print(f"⚠️ DEBUG: Force killing process {i}: {proc.name}")
                        proc.kill()
                        proc.join(timeout=0.2)  # Brief wait after kill
                    
                    if proc.is_alive():
                        print(f"❌ DEBUG: Process {i} still alive after kill attempt")
                    else:
                        print(f"✅ DEBUG: Process {i} terminated successfully")
                else:
                    print(f"🔍 DEBUG: Process {i} already terminated or None")
            except Exception as e:
                print(f"❌ DEBUG: Error terminating process {i}: {e}")
        
        # Wait for threads to finish with reduced timeouts
        print("🧵 DEBUG: Waiting for display threads to finish")
        
        # Wait for individual threads with shorter timeouts
        if hasattr(self, 'bf_thread') and self.bf_thread and self.bf_thread.is_alive():
            print("🧵 DEBUG: Waiting for BF thread to finish")
            self.bf_thread.join(timeout=0.3)  # Reduced from 1.0 to 0.3
            if self.bf_thread.is_alive():
                print("⚠️ DEBUG: BF thread still alive after timeout - will be terminated by daemon flag")
        
        if hasattr(self, 'od_thread') and self.od_thread and self.od_thread.is_alive():
            print("🧵 DEBUG: Waiting for OD thread to finish")
            self.od_thread.join(timeout=0.3)  # Reduced from 1.0 to 0.3
            if self.od_thread.is_alive():
                print("⚠️ DEBUG: OD thread still alive after timeout - will be terminated by daemon flag")
                
        # Wait for any other threads in the preview_threads list with reduced timeouts
        for i, thread in enumerate(self.preview_threads):
            try:
                if thread and thread.is_alive():
                    print(f"🧵 DEBUG: Waiting for thread {i}: {thread.name}")
                    thread.join(timeout=0.2)  # Reduced from 1.0 to 0.2
                    
                    if thread.is_alive():
                        print(f"⚠️ DEBUG: Thread {i} still alive after timeout - daemon will clean up")
                    else:
                        print(f"✅ DEBUG: Thread {i} finished successfully")
                else:
                    print(f"🔍 DEBUG: Thread {i} already finished or None")
            except Exception as e:
                print(f"❌ DEBUG: Error waiting for thread {i}: {e}")
          
        # Continue with rest of cleanup
        self._finish_cleanup_operations()

    def _finish_cleanup_operations(self):
        """
        Finish cleanup operations and update UI.
        This method is called after the async cleanup is complete.
        """
        # Clear process and thread lists
        print("🧹 DEBUG: Clearing process and thread references")
        self.preview_processes = []
        self.preview_threads = []
        
        # Clear individual thread references
        self.bf_thread = None
        self.od_thread = None
        
        # Reset shared memory
        print("🔄 DEBUG: Resetting shared memory")
        self._reset_shared_memory()
        
        # Release cameras (only for direct camera mode)
        print("📹 DEBUG: Releasing cameras")
        if hasattr(self, 'bf_camera') and self.bf_camera:
            try:
                self.bf_camera.release()
                self.bf_camera = None
                print("✅ DEBUG: BF camera released")
            except Exception as e:
                print(f"❌ DEBUG: Error releasing BF camera: {e}")
        
        if hasattr(self, 'od_camera') and self.od_camera:
            try:
                self.od_camera.release()
                self.od_camera = None
                print("✅ DEBUG: OD camera released")
            except Exception as e:
                print(f"❌ DEBUG: Error releasing OD camera: {e}")
        
        # Clear canvases and restore placeholders (schedule on main thread)
        def update_ui_final():
            try:
                # Reset status indicators to READY
                self.bf_prediction_status.config(text="● READY", fg="#ffc107")
                self.od_prediction_status.config(text="● READY", fg="#ffc107")
                
                # Clear canvases
                if hasattr(self, 'bf_preview_canvas') and self.bf_preview_canvas.winfo_exists():
                    self.bf_preview_canvas.delete("all")
                    print("✅ DEBUG: BF canvas cleared")
                    
                if hasattr(self, 'od_preview_canvas') and self.od_preview_canvas.winfo_exists():
                    self.od_preview_canvas.delete("all")
                    print("✅ DEBUG: OD canvas cleared")
                
                # Clear canvas image references
                if hasattr(self, '_bf_prev_img_id'):
                    self._bf_prev_img_id = None
                if hasattr(self, '_od_prev_img_id'):
                    self._od_prev_img_id = None
                
                # Unfreeze model selection dropdowns
                self.preview_od_model_combo.config(state="readonly")
                self.preview_bf_model_combo.config(state="readonly")
                print("🔓 Model selection dropdowns unfrozen after preview")
                
                # Unlock all navigation tabs
                if hasattr(self.app, 'unlock_all_tabs'):
                    self.app.unlock_all_tabs()
                
                # Re-enable start preview button after stopping
                if hasattr(self, 'start_preview_loading') and self.start_preview_loading:
                    self.start_preview_loading.enable_button()
                
                # Restore placeholders after a short delay
                self.parent.after(50, self._restore_canvas_placeholders)
                
                print("✅ DEBUG: Model preview stopped successfully")
                
            except Exception as e:
                print(f"❌ DEBUG: Error in final UI update: {e}")
        
        # Schedule UI updates on main thread
        self.parent.after(0, update_ui_final)
        
        # Force garbage collection
        import gc
        gc.collect()
        print("🧹 DEBUG: Cleanup completed - garbage collection forced")
    def _cleanup_preview_resources(self):
        """Clean up any existing preview resources before starting new ones"""
        print("🧹 DEBUG: Cleaning up preview resources")
        
        # Check for any lingering processes
        if hasattr(self, 'preview_processes') and self.preview_processes:
            print(f"🔍 DEBUG: Found {len(self.preview_processes)} existing processes")
            for i, proc in enumerate(self.preview_processes):
                if proc and proc.is_alive():
                    print(f"⚠️ DEBUG: Terminating lingering process {i}: {proc.name}")
                    try:
                        proc.terminate()
                        proc.join(timeout=1)
                        if proc.is_alive():
                            proc.kill()
                    except Exception as e:
                        print(f"❌ DEBUG: Error cleaning up process {i}: {e}")
        
        # Check for any lingering threads
        if hasattr(self, 'preview_threads') and self.preview_threads:
            print(f"🔍 DEBUG: Found {len(self.preview_threads)} existing threads")
            for i, thread in enumerate(self.preview_threads):
                if thread and thread.is_alive():
                    print(f"⚠️ DEBUG: Found lingering thread {i}: {thread.name}")
                    # Threads will exit when preview_running is set to False
        
        # Clean up individual thread references
        if hasattr(self, 'bf_thread') and self.bf_thread and self.bf_thread.is_alive():
            print("⚠️ DEBUG: Found lingering BF thread")
        if hasattr(self, 'od_thread') and self.od_thread and self.od_thread.is_alive():
            print("⚠️ DEBUG: Found lingering OD thread")
        
        # Clear lists
        self.preview_processes = []
        self.preview_threads = []
        
        # Clear individual thread references
        self.bf_thread = None
        self.od_thread = None
        
        print("🧹 DEBUG: Preview resource cleanup completed")
    
    def _force_cleanup_lingering_resources(self):
        """Force cleanup of any lingering processes/threads from previous starts - DEADLOCK PREVENTION"""
        print("🧹 DEBUG: Force cleanup - checking for lingering resources")
        
        # Kill any processes that might be stuck
        lingering_processes = []
        if hasattr(self, 'preview_processes'):
            for i, proc in enumerate(self.preview_processes):
                if proc and proc.is_alive():
                    print(f"⚠️ DEBUG: Found lingering process {i}: {proc.name} (PID: {proc.pid})")
                    lingering_processes.append(proc)
                    try:
                        proc.terminate()
                        proc.join(timeout=0.1)  # Very short timeout
                        if proc.is_alive():
                            print(f"🔥 DEBUG: Force killing stuck process {i}")
                            proc.kill()
                            proc.join(timeout=0.1)
                    except Exception as e:
                        print(f"❌ DEBUG: Error force cleaning process {i}: {e}")
        
        # Clear all references regardless of state
        self.preview_processes = []
        self.preview_threads = []
        self.bf_thread = None
        self.od_thread = None
        
        # Force release any stuck locks (non-blocking attempt)
        try:
            if hasattr(self, 'frame_lock_bf_preview'):
                # Try to acquire and immediately release to clear any stuck state
                if self.frame_lock_bf_preview.acquire(blocking=False):
                    self.frame_lock_bf_preview.release()
                    print("🔓 DEBUG: BF lock cleared")
        except Exception as e:
            print(f"⚠️ DEBUG: BF lock cleanup error: {e}")
            
        try:
            if hasattr(self, 'frame_lock_od_preview'):
                # Try to acquire and immediately release to clear any stuck state
                if self.frame_lock_od_preview.acquire(blocking=False):
                    self.frame_lock_od_preview.release()
                    print("🔓 DEBUG: OD lock cleared")
        except Exception as e:
            print(f"⚠️ DEBUG: OD lock cleanup error: {e}")
        
        # Force garbage collection
        import gc
        gc.collect()
        
        if lingering_processes:
            print(f"🧹 DEBUG: Force cleanup completed - {len(lingering_processes)} lingering processes cleaned")
        else:
            print("✅ DEBUG: No lingering resources found")
    
    def _reset_shared_memory(self):
        """Reset shared memory arrays to clean state - optimized for speed and deadlock prevention"""
        print("🔄 DEBUG: Resetting shared memory arrays (optimized with timeout)")
        
        try:
            from config import FRAME_SHAPE
            
            frame_size = int(np.prod(FRAME_SHAPE))
            print(f"🔄 DEBUG: Frame size to reset: {frame_size} bytes")
            
            # === FAST, NON-BLOCKING RESET APPROACH WITH TIMEOUT PROTECTION ===
            # Use timeout-based locks to prevent deadlock and skip if can't acquire immediately
            
            # Reset BF shared frame with strict timeout
            if hasattr(self, 'shared_frame_bf_preview') and self.shared_frame_bf_preview:
                print("🔄 DEBUG: Attempting BF lock for reset (non-blocking with timeout)...")
                try:
                    # Use threading timeout for more robust lock acquisition
                    import threading
                    import time
                    
                    lock_acquired = False
                    lock_timeout = 0.1  # 100ms timeout - very short to prevent deadlock
                    start_time = time.time()
                    
                    # Try to acquire lock with timeout
                    while not lock_acquired and (time.time() - start_time) < lock_timeout:
                        lock_acquired = self.frame_lock_bf_preview.acquire(blocking=False)
                        if not lock_acquired:
                            time.sleep(0.001)  # 1ms sleep before retry
                    
                    if lock_acquired:
                        try:
                            # Fast reset using slicing (no loops)
                            shared_array = self.shared_frame_bf_preview.get_obj()
                            shared_array[:] = 0  # Reset all elements to 0
                            print("✅ DEBUG: BF shared memory reset (fast)")
                        except Exception as slice_error:
                            print(f"⚠️ DEBUG: BF reset skipped due to error: {slice_error}")
                        finally:
                            self.frame_lock_bf_preview.release()
                    else:
                        print("⚠️ DEBUG: BF lock busy/timeout - skipping reset (safe deadlock prevention)")
                except Exception as e:
                    print(f"⚠️ DEBUG: BF reset error: {e}")
            
            # Reset OD shared frame with strict timeout
            if hasattr(self, 'shared_frame_od_preview') and self.shared_frame_od_preview:
                print("🔄 DEBUG: Attempting OD lock for reset (non-blocking with timeout)...")
                try:
                    import threading
                    import time
                    
                    lock_acquired = False
                    lock_timeout = 0.1  # 100ms timeout - very short to prevent deadlock
                    start_time = time.time()
                    
                    # Try to acquire lock with timeout
                    while not lock_acquired and (time.time() - start_time) < lock_timeout:
                        lock_acquired = self.frame_lock_od_preview.acquire(blocking=False)
                        if not lock_acquired:
                            time.sleep(0.001)  # 1ms sleep before retry
                    
                    if lock_acquired:
                        try:
                            # Fast reset using slicing (no loops)
                            shared_array = self.shared_frame_od_preview.get_obj()
                            shared_array[:] = 0  # Reset all elements to 0
                            print("✅ DEBUG: OD shared memory reset (fast)")
                        except Exception as slice_error:
                            print(f"⚠️ DEBUG: OD reset skipped due to error: {slice_error}")
                        finally:
                            self.frame_lock_od_preview.release()
                    else:
                        print("⚠️ DEBUG: OD lock busy/timeout - skipping reset (safe deadlock prevention)")
                except Exception as e:
                    print(f"⚠️ DEBUG: OD reset error: {e}")
            
            print("✅ DEBUG: Shared memory reset completed (with timeout protection)")
        
        except Exception as e:
            print(f"❌ DEBUG: Shared memory reset failed: {e}")

    def _check_lock_status(self):
        """
        Check the status of all locks to detect potential deadlocks.
        This is a diagnostic method to help identify lock contention issues.
        """
        print("🔍 DEBUG: Checking lock status for deadlock detection")
        
        lock_status = {}
        
        # Check BF frame lock
        if hasattr(self, 'frame_lock_bf_preview'):
            try:
                acquired = self.frame_lock_bf_preview.acquire(blocking=False)
                if acquired:
                    self.frame_lock_bf_preview.release()
                    lock_status['bf_frame_lock'] = 'Available'
                else:
                    lock_status['bf_frame_lock'] = 'BUSY/LOCKED'
            except Exception as e:
                lock_status['bf_frame_lock'] = f'Error: {e}'
        
        # Check OD frame lock
        if hasattr(self, 'frame_lock_od_preview'):
            try:
                acquired = self.frame_lock_od_preview.acquire(blocking=False)
                if acquired:
                    self.frame_lock_od_preview.release()
                    lock_status['od_frame_lock'] = 'Available'
                else:
                    lock_status['od_frame_lock'] = 'BUSY/LOCKED'
            except Exception as e:
                lock_status['od_frame_lock'] = f'Error: {e}'
        
        # Check annotated frame locks if they exist
        if hasattr(self, 'annotated_frame_lock_bf_preview'):
            try:
                acquired = self.annotated_frame_lock_bf_preview.acquire(blocking=False)
                if acquired:
                    self.annotated_frame_lock_bf_preview.release()
                    lock_status['bf_annotated_lock'] = 'Available'
                else:
                    lock_status['bf_annotated_lock'] = 'BUSY/LOCKED'
            except Exception as e:
                lock_status['bf_annotated_lock'] = f'Error: {e}'
        
        if hasattr(self, 'annotated_frame_lock_od_preview'):
            try:
                acquired = self.annotated_frame_lock_od_preview.acquire(blocking=False)
                if acquired:
                    self.annotated_frame_lock_od_preview.release()
                    lock_status['od_annotated_lock'] = 'Available'
                else:
                    lock_status['od_annotated_lock'] = 'BUSY/LOCKED'
            except Exception as e:
                lock_status['od_annotated_lock'] = f'Error: {e}'
        
        # Report status
        busy_locks = [name for name, status in lock_status.items() if 'BUSY' in status]
        if busy_locks:
            print(f"⚠️ DEBUG: BUSY LOCKS DETECTED: {busy_locks}")
            print("🔍 DEBUG: This may indicate lock contention or deadlock risk")
        else:
            print("✅ DEBUG: All locks are available - no deadlock detected")
        
        print(f"🔍 DEBUG: Lock status summary: {lock_status}")
        return lock_status

    def debug_preview_state(self):
        """Debug method to check the current state of preview components"""
        print("🔍 DEBUG: Current Preview State:")
        print(f"   preview_running: {self.preview_running}")
        print(f"   start_count: {self.start_count}")
        print(f"   stop_count: {self.stop_count}")
        print(f"   processes: {len(self.preview_processes)}")
        print(f"   threads: {len(self.preview_threads)}")
        
        # Check process states
        for i, proc in enumerate(self.preview_processes):
            if proc:
                print(f"   process[{i}]: {proc.name}, alive: {proc.is_alive()}, pid: {getattr(proc, 'pid', 'None')}")
            else:
                print(f"   process[{i}]: None")
        
        # Check thread states
        for i, thread in enumerate(self.preview_threads):
            if thread:
                print(f"   thread[{i}]: {thread.name}, alive: {thread.is_alive()}")
            else:
                print(f"   thread[{i}]: None")
        
        # Check models
        print(f"   BF model loaded: {self.loaded_preview_bf_model is not None}")
        print(f"   OD model loaded: {self.loaded_preview_od_model is not None}")
        
        # Check shared memory
        try:
            bf_has_data = hasattr(self, 'shared_frame_bf_preview') and self.shared_frame_bf_preview is not None
            od_has_data = hasattr(self, 'shared_frame_od_preview') and self.shared_frame_od_preview is not None
            print(f"   BF shared memory: {bf_has_data}")
            print(f"   OD shared memory: {od_has_data}")
        except Exception as e:
            print(f"   Shared memory check error: {e}")
    
    def _check_shared_memory_quality(self):
        """Check the quality of data in shared memory"""
        print("🔍 DEBUG: Checking shared memory data quality...")
        
        try:
            from config import FRAME_SHAPE
            
            # Check BF shared memory
            if hasattr(self, 'shared_frame_bf_preview') and self.shared_frame_bf_preview:
                with self.frame_lock_bf_preview:
                    try:
                        shared_data = self.shared_frame_bf_preview.get_obj()
                        if len(shared_data) > 0:
                            frame_sum = sum(shared_data[:1000])  # Check first 1000 bytes
                            frame_max = max(shared_data[:1000]) if len(shared_data) >= 1000 else 0
                            print(f"🔍 DEBUG: BF shared memory sample - sum:{frame_sum}, max:{frame_max}")
                        else:
                            print("⚠️ DEBUG: BF shared memory is empty")
                    except Exception as e:
                        print(f"❌ DEBUG: Error checking BF shared memory: {e}")
            
            # Check OD shared memory
            if hasattr(self, 'shared_frame_od_preview') and self.shared_frame_od_preview:
                with self.frame_lock_od_preview:
                    try:
                        shared_data = self.shared_frame_od_preview.get_obj()
                        if len(shared_data) > 0:
                            frame_sum = sum(shared_data[:1000])  # Check first 1000 bytes
                            frame_max = max(shared_data[:1000]) if len(shared_data) >= 1000 else 0
                            print(f"🔍 DEBUG: OD shared memory sample - sum:{frame_sum}, max:{frame_max}")
                        else:
                            print("⚠️ DEBUG: OD shared memory is empty")
                    except Exception as e:
                        print(f"❌ DEBUG: Error checking OD shared memory: {e}")
                        
            # Check BF annotated shared memory
            if hasattr(self, 'shared_annotated_bf_preview') and self.shared_annotated_bf_preview:
                with self.annotated_frame_lock_bf_preview:
                    try:
                        shared_data = self.shared_annotated_bf_preview.get_obj()
                        if len(shared_data) > 0:
                            frame_sum = sum(shared_data[:1000])  # Check first 1000 bytes
                            frame_max = max(shared_data[:1000]) if len(shared_data) >= 1000 else 0
                            print(f"🔍 DEBUG: BF annotated shared memory sample - sum:{frame_sum}, max:{frame_max}")
                        else:
                            print("⚠️ DEBUG: BF annotated shared memory is empty")
                    except Exception as e:
                        print(f"❌ DEBUG: Error checking BF annotated shared memory: {e}")
            
            # Check OD annotated shared memory
            if hasattr(self, 'shared_annotated_od_preview') and self.shared_annotated_od_preview:
                with self.annotated_frame_lock_od_preview:
                    try:
                        shared_data = self.shared_annotated_od_preview.get_obj()
                        if len(shared_data) > 0:
                            frame_sum = sum(shared_data[:1000])  # Check first 1000 bytes
                            frame_max = max(shared_data[:1000]) if len(shared_data) >= 1000 else 0
                            print(f"🔍 DEBUG: OD annotated shared memory sample - sum:{frame_sum}, max:{frame_max}")
                        else:
                            print("⚠️ DEBUG: OD annotated shared memory is empty")
                    except Exception as e:
                        print(f"❌ DEBUG: Error checking OD annotated shared memory: {e}")
                        
        except Exception as e:
            print(f"❌ DEBUG: Error in shared memory quality check: {e}")
    
    def _quick_status_check(self):
        """
        Quick status check to update UI immediately after start.
        This provides instant feedback while full validation happens in background.
        """
        try:
            if not self.preview_running:
                return
                
            # Quick check of process status
            alive_processes = [p for p in self.preview_processes if p and p.is_alive()]
            alive_threads = [t for t in self.preview_threads if t and t.is_alive()]
            
            print(f"🔄 DEBUG: Quick status check - {len(alive_processes)}/{len(self.preview_processes)} processes, {len(alive_threads)}/{len(self.preview_threads)} threads alive")
            
            # Update status to RUNNING if processes are alive
            if len(alive_processes) == len(self.preview_processes):
                self.bf_prediction_status.config(text="● RUNNING", fg="#00ff00")
                self.od_prediction_status.config(text="● RUNNING", fg="#00ff00")
                print("✅ DEBUG: Quick check passed - status updated to RUNNING")
            else:
                print(f"⚠️ DEBUG: Quick check - only {len(alive_processes)} processes running")
                
        except Exception as e:
            print(f"❌ DEBUG: Quick status check failed: {e}")

    def _validate_preview_startup(self):
        """Validate that preview started correctly after a delay"""
        print("🔍 DEBUG: Validating preview startup...")
        
        issues = []
        
        # Check if still in running state
        if not self.preview_running:
            issues.append("preview_running is False")
        
        # Check processes
        alive_processes = [p for p in self.preview_processes if p and p.is_alive()]
        if len(alive_processes) != len(self.preview_processes):
            issues.append(f"Not all processes alive: {len(alive_processes)}/{len(self.preview_processes)}")
        
        # Check threads
        alive_threads = [t for t in self.preview_threads if t and t.is_alive()]
        if len(alive_threads) != len(self.preview_threads):
            issues.append(f"Not all threads alive: {len(alive_threads)}/{len(self.preview_threads)}")
        
        if issues:
            print(f"⚠️ DEBUG: Preview startup issues detected: {issues}")
            print("🔄 DEBUG: Attempting recovery...")
            # Optionally try to restart or provide user feedback
            self.bf_prediction_status.config(text="● STARTUP ISSUES", fg="#ffc107")
            self.od_prediction_status.config(text="● STARTUP ISSUES", fg="#ffc107")
        else:
            print("✅ DEBUG: Preview startup validation successful")
            
        # Print current state for debugging
        self.debug_preview_state()
        
        # Check shared memory for data quality
        self._check_shared_memory_quality()
    
    def run_bf_preview(self):
        if self.bf_camera is None:
            return  # BF camera not enabled
            
        while self.preview_running and self.bf_camera and self.bf_camera.isOpened():
            try:
                ret, frame = self.bf_camera.read()
                if not ret:
                    print("❌ BF Camera: Failed to read frame")
                    time.sleep(0.1)
                    continue
                
                # Get threshold from app settings
                threshold = getattr(self.app, 'bf_conf_threshold', 0.25)
                
                # Run YOLO inference using the selected model from inference tab
                if self.loaded_bf_model:
                    try:
                        results = self.loaded_bf_model(frame, conf=threshold, verbose=False)
                        
                        # Process results
                        annotated_frame = frame.copy()
                        max_confidence = 0
                        
                        for result in results:
                            if result.boxes is not None and len(result.boxes) > 0:
                                for box in result.boxes:
                                    confidence = float(box.conf[0])
                                    max_confidence = max(max_confidence, confidence)
                                    
                                    # Draw bounding boxes
                                    x1, y1, x2, y2 = box.xyxy[0].int().tolist()
                                    color = (0, 255, 0) if confidence >= threshold else (0, 0, 255)
                                    cv2.rectangle(annotated_frame, (x1, y1), (x2, y2), color, 2)
                                    
                                    # Add confidence text
                                    label = f"BF: {confidence:.2f}"
                                    cv2.putText(annotated_frame, label, (x1, y1-10), 
                                              cv2.FONT_HERSHEY_SIMPLEX, 0.6, color, 2)
                        
                        # Update status indicator
                        if max_confidence > 0:
                            if max_confidence >= threshold:
                                status = "ACCEPTED"
                                status_color = "#00ff00"
                            else:
                                status = "REJECTED"
                                status_color = "#ff0000"
                            
                            self.parent.after(0, lambda s=status, c=status_color: 
                                             self.bf_prediction_status.config(text=f"● {s}", fg=c))
                        
                        # Convert and display the frame
                        processed_frame = self.process_frame_for_display(annotated_frame, "bf")
                        self.parent.after(0, lambda img=processed_frame: self.update_bf_canvas(img))
                        
                    except Exception as model_error:
                        # Fallback: show raw camera feed
                        processed_frame = self.process_frame_for_display(frame, "bf")
                        self.parent.after(0, lambda img=processed_frame: self.update_bf_canvas(img))
                        print(f"BF Model inference error: {model_error}")
                
                else:
                    # No model available - show raw camera feed with message
                    processed_frame = self.process_frame_for_display(frame, "bf")
                    self.parent.after(0, lambda img=processed_frame: self.update_bf_canvas(img))
                    
                    # Update status to show no model
                    self.parent.after(0, lambda: self.bf_prediction_status.config(text="● NO MODEL", fg="#ffc107"))
                
                time.sleep(0.033)  # ~90 FPS
                
            except Exception as e:
                print(f"BF Preview error: {e}")
                break
    
    def run_od_preview(self):
        if self.od_camera is None:
            return  # OD camera not enabled
            
        while self.preview_running and self.od_camera and self.od_camera.isOpened():
            try:
                # Small delay to avoid camera conflicts (only needed when sharing cameras)
                if self.bf_camera == self.od_camera:
                    time.sleep(0.02)
                ret, frame = self.od_camera.read()
                if not ret:
                    print("❌ OD Camera: Failed to read frame")
                    time.sleep(0.1)
                    continue
                
                # Get threshold from app settings
                threshold = getattr(self.app, 'od_conf_threshold', 0.25)
                
                # Run YOLO inference using the selected model from inference tab
                if self.loaded_od_model:
                    try:
                        results = self.loaded_od_model(frame, conf=threshold, verbose=False)
                        
                        # Process results
                        annotated_frame = frame.copy()
                        max_confidence = 0
                        
                        for result in results:
                            if result.boxes is not None and len(result.boxes) > 0:
                                for box in result.boxes:
                                    confidence = float(box.conf[0])
                                    max_confidence = max(max_confidence, confidence)
                                    
                                    # Draw bounding boxes
                                    x1, y1, x2, y2 = box.xyxy[0].int().tolist()
                                    color = (0, 255, 0) if confidence >= threshold else (0, 0, 255)
                                    cv2.rectangle(annotated_frame, (x1, y1), (x2, y2), color, 2)
                                    
                                    # Add confidence text
                                    label = f"OD: {confidence:.2f}"
                                    cv2.putText(annotated_frame, label, (x1, y1-10), 
                                              cv2.FONT_HERSHEY_SIMPLEX, 0.6, color, 2)
                        
                        # Update status indicator
                        if max_confidence > 0:
                            if max_confidence >= threshold:
                                status = "ACCEPTED"
                                status_color = "#00ff00"
                            else:
                                status = "REJECTED"
                                status_color = "#ff0000"
                            
                            self.parent.after(0, lambda s=status, c=status_color: 
                                             self.od_prediction_status.config(text=f"● {s}", fg=c))
                        
                        # Convert and display the frame
                        processed_frame = self.process_frame_for_display(annotated_frame, "od")
                        self.parent.after(0, lambda img=processed_frame: self.update_od_canvas(img))
                        
                    except Exception as model_error:
                        # Fallback: show raw camera feed
                        processed_frame = self.process_frame_for_display(frame, "od")
                        self.parent.after(0, lambda img=processed_frame: self.update_od_canvas(img))
                        print(f"OD Model inference error: {model_error}")
                
                else:
                    # No model available - show raw camera feed with message
                    processed_frame = self.process_frame_for_display(frame, "od")
                    self.parent.after(0, lambda img=processed_frame: self.update_od_canvas(img))
                    
                    # Update status to show no model
                    self.parent.after(0, lambda: self.od_prediction_status.config(text="● NO MODEL", fg="#ffc107"))
                
                time.sleep(0.033)  # ~90 FPS
                
            except Exception as e:
                print(f"OD Preview error: {e}")
                break
    
    def process_frame_for_display(self, frame, canvas_type="bf"):
        """
        Convert OpenCV frame to PIL Image for display in canvas with intelligent compression.
        
        Implements smart frame compression to ensure full frame visibility:
        - Maintains aspect ratio to prevent distortion
        - Scales frame to fit within canvas while showing all content
        - Uses high-quality interpolation for better image quality
        - Centers the frame within the canvas with black padding if needed
        
        Args:
            frame: OpenCV frame (BGR format)
            canvas_type: "bf" or "od" to determine target canvas
            
        Returns:
            PIL Image ready for tkinter display
        """
        try:
            # Get canvas dimensions
            canvas_width, canvas_height = self.canvas_width, self.canvas_height
            
            # Get original frame dimensions
            frame_height, frame_width = frame.shape[:2]
            
            print(f"🔍 {canvas_type.upper()} Frame: Original {frame_width}x{frame_height} → Canvas {canvas_width}x{canvas_height}")
            
            # Apply compression mode-specific processing
            if self.compression_mode == "smart_fit":
                # Maintain aspect ratio, fit entire frame with padding
                width_scale = canvas_width / frame_width
                height_scale = canvas_height / frame_height
                scale_factor = min(width_scale, height_scale)
                
                new_width = int(frame_width * scale_factor)
                new_height = int(frame_height * scale_factor)
                
                # Create canvas-sized image with black background
                canvas_image = np.zeros((canvas_height, canvas_width, 3), dtype=np.uint8)
                
                # Center the resized frame
                x_offset = (canvas_width - new_width) // 2
                y_offset = (canvas_height - new_height) // 2
                
            elif self.compression_mode == "fill_canvas":
                # Fill entire canvas, may crop edges
                width_scale = canvas_width / frame_width
                height_scale = canvas_height / frame_height
                scale_factor = max(width_scale, height_scale)  # Use larger scale to fill
                
                new_width = int(frame_width * scale_factor)
                new_height = int(frame_height * scale_factor)
                
                # Create canvas-sized image
                canvas_image = np.zeros((canvas_height, canvas_width, 3), dtype=np.uint8)
                
                # Center and crop if necessary
                x_offset = (canvas_width - new_width) // 2
                y_offset = (canvas_height - new_height) // 2
                
            else:  # preserve_quality
                # Minimal compression, may not fit entirely
                max_scale = 0.95  # Limit scaling to preserve quality
                width_scale = min(canvas_width / frame_width, max_scale)
                height_scale = min(canvas_height / frame_height, max_scale)
                scale_factor = min(width_scale, height_scale)
                
                new_width = int(frame_width * scale_factor)
                new_height = int(frame_height * scale_factor)
                
                # Create canvas-sized image with black background
                canvas_image = np.zeros((canvas_height, canvas_width, 3), dtype=np.uint8)
                
                # Center the frame
                x_offset = (canvas_width - new_width) // 2
                y_offset = (canvas_height - new_height) // 2
            
            print(f"📏 {canvas_type.upper()} {self.compression_mode}: {scale_factor:.3f}x → {new_width}x{new_height}")
            
            # Choose interpolation based on quality setting
            if self.compression_quality == "high":
                if scale_factor < 1.0:
                    interpolation = cv2.INTER_AREA  # Best for downscaling
                else:
                    interpolation = cv2.INTER_CUBIC  # Best for upscaling
            elif self.compression_quality == "medium":
                interpolation = cv2.INTER_LINEAR  # Balanced
            else:  # fast
                interpolation = cv2.INTER_NEAREST  # Fastest
            
            # Resize frame with selected interpolation
            resized_frame = cv2.resize(frame, (new_width, new_height), interpolation=interpolation)
            
            # Handle different placement modes
            if self.compression_mode == "fill_canvas" and (new_width > canvas_width or new_height > canvas_height):
                # Crop the resized frame to fit canvas
                crop_x = max(0, (new_width - canvas_width) // 2)
                crop_y = max(0, (new_height - canvas_height) // 2)
                
                end_x = min(new_width, crop_x + canvas_width)
                end_y = min(new_height, crop_y + canvas_height)
                
                cropped_frame = resized_frame[crop_y:end_y, crop_x:end_x]
                
                # Place cropped frame in canvas
                place_h, place_w = cropped_frame.shape[:2]
                canvas_image[0:place_h, 0:place_w] = cropped_frame
            else:
                # Place the resized frame in the center of the canvas
                end_y = min(canvas_height, y_offset + new_height)
                end_x = min(canvas_width, x_offset + new_width)
                
                # Handle negative offsets (frame larger than canvas)
                start_y = max(0, y_offset)
                start_x = max(0, x_offset)
                
                frame_start_y = max(0, -y_offset)
                frame_start_x = max(0, -x_offset)
                
                canvas_image[start_y:end_y, start_x:end_x] = resized_frame[
                    frame_start_y:frame_start_y + (end_y - start_y),
                    frame_start_x:frame_start_x + (end_x - start_x)
                ]
            
            # Convert to PIL Image
            img = PIL.Image.fromarray(cv2.cvtColor(canvas_image, cv2.COLOR_BGR2RGB))
            
            # Log compression info occasionally for debugging
            if hasattr(self, '_frame_count'):
                self._frame_count += 1
            else:
                self._frame_count = 1
                
            if self._frame_count % 100 == 0:  # Log every 100 frames
                compression_ratio = (frame_width * frame_height) / (new_width * new_height)
                print(f"📊 {canvas_type.upper()} Compression: {compression_ratio:.1f}x reduction, Full frame visible")
            
            return img
            
        except Exception as e:
            print(f"❌ Error processing frame for {canvas_type} display: {e}")
            # Return error image with canvas dimensions
            try:
                canvas_width, canvas_height = self.canvas_width, self.canvas_height
                error_image = PIL.Image.new('RGB', (canvas_width, canvas_height), (50, 0, 0))
                from PIL import ImageDraw, ImageFont
                draw = ImageDraw.Draw(error_image)
                try:
                    font = ImageFont.load_default()
                    draw.text((canvas_width//2, canvas_height//2), "Camera Error\nFrame Processing Failed", 
                             fill=(255, 255, 255), font=font, anchor="mm", align="center")
                except:
                    pass
                return error_image
            except:
                return PIL.Image.new('RGB', (self.canvas_width, self.canvas_height), (50, 0, 0))
    
    def update_bf_canvas(self, pil_image):
        """Update the BigFace canvas with the processed image"""
        try:
            # print(f"🎨 DEBUG: update_bf_canvas called")
            # print(f"🎨 DEBUG: Input image type: {type(pil_image)}")
            
            # Validate inputs - pil_image should be either PIL.Image or PhotoImage
            if pil_image is None or self.bf_preview_canvas is None:
                # print("⚠️ BF canvas update: Invalid inputs")
                # print(f"🎨 DEBUG: pil_image is None: {pil_image is None}")
                # print(f"🎨 DEBUG: bf_preview_canvas is None: {self.bf_preview_canvas is None}")
                return
            
            # Check if preview is still running - don't update if stopped
            if not self.preview_running:
                print("⚠️ BF canvas update: Preview not running, skipping update")
                return
            
            # print(f"🎨 DEBUG: Canvas widget info - exists: {self.bf_preview_canvas.winfo_exists()}")
            # print(f"🎨 DEBUG: Canvas visible: {self.bf_preview_canvas.winfo_viewable()}")
            # print(f"🎨 DEBUG: Canvas mapped: {self.bf_preview_canvas.winfo_ismapped()}")
            # print(f"🎨 DEBUG: Canvas width: {self.bf_preview_canvas.winfo_width()}")
            # print(f"🎨 DEBUG: Canvas height: {self.bf_preview_canvas.winfo_height()}")
            # print(f"🎨 DEBUG: Canvas size: {self.canvas_width}x{self.canvas_height}")
            
            # Clear any placeholder content first
            self.bf_preview_canvas.delete("bf_placeholder")
            
            # Handle both PIL.Image and PhotoImage inputs
            if isinstance(pil_image, PIL.ImageTk.PhotoImage):
                # Already a PhotoImage, use directly
                # print(f"🎨 DEBUG: Using existing PhotoImage")
                imgtk = pil_image
            elif hasattr(pil_image, 'mode'):
                # PIL Image, convert to PhotoImage
                # print(f"🎨 DEBUG: Converting PIL Image to PhotoImage")
                imgtk = PIL.ImageTk.PhotoImage(image=pil_image)
            else:
                print(f"⚠️ BF canvas update: Unexpected image type: {type(pil_image)}")
                return

            # print(f"🎨 DEBUG: Final PhotoImage: {imgtk}")

            # Create or update canvas image item - CENTER the image
            # Use actual canvas widget dimensions for centering
            actual_canvas_width = self.bf_preview_canvas.winfo_width()
            actual_canvas_height = self.bf_preview_canvas.winfo_height()
            canvas_center_x = actual_canvas_width // 2
            canvas_center_y = actual_canvas_height // 2
            # print(f"🎨 DEBUG: Actual canvas size: {actual_canvas_width}x{actual_canvas_height}")
            # print(f"🎨 DEBUG: Canvas center: ({canvas_center_x}, {canvas_center_y})")

            if not hasattr(self, "_bf_prev_img_id") or self._bf_prev_img_id is None:
                # Create new image item on canvas (centered)
                # print(f"🎨 DEBUG: Creating new canvas image item")
                self._bf_prev_img_id = self.bf_preview_canvas.create_image(canvas_center_x, canvas_center_y, anchor=tk.CENTER, image=imgtk)
                # print(f"🎨 DEBUG: Created image item with ID: {self._bf_prev_img_id}")
            else:
                # Update existing image item
                # print(f"🎨 DEBUG: Updating existing canvas image item (ID: {self._bf_prev_img_id})")
                try:
                    self.bf_preview_canvas.itemconfig(self._bf_prev_img_id, image=imgtk)
                    # Ensure it's still centered
                    self.bf_preview_canvas.coords(self._bf_prev_img_id, canvas_center_x, canvas_center_y)
                    # print(f"🎨 DEBUG: Updated existing image item successfully")
                except tk.TclError:
                    # Item doesn't exist anymore, create new one
                    # print(f"🎨 DEBUG: Previous item doesn't exist, creating new one")
                    self._bf_prev_img_id = self.bf_preview_canvas.create_image(canvas_center_x, canvas_center_y, anchor=tk.CENTER, image=imgtk)
                    # print(f"🎨 DEBUG: Created new image item with ID: {self._bf_prev_img_id}")

            # Keep reference to prevent garbage collection
            # print(f"🎨 DEBUG: Setting canvas image reference")
            self.bf_preview_canvas.image = imgtk
            
            # Store current frame for capture (convert PIL to OpenCV format)
            try:
                if hasattr(pil_image, 'mode'):
                    # Convert PIL Image to OpenCV format for capture
                    self.current_bf_frame = cv2.cvtColor(np.array(pil_image), cv2.COLOR_RGB2BGR)
                    # print(f"🎨 DEBUG: Stored BF frame for capture")
            except Exception as store_error:
                print(f"⚠️ Could not store BF frame for capture: {store_error}")
             
            # Force canvas refresh
            # print(f"🎨 DEBUG: Forcing canvas refresh")
            self.bf_preview_canvas.update_idletasks()
            # print(f"🎨 DEBUG: Canvas refresh completed")
                 
        except Exception as e:
            print(f"❌ BF canvas update failed: {e}")
            import traceback
            print(f"🔍 BF canvas error: {traceback.format_exc()}")
    
    def update_od_canvas(self, pil_image):
        """Update the OD canvas with the processed image"""
        try:
            # Validate inputs - pil_image should be either PIL.Image or PhotoImage
            if pil_image is None or self.od_preview_canvas is None:
                print("⚠️ OD canvas update: Invalid inputs")
                return
            
            # Check if preview is still running - don't update if stopped
            if not self.preview_running:
                print("⚠️ OD canvas update: Preview not running, skipping update")
                return
            
            # Clear any placeholder content first
            self.od_preview_canvas.delete("od_placeholder")
            
            # Handle both PIL.Image and PhotoImage inputs
            if isinstance(pil_image, PIL.ImageTk.PhotoImage):
                # Already a PhotoImage, use directly
                imgtk = pil_image
            elif hasattr(pil_image, 'mode'):
                # PIL Image, convert to PhotoImage
                imgtk = PIL.ImageTk.PhotoImage(image=pil_image)
            else:
                print(f"⚠️ OD canvas update: Unexpected image type: {type(pil_image)}")
                return
            
            # Create or update canvas image item
            # Use actual canvas widget dimensions for centering
            actual_canvas_width = self.od_preview_canvas.winfo_width()
            actual_canvas_height = self.od_preview_canvas.winfo_height()
            canvas_center_x = actual_canvas_width // 2
            canvas_center_y = actual_canvas_height // 2
            # print(f"🎨 DEBUG: OD actual canvas size: {actual_canvas_width}x{actual_canvas_height}")
            # print(f"🎨 DEBUG: OD canvas center: ({canvas_center_x}, {canvas_center_y})")
            
            if not hasattr(self, "_od_prev_img_id") or self._od_prev_img_id is None:
                # Create new image item on canvas (centered)
                self._od_prev_img_id = self.od_preview_canvas.create_image(canvas_center_x, canvas_center_y, anchor=tk.CENTER, image=imgtk)
            else:
                # Update existing image item
                try:
                    self.od_preview_canvas.itemconfig(self._od_prev_img_id, image=imgtk)
                    # Ensure it's still centered
                    self.od_preview_canvas.coords(self._od_prev_img_id, canvas_center_x, canvas_center_y)
                except tk.TclError:
                    # Item doesn't exist anymore, create new one
                    self._od_prev_img_id = self.od_preview_canvas.create_image(canvas_center_x, canvas_center_y, anchor=tk.CENTER, image=imgtk)
            
            # Keep reference to prevent garbage collection
            self.od_preview_canvas.image = imgtk
            
            # Store current frame for capture (convert PIL to OpenCV format)
            try:
                if hasattr(pil_image, 'mode'):
                    # Convert PIL Image to OpenCV format for capture
                    self.current_od_frame = cv2.cvtColor(np.array(pil_image), cv2.COLOR_RGB2BGR)
                    # print(f"🎨 DEBUG: Stored OD frame for capture")
            except Exception as store_error:
                print(f"⚠️ Could not store OD frame for capture: {store_error}")
                
            # Force canvas refresh
            self.od_preview_canvas.update_idletasks()
                
        except Exception as e:
            print(f"❌ OD canvas update failed: {e}")
            import traceback
            print(f"🔍 OD canvas error: {traceback.format_exc()}")
    
    def _thread_safe_bf_canvas_update(self, pil_image, frame_count):
        """Thread-safe wrapper for BF canvas updates"""
        try:
            print(f"🔧 DEBUG: _thread_safe_bf_canvas_update called for frame {frame_count}")
            print(f"🔧 DEBUG: PIL image type: {type(pil_image)}")
            print(f"🔧 DEBUG: PIL image size: {getattr(pil_image, 'size', 'N/A')}")
            print(f"🔧 DEBUG: Canvas exists: {hasattr(self, 'bf_preview_canvas') and self.bf_preview_canvas is not None}")
            
            # Convert PIL Image to PhotoImage for canvas update
            if isinstance(pil_image, PIL.Image.Image):
                print(f"🔧 DEBUG: Converting PIL Image to PhotoImage...")
                imgtk = PIL.ImageTk.PhotoImage(image=pil_image)
                print(f"🔧 DEBUG: PhotoImage created: {imgtk}")
                print(f"🔧 DEBUG: PhotoImage width: {imgtk.width()}, height: {imgtk.height()}")
                print(f"🔧 DEBUG: Calling update_bf_canvas...")
                self.update_bf_canvas(imgtk)
                print(f"✅ DEBUG: BF canvas updated successfully for frame {frame_count}")
            else:
                print(f"⚠️ DEBUG: BF canvas update - invalid image type: {type(pil_image)}")
        except Exception as e:
            print(f"❌ Thread-safe BF canvas update failed for frame {frame_count}: {e}")
            import traceback
            print(f"🔍 BF canvas update error: {traceback.format_exc()}")
    
    def _thread_safe_od_canvas_update(self, pil_image, frame_count):
        """Thread-safe wrapper for OD canvas updates"""
        try:
            print(f"🔧 DEBUG: _thread_safe_od_canvas_update called for frame {frame_count}")
            print(f"🔧 DEBUG: OD PIL image type: {type(pil_image)}")
            
            # Convert PIL Image to PhotoImage for canvas update
            if isinstance(pil_image, PIL.Image.Image):
                print(f"🔧 DEBUG: Converting OD PIL Image to PhotoImage...")
                imgtk = PIL.ImageTk.PhotoImage(image=pil_image)
                print(f"🔧 DEBUG: OD PhotoImage created: {imgtk}")
                self.update_od_canvas(imgtk)
                print(f"✅ DEBUG: OD canvas updated successfully for frame {frame_count}")
            else:
                print(f"⚠️ DEBUG: OD canvas update - invalid image type: {type(pil_image)}")
        except Exception as e:
            print(f"❌ Thread-safe OD canvas update failed for frame {frame_count}: {e}")
            import traceback
            print(f"🔍 OD canvas update error: {traceback.format_exc()}")
    
    def _optimized_bf_canvas_update(self, pil_image, frame_count):
        """🔹 FEATURE 2: OPTIMIZED canvas update function with reduced debug output"""
        try:
            # Minimal logging - only log errors or every 100 frames
            debug_this_frame = (frame_count % 100 == 0)
            
            if debug_this_frame:
                print(f"🔧 Optimized BF canvas update - frame {frame_count}")
            
            # Convert PIL Image to PhotoImage for canvas update
            if isinstance(pil_image, PIL.Image.Image):
                imgtk = PIL.ImageTk.PhotoImage(image=pil_image)
                self.update_bf_canvas(imgtk)
                
                if debug_this_frame:
                    print(f"✅ BF canvas updated - frame {frame_count}")
            else:
                if debug_this_frame:
                    print(f"⚠️ BF canvas update - invalid image type: {type(pil_image)}")
        except Exception as e:
            # Always log errors
            print(f"❌ Optimized BF canvas update failed for frame {frame_count}: {e}")

    def _optimized_od_canvas_update(self, pil_image, frame_count):
        """🔹 FEATURE 2: OPTIMIZED canvas update function with reduced debug output"""
        try:
            # Minimal logging - only log errors or every 100 frames
            debug_this_frame = (frame_count % 100 == 0)
            
            if debug_this_frame:
                print(f"🔧 Optimized OD canvas update - frame {frame_count}")
            
            # Convert PIL Image to PhotoImage for canvas update
            if isinstance(pil_image, PIL.Image.Image):
                imgtk = PIL.ImageTk.PhotoImage(image=pil_image)
                self.update_od_canvas(imgtk)
                
                if debug_this_frame:
                    print(f"✅ OD canvas updated - frame {frame_count}")
            else:
                if debug_this_frame:
                    print(f"⚠️ OD canvas update - invalid image type: {type(pil_image)}")
        except Exception as e:
            # Always log errors
            print(f"❌ Optimized OD canvas update failed for frame {frame_count}: {e}")
    
    def save_model_preview_settings(self):
        """
        Save model preview settings including confidence thresholds, defect thresholds, and selected models to database.
        
        This method collects all threshold values from the model preview tab sliders,
        saves them to the database, sets the selected models as active, and immediately updates shared_data for running processes.
        """
        try:
            print("🔧 Starting model preview settings save...")
            
            # Get selected models from preview tab dropdowns
            selected_od_model = self.preview_od_model_var.get()
            selected_bf_model = self.preview_bf_model_var.get()
            
            print(f"🔧 Selected OD Model: {selected_od_model}")
            print(f"🔧 Selected BF Model: {selected_bf_model}")
            
            # Collect confidence threshold values from sliders (BF first, then OD)
            bf_conf_threshold = None
            od_conf_threshold = None
            
            if hasattr(self.app, 'bf_conf_slider_value'):
                bf_conf_percent = float(self.app.bf_conf_slider_value.get())
                bf_conf_threshold = bf_conf_percent / 100.0
                self.app.bf_conf_threshold = bf_conf_threshold
                print(f"🔧 Collected BF Confidence: {bf_conf_percent}% ({bf_conf_threshold})")
            
            if hasattr(self.app, 'od_conf_slider_value'):
                od_conf_percent = float(self.app.od_conf_slider_value.get())
                od_conf_threshold = od_conf_percent / 100.0
                self.app.od_conf_threshold = od_conf_threshold
                print(f"🔧 Collected OD Confidence: {od_conf_percent}% ({od_conf_threshold})")
            
            # IMMEDIATELY update shared_data for running processes (CRITICAL)
            if hasattr(self.app, 'shared_data'):
                if bf_conf_threshold is not None:
                    self.app.shared_data['bf_conf_threshold'] = bf_conf_threshold
                    print(f"✅ Updated shared_data BF confidence: {bf_conf_threshold}")
                
                if od_conf_threshold is not None:
                    self.app.shared_data['od_conf_threshold'] = od_conf_threshold
                    print(f"✅ Updated shared_data OD confidence: {od_conf_threshold}")
                
                print("🚀 CRITICAL: Shared data updated - processes will use new confidence values immediately!")
            else:
                print("⚠️ WARNING: shared_data not available - processes may not get updated values")
            
            # Collect defect thresholds from sliders (BF first, then OD)
            bf_thresholds = self._collect_defect_thresholds_from_sliders(is_od=False)
            od_thresholds = self._collect_defect_thresholds_from_sliders(is_od=True)
            
            print(f"🔧 Collected BF Defect Thresholds: {bf_thresholds}")
            print(f"🔧 Collected OD Defect Thresholds: {od_thresholds}")
            
            # Validate threshold values
            if not self._validate_threshold_values():
                print("❌ Threshold validation failed")
                messagebox.showerror("Validation Error", 
                                   "Invalid threshold values detected. Please check your settings.")
                return
            
                        # Get current user info
            employee_id = getattr(self.app, 'current_user', 'UNKNOWN')
            
            # Save selected models as active models (BF first, then OD)
            from database import db_manager
            model_save_success = True
            model_save_messages = []
            
            if selected_bf_model and selected_bf_model != "":
                # Get BF model ID
                bf_models = db_manager.get_bigface_models()
                bf_model_data = next((m for m in bf_models if m['model_name'] == selected_bf_model), None)
                if bf_model_data:
                    success, message = db_manager.set_active_bigface_model(bf_model_data['id'], employee_id)
                    if success:
                        print(f"✅ Set active BF model: {selected_bf_model}")
                        model_save_messages.append(f"Active BF Model: {selected_bf_model}")
                        # Update app references
                        self.app.model_bigface_path = bf_model_data['model_path']
                        self.app.current_bf_model = bf_model_data
                        if hasattr(self.app, 'bf_model_var'):
                            self.app.bf_model_var.set(selected_bf_model)
                    else:
                        print(f"❌ Failed to set active BF model: {message}")
                        model_save_success = False
                        model_save_messages.append(f"Failed to set BF model: {message}")
                else:
                    print(f"❌ BF model '{selected_bf_model}' not found in database")
                    model_save_success = False
                    model_save_messages.append(f"BF model '{selected_bf_model}' not found")
            
            if selected_od_model and selected_od_model != "":
                # Get OD model ID
                od_models = db_manager.get_od_models()
                od_model_data = next((m for m in od_models if m['model_name'] == selected_od_model), None)
                if od_model_data:
                    success, message = db_manager.set_active_od_model(od_model_data['id'], employee_id)
                    if success:
                        print(f"✅ Set active OD model: {selected_od_model}")
                        model_save_messages.append(f"Active OD Model: {selected_od_model}")
                        # Update app references
                        self.app.model_od_path = od_model_data['model_path']
                        self.app.current_od_model = od_model_data
                        if hasattr(self.app, 'od_model_var'):
                            self.app.od_model_var.set(selected_od_model)
                    else:
                        print(f"❌ Failed to set active OD model: {message}")
                        model_save_success = False
                        model_save_messages.append(f"Failed to set OD model: {message}")
                else:
                    print(f"❌ OD model '{selected_od_model}' not found in database")
                    model_save_success = False
                    model_save_messages.append(f"OD model '{selected_od_model}' not found")

            # Save to database
            try:
                if hasattr(self.app, 'db_manager') and self.app.db_manager:
                    # Generate session ID for tracking
                    from datetime import datetime
                    session_id = f"GUI_SESSION_{datetime.now().strftime('%Y%m%d_%H%M%S')}"
                    
                    # Save OD thresholds
                    if od_conf_threshold is not None:
                        od_thresholds['model_confidence'] = od_conf_threshold
                    
                    success_od, msg_od = self.app.db_manager.save_od_thresholds(
                        employee_id, od_thresholds, session_id=session_id, model_name=selected_od_model
                    )
                    
                    # Save BF thresholds
                    if bf_conf_threshold is not None:
                        bf_thresholds['model_confidence'] = bf_conf_threshold
                    
                    success_bf, msg_bf = self.app.db_manager.save_bigface_thresholds(
                        employee_id, bf_thresholds, session_id=session_id, model_name=selected_bf_model
                    )
                    
                    if success_od and success_bf:
                        print("✅ All thresholds saved to database successfully")
                        print(f"   OD: {msg_od}")
                        print(f"   BF: {msg_bf}")
                        
                        # Build detailed success message including selected models and defect thresholds
                        success_message = f"✅ Settings saved successfully to database\n\n"
                        
                        # Selected Models Section
                        if model_save_messages:
                            success_message += f"🎯 ACTIVE MODELS:\n"
                            for msg in model_save_messages:
                                success_message += f"   • {msg}\n"
                            success_message += "\n"
                        
                        # Model Confidence Section (BF first, then OD)
                        success_message += f"📊 MODEL CONFIDENCE:\n"
                        success_message += f"🔧 BF Confidence: {int(bf_conf_percent)}%\n"
                        success_message += f"🔧 OD Confidence: {int(od_conf_percent)}%\n\n"
                        
                        # BigFace Defect Thresholds Section (BF first)
                        if bf_thresholds:
                            success_message += f"🎯 BIGFACE DEFECT THRESHOLDS:\n"
                            for defect, value in bf_thresholds.items():
                                if defect != 'model_confidence':  # Skip model confidence (already shown above)
                                    # Format defect name for better display (capitalize and clean up)
                                    display_name = defect.replace('_', ' ').title()
                                    success_message += f"   • {display_name}: {value}%\n"
                            success_message += "\n"
                        
                        # OD Defect Thresholds Section (OD second)
                        if od_thresholds:
                            success_message += f"🎯 OD DEFECT THRESHOLDS:\n"
                            for defect, value in od_thresholds.items():
                                if defect != 'model_confidence':  # Skip model confidence (already shown above)
                                    # Format defect name for better display (capitalize and clean up)
                                    display_name = defect.replace('_', ' ').title()
                                    success_message += f"   • {display_name}: {value}%\n"
                            success_message += "\n"
                        
                        success_message += f"🚀 Changes applied immediately to inference page!\nSelected models are now active."
                        
                        # Show success message with all threshold details
                        messagebox.showinfo("Settings Saved Successfully", success_message)
                        
                        # Refresh model display in inference tab to show selected models
                        if hasattr(self.app, 'inference_tab'):
                            try:
                                self.app.inference_tab.load_active_models_display()
                                print("✅ Refreshed inference tab model display")
                            except Exception as refresh_error:
                                print(f"⚠️ Warning: Could not refresh inference tab: {refresh_error}")
                        
                        # Mark settings as saved (update button appearance)
                        if hasattr(self.app, 'mark_settings_saved'):
                            self.app.mark_settings_saved()
                        
                        # AUTOMATIC THRESHOLD LOADING: Load thresholds for the currently selected models
                        # This ensures the UI reflects the saved values from database
                        print("🔄 Automatically loading thresholds from database after save...")
                        try:
                            if selected_od_model and selected_od_model != "":
                                self.load_model_specific_thresholds('OD', selected_od_model)
                            if selected_bf_model and selected_bf_model != "":
                                self.load_model_specific_thresholds('BIGFACE', selected_bf_model)
                            print("✅ Automatic threshold loading completed")
                        except Exception as load_error:
                            print(f"⚠️ Warning: Automatic threshold loading failed: {load_error}")
                        
                        # Log the successful save
                        if hasattr(self.app, 'db_manager'):
                            self.app.db_manager.log_system_event(
                                employee_id, 
                                "THRESHOLD_SAVE_SUCCESS", 
                                f"OD_conf:{od_conf_threshold}, BF_conf:{bf_conf_threshold}, Session:{session_id}"
                            )
                        
                        # === ENHANCED BACKUP SYSTEM INTEGRATION ===
                        # Update backup system when Save Settings is clicked during preview
                        if (self.threshold_backup_system and 
                            hasattr(self.threshold_backup_system, 'preview_is_running') and 
                            self.threshold_backup_system.preview_is_running):
                            print("💾 Updating enhanced backup system with saved state")
                            self.threshold_backup_system.backup_last_saved_state()
                        
                        return True
                    else:
                        error_msgs = []
                        if not success_od:
                            error_msgs.append(f"OD: {msg_od}")
                        if not success_bf:
                            error_msgs.append(f"BF: {msg_bf}")
                        
                        error_msg = "Failed to save some thresholds to database:\n" + "\n".join(error_msgs)
                        print(f"❌ {error_msg}")
                        messagebox.showerror("Save Error", error_msg)
                        return False
                else:
                    print("⚠️ Database manager not available")
                    messagebox.showwarning("Database Warning", 
                                         "Database not available. Settings saved locally but may not persist.")
                    return False
                    
            except Exception as db_error:
                print(f"❌ Database save error: {db_error}")
                messagebox.showerror("Database Error", 
                                   f"Failed to save to database: {str(db_error)}\n\n"
                                   f"However, running processes have been updated with new values.")
                return False
            
        except Exception as e:
            print(f"❌ Error saving model preview settings: {e}")
            messagebox.showerror("Save Error", 
                               f"An error occurred while saving settings: {str(e)}")
            return False
    
    def _collect_defect_thresholds_from_sliders(self, is_od=True):
        """
        Collect defect threshold values from sliders in the model preview tab.
        Uses dynamic class names from the actual model instead of static mapping.
        
        Args:
            is_od (bool): True for OD thresholds, False for BF thresholds
            
        Returns:
            dict: Dictionary of defect thresholds with actual class names as keys
        """
        try:
            thresholds = {}
            model_type = "OD" if is_od else "BF"
            print(f"🔧 Collecting {model_type} defect thresholds from model preview sliders...")
            
            # Get the appropriate threshold dictionary (contains actual dynamic class names)
            source_thresholds = self.app.od_defect_thresholds if is_od else self.app.bf_defect_thresholds
            
            print(f"   🔍 Current {model_type} thresholds: {source_thresholds}")
            
            # Use the actual class names from the dynamic thresholds
            for class_name, current_value in source_thresholds.items():
                # Use the actual class name as the key (this matches what the model produces)
                thresholds[class_name] = current_value
                print(f"   📊 Collected {model_type} {class_name}: {current_value}%")
            
            print(f"✅ {model_type} defect threshold collection completed: {thresholds}")
            return thresholds
            
        except Exception as e:
            print(f"❌ Error collecting {model_type} defect thresholds: {e}")
            # Return empty dict on error to avoid conflicts
            return {}
    
    def _validate_threshold_values(self):
        """
        Validate all threshold values are within acceptable ranges.
        
        Returns:
            bool: True if all values are valid, False otherwise
        """
        try:
            # Validate confidence thresholds (0.0 to 1.0)
            if hasattr(self.app, 'od_conf_threshold'):
                if not (0.0 <= self.app.od_conf_threshold <= 1.0):
                    print(f"❌ Invalid OD confidence threshold: {self.app.od_conf_threshold}")
                    return False
            
            if hasattr(self.app, 'bf_conf_threshold'):
                if not (0.0 <= self.app.bf_conf_threshold <= 1.0):
                    print(f"❌ Invalid BF confidence threshold: {self.app.bf_conf_threshold}")
                    return False
            
            # Validate defect thresholds (0 to 100)
            for defect, value in self.app.od_defect_thresholds.items():
                if not (0 <= value <= 100):
                    print(f"❌ Invalid OD {defect} threshold: {value}")
                    return False
            
            for defect, value in self.app.bf_defect_thresholds.items():
                if not (0 <= value <= 100):
                    print(f"❌ Invalid BF {defect} threshold: {value}")
                    return False
            
            print("✅ All threshold values validated successfully")
            return True
            
        except Exception as e:
            print(f"❌ Error during threshold validation: {e}")
            return False
    
    def load_saved_confidence_values(self):
        """Load saved confidence threshold values and update the sliders"""
        try:
            # The confidence thresholds should already be loaded by load_current_thresholds() in main.py
            # Update the slider variables to reflect the loaded values
            if hasattr(self.app, 'od_conf_threshold') and hasattr(self.app, 'od_conf_slider_value'):
                saved_od_percent = self.app.od_conf_threshold * 100
                self.app.od_conf_slider_value.set(saved_od_percent)
                if hasattr(self.app, 'od_conf_value_label'):
                    self.app.od_conf_value_label.config(text=f"{int(saved_od_percent)}%")
                print(f"🔧 Loaded OD confidence: {int(saved_od_percent)}%")
            
            if hasattr(self.app, 'bf_conf_threshold') and hasattr(self.app, 'bf_conf_slider_value'):
                saved_bf_percent = self.app.bf_conf_threshold * 100
                self.app.bf_conf_slider_value.set(saved_bf_percent)
                if hasattr(self.app, 'bf_conf_value_label'):
                    self.app.bf_conf_value_label.config(text=f"{int(saved_bf_percent)}%")
                print(f"🔧 Loaded BF confidence: {int(saved_bf_percent)}%")
                
        except Exception as e:
            print(f"❌ Error loading saved confidence values: {e}")

    def load_model_specific_thresholds(self, model_type, model_name):
        """
        ENHANCED: Load threshold values specific to a model with DYNAMIC defect support
        
        Features:
        - Detects actual defects from model file
        - Handles NEW defects not seen before 
        - Creates GUI sliders dynamically for any defect
        - Maps unknown defect names automatically
        """
        try:
            print(f"🔧 Loading DYNAMIC model-specific thresholds for {model_type} model: {model_name}")
            
            if not hasattr(self.app, 'db_manager') or not self.app.db_manager:
                print("⚠️ Database manager not available, using default values")
                return
            
            # STEP 1: Detect actual defects in the model file
            detected_defects = self._detect_model_defects(model_type)
            if detected_defects:
                print(f"🎯 Detected {len(detected_defects)} defects in model: {detected_defects}")
            else:
                print(f"⚠️ Could not detect defects from model, using defaults")
                detected_defects = self._get_default_defects(model_type)
            
            # STEP 2: Load model-specific thresholds from database
            thresholds = self.app.db_manager.get_current_thresholds(model_type, model_name)
            
            if thresholds:
                print(f"📊 Found model-specific thresholds in database: {thresholds}")
                
                # STEP 3: Apply database thresholds with dynamic mapping
                self._apply_database_thresholds(thresholds, model_type, detected_defects)
                
            else:
                print(f"⚠️ No model-specific thresholds found for {model_name}")
                print(f"🔄 Setting all defects to 50% default (including NEW defects)")
                
                # STEP 4: Reset to 50% but include any new defects detected
                self._reset_thresholds_to_default(model_type, detected_defects)
            
            # STEP 5: Update GUI sliders dynamically for ALL defects
            self._update_dynamic_threshold_sliders(detected_defects, model_type)
            
            # STEP 6: Update shared data
            self._update_shared_data_with_dynamic_thresholds(model_type)
            
            print(f"✅ DYNAMIC threshold loading completed for {model_type} model: {model_name}")
            
        except Exception as e:
            print(f"❌ Error in dynamic threshold loading: {e}")
            import traceback
            traceback.print_exc()
            print("� Falling back to basic default reset")
            self._reset_thresholds_to_default(model_type)
    
    def _detect_model_defects(self, model_type):
        """NEW: Detect actual defect classes from the model file"""
        try:
            # Get the model path
            if model_type == 'OD':
                model_path = getattr(self, 'current_preview_od_model_path', None)
            else:
                model_path = getattr(self, 'current_preview_bf_model_path', None)
                
            if not model_path:
                print(f"⚠️ No model path available for {model_type} defect detection")
                return None
                
            # Check if file exists
            import os
            if not os.path.exists(model_path):
                print(f"⚠️ Model file not found: {model_path}")
                return None
                
            print(f"🔍 Detecting defects from model: {model_path}")
            
            # Load model temporarily to get class names
            from ultralytics import YOLO
            temp_model = YOLO(model_path)
            
            if hasattr(temp_model, 'names') and temp_model.names:
                defect_names = list(temp_model.names.values())
                print(f"✅ Detected {len(defect_names)} defects: {defect_names}")
                return defect_names
            else:
                print(f"⚠️ Could not extract defect names from model")
                return None
                
        except Exception as e:
            print(f"❌ Error detecting model defects: {e}")
            return None
    
    def _apply_database_thresholds(self, thresholds, model_type, detected_defects):
        """NEW: Apply database thresholds with dynamic mapping for unknown defects"""
        try:
            print(f"🔧 Applying database thresholds with DYNAMIC mapping...")
            
            # Get target threshold dictionary
            if model_type == 'OD':
                target_thresholds = self.app.od_defect_thresholds
            else:
                target_thresholds = self.app.bf_defect_thresholds
            
            # Clear existing if we have detected defects (fresh start)
            if detected_defects:
                target_thresholds.clear()
                print(f"🧹 Cleared existing {model_type} thresholds for dynamic update")
            
            # Process thresholds from database
            for db_key, value in thresholds.items():
                if db_key in ['model_confidence', 'last_updated', 'updated_by', 'model_name']:
                    continue
                    
                # Convert database key to display format DYNAMICALLY
                display_key = self._convert_db_key_to_display(db_key)
                target_thresholds[display_key] = int(value)
                print(f"  ✅ DB->GUI: {db_key} -> {display_key}: {value}%")
            
            # Handle confidence threshold
            if 'model_confidence' in thresholds:
                if model_type == 'OD':
                    self.app.od_conf_threshold = float(thresholds['model_confidence'])
                    if hasattr(self.app, 'od_conf_slider_value'):
                        self.app.od_conf_slider_value.set(float(thresholds['model_confidence']) * 100)
                    if hasattr(self.app, 'od_conf_value_label'):
                        self.app.od_conf_value_label.config(text=f"{int(float(thresholds['model_confidence']) * 100)}%")
                else:
                    self.app.bf_conf_threshold = float(thresholds['model_confidence'])
                    if hasattr(self.app, 'bf_conf_slider_value'):
                        self.app.bf_conf_slider_value.set(float(thresholds['model_confidence']) * 100)
                    if hasattr(self.app, 'bf_conf_value_label'):
                        self.app.bf_conf_value_label.config(text=f"{int(float(thresholds['model_confidence']) * 100)}%")
            
            # Add any detected defects missing from database at 50%
            if detected_defects:
                for defect_name in detected_defects:
                    display_name = defect_name.replace('_', ' ').title()
                    if display_name not in target_thresholds:
                        target_thresholds[display_name] = 50
                        print(f"  ➕ NEW defect not in DB: {display_name} = 50% (default)")
                        
        except Exception as e:
            print(f"❌ Error applying database thresholds: {e}")
    
    def _convert_db_key_to_display(self, db_key):
        """ENHANCED: Convert database key to display format using enhanced name mapper"""
        try:
            # Use enhanced name mapper if available
            if hasattr(self, 'name_mapper') and self.name_mapper:
                display_name = self.name_mapper.from_slug(db_key)
                print(f"🔄 Enhanced mapper DB->Display: '{db_key}' -> '{display_name}'")
                return display_name
            else:
                # Fallback to legacy mapping
                print(f"⚠️ Enhanced mapper not available, using legacy conversion")
        except Exception as e:
            print(f"❌ Error in enhanced mapping, falling back: {e}")
        
        # Legacy fallback conversion
        known_mappings = {
            'rust': 'Rust',
            'dent': 'Dent',
            'spherical_mark': 'Spherical Mark',
            'damage': 'Damage', 
            'flat_line': 'Flat Line',
            'damage_on_end': 'Damage On End',
            'roller': 'Roller',
            'black_head': 'Black Head',
            # Handle direct space-included from database
            'Damage On End': 'Damage On End',
            'Flat Line': 'Flat Line',
            'Spherical Mark': 'Spherical Mark',
            'Black Head': 'Black Head'
        }
        
        if db_key in known_mappings:
            return known_mappings[db_key]
        
        # DYNAMIC: Convert unknown database keys to display format
        display_key = db_key.replace('_', ' ').title()
        print(f"🆕 DYNAMIC DB->Display: '{db_key}' -> '{display_key}'")
        return display_key
    
    def _update_dynamic_threshold_sliders(self, defect_names, model_type):
        """NEW: Update threshold sliders with complete dynamic support"""
        try:
            print(f"🎛️ Updating DYNAMIC threshold sliders for {model_type}")
            
            # Use the existing slider update method
            if model_type == 'OD':
                self.update_threshold_sliders_for_classes(defect_names, is_od=True)
            else:
                self.update_threshold_sliders_for_classes(defect_names, is_od=False)
                
        except Exception as e:
            print(f"❌ Error updating dynamic sliders: {e}")
    
    def _get_default_defects(self, model_type):
        """NEW: Get default defect list for fallback"""
        if model_type == 'OD':
            return ["Rust", "Dent", "Spherical Mark", "Damage", "Flat Line", "Damage on End", "Roller"]
        else:
            return ["Rust", "Dent", "Damage", "Roller", "Black Head"]
    
    def _update_shared_data_with_dynamic_thresholds(self, model_type):
        """NEW: Update shared data with dynamic thresholds"""
        try:
            if hasattr(self.app, 'shared_data'):
                if model_type == 'OD':
                    self.app.shared_data['od_conf_threshold'] = self.app.od_conf_threshold
                    self.app.shared_data['od_defect_thresholds'] = self.app.od_defect_thresholds.copy()
                else:
                    self.app.shared_data['bf_conf_threshold'] = self.app.bf_conf_threshold
                    self.app.shared_data['bf_defect_thresholds'] = self.app.bf_defect_thresholds.copy()
                print(f"🔧 Updated shared data with DYNAMIC {model_type} thresholds")
        except Exception as e:
            print(f"❌ Error updating shared data: {e}")

    def _reset_thresholds_to_default(self, model_type, detected_defects=None):
        """
        ENHANCED: Reset thresholds to 50% with DYNAMIC defect support
        
        Args:
            model_type: 'OD' or 'BIGFACE'
            detected_defects: List of defects detected in model (optional)
        """
        try:
            print(f"🔄 Resetting {model_type} thresholds to 50% with DYNAMIC defect support")
            
            # Reset confidence threshold to 50% (0.5)
            if model_type == 'OD':
                self.app.od_conf_threshold = 0.5
                if hasattr(self.app, 'od_conf_slider_value'):
                    self.app.od_conf_slider_value.set(50)
                if hasattr(self.app, 'od_conf_value_label'):
                    self.app.od_conf_value_label.config(text="50%")
                print(f"🔧 Reset OD confidence threshold to: 50%")
                
                # Use detected defects if available, otherwise use defaults
                if detected_defects:
                    defect_classes = [defect.replace('_', ' ').title() for defect in detected_defects]
                    print(f"🎯 Using DETECTED defects: {defect_classes}")
                else:
                    defect_classes = ['Rust', 'Dent', 'Spherical Mark', 'Damage', 'Flat Line', 'Damage on End', 'Roller']
                    print(f"📋 Using DEFAULT defects: {defect_classes}")
                
                # Clear and rebuild OD thresholds
                if hasattr(self.app, 'od_defect_thresholds'):
                    self.app.od_defect_thresholds.clear()
                    for defect_class in defect_classes:
                        self.app.od_defect_thresholds[defect_class] = 50
                        print(f"🔧 Set OD {defect_class} threshold to: 50%")
                
                # Update shared data
                if hasattr(self.app, 'shared_data'):
                    self.app.shared_data['od_conf_threshold'] = self.app.od_conf_threshold
                    self.app.shared_data['od_defect_thresholds'] = self.app.od_defect_thresholds.copy()
                    
            else:  # BIGFACE
                self.app.bf_conf_threshold = 0.5
                if hasattr(self.app, 'bf_conf_slider_value'):
                    self.app.bf_conf_slider_value.set(50)
                if hasattr(self.app, 'bf_conf_value_label'):
                    self.app.bf_conf_value_label.config(text="50%")
                print(f"🔧 Reset BF confidence threshold to: 50%")
                
                # Use detected defects if available, otherwise use defaults
                if detected_defects:
                    defect_classes = [defect.replace('_', ' ').title() for defect in detected_defects]
                    print(f"🎯 Using DETECTED defects: {defect_classes}")
                else:
                    defect_classes = ['Rust', 'Dent', 'Damage', 'Roller', 'Black Head']
                    print(f"� Using DEFAULT defects: {defect_classes}")
                
                # Clear and rebuild BF thresholds
                if hasattr(self.app, 'bf_defect_thresholds'):
                    self.app.bf_defect_thresholds.clear()
                    for defect_class in defect_classes:
                        self.app.bf_defect_thresholds[defect_class] = 50
                        print(f"🔧 Set BF {defect_class} threshold to: 50%")
                
                # Update shared data
                if hasattr(self.app, 'shared_data'):
                    self.app.shared_data['bf_conf_threshold'] = self.app.bf_conf_threshold
                    self.app.shared_data['bf_defect_thresholds'] = self.app.bf_defect_thresholds.copy()
            
            print(f"✅ All {model_type} thresholds reset to 50% successfully (including DYNAMIC defects)")
            
        except Exception as e:
            print(f"❌ Error resetting {model_type} thresholds to default: {e}")

    def load_thresholds_from_database(self):
        """Load threshold values from database and update sliders"""
        try:
            print("🔧 Loading thresholds from database...")
            
            if not hasattr(self.app, 'db_manager') or not self.app.db_manager:
                print("⚠️ Database manager not available, using default values")
                return
            
            # Get current active models
            active_od_model = self.app.db_manager.get_active_od_model()
            active_bf_model = self.app.db_manager.get_active_bigface_model()
            
            od_model_name = active_od_model['model_name'] if active_od_model else None
            bf_model_name = active_bf_model['model_name'] if active_bf_model else None
            
            # Load OD thresholds (model-specific if available)
            od_thresholds = self.app.db_manager.get_current_thresholds('OD', od_model_name)
            if od_thresholds:
                print(f"📊 Loaded OD thresholds from database for model {od_model_name}: {od_thresholds}")
                
                # Update app threshold dictionaries
                for key, value in od_thresholds.items():
                    if key == 'model_confidence':
                        self.app.od_conf_threshold = float(value)
                        if hasattr(self.app, 'od_conf_slider_value'):
                            self.app.od_conf_slider_value.set(float(value) * 100)
                        if hasattr(self.app, 'od_conf_value_label'):
                            self.app.od_conf_value_label.config(text=f"{int(float(value) * 100)}%")
                    elif key in ['rust', 'dent', 'spherical_mark', 'damage', 'flat_line', 'damage_on_end', 'roller', 'Damage On End', 'Flat Line', 'Spherical Mark']:
                        # Map database keys to display names
                        display_key = {
                            'rust': 'Rust',
                            'dent': 'Dent', 
                            'spherical_mark': 'Spherical Mark',
                            'damage': 'Damage',
                            'flat_line': 'Flat Line',
                            'damage_on_end': 'Damage on End',
                            'roller': 'Roller',
                            # Handle space-included defects from database
                            'Damage On End': 'Damage On End',  # DB has capital "On"
                            'Flat Line': 'Flat Line',
                            'Spherical Mark': 'Spherical Mark'
                        }.get(key, key)
                        
                        if display_key in self.app.od_defect_thresholds:
                            self.app.od_defect_thresholds[display_key] = int(value)
                            # Update slider if it exists
                            if hasattr(self.app, 'slider_values') and display_key in self.app.slider_values:
                                self.app.slider_values[display_key].set(int(value))
            
            # Load BF thresholds (model-specific if available)
            bf_thresholds = self.app.db_manager.get_current_thresholds('BIGFACE', bf_model_name)
            if bf_thresholds:
                print(f"📊 Loaded BF thresholds from database for model {bf_model_name}: {bf_thresholds}")
                
                # Update app threshold dictionaries
                for key, value in bf_thresholds.items():
                    if key == 'model_confidence':
                        self.app.bf_conf_threshold = float(value)
                        if hasattr(self.app, 'bf_conf_slider_value'):
                            self.app.bf_conf_slider_value.set(float(value) * 100)
                        if hasattr(self.app, 'bf_conf_value_label'):
                            self.app.bf_conf_value_label.config(text=f"{int(float(value) * 100)}%")
                    elif key in ['rust', 'dent', 'damage', 'roller']:
                        # Map database keys to display names
                        display_key = {
                            'rust': 'Rust',
                            'dent': 'Dent',
                            'damage': 'Damage', 
                            'roller': 'Roller'
                        }.get(key, key)
                        
                        if display_key in self.app.bf_defect_thresholds:
                            self.app.bf_defect_thresholds[display_key] = int(value)
                            # Update slider if it exists
                            if hasattr(self.app, 'slider_values') and display_key in self.app.slider_values:
                                self.app.slider_values[display_key].set(int(value))
            
            print("✅ Thresholds loaded from database successfully")
            
        except Exception as e:
            print(f"❌ Error loading thresholds from database: {e}")
            print("Using default threshold values")
    
    def initialize_model_thresholds_on_startup(self):
        """
        Initialize model-specific thresholds when the app starts.
        This ensures that when the app is reopened, it loads the thresholds
        for whatever models are currently selected in the dropdowns.
        """
        try:
            print("🚀 Initializing model-specific thresholds on startup...")
            
            # Get currently selected models from dropdowns
            selected_od_model = self.preview_od_model_combo.get() if hasattr(self, 'preview_od_model_combo') else None
            selected_bf_model = self.preview_bf_model_combo.get() if hasattr(self, 'preview_bf_model_combo') else None
            
            # Load thresholds for the selected OD model
            if selected_od_model:
                print(f"🔧 Loading startup thresholds for OD model: {selected_od_model}")
                self.load_model_specific_thresholds('OD', selected_od_model)
            else:
                print("⚠️ No OD model selected on startup")
            
            # Load thresholds for the selected BF model
            if selected_bf_model:
                print(f"🔧 Loading startup thresholds for BF model: {selected_bf_model}")
                self.load_model_specific_thresholds('BIGFACE', selected_bf_model)
            else:
                print("⚠️ No BF model selected on startup")
            
            print("✅ Model-specific thresholds initialized on startup")
            
        except Exception as e:
            print(f"❌ Error initializing model-specific thresholds on startup: {e}")
            print("Will use default threshold values")
    
    def toggle_resize_mode(self):
        """
        Toggle between aspect-ratio preserving and direct resize modes.
        
        This is a convenience method to quickly switch between the two main display modes:
        - Aspect-ratio preserving: Maintains original proportions with black padding
        - Direct resize: Fills entire canvas (may distort proportions but shows full frame)
        
        Returns:
            str: Description of the new mode
        """
        try:
            self.preserve_aspect_ratio = not self.preserve_aspect_ratio
            
            if self.preserve_aspect_ratio:
                mode_description = "Aspect-ratio preserving with padding"
                print(f"🔄 Switched to: {mode_description}")
            else:
                mode_description = "Direct resize (zoomed-out effect)"
                print(f"🔄 Switched to: {mode_description}")
            
            return mode_description
            
        except Exception as e:
            print(f"❌ Error toggling resize mode: {e}")
            return "Error switching modes"
    
    def set_frame_sizing_mode(self, mode: str) -> bool:
        """
        Set the frame sizing mode for camera display.
        
        Args:
            mode: Sizing mode from available_sizing_modes
            
        Returns:
            bool: True if mode was set successfully
        """
        try:
            if mode in self.available_sizing_modes:
                old_mode = self.frame_sizing_mode
                self.frame_sizing_mode = mode
                print(f"🔧 Frame sizing mode changed: {old_mode} → {mode}")
                print(f"📝 Description: {self.available_sizing_modes[mode]}")
                
                # Update legacy preserve_aspect_ratio flag for compatibility
                self.preserve_aspect_ratio = (mode == "aspect_ratio")
                
                return True
            else:
                print(f"❌ Invalid frame sizing mode: {mode}")
                print(f"📋 Available modes: {list(self.available_sizing_modes.keys())}")
                return False
                
        except Exception as e:
            print(f"❌ Error setting frame sizing mode: {e}")
            return False
    
    def set_custom_scale(self, scale_factor: float) -> bool:
        """
        Set custom scale factor for custom_scale mode.
        
        Args:
            scale_factor: Scaling factor (1.0 = original size)
            
        Returns:
            bool: True if scale was set successfully
        """
        try:
            if 0.1 <= scale_factor <= 5.0:  # Reasonable scale limits
                self.custom_scale_factor = scale_factor
                print(f"🔧 Custom scale factor set to: {scale_factor:.2f}x")
                
                # Switch to custom scale mode if not already active
                if self.frame_sizing_mode != "custom_scale":
                    self.set_frame_sizing_mode("custom_scale")
                
                return True
            else:
                print(f"❌ Scale factor {scale_factor} out of range (0.1 - 5.0)")
                return False
                
        except Exception as e:
            print(f"❌ Error setting custom scale: {e}")
            return False
    
    def get_current_sizing_info(self) -> dict:
        """
        Get information about current frame sizing configuration.
        
        Returns:
            dict: Current sizing configuration
        """
        return {
            'current_mode': self.frame_sizing_mode,
            'mode_description': self.available_sizing_modes.get(self.frame_sizing_mode, "Unknown"),
            'custom_scale_factor': self.custom_scale_factor,
            'high_quality_interpolation': self.use_high_quality_interpolation,
            'debug_enabled': self.debug_frame_processing,
            'available_modes': self.available_sizing_modes
        }
    
    def list_available_sizing_modes(self):
        """Print all available frame sizing modes with descriptions."""
        print("📋 Available Frame Sizing Modes:")
        print("=" * 50)
        for i, (mode, description) in enumerate(self.available_sizing_modes.items(), 1):
            current = " (CURRENT)" if mode == self.frame_sizing_mode else ""
            print(f"{i:2}. {mode:15} - {description}{current}")
        print("=" * 50)
        print(f"Custom scale factor: {self.custom_scale_factor:.2f}x")
        print(f"High quality interpolation: {self.use_high_quality_interpolation}")
    
    def quick_set_sizing_mode(self, mode_number: int) -> bool:
        """
        Quickly set sizing mode by number (1-9).
        
        Args:
            mode_number: Mode number (1-9) from list_available_sizing_modes()
            
        Returns:
            bool: True if mode was set successfully
        """
        try:
            mode_list = list(self.available_sizing_modes.keys())
            if 1 <= mode_number <= len(mode_list):
                selected_mode = mode_list[mode_number - 1]
                return self.set_frame_sizing_mode(selected_mode)
            else:
                print(f"❌ Mode number {mode_number} out of range (1-{len(mode_list)})")
                return False
                
        except Exception as e:
            print(f"❌ Error setting mode by number: {e}")
            return False
    
    def get_optimal_canvas_dimensions(self):
        """
        Calculate optimal canvas dimensions based on current monitor resolution.
        
        Returns:
            tuple: (width, height) for canvas dimensions
        """
        try:
            # Get screen dimensions
            root = tk.Tk()
            screen_width = root.winfo_screenwidth()
            screen_height = root.winfo_screenheight()
            root.destroy()
            
            print(f"🖥️ Monitor Resolution: {screen_width}x{screen_height}")
            
            # Calculate optimal canvas dimensions based on screen size
            # Use approximately 30% of screen width and 40% of screen height for each canvas
            optimal_width = int(screen_width * 0.30)
            optimal_height = int(screen_height * 0.40)
            
            # Ensure minimum dimensions for visibility
            min_width = 400
            min_height = 300
            
            # Ensure maximum dimensions to prevent UI overflow
            max_width = 600
            max_height = 500
            
            # Apply constraints
            canvas_width = max(min_width, min(optimal_width, max_width))
            canvas_height = max(min_height, min(optimal_height, max_height))
            
            print(f"🎯 Calculated optimal dimensions: {canvas_width}x{canvas_height}")
            print(f"📊 Screen utilization: {(canvas_width/screen_width)*100:.1f}% width, {(canvas_height/screen_height)*100:.1f}% height")
            
            return canvas_width, canvas_height
            
        except Exception as e:
            print(f"❌ Error getting monitor resolution: {e}")
            # Fallback to larger default dimensions
            return 500, 400
    
    def set_compression_mode(self, mode: str) -> bool:
        """
        Set frame compression mode for optimal display.
        
        Args:
            mode: Compression mode
                - "smart_fit": Maintains aspect ratio, fits entire frame (default)
                - "fill_canvas": Fills entire canvas, may crop edges
                - "preserve_quality": Minimal compression, may not fit entirely
                
        Returns:
            bool: True if mode was set successfully
        """
        try:
            valid_modes = ["smart_fit", "fill_canvas", "preserve_quality"]
            if mode in valid_modes:
                old_mode = self.compression_mode
                self.compression_mode = mode
                print(f"🔧 Compression mode changed: {old_mode} → {mode}")
                return True
            else:
                print(f"❌ Invalid compression mode: {mode}")
                print(f"📋 Available modes: {valid_modes}")
                return False
        except Exception as e:
            print(f"❌ Error setting compression mode: {e}")
            return False
    
    def set_compression_quality(self, quality: str) -> bool:
        """
        Set frame compression quality.
        
        Args:
            quality: Quality level
                - "high": Best quality, slower processing
                - "medium": Balanced quality and speed
                - "fast": Fastest processing, lower quality
                
        Returns:
            bool: True if quality was set successfully
        """
        try:
            valid_qualities = ["high", "medium", "fast"]
            if quality in valid_qualities:
                old_quality = self.compression_quality
                self.compression_quality = quality
                print(f"🔧 Compression quality changed: {old_quality} → {quality}")
                return True
            else:
                print(f"❌ Invalid compression quality: {quality}")
                print(f"📋 Available qualities: {valid_qualities}")
                return False
        except Exception as e:
            print(f"❌ Error setting compression quality: {e}")
            return False
    
    def get_compression_info(self) -> dict:
        """
        Get current compression settings.
        
        Returns:
            dict: Current compression configuration
        """
        return {
            "mode": self.compression_mode,
            "quality": self.compression_quality,
            "canvas_size": f"{self.canvas_width}x{self.canvas_height}",
            "frames_processed": getattr(self, '_frame_count', 0)
        }
    
    def run_shared_bf_preview(self):
        """Run BF preview using shared frames from capture_frames_bigface process"""
        from config import FRAME_SHAPE
        
        thread_id = threading.current_thread().name
        print(f"🔄 DEBUG: Starting BF preview thread: {thread_id}")
        frame_count = 0
        
        # 🔹 FEATURE 2: FRAME LAG FIX - Reduce debug output and optimize processing
        debug_interval = 100  # Only print debug info every 100 frames
        
        while self.preview_running:
            try:
                # Check if canvas still exists (reduced frequency check)
                if frame_count % 50 == 0:  # Check every 50 frames instead of every frame
                    if not self.bf_preview_canvas or not self.bf_preview_canvas.winfo_exists():
                        print(f"⚠️ DEBUG: BF canvas no longer exists, thread {thread_id} exiting")
                        break
                
                # Get shared frame from capture_frames_bigface process
                if self.shared_frame_bf_preview is not None and self.frame_lock_bf_preview is not None:
                    with self.frame_lock_bf_preview:
                        try:
                            # Get the shared frame data
                            shared_data = self.shared_frame_bf_preview.get_obj()
                            
                            # Check if we have valid data
                            if hasattr(shared_data, '__len__') and len(shared_data) > 0:
                                # Calculate expected size
                                expected_size = FRAME_SHAPE[0] * FRAME_SHAPE[1] * FRAME_SHAPE[2]
                                if len(shared_data) == expected_size:
                                    np_frame = np.frombuffer(shared_data, dtype=np.uint8).reshape(FRAME_SHAPE)
                                    frame = np_frame.copy()
                                    
                                    # Debug frame data quality (reduced frequency)
                                    if frame_count % debug_interval == 0:  # Log every 100 frames
                                        frame_sum = np.sum(frame)
                                        frame_mean = np.mean(frame)
                                        frame_max = np.max(frame)
                                        print(f"🔍 DEBUG: BF frame {frame_count} - sum:{frame_sum}, mean:{frame_mean:.1f}, max:{frame_max}")
                                else:
                                    if frame_count % debug_interval == 0:
                                        print(f"⚠️ BF shared data size mismatch: {len(shared_data)} vs {expected_size}")
                                    frame = None
                            else:
                                frame = None
                        except Exception as e:
                            if frame_count % debug_interval == 0:
                                print(f"❌ Error accessing BF shared frame: {e}")
                            frame = None
                    
                    # Check if frame has valid data (simplified validation)
                    if frame is not None and frame.size > 0 and np.sum(frame) > 0:
                        # Validate frame shape and data type (less verbose)
                        if frame.shape == FRAME_SHAPE and frame.dtype == np.uint8:
                            # Run inference with selected preview model
                            annotated_frame = self._run_bf_inference_preview(frame)
                            
                            # Validate annotated frame before processing
                            if annotated_frame is not None and isinstance(annotated_frame, np.ndarray):
                                # Process and display frame (returns PIL Image)
                                processed_image = self.process_frame_for_display(annotated_frame, "bf")
                                
                                # Validate processed image (should be PIL Image)
                                if processed_image is not None and isinstance(processed_image, PIL.Image.Image):
                                    # Debug canvas update specifically (reduced frequency)
                                    if frame_count % debug_interval == 0:  # Debug every 100th frame
                                        print(f"🖼️ DEBUG: BF frame {frame_count} - PIL image size: {processed_image.size}, mode: {processed_image.mode}")
                                    
                                    # Store frame for capture BEFORE updating canvas
                                    try:
                                        # Store both the original frame and processed image for capture
                                        self.current_bf_frame = annotated_frame.copy()  # Store annotated OpenCV frame
                                        self.current_bf_pil_image = processed_image.copy()  # Store PIL image
                                        
                                        if frame_count % debug_interval == 0:  # Debug every 100 frames
                                            print(f"📸 DEBUG: BF frame {frame_count} stored for capture")
                                    except Exception as store_error:
                                        if frame_count % debug_interval == 0:
                                            print(f"❌ Error storing BF frame for capture: {store_error}")
                                    
                                    # Update canvas using optimized thread-safe GUI update
                                    def canvas_update_callback():
                                        self._optimized_bf_canvas_update(processed_image, frame_count)
                                    
                                    self.parent.after(0, canvas_update_callback)
                                    
                                    frame_count += 1
                                    if frame_count % debug_interval == 0:  # Log every 100 frames
                                        print(f"🎬 DEBUG: BF thread {thread_id} processed {frame_count} frames")
                                    
                                    # � FRAME LAG FIX: Reduced sleep time for smoother frame updates
                                    time.sleep(0.016)  # ~60 FPS instead of 90 FPS for better performance
                                    continue
                                else:
                                    if frame_count % debug_interval == 0:
                                        print("⚠️ BF processed image is invalid")
                            else:
                                if frame_count % debug_interval == 0:
                                    print("⚠️ BF annotated frame is invalid")
                        else:
                            if frame_count % debug_interval == 0:
                                print(f"⚠️ BF frame shape/type mismatch: {frame.shape} vs {FRAME_SHAPE}, dtype: {frame.dtype}")
                    else:
                        if frame is not None and frame_count % debug_interval == 0:
                            print(f"⚠️ BF frame validation failed: shape={getattr(frame, 'shape', 'None')}, sum={np.sum(frame) if hasattr(frame, 'sum') else 'N/A'}")
                
                # No valid frame data - show waiting message (less frequent updates)
                if frame_count % 30 == 0:  # Update waiting message every 30 iterations
                    self.bf_preview_canvas.delete("all")
                    self.bf_preview_canvas.create_text(self.canvas_width//2, self.canvas_height//2, 
                                                     text="Waiting for BF capture frames...", 
                                                     fill="yellow", font=("Arial", 11), justify="center")
                time.sleep(0.1)
                
            except Exception as e:
                print(f"❌ DEBUG: BF shared preview error in {thread_id}: {e}")
                import traceback
                print(f"🔍 DEBUG: BF error traceback: {traceback.format_exc()}")
                break
        
        print(f"🏁 DEBUG: BF preview thread {thread_id} exiting (processed {frame_count} frames)")  
          
    def run_shared_od_preview(self):
        """Run OD preview using shared frames from capture_frames_od process"""
        from config import FRAME_SHAPE

        thread_id = threading.current_thread().name
        print(f"🔄 DEBUG: Starting OD preview thread: {thread_id}")
        frame_count = 0
        
        while self.preview_running:
            try:
                # Check if canvas still exists
                if not self.od_preview_canvas or not self.od_preview_canvas.winfo_exists():
                    print(f"⚠️ DEBUG: OD canvas no longer exists, thread {thread_id} exiting")
                    break
                
                # Get shared frame from capture_frames_od process
                if self.shared_frame_od_preview is not None and self.frame_lock_od_preview is not None:
                    with self.frame_lock_od_preview:
                        try:
                            # Get the shared frame data
                            shared_data = self.shared_frame_od_preview.get_obj()
                            
                            # Check if we have valid data
                            if hasattr(shared_data, '__len__') and len(shared_data) > 0:
                                # Calculate expected size
                                expected_size = FRAME_SHAPE[0] * FRAME_SHAPE[1] * FRAME_SHAPE[2]
                                if len(shared_data) == expected_size:
                                    np_frame = np.frombuffer(shared_data, dtype=np.uint8).reshape(FRAME_SHAPE)
                                    frame = np_frame.copy()
                                    
                                    # Debug frame data quality (reduced frequency for performance)
                                    if frame_count % 100 == 0:  # Log every 100 frames instead of 50
                                        frame_sum = np.sum(frame)
                                        frame_mean = np.mean(frame)
                                        frame_max = np.max(frame)
                                        print(f"🔍 DEBUG: OD frame {frame_count} - sum:{frame_sum}, mean:{frame_mean:.1f}, max:{frame_max}")
                                else:
                                    print(f"⚠️ OD shared data size mismatch: {len(shared_data)} vs {expected_size}")
                                    frame = None
                            else:
                                frame = None
                        except Exception as e:
                            print(f"❌ Error accessing OD shared frame: {e}")
                            frame = None
                    
                    # Check if frame has valid data
                    if frame is not None and frame.size > 0 and np.sum(frame) > 0:
                        # Validate frame shape and data type
                        if frame.shape == FRAME_SHAPE and frame.dtype == np.uint8:
                            # Run inference with selected preview model
                            annotated_frame = self._run_od_inference_preview(frame)
                            
                            # Validate annotated frame before processing
                            if annotated_frame is not None and isinstance(annotated_frame, np.ndarray):
                                # Process and display frame (returns PIL Image)
                                processed_image = self.process_frame_for_display(annotated_frame, "od")
                                
                                # Validate processed image (should be PIL Image)
                                if processed_image is not None and isinstance(processed_image, PIL.Image.Image):
                                    # Debug canvas update specifically (reduced frequency for performance)
                                    if frame_count % 100 == 0:  # Debug every 100th frame instead of every 50th
                                        print(f"🖼️ DEBUG: OD frame {frame_count} - PIL image size: {processed_image.size}, mode: {processed_image.mode}")
                                        if hasattr(self, 'od_preview_canvas'):
                                            try:
                                                canvas_exists = self.od_preview_canvas.winfo_exists()
                                                print(f"🖼️ DEBUG: OD canvas state - exists: {canvas_exists}")
                                            except Exception as canvas_error:
                                                print(f"❌ DEBUG: OD canvas check error: {canvas_error}")
                                    
                                    # Store frame for capture BEFORE updating canvas
                                    try:
                                        # Store both the original frame and processed image for capture
                                        self.current_od_frame = annotated_frame.copy()  # Store annotated OpenCV frame
                                        self.current_od_pil_image = processed_image.copy()  # Store PIL image
                                        
                                        if frame_count % 100 == 0:  # Debug every 100 frames instead of 50
                                            print(f"📸 DEBUG: OD frame {frame_count} stored for capture")
                                    except Exception as store_error:
                                        print(f"❌ Error storing OD frame for capture: {store_error}")
                                    
                                    # Update canvas using thread-safe GUI update
                                    try:
                                        # 🔹 FEATURE 2: OPTIMIZED canvas update with reduced overhead
                                        # Use optimized function instead of debug-heavy version
                                        self.parent.after(0, lambda img=processed_image, fc=frame_count: self._optimized_od_canvas_update(img, fc))
                                        if frame_count % 100 == 0:  # Reduced debug frequency from every 5 frames to every 100
                                            print(f"✅ DEBUG: OD canvas update scheduled for frame {frame_count}")
                                    except Exception as canvas_update_error:
                                        print(f"❌ DEBUG: OD canvas update scheduling failed for frame {frame_count}: {canvas_update_error}")
                                    
                                    frame_count += 1
                                    if frame_count % 100 == 0:  # Log every 100 frames
                                        print(f"🎬 DEBUG: OD thread {thread_id} processed {frame_count} frames")
                                    
                                    # 🔹 FRAME LAG FIX: Reduced sleep time for smoother frame updates
                                    time.sleep(0.016)  # ~60 FPS instead of 90 FPS for better performance
                                    continue
                                else:
                                    print("⚠️ OD processed image is invalid - 1")
                            else:
                                print("⚠️ OD annotated frame is invalid - 2")
                        else:
                            print(f"⚠️ OD frame shape/type mismatch: {frame.shape} vs {FRAME_SHAPE}, dtype: {frame.dtype}")
                    else:
                        if frame is not None:
                            print(f"⚠️ OD frame validation failed: shape={getattr(frame, 'shape', 'None')}, sum={np.sum(frame) if hasattr(frame, 'sum') else 'N/A'}")
                
                # No valid frame data - show waiting message
                self.od_preview_canvas.delete("all")
                self.od_preview_canvas.create_text(self.canvas_width//2, self.canvas_height//2, 
                                                 text="Waiting for OD capture frames...", 
                                                 fill="yellow", font=("Arial", 11), justify="center")
                time.sleep(0.1)
                
            except Exception as e:
                print(f"❌ DEBUG: OD shared preview error in {thread_id}: {e}")
                import traceback
                print(f"🔍 DEBUG: OD error traceback: {traceback.format_exc()}")
                break
        
        print(f"🏁 DEBUG: OD preview thread {thread_id} exiting (processed {frame_count} frames)")
    
    def on_threshold_changed(self, defect_type, threshold_value, is_od):
        """
        Callback function triggered when defect thresholds are changed.
        This ensures immediate updates to the live preview.
        """
        try:
            print(f"🔄 THRESHOLD CHANGE DETECTED: {'OD' if is_od else 'BF'} {defect_type} → {threshold_value}%")
            
            # IMMEDIATELY update app thresholds for real-time effect
            if is_od:
                if hasattr(self.app, 'od_defect_thresholds'):
                    old_value = self.app.od_defect_thresholds.get(defect_type, "unknown")
                    self.app.od_defect_thresholds[defect_type] = threshold_value
                    print(f"✅ Updated app.od_defect_thresholds[{defect_type}]: {old_value} → {threshold_value}%")
                
                # Update local tracking
                self.last_od_thresholds[defect_type] = threshold_value
                
                # Update shared_data for running processes
                if hasattr(self.app, 'shared_data') and 'od_defect_thresholds' in self.app.shared_data:
                    shared_thresholds = dict(self.app.shared_data['od_defect_thresholds'])
                    shared_thresholds[defect_type] = threshold_value
                    self.app.shared_data['od_defect_thresholds'] = shared_thresholds
                    print(f"✅ Updated shared_data.od_defect_thresholds[{defect_type}] = {threshold_value}%")
                    
                # Debug: Show all current OD thresholds
                print(f"📊 ALL CURRENT OD THRESHOLDS: {self.app.od_defect_thresholds}")
            else:
                if hasattr(self.app, 'bf_defect_thresholds'):
                    old_value = self.app.bf_defect_thresholds.get(defect_type, "unknown")
                    self.app.bf_defect_thresholds[defect_type] = threshold_value
                    print(f"✅ Updated app.bf_defect_thresholds[{defect_type}]: {old_value} → {threshold_value}%")
                
                # Update local tracking
                self.last_bf_thresholds[defect_type] = threshold_value
                
                # Update shared_data for running processes
                if hasattr(self.app, 'shared_data') and 'bf_defect_thresholds' in self.app.shared_data:
                    shared_thresholds = dict(self.app.shared_data['bf_defect_thresholds'])
                    shared_thresholds[defect_type] = threshold_value
                    self.app.shared_data['bf_defect_thresholds'] = shared_thresholds
                    print(f"✅ Updated shared_data.bf_defect_thresholds[{defect_type}] = {threshold_value}%")
                    
                # Debug: Show all current BF thresholds
                print(f"📊 ALL CURRENT BF THRESHOLDS: {self.app.bf_defect_thresholds}")
            
            # Set flag to indicate thresholds have changed
            if hasattr(self, 'threshold_update_flag'):
                self.threshold_update_flag.set()
            
            # Force immediate visual feedback if preview is running
            if self.preview_running:
                print(f"🚀 LIVE PREVIEW: New threshold applied immediately - filtering will use {threshold_value}% for {defect_type}")
                
        except Exception as e:
            print(f"❌ Error in threshold change callback: {e}")
            import traceback
            traceback.print_exc()
    
    def align_detection_labels_with_thresholds(self, detections, thresholds):
        """
        Align detection labels with threshold dictionary keys to ensure proper filtering.
        
        This function solves the name mismatch issue between:
        - Model detection labels (lowercase with underscores): 'damage_on_end', 'black_head'
        - Threshold dictionary keys (title case with spaces): 'Damage On End', 'Black Head'
        
        Args:
            detections: List of detection tuples (label, x1, y1, x2, y2, class_id, confidence)
            thresholds: Dictionary with threshold keys in display format
            
        Returns:
            List of detection tuples with aligned labels that match threshold keys
        """
        aligned_detections = []
        
        print(f"🔗 ALIGNING LABELS: {len(detections)} detections with {len(thresholds)} thresholds")
        
        # Create mapping of possible label formats to threshold keys
        label_mapping = {}
        
        for threshold_key in thresholds.keys():
            # Create variations of threshold key that might match model labels
            variations = [
                threshold_key.lower().replace(' ', '_'),    # "Damage On End" -> "damage_on_end"
                threshold_key.lower().replace(' ', ''),     # "Damage On End" -> "damageonend"
                threshold_key.lower(),                      # "Damage On End" -> "damage on end"
                threshold_key,                              # "Damage On End"
            ]
            
            for variation in variations:
                label_mapping[variation] = threshold_key
        
        print(f"📝 Created label mapping: {label_mapping}")
        
        # Align each detection
        for det in detections:
            label, x1, y1, x2, y2, class_id, confidence = det
            
            # Try to find matching threshold key
            aligned_label = label
            
            if label in label_mapping:
                aligned_label = label_mapping[label]
                print(f"   🔄 '{label}' -> '{aligned_label}'")
            else:
                # Try converting the label to different formats
                converted_formats = [
                    label.replace('_', ' ').title(),        # "damage_on_end" -> "Damage On End"
                    label.title(),                          # "damage" -> "Damage"
                    label.capitalize(),                     # "damage" -> "Damage"
                    label.upper(),                          # "damage" -> "DAMAGE"
                ]
                
                for converted in converted_formats:
                    if converted in thresholds:
                        aligned_label = converted
                        print(f"   🔄 '{label}' -> '{aligned_label}' (converted)")
                        break
                else:
                    print(f"   ⚠️ '{label}' - no threshold match found, keeping original")
            
            # Create aligned detection tuple
            aligned_detection = (aligned_label, x1, y1, x2, y2, class_id, confidence)
            aligned_detections.append(aligned_detection)
        
        print(f"✅ Alignment complete: {len(aligned_detections)} detections aligned")
        return aligned_detections
    
    def _run_bf_inference_preview(self, frame):
        """Run BF inference using selected preview model with app thresholds"""
        try:
            # Validate input frame
            if frame is None or not isinstance(frame, np.ndarray) or frame.size == 0:
                print("⚠️ BF inference: Invalid input frame")
                return frame
            
            # Use preview model if available, otherwise use main app model
            model = getattr(self, 'loaded_preview_bf_model', None)
            
            # If no preview model loaded or model path changed, try to load it
            if not model and hasattr(self, 'current_preview_bf_model_path') and self.current_preview_bf_model_path:
                print(f"🔄 Loading BF model for inference: {self.current_preview_bf_model_path}")
                try:
                    from ultralytics import YOLO
                    self.loaded_preview_bf_model = YOLO(self.current_preview_bf_model_path)
                    model = self.loaded_preview_bf_model
                    print(f"✅ Successfully loaded preview BF model")
                except Exception as load_error:
                    print(f"❌ Failed to load preview BF model: {load_error}")
                    model = None
            
            # Fallback to main app model if preview model not available
            if not model and hasattr(self.app, 'model_bigface'):
                model = self.app.model_bigface
                print(f"🔄 Using main app BF model as fallback")
            
            if model:
                # Get confidence threshold from model preview sliders (dynamic adjustment)
                threshold = 0.25  # Default threshold
                if hasattr(self.app, 'bf_conf_slider_value'):
                    threshold = self.app.bf_conf_slider_value.get() / 100.0  # Convert percentage to decimal
                    print(f"🎯 BF using dynamic model confidence: {threshold:.3f} ({threshold*100:.1f}%)")
                elif hasattr(self.app, 'bf_conf_threshold'):
                    threshold = self.app.bf_conf_threshold
                    print(f"🎯 BF using app model confidence: {threshold:.3f} ({threshold*100:.1f}%)")
                elif hasattr(self.app, 'settings_tab') and hasattr(self.app.settings_tab, 'bf_conf_threshold'):
                    threshold = self.app.settings_tab.bf_conf_threshold
                    print(f"🎯 BF using settings model confidence: {threshold:.3f} ({threshold*100:.1f}%)")
                
                print(f"🔬 BF MODEL INFERENCE: confidence_threshold={threshold:.3f}")
                
                # Run inference
                results = model(frame, conf=threshold)
                
                # Validate results
                if results and len(results) > 0 and results[0].boxes is not None:
                    # Extract detections in the format needed by filter_detections
                    detections = []
                    class_names = model.names if hasattr(model, 'names') else {}
                    
                    for box in results[0].boxes:
                        x1, y1, x2, y2 = box.xyxy[0].cpu().numpy()
                        class_id = int(box.cls.item())
                        confidence = float(box.conf.item())
                        label = class_names.get(class_id, f"Class{class_id}")
                        
                        # Create detection tuple: (label, x1, y1, x2, y2, class_id, confidence)
                        detection = (label, x1, y1, x2, y2, class_id, confidence)
                        detections.append(detection)
                        
                        # Debug: Print each detection
                        print(f"🔍 BF RAW DETECTION: {label} - {confidence:.3f} ({confidence*100:.1f}%)")
                    
                    print(f"📊 BF TOTAL RAW DETECTIONS: {len(detections)}")
                    
                    # Get defect thresholds from app (read fresh values each time for real-time updates)
                    defect_thresholds = {}
                    if hasattr(self.app, 'bf_defect_thresholds'):
                        defect_thresholds = self.app.bf_defect_thresholds.copy()
                        
                        # Debug print for threshold tracking (reduced frequency)
                        if hasattr(self, '_bf_debug_counter'):
                            self._bf_debug_counter += 1
                        else:
                            self._bf_debug_counter = 0
                        
                        if self._bf_debug_counter % 30 == 0:
                            print(f"🎯 BF defect thresholds (debug #{self._bf_debug_counter}): {defect_thresholds}")
                        self.last_bf_thresholds = defect_thresholds.copy()
                    else:
                        print("⚠️ BF defect thresholds not found in app")
                    
                    # Also check shared_data if available (prioritize shared_data for latest values)
                    if hasattr(self.app, 'shared_data') and 'bf_defect_thresholds' in self.app.shared_data:
                        try:
                            shared_thresholds = dict(self.app.shared_data['bf_defect_thresholds'])
                            if hasattr(self, '_bf_debug_counter') and self._bf_debug_counter % 30 == 0:
                                print(f"🎯 BF shared thresholds (debug #{self._bf_debug_counter}): {shared_thresholds}")
                            # Use shared data if available (more recent)
                            defect_thresholds.update(shared_thresholds)
                        except Exception as shared_error:
                            print(f"⚠️ Error reading BF shared thresholds: {shared_error}")
                    
                    # Print current thresholds for debugging every frame when detections exist
                    if detections:
                        print(f"🎯 CURRENT BF THRESHOLDS: {defect_thresholds}")
                    
                    # REAL-TIME VALIDATION: Ensure all threshold values are valid percentages
                    valid_thresholds = {}
                    for key, value in defect_thresholds.items():
                        if isinstance(value, (int, float)) and 0 <= value <= 100:
                            valid_thresholds[key] = value
                        else:
                            print(f"⚠️ Invalid BF threshold for {key}: {value}, using 50% default")
                            valid_thresholds[key] = 50.0
                    
                    defect_thresholds = valid_thresholds
                    
                    # Filter detections based on defect thresholds
                    try:
                        # CRITICAL FIX: Align detection labels with threshold keys before filtering
                        aligned_detections = self.align_detection_labels_with_thresholds(detections, defect_thresholds)
                        filtered_detections = filter_detections(aligned_detections, class_names, defect_thresholds)
                        # Always print filtering results for debugging
                        print(f"🔍 BF FILTERING: {len(detections)} total -> {len(filtered_detections)} after filtering")
                        
                        # Debug each filtering decision using aligned detections
                        for det in aligned_detections:
                            label = det[0]
                            conf = det[6]
                            threshold_value = defect_thresholds.get(label, 50)
                            threshold = threshold_value / 100.0
                            passed = conf >= threshold
                            print(f"   {label}: {conf:.3f} vs {threshold:.3f} -> {'✅ PASS' if passed else '❌ FILTER'}")
                    except Exception as filter_error:
                        print(f"❌ BF filter_detections error: {filter_error}")
                        # Fallback: use all detections if filtering fails
                        filtered_detections = detections
                    
                    # Create a copy of the frame for annotation
                    annotated_frame = frame.copy()
                    
                    # Annotate frame with filtered detections
                    if filtered_detections:
                        try:
                            annotated_frame = annotate_detections(annotated_frame, filtered_detections)
                        except Exception as annotate_error:
                            print(f"❌ BF annotate_detections error: {annotate_error}")
                            # Fallback: use original frame if annotation fails
                            annotated_frame = frame.copy()
                    
                    # Validate annotated frame
                    if annotated_frame is not None and isinstance(annotated_frame, np.ndarray):
                        # Update prediction status with detection count
                        total_detections = len(detections)
                        filtered_count = len(filtered_detections)
                        
                        if filtered_count > 0:
                            detected_classes = []
                            for det in filtered_detections:
                                label = det[0]
                                detected_classes.append(label)
                            
                            class_summary = ", ".join(set(detected_classes[:3]))  # Show max 3 unique classes
                            self.bf_prediction_status.config(text=f"● DETECTED ({filtered_count}/{total_detections}): {class_summary}", fg="#ff6600")
                        else:
                            if total_detections > 0:
                                self.bf_prediction_status.config(text=f"● FILTERED OUT ({total_detections} detections below threshold)", fg="#ffc107")
                            else:
                                self.bf_prediction_status.config(text="● NO DEFECTS DETECTED", fg="#00ff00")
                        
                        return annotated_frame
                    else:
                        print("⚠️ BF inference: Invalid annotated frame")
                        return frame
                else:
                    self.bf_prediction_status.config(text="● NO DEFECTS DETECTED", fg="#00ff00")
                    return frame
            else:
                self.bf_prediction_status.config(text="● MODEL NOT LOADED", fg="#dc3545")
                return frame
            
        except Exception as e:
            print(f"❌ BF inference error: {e}")
            self.bf_prediction_status.config(text="● INFERENCE ERROR", fg="#dc3545")
            return frame
    
    def _run_od_inference_preview(self, frame):
        """Run OD inference using selected preview model with app thresholds"""
        try:
            # Validate input frame
            if frame is None or not isinstance(frame, np.ndarray) or frame.size == 0:
                print("⚠️ OD inference: Invalid input frame")
                return frame
            
            # Use preview model if available, otherwise use main app model
            model = getattr(self, 'loaded_preview_od_model', None)
            
            # If no preview model loaded or model path changed, try to load it
            if not model and hasattr(self, 'current_preview_od_model_path') and self.current_preview_od_model_path:
                print(f"🔄 Loading OD model for inference: {self.current_preview_od_model_path}")
                try:
                    from ultralytics import YOLO
                    self.loaded_preview_od_model = YOLO(self.current_preview_od_model_path)
                    model = self.loaded_preview_od_model
                    print(f"✅ Successfully loaded preview OD model")
                except Exception as load_error:
                    print(f"❌ Failed to load preview OD model: {load_error}")
                    model = None
            
            # Fallback to main app model if preview model not available
            if not model and hasattr(self.app, 'model_od'):
                model = self.app.model_od
                print(f"🔄 Using main app OD model as fallback")
            
            if model:
                # Get confidence threshold from model preview sliders (dynamic adjustment)
                threshold = 0.25  # Default threshold
                if hasattr(self.app, 'od_conf_slider_value'):
                    threshold = self.app.od_conf_slider_value.get() / 100.0  # Convert percentage to decimal
                    print(f"🎯 OD using dynamic model confidence: {threshold:.3f} ({threshold*100:.1f}%)")
                elif hasattr(self.app, 'od_conf_threshold'):
                    threshold = self.app.od_conf_threshold
                    print(f"🎯 OD using app model confidence: {threshold:.3f} ({threshold*100:.1f}%)")
                elif hasattr(self.app, 'settings_tab') and hasattr(self.app.settings_tab, 'od_conf_threshold'):
                    threshold = self.app.settings_tab.od_conf_threshold
                    print(f"🎯 OD using settings model confidence: {threshold:.3f} ({threshold*100:.1f}%)")
                
                print(f"🔬 OD MODEL INFERENCE: confidence_threshold={threshold:.3f}")
                
                # Run inference
                results = model(frame, conf=threshold)
                
                # Validate results
                if results and len(results) > 0 and results[0].boxes is not None:
                    # Extract detections in the format needed by filter_detections
                    detections = []
                    class_names = model.names if hasattr(model, 'names') else {}
                    
                    for box in results[0].boxes:
                        x1, y1, x2, y2 = box.xyxy[0].cpu().numpy()
                        class_id = int(box.cls.item())
                        confidence = float(box.conf.item())
                        label = class_names.get(class_id, f"Class{class_id}")
                        
                        # Create detection tuple: (label, x1, y1, x2, y2, class_id, confidence)
                        detection = (label, x1, y1, x2, y2, class_id, confidence)
                        detections.append(detection)
                        
                        # Debug: Print each raw detection with explicit confidence
                        print(f"🔍 OD RAW DETECTION: {label} - {confidence:.3f} ({confidence*100:.1f}%)")
                    
                    print(f"📊 OD TOTAL RAW DETECTIONS: {len(detections)}")
                    
                    # Get defect thresholds from app (read fresh values each time for real-time updates)
                    defect_thresholds = {}
                    if hasattr(self.app, 'od_defect_thresholds'):
                        defect_thresholds = self.app.od_defect_thresholds.copy()
                        
                        # Debug print for threshold tracking (reduced frequency)
                        if hasattr(self, '_od_debug_counter'):
                            self._od_debug_counter += 1
                        else:
                            self._od_debug_counter = 0
                        
                        if self._od_debug_counter % 30 == 0:
                            print(f"🎯 OD defect thresholds (debug #{self._od_debug_counter}): {defect_thresholds}")
                        self.last_od_thresholds = defect_thresholds.copy()
                    else:
                        print("⚠️ OD defect thresholds not found in app")
                    
                    # Also check shared_data if available (prioritize shared_data for latest values)
                    if hasattr(self.app, 'shared_data') and 'od_defect_thresholds' in self.app.shared_data:
                        try:
                            shared_thresholds = dict(self.app.shared_data['od_defect_thresholds'])
                            if hasattr(self, '_od_debug_counter') and self._od_debug_counter % 30 == 0:
                                print(f"🎯 OD shared thresholds (debug #{self._od_debug_counter}): {shared_thresholds}")
                            # Use shared data if available (more recent)
                            defect_thresholds.update(shared_thresholds)
                        except Exception as shared_error:
                            print(f"⚠️ Error reading OD shared thresholds: {shared_error}")
                    
                    # Print current thresholds for debugging every frame when detections exist
                    if detections:
                        print(f"🎯 CURRENT OD THRESHOLDS: {defect_thresholds}")
                    
                    # REAL-TIME VALIDATION: Ensure all threshold values are valid percentages
                    valid_thresholds = {}
                    for key, value in defect_thresholds.items():
                        if isinstance(value, (int, float)) and 0 <= value <= 100:
                            valid_thresholds[key] = value
                        else:
                            print(f"⚠️ Invalid OD threshold for {key}: {value}, using 50% default")
                            valid_thresholds[key] = 50.0
                    
                    defect_thresholds = valid_thresholds
                    
                    # Filter detections based on defect thresholds
                    try:
                        # CRITICAL FIX: Align detection labels with threshold keys before filtering
                        aligned_detections = self.align_detection_labels_with_thresholds(detections, defect_thresholds)
                        filtered_detections = filter_detections(aligned_detections, class_names, defect_thresholds)
                        # Always print filtering results for debugging
                        print(f"🔍 OD FILTERING: {len(detections)} total -> {len(filtered_detections)} after filtering")
                        
                        # Debug each filtering decision using aligned detections
                        for det in aligned_detections:
                            label = det[0]
                            conf = det[6]
                            threshold_value = defect_thresholds.get(label, 50)
                            threshold = threshold_value / 100.0
                            passed = conf >= threshold
                            print(f"   {label}: {conf:.3f} vs {threshold:.3f} -> {'✅ PASS' if passed else '❌ FILTER'}")
                    except Exception as filter_error:
                        print(f"❌ OD filter_detections error: {filter_error}")
                        # Fallback: use all detections if filtering fails
                        filtered_detections = detections
                    
                    # Create a copy of the frame for annotation
                    annotated_frame = frame.copy()
                    
                    # Annotate frame with filtered detections
                    if filtered_detections:
                        try:
                            annotated_frame = annotate_detections(annotated_frame, filtered_detections)
                        except Exception as annotate_error:
                            print(f"❌ OD annotate_detections error: {annotate_error}")
                            # Fallback: use original frame if annotation fails
                            annotated_frame = frame.copy()
                    
                    # Validate annotated frame
                    if annotated_frame is not None and isinstance(annotated_frame, np.ndarray):
                        # Update prediction status with detection count
                        total_detections = len(detections)
                        filtered_count = len(filtered_detections)
                        
                        if filtered_count > 0:
                            detected_classes = []
                            for det in filtered_detections:
                                label = det[0]
                                detected_classes.append(label)
                            
                            class_summary = ", ".join(set(detected_classes[:3]))  # Show max 3 unique classes
                            self.od_prediction_status.config(text=f"● DETECTED ({filtered_count}/{total_detections}): {class_summary}", fg="#ff6600")
                        else:
                            if total_detections > 0:
                                self.od_prediction_status.config(text=f"● FILTERED OUT ({total_detections} detections below threshold)", fg="#ffc107")
                            else:
                                self.od_prediction_status.config(text="● NO DEFECTS DETECTED", fg="#00ff00")
                        
                        return annotated_frame
                    else:
                        print("⚠️ OD inference: Invalid annotated frame")
                        return frame
                else:
                    self.od_prediction_status.config(text="● NO DEFECTS DETECTED", fg="#00ff00")
                    return frame
            else:
                self.od_prediction_status.config(text="● MODEL NOT LOADED", fg="#dc3545")
                return frame
            
        except Exception as e:
            print(f"❌ OD inference error: {e}")
            self.od_prediction_status.config(text="● INFERENCE ERROR", fg="#dc3545")
            return frame
    
    def load_preview_model_dropdowns(self):
        """Load available models from database into preview dropdowns"""
        try:
            from database import db_manager
            import os
            
            # Load OD models from database
            od_models = db_manager.get_od_models()
            od_model_names = [model['model_name'] for model in od_models]
            self.preview_od_model_combo['values'] = od_model_names
            
            # Set active OD model as selected, or first available
            active_od = db_manager.get_active_od_model()
            if active_od and active_od['model_name'] in od_model_names:
                # Validate the active model path
                if os.path.exists(active_od['model_path']):
                    self.preview_od_model_combo.set(active_od['model_name'])
                    self.current_preview_od_model_path = active_od['model_path']
                    print(f"✅ Active OD model loaded: {active_od['model_name']} -> {active_od['model_path']}")
                else:
                    print(f"❌ Active OD model path does not exist: {active_od['model_path']}")
                    # Try to find first valid model
                    self._set_first_valid_od_model(od_models)
            elif od_model_names:
                # Set first available model
                self._set_first_valid_od_model(od_models)
            
            # Load BigFace models from database
            bf_models = db_manager.get_bigface_models()
            bf_model_names = [model['model_name'] for model in bf_models]
            self.preview_bf_model_combo['values'] = bf_model_names
            
            # Set active BigFace model as selected, or first available
            active_bf = db_manager.get_active_bigface_model()
            if active_bf and active_bf['model_name'] in bf_model_names:
                # Validate the active model path
                if os.path.exists(active_bf['model_path']):
                    self.preview_bf_model_combo.set(active_bf['model_name'])
                    self.current_preview_bf_model_path = active_bf['model_path']
                    print(f"✅ Active BF model loaded: {active_bf['model_name']} -> {active_bf['model_path']}")
                else:
                    print(f"❌ Active BF model path does not exist: {active_bf['model_path']}")
                    # Try to find first valid model
                    self._set_first_valid_bf_model(bf_models)
            elif bf_model_names:
                # Set first available model
                self._set_first_valid_bf_model(bf_models)
            
            print(f"📊 Loaded {len(od_model_names)} OD models and {len(bf_model_names)} BigFace models from database")
            
            # After loading models, update sliders for the selected models AND load model-specific thresholds
            if hasattr(self, 'current_preview_od_model_path') and self.current_preview_od_model_path:
                self.update_od_defect_sliders()
                # Load model-specific thresholds for the selected OD model
                selected_od_model = self.preview_od_model_combo.get()
                if selected_od_model:
                    print(f"🔧 Loading model-specific thresholds for selected OD model: {selected_od_model}")
                    self.load_model_specific_thresholds('OD', selected_od_model)
                    
            if hasattr(self, 'current_preview_bf_model_path') and self.current_preview_bf_model_path:
                self.update_bf_defect_sliders()
                # Load model-specific thresholds for the selected BF model
                selected_bf_model = self.preview_bf_model_combo.get()
                if selected_bf_model:
                    print(f"🔧 Loading model-specific thresholds for selected BF model: {selected_bf_model}")
                    self.load_model_specific_thresholds('BIGFACE', selected_bf_model)
            
            # Refresh inference tab display to show current active models
            if hasattr(self.app, 'inference_tab'):
                try:
                    self.app.inference_tab.load_active_models_display()
                    print("✅ Refreshed inference tab model display after loading preview models")
                except Exception as refresh_error:
                    print(f"⚠️ Warning: Could not refresh inference tab: {refresh_error}")
            
        except Exception as e:
            print(f"❌ Error loading models from database: {e}")
            # Fallback to file-based loading
            self._load_preview_model_dropdowns_fallback()
    
    def _set_first_valid_od_model(self, od_models):
        """Set the first valid OD model that exists on filesystem"""
        import os
        for model in od_models:
            if os.path.exists(model['model_path']):
                self.preview_od_model_combo.set(model['model_name'])
                self.current_preview_od_model_path = model['model_path']
                print(f"✅ First valid OD model set: {model['model_name']} -> {model['model_path']}")
                return
        
        # If no valid models found in database, try fallback
        print("❌ No valid OD models found in database, trying fallback paths")
        fallback_paths = ["models/BF_sr.pt", "models/od/BF_sr.pt"]
        for path in fallback_paths:
            if os.path.exists(path):
                self.current_preview_od_model_path = path
                print(f"✅ Using fallback OD model: {path}")
                return
        
        print("❌ No valid OD model found")
        self.current_preview_od_model_path = None
    
    def _set_first_valid_bf_model(self, bf_models):
        """Set the first valid BF model that exists on filesystem"""
        import os
        for model in bf_models:
            if os.path.exists(model['model_path']):
                self.preview_bf_model_combo.set(model['model_name'])
                self.current_preview_bf_model_path = model['model_path']
                print(f"✅ First valid BF model set: {model['model_name']} -> {model['model_path']}")
                return
        
        # If no valid models found in database, try fallback
        print("❌ No valid BF models found in database, trying fallback paths")
        fallback_paths = ["models/BF_br.pt", "models/bigface/BF_br.pt"]
        for path in fallback_paths:
            if os.path.exists(path):
                self.current_preview_bf_model_path = path
                print(f"✅ Using fallback BF model: {path}")
                return
        
        print("❌ No valid BF model found")
        self.current_preview_bf_model_path = None
    
    def _load_preview_model_dropdowns_fallback(self):
        """Fallback method to load models from file system"""
        try:
            import os
            import glob
            
            # Get available OD models
            od_models = []
            od_model_paths = [
                "models/BF_sr.pt",  # Main OD model
                "models/od/*.pt"    # Additional OD models
            ]
            
            for pattern in od_model_paths:
                if "*" in pattern:
                    od_models.extend(glob.glob(pattern))
                else:
                    if os.path.exists(pattern):
                        od_models.append(pattern)
            
            # Get available BF models  
            bf_models = []
            bf_model_paths = [
                "models/BF_br.pt",  # Main BF model
                "models/bigface/*.pt"  # Additional BF models
            ]
            
            for pattern in bf_model_paths:
                if "*" in pattern:
                    bf_models.extend(glob.glob(pattern))
                else:
                    if os.path.exists(pattern):
                        bf_models.append(pattern)
            
            # Populate OD dropdown
            od_model_names = [os.path.basename(path) for path in od_models]
            self.preview_od_model_combo['values'] = od_model_names
            if od_model_names:
                self.preview_od_model_combo.set(od_model_names[0])
                self.current_preview_od_model_path = od_models[0]
            
            # Populate BF dropdown
            bf_model_names = [os.path.basename(path) for path in bf_models]
            self.preview_bf_model_combo['values'] = bf_model_names
            if bf_model_names:
                self.preview_bf_model_combo.set(bf_model_names[0])
                self.current_preview_bf_model_path = bf_models[0]
            
            print(f"✅ Loaded {len(od_models)} OD models and {len(bf_models)} BF models for preview (fallback)")
            
        except Exception as e:
            print(f"❌ Error loading preview model dropdowns (fallback): {e}")
    
    def on_preview_od_model_changed(self, event=None):
        """Handle OD model selection change for preview"""
        try:
            from database import db_manager
            import os
            selected_model = self.preview_od_model_var.get()
            if selected_model:
                print(f"🔄 OD MODEL CHANGE: Switching to {selected_model}")
                
                # Get model path from database
                od_models = db_manager.get_od_models()
                selected_model_data = next((m for m in od_models if m['model_name'] == selected_model), None)
                
                if selected_model_data:
                    model_path = selected_model_data['model_path']
                    
                    # Validate path exists
                    if os.path.exists(model_path):
                        self.current_preview_od_model_path = model_path
                        print(f"✅ Selected OD model for preview: {selected_model} -> {self.current_preview_od_model_path}")
                        
                        # Clear cached model to force reload
                        if hasattr(self, 'loaded_preview_od_model'):
                            self.loaded_preview_od_model = None
                            print("🔄 Cleared cached OD model for reload")
                        
                        # Load model-specific thresholds
                        self.load_model_specific_thresholds('OD', selected_model)
                        
                        # Update threshold sliders for OD model defects
                        self.update_od_defect_sliders()
                        
                        # Ensure shared_data is updated with current thresholds
                        if hasattr(self.app, 'shared_data') and 'od_defect_thresholds' in self.app.shared_data:
                            self.app.shared_data['od_defect_thresholds'] = self.app.od_defect_thresholds.copy()
                            print(f"🔄 Synchronized shared_data OD thresholds: {self.app.shared_data['od_defect_thresholds']}")
                        
                    else:
                        print(f"❌ OD model path does not exist: {model_path}")
                        # Try fallback paths
                        fallback_paths = [
                            f"models/{selected_model}",
                            f"models/od/{selected_model}",
                            f"models/BF_sr.pt"  # Default fallback
                        ]
                        
                        for fallback_path in fallback_paths:
                            if os.path.exists(fallback_path):
                                self.current_preview_od_model_path = fallback_path
                                print(f"✅ Using fallback OD model path: {fallback_path}")
                                break
                        else:
                            print(f"❌ No valid OD model path found for: {selected_model}")
                            self.current_preview_od_model_path = None
                else:
                    print(f"❌ Could not find OD model data for: {selected_model}")
                    
        except Exception as e:
            print(f"❌ Error handling OD model change: {e}")
            import traceback
            traceback.print_exc()
    
    def on_preview_bf_model_changed(self, event=None):
        """Handle BF model selection change for preview"""
        try:
            from database import db_manager
            import os
            selected_model = self.preview_bf_model_var.get()
            if selected_model:
                print(f"🔄 BF MODEL CHANGE: Switching to {selected_model}")
                
                # Get model path from database
                bf_models = db_manager.get_bigface_models()
                selected_model_data = next((m for m in bf_models if m['model_name'] == selected_model), None)
                
                if selected_model_data:
                    model_path = selected_model_data['model_path']
                    
                    # Validate path exists
                    if os.path.exists(model_path):
                        self.current_preview_bf_model_path = model_path
                        print(f"✅ Selected BF model for preview: {selected_model} -> {self.current_preview_bf_model_path}")
                        
                        # Clear cached model to force reload
                        if hasattr(self, 'loaded_preview_bf_model'):
                            self.loaded_preview_bf_model = None
                            print("🔄 Cleared cached BF model for reload")
                        
                        # Load model-specific thresholds
                        self.load_model_specific_thresholds('BIGFACE', selected_model)
                        
                        # Update threshold sliders for BF model defects
                        self.update_bf_defect_sliders()
                        
                        # Ensure shared_data is updated with current thresholds
                        if hasattr(self.app, 'shared_data') and 'bf_defect_thresholds' in self.app.shared_data:
                            self.app.shared_data['bf_defect_thresholds'] = self.app.bf_defect_thresholds.copy()
                            print(f"🔄 Synchronized shared_data BF thresholds: {self.app.shared_data['bf_defect_thresholds']}")
                        
                    else:
                        print(f"❌ BF model path does not exist: {model_path}")
                        # Try fallback paths
                        fallback_paths = [
                            f"models/{selected_model}",
                            f"models/bigface/{selected_model}",
                            f"models/BF_br.pt"  # Default fallback
                        ]
                        
                        for fallback_path in fallback_paths:
                            if os.path.exists(fallback_path):
                                self.current_preview_bf_model_path = fallback_path
                                print(f"✅ Using fallback BF model path: {fallback_path}")
                                break
                        else:
                            print(f"❌ No valid BF model path found for: {selected_model}")
                            self.current_preview_bf_model_path = None
                else:
                    print(f"❌ Could not find BF model data for: {selected_model}")
                    
        except Exception as e:
            print(f"❌ Error handling BF model change: {e}")
    
    def refresh_preview_model_dropdowns(self):
        """Refresh model dropdowns after models are updated from model management"""
        try:
            self.load_preview_model_dropdowns()
            print("✅ Preview model dropdowns refreshed from model management update")
        except Exception as e:
            print(f"❌ Error refreshing preview model dropdowns: {e}")
    
    def load_preview_od_model(self):
        """Load the selected OD model for preview with validation"""
        try:
            import os
            if hasattr(self, 'current_preview_od_model_path') and self.current_preview_od_model_path:
                # Validate path exists before loading
                if not os.path.exists(self.current_preview_od_model_path):
                    print(f"❌ OD model file not found: {self.current_preview_od_model_path}")
                    # Try to find alternative path
                    fallback_paths = [
                        "models/BF_sr.pt",
                        "models/od/BF_sr.pt"
                    ]
                    for fallback in fallback_paths:
                        if os.path.exists(fallback):
                            print(f"✅ Using fallback OD model: {fallback}")
                            self.current_preview_od_model_path = fallback
                            break
                    else:
                        print("❌ No valid OD model found")
                        self.loaded_preview_od_model = None
                        return
                
                from ultralytics import YOLO
                self.loaded_preview_od_model = YOLO(self.current_preview_od_model_path)
                self.loaded_preview_od_model.to('cpu')
                print(f"✅ Loaded preview OD model: {self.current_preview_od_model_path}")
            else:
                print("⚠️ No OD model path set for preview")
                self.loaded_preview_od_model = None
        except Exception as e:
            print(f"❌ Error loading preview OD model: {e}")
            self.loaded_preview_od_model = None
    
    def load_preview_bf_model(self):
        """Load the selected BF model for preview with validation"""
        try:
            import os
            if hasattr(self, 'current_preview_bf_model_path') and self.current_preview_bf_model_path:
                # Validate path exists before loading
                if not os.path.exists(self.current_preview_bf_model_path):
                    print(f"❌ BF model file not found: {self.current_preview_bf_model_path}")
                    # Try to find alternative path
                    fallback_paths = [
                        "models/BF_br.pt",
                        "models/bigface/BF_br.pt"
                    ]
                    for fallback in fallback_paths:
                        if os.path.exists(fallback):
                            print(f"✅ Using fallback BF model: {fallback}")
                            self.current_preview_bf_model_path = fallback
                            break
                    else:
                        print("❌ No valid BF model found")
                        self.loaded_preview_bf_model = None
                        return
                
                from ultralytics import YOLO
                self.loaded_preview_bf_model = YOLO(self.current_preview_bf_model_path)
                self.loaded_preview_bf_model.to('cpu')
                print(f"✅ Loaded preview BF model: {self.current_preview_bf_model_path}")
            else:
                print("⚠️ No BF model path set for preview")
                self.loaded_preview_bf_model = None
        except Exception as e:
            print(f"❌ Error loading preview BF model: {e}")
            self.loaded_preview_bf_model = None

    def refresh_models_from_inference(self):
        """Refresh model dropdowns with latest models"""
        try:
            self.load_preview_model_dropdowns()
            print("✅ Refreshed preview model dropdowns")
        except Exception as e:
            print(f"Error refreshing models: {e}") 

    def _clear_canvas_placeholders(self):
        """Clear all placeholder content from canvases before starting preview"""
        print("🧹 DEBUG: Clearing canvas placeholders")
        
        try:
            # Clear BF canvas placeholders and temporary content
            if hasattr(self, 'bf_preview_canvas') and self.bf_preview_canvas and self.bf_preview_canvas.winfo_exists():
                self.bf_preview_canvas.delete("bf_placeholder")  # Remove placeholder content
                self.bf_preview_canvas.delete("all")  # Clear everything else
                print("✅ DEBUG: BF canvas placeholders cleared")
        except Exception as e:
            print(f"❌ DEBUG: Error clearing BF canvas placeholders: {e}")
        
        try:
            # Clear OD canvas placeholders and temporary content
            if hasattr(self, 'od_preview_canvas') and self.od_preview_canvas and self.od_preview_canvas.winfo_exists():
                self.od_preview_canvas.delete("od_placeholder")  # Remove placeholder content
                self.od_preview_canvas.delete("all")  # Clear everything else
                print("✅ DEBUG: OD canvas placeholders cleared")
        except Exception as e:
            print(f"❌ DEBUG: Error clearing OD canvas placeholders: {e}")
        
        # Reset canvas item IDs to ensure clean state
        self._bf_prev_img_id = None
        self._od_prev_img_id = None
        
        # Clear any canvas image references
        try:
            if hasattr(self, 'bf_preview_canvas') and hasattr(self.bf_preview_canvas, 'image'):
                delattr(self.bf_preview_canvas, 'image')
        except:
            pass
        try:
            if hasattr(self, 'od_preview_canvas') and hasattr(self.od_preview_canvas, 'image'):
                delattr(self.od_preview_canvas, 'image')
        except:
            pass
        
        print("✅ DEBUG: Canvas placeholders cleared and state reset")

    def _restore_canvas_placeholders(self):
        """Restore placeholder content to canvases after stopping preview"""
        # print("🎨 DEBUG: Restoring canvas placeholders after stop")
        
        # Use the stored placeholder update functions
        if hasattr(self, '_update_bf_placeholder'):
            try:
                self._update_bf_placeholder()
                print("✅ DEBUG: BF placeholder restored")
            except Exception as e:
                print(f"❌ DEBUG: Error restoring BF placeholder: {e}")
        
        if hasattr(self, '_update_od_placeholder'):
            try:
                self._update_od_placeholder()
                print("✅ DEBUG: OD placeholder restored")
            except Exception as e:
                print(f"❌ DEBUG: Error restoring OD placeholder: {e}")

    def create_capture_directories(self):
        """Create directories for model preview frame captures"""
        try:
            os.makedirs(self.capture_bf_folder, exist_ok=True)
            os.makedirs(self.capture_od_folder, exist_ok=True)
            print(f"📁 Model preview capture directories created: {self.capture_bf_folder}, {self.capture_od_folder}")
        except Exception as e:
            print(f"❌ Error creating capture directories: {e}")
    
    def capture_bf_frame(self):
        """Capture the current BigFace frame displayed in model preview"""
        try:
            # Check multiple sources for the current frame
            frame_to_save = None
            frame_source = ""
            
            # Option 1: Use stored OpenCV frame
            if hasattr(self, 'current_bf_frame') and self.current_bf_frame is not None:
                frame_to_save = self.current_bf_frame
                frame_source = "OpenCV frame"
                print(f"📸 Using stored OpenCV BF frame: {self.current_bf_frame.shape}")
            
            # Option 2: Convert from stored PIL image
            elif hasattr(self, 'current_bf_pil_image') and self.current_bf_pil_image is not None:
                try:
                    frame_to_save = cv2.cvtColor(np.array(self.current_bf_pil_image), cv2.COLOR_RGB2BGR)
                    frame_source = "PIL image converted"
                    print(f"📸 Using converted PIL BF image: {self.current_bf_pil_image.size}")
                except Exception as convert_error:
                    print(f"❌ Failed to convert PIL to OpenCV: {convert_error}")
            
            # Option 3: Check if we have the old stored frame
            elif hasattr(self, 'current_bf_frame') and self.current_bf_frame is not None:
                frame_to_save = self.current_bf_frame
                frame_source = "fallback OpenCV frame"
                print(f"📸 Using fallback BF frame")
            
            if frame_to_save is None:
                print("❌ No BF frame available from any source:")
                # Show detailed debug status
                self.debug_frame_storage_status()
                messagebox.showwarning("No Frame", 
                                     "No BigFace frame available to capture!\n\n"
                                     "Please ensure:\n"
                                     "• Model Preview is running\n"
                                     "• BF feed is displaying frames\n"
                                     "• Wait a few seconds for frame capture\n"
                                     "• Check console for detailed debug info")
                return
            
            # Generate filename and path using folder structure manager
            try:
                from folder_structure_manager import get_model_preview_path
                
                # Generate timestamp
                timestamp = datetime.now().strftime("%d-%m-%Y-%H-%M-%S-%f")[:-3]
                filepath = get_model_preview_path('bf', timestamp)
                print(f"📁 BF PREVIEW: Using structured folder path: {filepath}")
                
            except ImportError:
                # Fallback to original method if folder structure manager not available
                timestamp = datetime.now().strftime("%Y%m%d_%H%M%S_%f")[:-3]
                filename = f"bf_preview_{timestamp}.jpg"
                filepath = os.path.join(self.capture_bf_folder, filename)
            
            # Save the frame
            success = cv2.imwrite(filepath, frame_to_save)
            
            if success:
                messagebox.showinfo("Frame Captured", 
                                  f"✅ BigFace frame captured successfully!\n\n"
                                  f"📁 Saved to: {filepath}\n"
                                  f"🕒 Timestamp: {timestamp}\n"
                                  f"🔧 Source: {frame_source}\n"
                                  f"📏 Size: {frame_to_save.shape}")
                print(f"📸 BigFace frame captured: {filepath} ({frame_source})")
            else:
                messagebox.showerror("Capture Failed", "❌ Failed to save BigFace frame!")
                
        except Exception as e:
            print(f"❌ Error capturing BigFace frame: {e}")
            messagebox.showerror("Capture Error", f"❌ Error capturing BigFace frame:\n{e}")
    
    def capture_od_frame(self):
        """Capture the current OD frame displayed in model preview"""
        try:
            # Check multiple sources for the current frame
            frame_to_save = None
            frame_source = ""
            
            # Option 1: Use stored OpenCV frame
            if hasattr(self, 'current_od_frame') and self.current_od_frame is not None:
                frame_to_save = self.current_od_frame
                frame_source = "OpenCV frame"
                print(f"📸 Using stored OpenCV OD frame: {self.current_od_frame.shape}")
            
            # Option 2: Convert from stored PIL image
            elif hasattr(self, 'current_od_pil_image') and self.current_od_pil_image is not None:
                try:
                    frame_to_save = cv2.cvtColor(np.array(self.current_od_pil_image), cv2.COLOR_RGB2BGR)
                    frame_source = "PIL image converted"
                    print(f"📸 Using converted PIL OD image: {self.current_od_pil_image.size}")
                except Exception as convert_error:
                    print(f"❌ Failed to convert PIL to OpenCV: {convert_error}")
            
            # Option 3: Check if we have the old stored frame
            elif hasattr(self, 'current_od_frame') and self.current_od_frame is not None:
                frame_to_save = self.current_od_frame
                frame_source = "fallback OpenCV frame"
                print(f"📸 Using fallback OD frame")
            
            if frame_to_save is None:
                print("❌ No OD frame available from any source:")
                # Show detailed debug status
                self.debug_frame_storage_status()
                messagebox.showwarning("No Frame", 
                                     "No OD frame available to capture!\n\n"
                                     "Please ensure:\n"
                                     "• Model Preview is running\n"
                                     "• OD feed is displaying frames\n"
                                     "• Wait a few seconds for frame capture\n"
                                     "• Check console for detailed debug info")
                return
            
            # Generate filename and path using folder structure manager
            try:
                from folder_structure_manager import get_model_preview_path
                
                # Generate timestamp
                timestamp = datetime.now().strftime("%d-%m-%Y-%H-%M-%S-%f")[:-3]
                filepath = get_model_preview_path('od', timestamp)
                print(f"📁 OD PREVIEW: Using structured folder path: {filepath}")
                
            except ImportError:
                # Fallback to original method if folder structure manager not available
                timestamp = datetime.now().strftime("%Y%m%d_%H%M%S_%f")[:-3]
                filename = f"od_preview_{timestamp}.jpg"
                filepath = os.path.join(self.capture_od_folder, filename)
            
            # Save the frame
            success = cv2.imwrite(filepath, frame_to_save)
            
            if success:
                messagebox.showinfo("Frame Captured", 
                                  f"✅ OD frame captured successfully!\n\n"
                                  f"📁 Saved to: {filepath}\n"
                                  f"🕒 Timestamp: {timestamp}\n"
                                  f"🔧 Source: {frame_source}\n"
                                  f"📏 Size: {frame_to_save.shape}")
                print(f"📸 OD frame captured: {filepath} ({frame_source})")
            else:
                messagebox.showerror("Capture Failed", "❌ Failed to save OD frame!")
                
        except Exception as e:
            print(f"❌ Error capturing OD frame: {e}")
            messagebox.showerror("Capture Error", f"❌ Error capturing OD frame:\n{e}")

    def debug_frame_storage_status(self):
        """Debug method to check current frame storage status"""
        try:
            print("🔍 FRAME STORAGE DEBUG STATUS:")
            print(f"  📹 Preview running: {getattr(self, 'preview_running', False)}")
            
            # Check BF frame storage
            bf_opencv_exists = hasattr(self, 'current_bf_frame') and self.current_bf_frame is not None
            bf_pil_exists = hasattr(self, 'current_bf_pil_image') and self.current_bf_pil_image is not None
            
            print(f"  🔵 BF OpenCV frame: {'✅ Available' if bf_opencv_exists else '❌ Not available'}")
            if bf_opencv_exists:
                print(f"     - Shape: {self.current_bf_frame.shape}")
                print(f"     - Type: {type(self.current_bf_frame)}")
                print(f"     - Sum: {np.sum(self.current_bf_frame)}")
            
            print(f"  🔵 BF PIL image: {'✅ Available' if bf_pil_exists else '❌ Not available'}")
            if bf_pil_exists:
                print(f"     - Size: {self.current_bf_pil_image.size}")
                print(f"     - Mode: {self.current_bf_pil_image.mode}")
                print(f"     - Type: {type(self.current_bf_pil_image)}")
            
            # Check OD frame storage
            od_opencv_exists = hasattr(self, 'current_od_frame') and self.current_od_frame is not None
            od_pil_exists = hasattr(self, 'current_od_pil_image') and self.current_od_pil_image is not None
            
            print(f"  🟡 OD OpenCV frame: {'✅ Available' if od_opencv_exists else '❌ Not available'}")
            if od_opencv_exists:
                print(f"     - Shape: {self.current_od_frame.shape}")
                print(f"     - Type: {type(self.current_od_frame)}")
                print(f"     - Sum: {np.sum(self.current_od_frame)}")
            
            print(f"  🟡 OD PIL image: {'✅ Available' if od_pil_exists else '❌ Not available'}")
            if od_pil_exists:
                print(f"     - Size: {self.current_od_pil_image.size}")
                print(f"     - Mode: {self.current_od_pil_image.mode}")
                print(f"     - Type: {type(self.current_od_pil_image)}")
            
            # Overall status
            bf_capture_ready = bf_opencv_exists or bf_pil_exists
            od_capture_ready = od_opencv_exists or od_pil_exists
            
            print(f"  📸 BF Capture Ready: {'✅ YES' if bf_capture_ready else '❌ NO'}")
            print(f"  📸 OD Capture Ready: {'✅ YES' if od_capture_ready else '❌ NO'}")
            
            return {
                'preview_running': getattr(self, 'preview_running', False),
                'bf_opencv_ready': bf_opencv_exists,
                'bf_pil_ready': bf_pil_exists,
                'od_opencv_ready': od_opencv_exists,
                'od_pil_ready': od_pil_exists,
                'bf_capture_ready': bf_capture_ready,
                'od_capture_ready': od_capture_ready
            }
            
        except Exception as e:
            print(f"❌ Error checking frame storage status: {e}")
            return None
            
    def update_od_defect_sliders(self):
        """Update OD defect threshold sliders based on selected model's actual classes"""
        try:
            print("🔧 Updating OD defect sliders for selected model...")
            
            # Get selected model path
            if not hasattr(self, 'current_preview_od_model_path') or not self.current_preview_od_model_path:
                print("❌ No OD model path available")
                return
                
            # Load the model to get its classes
            from ultralytics import YOLO
            import os
            
            if not os.path.exists(self.current_preview_od_model_path):
                print(f"❌ OD model file not found: {self.current_preview_od_model_path}")
                return
                
            print(f"📋 Loading OD model to get classes: {self.current_preview_od_model_path}")
            temp_model = YOLO(self.current_preview_od_model_path)
            
            # Get model classes
            model_classes = []
            if hasattr(temp_model, 'names') and temp_model.names:
                model_classes = list(temp_model.names.values())
                print(f"✅ OD Model classes found: {model_classes}")
            else:
                print("⚠️ Could not get classes from OD model, using default classes")
                model_classes = ["Rust", "Dent", "Spherical Mark", "Damage", "Flat Line", "Damage on End", "Roller"]
            
            # Update the threshold sliders dynamically
            self.update_threshold_sliders_for_classes(model_classes, is_od=True)
            
        except Exception as e:
            print(f"❌ Error updating OD defect sliders: {e}")
            # Fallback to default classes
            default_classes = ["Rust", "Dent", "Spherical Mark", "Damage", "Flat Line", "Damage on End", "Roller"]
            self.update_threshold_sliders_for_classes(default_classes, is_od=True)
            
    def update_bf_defect_sliders(self):
        """Update BF defect threshold sliders based on selected model's actual classes"""
        try:
            print("🔧 Updating BF defect sliders for selected model...")
            
            # Get selected model path
            if not hasattr(self, 'current_preview_bf_model_path') or not self.current_preview_bf_model_path:
                print("❌ No BF model path available")
                return
                
            # Load the model to get its classes
            from ultralytics import YOLO
            import os
            
            if not os.path.exists(self.current_preview_bf_model_path):
                print(f"❌ BF model file not found: {self.current_preview_bf_model_path}")
                return
                
            print(f"📋 Loading BF model to get classes: {self.current_preview_bf_model_path}")
            temp_model = YOLO(self.current_preview_bf_model_path)
            
            # Get model classes
            model_classes = []
            if hasattr(temp_model, 'names') and temp_model.names:
                model_classes = list(temp_model.names.values())
                print(f"✅ BF Model classes found: {model_classes}")
            else:
                print("⚠️ Could not get classes from BF model, using default classes")
                model_classes = ["Rust", "Dent", "Damage", "Roller"]
            
            # Update the threshold sliders dynamically
            self.update_threshold_sliders_for_classes(model_classes, is_od=False)
            
        except Exception as e:
            print(f"❌ Error updating BF defect sliders: {e}")
            # Fallback to default classes
            default_classes = ["Rust", "Dent", "Damage", "Roller"]
            self.update_threshold_sliders_for_classes(default_classes, is_od=False)
            
    def update_threshold_sliders_for_classes(self, model_classes, is_od=True):
        """Update threshold sliders based on model's actual classes"""
        try:
            # Get the appropriate slider frame
            if is_od:
                slider_frame = getattr(self, 'od_defect_frame', None)
                model_type = "OD"
                current_thresholds = self.app.od_defect_thresholds
            else:
                slider_frame = getattr(self, 'bf_defect_frame', None)
                model_type = "BF"
                current_thresholds = self.app.bf_defect_thresholds
                
            if not slider_frame:
                print(f"❌ Could not find {model_type} threshold frame")
                return
                
            print(f"🔧 Updating {model_type} sliders with {len(model_classes)} classes: {model_classes}")
            print(f"📊 Current {model_type} thresholds before update: {current_thresholds}")
            
            # PRESERVE existing threshold values during slider recreation
            preserved_thresholds = current_thresholds.copy()
            
            # Clear existing sliders
            for widget in slider_frame.winfo_children():
                widget.destroy()
            
            # Create new sliders for model classes
            for idx, class_name in enumerate(model_classes):
                # Create multiple name variations for better matching
                name_variations = [
                    class_name,                                    # Original name
                    class_name.replace('_', ' '),                 # underscore to space
                    class_name.replace('_', ' ').title(),         # underscore to space + title case
                    class_name.title(),                           # title case
                    class_name.capitalize(),                      # capitalize first letter
                ]
                
                # Try to find existing threshold value using any name variation
                current_value = 50  # default
                matched_key = None
                
                for name_var in name_variations:
                    if name_var in preserved_thresholds:
                        current_value = preserved_thresholds[name_var]
                        matched_key = name_var
                        print(f"  🔄 Found existing threshold for '{class_name}' via '{matched_key}': {current_value}%")
                        break
                
                if matched_key is None:
                    print(f"  ➕ New class '{class_name}', using default {current_value}%")
                
                # Use the most user-friendly display name (spaces, title case)
                display_name = class_name.replace('_', ' ').title()
                
                # Create slider using the app's create_slider method
                # IMPORTANT: Use the exact display_name for the threshold key to ensure consistency
                self.app.create_slider(slider_frame, display_name, 0, 100, current_value, row=idx, is_od=is_od)
                
                print(f"  ✅ Created slider for '{display_name}' with value {current_value}%")
            
            # Update the threshold dictionaries to match the NEW model classes
            # BUT preserve existing values where possible
            if is_od:
                new_thresholds = {}
                for class_name in model_classes:
                    display_name = class_name.replace('_', ' ').title()
                    
                    # Try to preserve existing value
                    preserved_value = None
                    for old_key, old_val in preserved_thresholds.items():
                        if (old_key.lower() == class_name.lower() or 
                            old_key.lower() == display_name.lower() or
                            old_key.replace('_', ' ').lower() == display_name.lower()):
                            preserved_value = old_val
                            break
                    
                    new_thresholds[display_name] = preserved_value if preserved_value is not None else 50
                    
                self.app.od_defect_thresholds = new_thresholds
                
                # Update shared_data immediately
                if hasattr(self.app, 'shared_data') and 'od_defect_thresholds' in self.app.shared_data:
                    self.app.shared_data['od_defect_thresholds'] = new_thresholds.copy()
                
                print(f"📊 Updated OD thresholds: {self.app.od_defect_thresholds}")
            else:
                new_thresholds = {}
                for class_name in model_classes:
                    display_name = class_name.replace('_', ' ').title()
                    
                    # Try to preserve existing value
                    preserved_value = None
                    for old_key, old_val in preserved_thresholds.items():
                        if (old_key.lower() == class_name.lower() or 
                            old_key.lower() == display_name.lower() or
                            old_key.replace('_', ' ').lower() == display_name.lower()):
                            preserved_value = old_val
                            break
                    
                    new_thresholds[display_name] = preserved_value if preserved_value is not None else 50
                    
                self.app.bf_defect_thresholds = new_thresholds
                
                # Update shared_data immediately
                if hasattr(self.app, 'shared_data') and 'bf_defect_thresholds' in self.app.shared_data:
                    self.app.shared_data['bf_defect_thresholds'] = new_thresholds.copy()
                
                print(f"📊 Updated BF thresholds: {self.app.bf_defect_thresholds}")
            
            print(f"✅ Successfully updated {model_type} threshold sliders")
            print(f"🔗 Threshold callbacks are maintained through app.create_slider() method")
            
        except Exception as e:
            print(f"❌ Error updating threshold sliders: {e}")
            import traceback
            traceback.print_exc()
