"""
Professional System Check Tab for WELVISION Application
Based on the final PLC Control implementation
"""

import time
import snap7
from snap7.util import set_bool, get_bool
from multiprocessing import Process, Manager, Queue
from snap7 import client
from snap7.type import Areas
import tkinter as tk
from tkinter import ttk, messagebox, scrolledtext
import threading
import logging
import queue
from datetime import datetime
import os

class QueueHandler(logging.Handler):
    """Custom logging handler that puts log records into a queue"""
    def __init__(self, log_queue):
        super().__init__()
        self.log_queue = log_queue
    
    def emit(self, record):
        self.log_queue.put(record)

def plc_communication(plc_ip, rack, slot, db_number, command_queue, shared_data):
    """Handles all PLC communication: reading sensor statuses and executing commands."""
    plc_client = snap7.client.Client()
    try:
        plc_client.connect(plc_ip, rack, slot)
        data = plc_client.read_area(Areas.DB, db_number, 0, 2)
        set_bool(data, byte_index=1, bool_index=6, value=True)  # Turn ON bit 1, 6
        set_bool(data, byte_index=1, bool_index=7, value=True)  # Turn ON bit 1, 7
        plc_client.write_area(Areas.DB, db_number, 0, data)
        print("*" * 100)
        print("Lights ON and App Ready Signal Sent !!!!!!!")
        print("*" * 100)
        print("PLC Communication: Connected to PLC.")
    except Exception as e:
        print(f"PLC Communication: Connection error: {e} ⚠️")
        return

    try:
        while True:
            # Read sensor statuses - UPDATED MAPPING
            try:
                data = plc_client.read_area(Areas.DB, db_number, 0, 1)
                # BF Accpt/Reject is used as BF Presence and BF Presence Sensor Position is changed
                bigface_status = get_bool(data, byte_index=0, bool_index=2)  # Updated from bit 1 to bit 2
                od_status = get_bool(data, byte_index=0, bool_index=0)      # Updated from bit 2 to bit 0
                shared_data['bigface'] = bigface_status
                shared_data['od'] = od_status
            except Exception as e:
                print(f"PLC Communication: Error reading sensors: {e} ⚠️")

            # Handle commands from other processes
            while not command_queue.empty():
                try:
                    command, params = command_queue.get_nowait()
                    if command == 'accept_bigface':
                        trigger_accept_slot(plc_client, db_number, byte_index=1, bool_index=0)
                    elif command == 'reject_bigface':
                        trigger_reject_slot(plc_client, db_number, byte_index=1, bool_index=1)
                    elif command == 'accept_od':
                        trigger_accept_slot(plc_client, db_number, byte_index=1, bool_index=2)
                    elif command == 'reject_od':
                        trigger_reject_slot(plc_client, db_number, byte_index=1, bool_index=3)
                except Exception as e:
                    print(f"PLC Communication: Error handling command: {e} ⚠️")
            time.sleep(0.05)
    except KeyboardInterrupt:
        print("PLC Communication: KeyboardInterrupt received. Disconnecting PLC.")
    finally:
        plc_client.disconnect()
        print("PLC Communication: Disconnected from PLC.")

def bigface_slot_control_unified(command_queue, shared_data, roller_count):
    """Unified BigFace control - dynamically switches between normal and alternate patterns"""
    detected_bigface = False
    while True:
        system_running = shared_data.get('system_running', False)
        bigface_triggered = shared_data.get('bigface', False)
        alternate_mode = shared_data.get('alternate_bf', False)

        if system_running and bigface_triggered and not detected_bigface:
            detected_bigface = True
            roller_count.value += 1
            print(f"Bigface Slot: Roller #{roller_count.value} detected at Bigface sensor.")
            
            if alternate_mode:
                if roller_count.value % 2 == 1:
                    command_queue.put(('accept_bigface', None))
                    shared_data['bf_accepted'] = shared_data.get('bf_accepted', 0) + 1
                else:
                    command_queue.put(('reject_bigface', None))
                    shared_data['bf_rejected'] = shared_data.get('bf_rejected', 0) + 1
            else:
                command = shared_data.get("bigface_command", "accept_bigface")
                command_queue.put((command, None))
                if command == "accept_bigface":
                    shared_data['bf_accepted'] = shared_data.get('bf_accepted', 0) + 1
                else:
                    shared_data['bf_rejected'] = shared_data.get('bf_rejected', 0) + 1
        elif not bigface_triggered:
            detected_bigface = False
        time.sleep(0.05)

def od_slot_control_unified(command_queue, shared_data, roller_count_od):
    """Unified OD control - dynamically switches between normal and alternate patterns"""
    detected_od = False
    while True:
        system_running = shared_data.get('system_running', False)
        od_triggered = shared_data.get('od', False)
        alternate_mode = shared_data.get('alternate_od', False)

        if system_running and od_triggered and not detected_od:
            detected_od = True
            roller_count_od.value += 1
            print(f"OD Slot: Roller #{roller_count_od.value} detected at OD sensor.")
            
            if alternate_mode:
                if roller_count_od.value % 2 == 1:
                    command_queue.put(('accept_od', None))
                    shared_data['od_accepted'] = shared_data.get('od_accepted', 0) + 1
                else:
                    command_queue.put(('reject_od', None))
                    shared_data['od_rejected'] = shared_data.get('od_rejected', 0) + 1
            else:
                command = shared_data.get("od_command", "reject_od")
                command_queue.put((command, None))
                if command == "accept_od":
                    shared_data['od_accepted'] = shared_data.get('od_accepted', 0) + 1
                else:
                    shared_data['od_rejected'] = shared_data.get('od_rejected', 0) + 1
        elif not od_triggered:
            detected_od = False
        time.sleep(0.05)

def trigger_accept_slot(plc_client, db_number, byte_index, bool_index):
    """Signal the PLC to accept a roller"""
    try:
        data = plc_client.read_area(Areas.DB, db_number, 0, 2)
        set_bool(data, byte_index=byte_index, bool_index=bool_index, value=True)
        plc_client.write_area(Areas.DB, db_number, 0, data)
        time.sleep(0.1)
        set_bool(data, byte_index=byte_index, bool_index=bool_index, value=False)
        plc_client.write_area(Areas.DB, db_number, 0, data)
    except Exception as e:
        print(f"PLC Action: Error triggering ACCEPT slot: {e} ⚠️")

def trigger_reject_slot(plc_client, db_number, byte_index, bool_index):
    """Signal the PLC to reject a roller"""
    try:
        data = plc_client.read_area(Areas.DB, db_number, 0, 2)
        set_bool(data, byte_index=byte_index, bool_index=bool_index, value=True)
        plc_client.write_area(Areas.DB, db_number, 0, data)
        time.sleep(0.1)
        set_bool(data, byte_index=byte_index, bool_index=bool_index, value=False)
        plc_client.write_area(Areas.DB, db_number, 0, data)
    except Exception as e:
        print(f"PLC Action: Error triggering REJECT slot: {e} ⚠️")

class SystemCheckTab:
    """Professional System Check Tab with PLC Control Interface"""
    
    def __init__(self, parent, app_instance):
        self.parent = parent
        self.app = app_instance
        
        # PLC Configuration
        self.plc_ip = "172.17.8.17"
        self.rack = 0
        self.slot = 1
        self.db_number = 86
        
        # Process management
        self.manager = None
        self.shared_data = None
        self.command_queue = None
        self.roller_count_bigface = None
        self.roller_count_od = None
        self.processes = []
        
        # Application state
        self.system_running = False
        
        # Logging setup
        self.log_queue = queue.Queue()
        self.setup_logging()
        
        # Variables for controls
        self.bigface_pattern_var = tk.StringVar(value="accept")
        self.od_pattern_var = tk.StringVar(value="reject")
        self.system_status_var = tk.StringVar(value="STOPPED")
        
        # Counter variables
        self.bf_processed_var = tk.StringVar(value="0")
        self.bf_accepted_var = tk.StringVar(value="0")
        self.bf_rejected_var = tk.StringVar(value="0")
        self.od_processed_var = tk.StringVar(value="0")
        self.od_accepted_var = tk.StringVar(value="0")
        self.od_rejected_var = tk.StringVar(value="0")
        self.total_processed_var = tk.StringVar(value="0")
        self.total_accepted_var = tk.StringVar(value="0")
        self.total_rejected_var = tk.StringVar(value="0")
        
        self.setup_ui()
        
    def setup_logging(self):
        """Setup logging configuration"""
        logs_dir = os.path.join(os.path.dirname(__file__), 'logs')
        if not os.path.exists(logs_dir):
            os.makedirs(logs_dir)
        
        log_filename = os.path.join(logs_dir, f'system_check_{datetime.now().strftime("%Y%m%d_%H%M%S")}.log')
        
        self.logger = logging.getLogger('SystemCheckTab')
        self.logger.setLevel(logging.DEBUG)
        self.logger.handlers.clear()
        
        file_handler = logging.FileHandler(log_filename)
        file_handler.setLevel(logging.DEBUG)
        
        queue_handler = QueueHandler(self.log_queue)
        queue_handler.setLevel(logging.DEBUG)
        
        formatter = logging.Formatter('%(asctime)s - %(levelname)s - %(message)s')
        file_handler.setFormatter(formatter)
        queue_handler.setFormatter(formatter)
        
        self.logger.addHandler(file_handler)
        self.logger.addHandler(queue_handler)
        
        self.start_log_processing()
        self.logger.info("System Check Tab initialized")
        
    def setup_ui(self):
        """Setup the main user interface"""
        # Create main canvas with visible scrollbar
        main_canvas = tk.Canvas(self.parent, bg="#0a2158", highlightthickness=0)
        scrollbar = tk.Scrollbar(self.parent, orient="vertical", command=main_canvas.yview)
        scrollable_frame = tk.Frame(main_canvas, bg="#0a2158")
        
        def configure_scroll_region(event):
            main_canvas.configure(scrollregion=main_canvas.bbox("all"))
            canvas_width = event.width
            main_canvas.itemconfig(canvas_window, width=canvas_width)
        
        scrollable_frame.bind("<Configure>", configure_scroll_region)
        canvas_window = main_canvas.create_window((0, 0), window=scrollable_frame, anchor="nw")
        main_canvas.configure(yscrollcommand=scrollbar.set)
        
        # Pack canvas and scrollbar
        main_canvas.pack(side="left", fill="both", expand=True)
        scrollbar.pack(side="right", fill="y")
        main_canvas.bind('<Configure>', configure_scroll_region)
        
        def _on_mousewheel(event):
            main_canvas.yview_scroll(int(-1*(event.delta/120)), "units")
        
        def _bind_to_mousewheel(event):
            main_canvas.bind_all("<MouseWheel>", _on_mousewheel)
        
        def _unbind_from_mousewheel(event):
            main_canvas.unbind_all("<MouseWheel>")
        
        # Bind mouse wheel events
        main_canvas.bind('<Enter>', _bind_to_mousewheel)
        main_canvas.bind('<Leave>', _unbind_from_mousewheel)
        
        # Setup sections (removed logging display)
        self.setup_header(scrollable_frame)
        self.setup_control_settings(scrollable_frame)
        self.setup_system_status(scrollable_frame)
        self.setup_counters(scrollable_frame)
        self.setup_control_buttons(scrollable_frame)
        
    def setup_header(self, parent):
        """Setup the header section"""
        header_frame = tk.Frame(parent, bg="#0a2158")
        header_frame.pack(fill=tk.X, pady=10)
        
        title_label = tk.Label(
            header_frame, 
            text="System Check - PLC Control Interface", 
            font=("Arial", 20, "bold"), 
            fg="white", 
            bg="#0a2158"
        )
        title_label.pack(pady=10)
        
        desc_label = tk.Label(
            header_frame,
            text="Professional interface for BigFace and OD roller inspection control",
            font=("Arial", 12),
            fg="#cccccc",
            bg="#0a2158"
        )
        desc_label.pack(pady=5)
        
    def setup_control_settings(self, parent):
        """Setup the control settings section"""
        self.control_frame = tk.LabelFrame(
            parent,
            text="Control Settings",
            font=("Arial", 14, "bold"),
            fg="white",
            bg="#0a2158",
            bd=2
        )
        self.control_frame.pack(fill=tk.X, pady=10, padx=20)
        
        settings_container = tk.Frame(self.control_frame, bg="#0a2158")
        settings_container.pack(fill=tk.X, padx=20, pady=15)
        
        # BigFace control
        bf_frame = tk.LabelFrame(
            settings_container,
            text="BigFace Control",
            font=("Arial", 12, "bold"),
            fg="#17a2b8",
            bg="#0a2158"
        )
        bf_frame.pack(side=tk.LEFT, fill=tk.BOTH, expand=True, padx=(0, 10))
        
        tk.Label(bf_frame, text="Select Pattern:", font=("Arial", 10, "bold"), fg="white", bg="#0a2158").pack(anchor='w', padx=15, pady=(10, 5))
        
        self.bf_accept_radio = tk.Radiobutton(bf_frame, text="Accept All", variable=self.bigface_pattern_var, value="accept", command=self.on_bigface_change, font=("Arial", 10), fg="white", bg="#0a2158", selectcolor="#0a2158", activebackground="#0a2158", activeforeground="white")
        self.bf_accept_radio.pack(anchor='w', padx=25, pady=2)
        
        self.bf_reject_radio = tk.Radiobutton(bf_frame, text="Reject All", variable=self.bigface_pattern_var, value="reject", command=self.on_bigface_change, font=("Arial", 10), fg="white", bg="#0a2158", selectcolor="#0a2158", activebackground="#0a2158", activeforeground="white")
        self.bf_reject_radio.pack(anchor='w', padx=25, pady=2)
        
        self.bf_alternate_radio = tk.Radiobutton(bf_frame, text="Alternate (1-0-1-0)", variable=self.bigface_pattern_var, value="alternate", command=self.on_bigface_change, font=("Arial", 10), fg="white", bg="#0a2158", selectcolor="#0a2158", activebackground="#0a2158", activeforeground="white")
        self.bf_alternate_radio.pack(anchor='w', padx=25, pady=2)
        
        self.bigface_status_label = tk.Label(bf_frame, text="Current: ACCEPT ALL", font=("Arial", 10, "bold"), fg="#28a745", bg="#0a2158")
        self.bigface_status_label.pack(anchor='w', padx=15, pady=(5, 10))
        
        # OD control
        od_frame = tk.LabelFrame(
            settings_container,
            text="OD Control",
            font=("Arial", 12, "bold"),
            fg="#28a745",
            bg="#0a2158"
        )
        od_frame.pack(side=tk.LEFT, fill=tk.BOTH, expand=True, padx=(10, 0))
        
        tk.Label(od_frame, text="Select Pattern:", font=("Arial", 10, "bold"), fg="white", bg="#0a2158").pack(anchor='w', padx=15, pady=(10, 5))
        
        self.od_accept_radio = tk.Radiobutton(od_frame, text="Accept All", variable=self.od_pattern_var, value="accept", command=self.on_od_change, font=("Arial", 10), fg="white", bg="#0a2158", selectcolor="#0a2158", activebackground="#0a2158", activeforeground="white")
        self.od_accept_radio.pack(anchor='w', padx=25, pady=2)
        
        self.od_reject_radio = tk.Radiobutton(od_frame, text="Reject All", variable=self.od_pattern_var, value="reject", command=self.on_od_change, font=("Arial", 10), fg="white", bg="#0a2158", selectcolor="#0a2158", activebackground="#0a2158", activeforeground="white")
        self.od_reject_radio.pack(anchor='w', padx=25, pady=2)
        
        self.od_alternate_radio = tk.Radiobutton(od_frame, text="Alternate (1-0-1-0)", variable=self.od_pattern_var, value="alternate", command=self.on_od_change, font=("Arial", 10), fg="white", bg="#0a2158", selectcolor="#0a2158", activebackground="#0a2158", activeforeground="white")
        self.od_alternate_radio.pack(anchor='w', padx=25, pady=2)
        
        self.od_status_label = tk.Label(od_frame, text="Current: REJECT ALL", font=("Arial", 10, "bold"), fg="#dc3545", bg="#0a2158")
        self.od_status_label.pack(anchor='w', padx=15, pady=(5, 10))
        
    def setup_system_status(self, parent):
        """Setup the system status section"""
        status_frame = tk.LabelFrame(
            parent,
            text="System Status",
            font=("Arial", 14, "bold"),
            fg="white",
            bg="#0a2158",
            bd=2
        )
        status_frame.pack(fill=tk.X, pady=10, padx=20)
        
        status_container = tk.Frame(status_frame, bg="#0a2158")
        status_container.pack(fill=tk.X, padx=20, pady=15)
        
        # System status
        system_frame = tk.Frame(status_container, bg="#0a2158")
        system_frame.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        
        tk.Label(system_frame, text="System Status:", font=("Arial", 12, "bold"), fg="white", bg="#0a2158").pack(anchor='w')
        
        self.system_status_label = tk.Label(system_frame, textvariable=self.system_status_var, font=("Arial", 12, "bold"), fg="#dc3545", bg="#0a2158")
        self.system_status_label.pack(anchor='w', padx=20)
        
        self.system_state_desc = tk.Label(system_frame, text="⚠️ System stopped - No rollers will be processed", font=("Arial", 10), fg="#ffc107", bg="#0a2158")
        self.system_state_desc.pack(anchor='w', padx=20, pady=(2, 0))
        
        # Sensor status
        sensor_frame = tk.Frame(status_container, bg="#0a2158")
        sensor_frame.pack(side=tk.RIGHT, fill=tk.BOTH, expand=True)
        
        tk.Label(sensor_frame, text="Sensor Status:", font=("Arial", 12, "bold"), fg="white", bg="#0a2158").pack(anchor='w')
        
        self.bigface_sensor_label = tk.Label(sensor_frame, text="BigFace: OFF", font=("Arial", 10), fg="#cccccc", bg="#0a2158")
        self.bigface_sensor_label.pack(anchor='w', padx=20)
        
        self.od_sensor_label = tk.Label(sensor_frame, text="OD: OFF", font=("Arial", 10), fg="#cccccc", bg="#0a2158")
        self.od_sensor_label.pack(anchor='w', padx=20)
        
    def setup_counters(self, parent):
        """Setup the counters display section"""
        counters_frame = tk.LabelFrame(
            parent,
            text="Processing Counters",
            font=("Arial", 14, "bold"),
            fg="white",
            bg="#0a2158",
            bd=2
        )
        counters_frame.pack(fill=tk.X, pady=10, padx=20)
        
        # BigFace counters
        bf_frame = tk.LabelFrame(counters_frame, text="BigFace Inspection", font=("Arial", 12, "bold"), fg="#17a2b8", bg="#0a2158")
        bf_frame.pack(side=tk.LEFT, fill=tk.BOTH, expand=True, padx=10, pady=10)
        
        self.create_counter_display(bf_frame, "Processed:", self.bf_processed_var)
        self.create_counter_display(bf_frame, "Accepted:", self.bf_accepted_var)
        self.create_counter_display(bf_frame, "Rejected:", self.bf_rejected_var)
        
        # OD counters
        od_frame = tk.LabelFrame(counters_frame, text="OD Inspection", font=("Arial", 12, "bold"), fg="#28a745", bg="#0a2158")
        od_frame.pack(side=tk.LEFT, fill=tk.BOTH, expand=True, padx=10, pady=10)
        
        self.create_counter_display(od_frame, "Processed:", self.od_processed_var)
        self.create_counter_display(od_frame, "Accepted:", self.od_accepted_var)
        self.create_counter_display(od_frame, "Rejected:", self.od_rejected_var)
        
        # Total counters
        total_frame = tk.LabelFrame(counters_frame, text="Total Processing", font=("Arial", 12, "bold"), fg="#ffc107", bg="#0a2158")
        total_frame.pack(side=tk.LEFT, fill=tk.BOTH, expand=True, padx=10, pady=10)
        
        self.create_counter_display(total_frame, "Total Passed:", self.total_processed_var)
        self.create_counter_display(total_frame, "Total Accepted:", self.total_accepted_var)
        self.create_counter_display(total_frame, "Total Rejected:", self.total_rejected_var)
        
    def create_counter_display(self, parent, label_text, variable):
        """Create a counter display widget"""
        container = tk.Frame(parent, bg="#0a2158")
        container.pack(fill=tk.X, padx=10, pady=5)
        
        label = tk.Label(container, text=label_text, font=("Arial", 10), fg="white", bg="#0a2158")
        label.pack(side=tk.LEFT)
        
        value_label = tk.Label(container, textvariable=variable, font=("Arial", 10, "bold"), fg="white", bg="#0a2158")
        value_label.pack(side=tk.RIGHT)
        
    def setup_control_buttons(self, parent):
        """Setup the control buttons section"""
        control_frame = tk.LabelFrame(
            parent,
            text="System Control",
            font=("Arial", 14, "bold"),
            fg="white",
            bg="#0a2158",
            bd=2
        )
        control_frame.pack(fill=tk.X, pady=10, padx=20)
        
        button_container = tk.Frame(control_frame, bg="#0a2158")
        button_container.pack(pady=20)
        
        # Start button
        self.start_button = tk.Button(
            button_container,
            text="START SYSTEM",
            command=self.start_system_with_loading,
            font=("Arial", 12, "bold"),
            fg="white",
            bg="#28a745",
            activebackground="#218838",
            activeforeground="white",
            width=18,
            height=2
        )
        self.start_button.pack(side=tk.LEFT, padx=10)
        
        # Initialize loading functionality for start system button
        from loading_spinner import LoadingButton
        self.start_system_loading = LoadingButton(self.start_button, spinner_color="#ffffff")
        
        # Stop button
        self.stop_button = tk.Button(
            button_container,
            text="STOP SYSTEM",
            command=self.stop_system,
            font=("Arial", 12, "bold"),
            fg="white",
            bg="#dc3545",
            activebackground="#c82333",
            activeforeground="white",
            width=18,
            height=2,
            state=tk.DISABLED
        )
        self.stop_button.pack(side=tk.LEFT, padx=10)
        
        # Reset counters button
        self.reset_button = tk.Button(
            button_container,
            text="RESET COUNTERS",
            command=self.reset_counters,
            font=("Arial", 12, "bold"),
            fg="white",
            bg="#6c757d",
            activebackground="#5a6268",
            activeforeground="white",
            width=18,
            height=2
        )
        self.reset_button.pack(side=tk.LEFT, padx=10)
        
        # Emergency stop button
        self.emergency_button = tk.Button(
            button_container,
            text="EMERGENCY STOP",
            command=self.emergency_stop,
            font=("Arial", 12, "bold"),
            fg="white",
            bg="#dc3545",
            activebackground="#c82333",
            activeforeground="white",
            width=18,
            height=2
        )
        self.emergency_button.pack(side=tk.LEFT, padx=10)
        
    def setup_logging_display(self, parent):
        """Setup the logging display section"""
        logging_frame = tk.LabelFrame(
            parent,
            text="System Logs & Debug Information",
            font=("Arial", 14, "bold"),
            fg="white",
            bg="#0a2158",
            bd=2
        )
        logging_frame.pack(fill=tk.BOTH, expand=True, pady=10, padx=20)
        
        # Control buttons frame
        control_frame = tk.Frame(logging_frame, bg="#0a2158")
        control_frame.pack(fill=tk.X, padx=10, pady=5)
        
        # Clear logs button
        clear_button = tk.Button(control_frame, text="Clear Logs", command=self.clear_logs, font=("Arial", 10), fg="white", bg="#6c757d", activebackground="#5a6268", activeforeground="white")
        clear_button.pack(side=tk.LEFT, padx=5)
        
        # Auto-scroll checkbox
        self.auto_scroll_var = tk.BooleanVar(value=True)
        auto_scroll_check = tk.Checkbutton(control_frame, text="Auto-scroll", variable=self.auto_scroll_var, font=("Arial", 10), fg="white", bg="#0a2158", selectcolor="#0a2158", activebackground="#0a2158", activeforeground="white")
        auto_scroll_check.pack(side=tk.RIGHT, padx=5)
        
        # Log display area
        log_display_frame = tk.Frame(logging_frame, bg="#0a2158")
        log_display_frame.pack(fill=tk.BOTH, expand=True, padx=10, pady=5)
        
        # Create scrolled text widget
        self.log_display = scrolledtext.ScrolledText(
            log_display_frame,
            wrap=tk.WORD,
            width=100,
            height=12,
            font=("Consolas", 9),
            bg="#1e1e1e",
            fg="#ffffff",
            insertbackground="white",
            state=tk.DISABLED
        )
        self.log_display.pack(fill=tk.BOTH, expand=True)
        
        # Configure text tags for different log levels
        self.log_display.tag_configure("DEBUG", foreground="#6c757d")
        self.log_display.tag_configure("INFO", foreground="#17a2b8")
        self.log_display.tag_configure("WARNING", foreground="#ffc107")
        self.log_display.tag_configure("ERROR", foreground="#dc3545")
        self.log_display.tag_configure("CRITICAL", foreground="#dc3545", background="#6f1a1a")
        self.log_display.tag_configure("PLC", foreground="#28a745")
        self.log_display.tag_configure("SENSOR", foreground="#fd7e14")
        
    def on_bigface_change(self):
        """Handle bigface pattern change with immediate feedback"""
        pattern = self.bigface_pattern_var.get()
        
        # Always update the status label immediately, regardless of system state
        if pattern == "alternate":
            status_text = "Current: ALTERNATE (1-0-1-0)"
            status_color = "#ffc107"
        elif pattern == "accept":
            status_text = "Current: ACCEPT ALL"
            status_color = "#28a745"
        else:
            status_text = "Current: REJECT ALL"
            status_color = "#dc3545"
        
        self.bigface_status_label.config(text=status_text, fg=status_color)
        self.logger.info(f"BigFace pattern changed to {pattern.upper()}")
        
        # Update shared data only if system is running
        if hasattr(self, 'shared_data') and self.shared_data:
            if pattern == "alternate":
                self.shared_data['alternate_bf'] = True
            else:
                self.shared_data['alternate_bf'] = False
                if pattern == "accept":
                    self.shared_data['bigface_command'] = "accept_bigface"
                else:
                    self.shared_data['bigface_command'] = "reject_bigface"
        
    def on_od_change(self):
        """Handle OD pattern change with immediate feedback"""
        pattern = self.od_pattern_var.get()
        
        # Always update the status label immediately, regardless of system state
        if pattern == "alternate":
            status_text = "Current: ALTERNATE (1-0-1-0)"
            status_color = "#ffc107"
        elif pattern == "accept":
            status_text = "Current: ACCEPT ALL"
            status_color = "#28a745"
        else:
            status_text = "Current: REJECT ALL"
            status_color = "#dc3545"
        
        self.od_status_label.config(text=status_text, fg=status_color)
        self.logger.info(f"OD pattern changed to {pattern.upper()}")
        
        # Update shared data only if system is running
        if hasattr(self, 'shared_data') and self.shared_data:
            if pattern == "alternate":
                self.shared_data['alternate_od'] = True
            else:
                self.shared_data['alternate_od'] = False
                if pattern == "accept":
                    self.shared_data['od_command'] = "accept_od"
                else:
                    self.shared_data['od_command'] = "reject_od"
        
    def start_system_with_loading(self):
        """Start system with loading spinner."""
        print("🚀 Start system with loading initiated")
        
        # Show loading state
        if hasattr(self, 'start_system_loading') and self.start_system_loading:
            self.start_system_loading.show_loading("Starting...")
        
        # Run system start in a separate thread to avoid blocking UI
        def run_start_system():
            try:
                # Perform the actual system start
                self.start_system()
            finally:
                # Always hide loading state when done
                if hasattr(self, 'start_system_loading') and self.start_system_loading:
                    # Check if system actually started
                    system_started = hasattr(self, 'system_running') and self.system_running
                    # Disable button if process started, enable if cancelled
                    self.parent.after(0, lambda: self.start_system_loading.hide_loading(keep_disabled=system_started))
        
        # Start system thread
        import threading
        system_thread = threading.Thread(target=run_start_system, daemon=True)
        system_thread.start()

    def start_system(self):
        """Start the roller inspection system"""
        if not self.system_running:
            try:
                # Initialize multiprocessing manager and shared data
                self.manager = Manager()
                self.shared_data = self.manager.dict()
                self.command_queue = Queue()
                self.roller_count_bigface = self.manager.Value('i', 0)
                self.roller_count_od = self.manager.Value('i', 0)
                
                # Initialize shared data
                self.shared_data['bigface'] = False
                self.shared_data['od'] = False
                self.shared_data['system_running'] = True
                self.shared_data['alternate_bf'] = (self.bigface_pattern_var.get() == 'alternate')
                self.shared_data['alternate_od'] = (self.od_pattern_var.get() == 'alternate')
                
                if not self.shared_data['alternate_bf']:
                    self.shared_data['bigface_command'] = "accept_bigface" if self.bigface_pattern_var.get() == 'accept' else "reject_bigface"
                if not self.shared_data['alternate_od']:
                    self.shared_data['od_command'] = "accept_od" if self.od_pattern_var.get() == 'accept' else "reject_od"
                
                # Initialize counters
                self.shared_data['bf_accepted'] = 0
                self.shared_data['bf_rejected'] = 0
                self.shared_data['od_accepted'] = 0
                self.shared_data['od_rejected'] = 0
                
                # Create and start processes
                p_plc = Process(target=plc_communication, args=(self.plc_ip, self.rack, self.slot, self.db_number, self.command_queue, self.shared_data))
                p_bigface = Process(target=bigface_slot_control_unified, args=(self.command_queue, self.shared_data, self.roller_count_bigface))
                p_od = Process(target=od_slot_control_unified, args=(self.command_queue, self.shared_data, self.roller_count_od))
                
                self.processes = [p_plc, p_bigface, p_od]
                
                for p in self.processes:
                    p.start()
                
                self.system_running = True
                
                # Update UI and lock conflicting tabs
                self.system_status_var.set("RUNNING")
                self.system_status_label.config(fg="#28a745")
                self.system_state_desc.config(text="✅ System running - Processing rollers detected by sensors", fg="#28a745")
                self.start_button.config(state=tk.DISABLED)
                self.stop_button.config(state=tk.NORMAL)
                
                # Disable Control Settings section when system starts
                self.disable_control_settings()
                
                # Lock Model Preview and Inference tabs
                if hasattr(self.app, 'lock_tabs_for_system_check'):
                    self.app.lock_tabs_for_system_check()
                
                # Start data monitoring
                self.start_data_monitoring()
                
                self.logger.info("System STARTED - Roller inspection active")
                messagebox.showinfo("System Started", "Roller inspection system is now ACTIVE!")
                
            except Exception as e:
                self.logger.error(f"Error starting system: {e}")
                messagebox.showerror("Error", f"Failed to start system: {e}")
                
    def stop_system(self):
        """Stop the roller inspection system"""
        if self.system_running:
            try:
                self.system_running = False
                
                if hasattr(self, 'shared_data') and self.shared_data:
                    self.shared_data['system_running'] = False
                
                # Turn off OD camera light using PLC communication
                try:
                    # Import snap7 modules with proper error handling
                    try:
                        import snap7
                        from snap7 import client as snap7_client
                        from snap7.util import set_bool
                        # from snap7.types import Areas
                    except ImportError as import_error:
                        # If snap7.types is not available, use direct constants
                        import snap7
                        from snap7 import client as snap7_client
                        from snap7.util import set_bool
                        # Define Areas constants manually if module is not available
                        class Areas:
                            DB = 0x84  # Database area constant
                    
                    # Create PLC client and connect
                    plc_client = snap7_client.Client()
                    plc_client.connect(self.plc_ip, self.rack, self.slot)
                    
                    # Turn off lights using correct offset value 1.7
                    # Offset 1.7 means byte 1, bit 7 (but using proper addressing)
                    data = plc_client.read_area(Areas.DB, self.db_number, 0, 3)  # Read 3 bytes to ensure we have enough data
                    
                    # Use offset 1.7 - this corresponds to byte 1, bit 7 with proper addressing
                    set_bool(data, byte_index=1, bool_index=7, value=False)  # Lights OFF at offset 1.7
                    
                    plc_client.write_area(Areas.DB, self.db_number, 0, data)
                    
                    plc_client.disconnect()
                    self.logger.info("✅ OD camera light turned OFF using offset 1.7")
                    
                except Exception as light_error:
                    self.logger.warning(f"⚠️ Could not turn off OD camera light with primary method: {light_error}")
                    
                    # Alternative method: Try direct byte write at offset 1.7
                    try:
                        import snap7
                        from snap7 import client as snap7_client
                        
                        plc_client = snap7_client.Client()
                        plc_client.connect(self.plc_ip, self.rack, self.slot)
                        
                        # Direct write to offset 1.7 (byte 1, bit 7) using raw area code
                        # 0x84 is the DB (Database) area code for Siemens PLCs
                        DB_AREA = 0x84
                        
                        # Read current byte value at offset 1 (for bit 7)
                        current_data = plc_client.read_area(DB_AREA, self.db_number, 1, 1)  # Read byte 1
                        current_byte = current_data[0]
                        
                        # Clear bit 7 (turn off light) - bit 7 = 0x80 = 128
                        new_byte = current_byte & ~0x80  # Clear bit 7 using bitwise AND with NOT 0x80
                        
                        # Write back the modified byte
                        plc_client.write_area(DB_AREA, self.db_number, 1, bytes([new_byte]))
                        
                        plc_client.disconnect()
                        self.logger.info("✅ OD camera light turned OFF using direct byte write at offset 1.7")
                        
                    except Exception as alt_error:
                        self.logger.error(f"❌ Failed to turn off OD light with alternative method: {alt_error}")
                        
                        # Final fallback: Try basic PLC write without snap7.types
                        try:
                            import snap7
                            
                            plc_client = snap7.Client()
                            plc_client.connect(self.plc_ip, self.rack, self.slot)
                            
                            # Most basic approach - write single byte to turn off light
                            # Write 0x00 to byte 1 to ensure bit 7 is off
                            plc_client.db_write(self.db_number, 1, b'\x00')  # Write 0 to byte 1
                            
                            plc_client.disconnect()
                            self.logger.info("✅ OD camera light turned OFF using basic PLC write")
                            
                        except Exception as final_error:
                            self.logger.error(f"❌ All methods failed to turn off OD light: {final_error}")
                            # Continue with system stop even if light control fails
                
                # Terminate processes
                for p in self.processes:
                    if p.is_alive():
                        p.terminate()
                        p.join(timeout=2)
                
                # Update UI and unlock tabs
                self.system_status_var.set("STOPPED")
                self.system_status_label.config(fg="#dc3545")
                self.system_state_desc.config(text="⚠️ System stopped - No rollers will be processed", fg="#ffc107")
                self.start_button.config(state=tk.NORMAL)
                self.stop_button.config(state=tk.DISABLED)
                
                # Re-enable Control Settings section when system stops
                self.enable_control_settings()
                
                # Unlock all navigation tabs
                if hasattr(self.app, 'unlock_all_tabs'):
                    self.app.unlock_all_tabs()
                
                # Re-enable start system button after stopping
                if hasattr(self, 'start_system_loading') and self.start_system_loading:
                    self.start_system_loading.enable_button()
                
                self.logger.info("System STOPPED - Roller inspection inactive")
                messagebox.showinfo("System Stopped", "Roller inspection system has been STOPPED.")
                
            except Exception as e:
                self.logger.error(f"Error stopping system: {e}")
                
    def reset_counters(self):
        """Reset all counters to zero"""
        try:
            # Reset shared data counters if they exist
            if hasattr(self, 'shared_data') and self.shared_data:
                self.shared_data['bf_accepted'] = 0
                self.shared_data['bf_rejected'] = 0
                self.shared_data['od_accepted'] = 0
                self.shared_data['od_rejected'] = 0
            
            # Reset roller count values if they exist
            if hasattr(self, 'roller_count_bigface') and self.roller_count_bigface:
                self.roller_count_bigface.value = 0
            if hasattr(self, 'roller_count_od') and self.roller_count_od:
                self.roller_count_od.value = 0
            
            # Immediately update the UI display variables to show zero
            self.bf_processed_var.set("0")
            self.bf_accepted_var.set("0")
            self.bf_rejected_var.set("0")
            self.od_processed_var.set("0")
            self.od_accepted_var.set("0")
            self.od_rejected_var.set("0")
            self.total_processed_var.set("0")
            self.total_accepted_var.set("0")
            self.total_rejected_var.set("0")
            
            self.logger.info("All counters reset to zero")
            messagebox.showinfo("Reset Complete", "All counters have been reset to zero.")
            
        except Exception as e:
            self.logger.error(f"Error resetting counters: {e}")
            messagebox.showerror("Error", f"Failed to reset counters: {e}")
        
    def emergency_stop(self):
        """Emergency stop function"""
        self.logger.warning("EMERGENCY STOP activated")
        self.stop_system()
        
        # Reset all settings to safe state
        self.bigface_pattern_var.set("reject")
        self.od_pattern_var.set("reject")
        self.on_bigface_change()
        self.on_od_change()
        
        # Unlock all tabs after emergency stop
        if hasattr(self.app, 'unlock_all_tabs'):
            self.app.unlock_all_tabs()
        
        messagebox.showwarning("Emergency Stop", "EMERGENCY STOP activated!\n\n- System stopped\n- All settings reset to REJECT for safety\n- All tabs unlocked")
        
    def start_data_monitoring(self):
        """Start monitoring shared data and update display"""
        def monitor_data():
            while self.system_running:
                try:
                    if hasattr(self, 'shared_data') and self.shared_data:
                        # Update sensor status
                        bigface_status = self.shared_data.get('bigface', False)
                        od_status = self.shared_data.get('od', False)
                        
                        # Update counters
                        bf_count = self.roller_count_bigface.value if self.roller_count_bigface else 0
                        od_count = self.roller_count_od.value if self.roller_count_od else 0
                        bf_accepted = self.shared_data.get('bf_accepted', 0)
                        bf_rejected = self.shared_data.get('bf_rejected', 0)
                        od_accepted = self.shared_data.get('od_accepted', 0)
                        od_rejected = self.shared_data.get('od_rejected', 0)
                        
                        # Schedule UI updates
                        self.parent.after(0, self.update_sensor_display, bigface_status, od_status)
                        self.parent.after(0, self.update_counters, bf_count, od_count, bf_accepted, bf_rejected, od_accepted, od_rejected)
                    
                    time.sleep(0.1)
                except Exception as e:
                    self.logger.error(f"Error in data monitoring: {e}")
                    time.sleep(1)
        
        threading.Thread(target=monitor_data, daemon=True).start()
        
    def update_sensor_display(self, bigface_status, od_status):
        """Update sensor status display"""
        # BigFace sensor
        bf_text = "BigFace: ON" if bigface_status else "BigFace: OFF"
        bf_color = "#28a745" if bigface_status else "#cccccc"
        self.bigface_sensor_label.config(text=bf_text, fg=bf_color)
        
        # OD sensor
        od_text = "OD: ON" if od_status else "OD: OFF"
        od_color = "#28a745" if od_status else "#cccccc"
        self.od_sensor_label.config(text=od_text, fg=od_color)
        
    def update_counters(self, bf_count, od_count, bf_accepted, bf_rejected, od_accepted, od_rejected):
        """Update counter displays"""
        # BigFace counters
        self.bf_processed_var.set(str(bf_count))
        self.bf_accepted_var.set(str(bf_accepted))
        self.bf_rejected_var.set(str(bf_rejected))
        
        # OD counters
        self.od_processed_var.set(str(od_count))
        self.od_accepted_var.set(str(od_accepted))
        self.od_rejected_var.set(str(od_rejected))
        
        # Total counters logic as per requirements:
        # Total Passed = BigFace Processed count
        # Total Accepted = OD Accepted count  
        # Total Rejected = BigFace Rejected + OD Rejected
        total_passed = bf_count  # Total Passed = BF Processed
        total_accepted = od_accepted  # Total Accepted = OD Accepted
        total_rejected = bf_rejected + od_rejected  # Total Rejected = BF Rejected + OD Rejected
        
        self.total_processed_var.set(str(total_passed))
        self.total_accepted_var.set(str(total_accepted))
        self.total_rejected_var.set(str(total_rejected))
        
    def start_log_processing(self):
        """Start processing log messages from the queue"""
        def process_logs():
            while True:
                try:
                    record = self.log_queue.get(timeout=0.1)
                    if record is None:
                        break
                    
                    msg = self.format_log_message(record)
                    if hasattr(self, 'parent'):
                        self.parent.after(0, self.add_log_to_display, msg, record.levelname)
                except queue.Empty:
                    continue
                except Exception as e:
                    print(f"Error processing log: {e}")
        
        threading.Thread(target=process_logs, daemon=True).start()
        
    def format_log_message(self, record):
        """Format log message for display"""
        timestamp = datetime.fromtimestamp(record.created).strftime("%H:%M:%S.%f")[:-3]
        level = record.levelname
        message = record.getMessage()
        return f"[{timestamp}] {level:8} | {message}"
        
    def add_log_to_display(self, message, level):
        """Add log message to the display widget"""
        if not hasattr(self, 'log_display'):
            return
        
        self.log_display.config(state=tk.NORMAL)
        
        tag = level if level in ["DEBUG", "INFO", "WARNING", "ERROR", "CRITICAL"] else "INFO"
        
        if "PLC" in message:
            tag = "PLC"
        elif "Sensor" in message or "SENSOR" in message:
            tag = "SENSOR"
        
        self.log_display.insert(tk.END, message + "\n", tag)
        
        # Limit lines
        lines = self.log_display.get("1.0", tk.END).split("\n")
        if len(lines) > 500:
            self.log_display.delete("1.0", f"{len(lines)-500}.0")
        
        # Auto-scroll
        if hasattr(self, 'auto_scroll_var') and self.auto_scroll_var.get():
            self.log_display.see(tk.END)
        
        self.log_display.config(state=tk.DISABLED)
        
    def clear_logs(self):
        """Clear the log display"""
        if hasattr(self, 'log_display'):
            self.log_display.config(state=tk.NORMAL)
            self.log_display.delete("1.0", tk.END)
            self.log_display.config(state=tk.DISABLED)
            self.logger.info("Logs cleared from display")
    
    def disable_control_settings(self):
        """Disable the Control Settings section when system starts"""
        try:
            if hasattr(self, 'control_frame'):
                # Disable all radiobuttons in the control settings
                for widget in self.control_frame.winfo_children():
                    self._disable_widget_recursive(widget)
                
                # Change the label frame text to indicate disabled state
                self.control_frame.config(text="Control Settings (Disabled - System Running)", fg="#888888")
                self.logger.info("Control Settings disabled - system is running")
        except Exception as e:
            self.logger.error(f"Error disabling control settings: {e}")
    
    def enable_control_settings(self):
        """Re-enable the Control Settings section when system stops"""
        try:
            if hasattr(self, 'control_frame'):
                # Re-enable all radiobuttons in the control settings
                for widget in self.control_frame.winfo_children():
                    self._enable_widget_recursive(widget)
                
                # Restore the original label frame text
                self.control_frame.config(text="Control Settings", fg="white")
                self.logger.info("Control Settings re-enabled - system stopped")
        except Exception as e:
            self.logger.error(f"Error enabling control settings: {e}")
    
    def _disable_widget_recursive(self, widget):
        """Recursively disable a widget and all its children"""
        try:
            # Disable the widget if it has a 'state' option
            if hasattr(widget, 'config'):
                try:
                    widget.config(state=tk.DISABLED)
                except tk.TclError:
                    # Some widgets don't have a state option, ignore
                    pass
            
            # Recursively disable children
            for child in widget.winfo_children():
                self._disable_widget_recursive(child)
        except Exception:
            # Ignore any errors during recursive disabling
            pass
    
    def _enable_widget_recursive(self, widget):
        """Recursively enable a widget and all its children"""
        try:
            # Enable the widget if it has a 'state' option
            if hasattr(widget, 'config'):
                try:
                    widget.config(state=tk.NORMAL)
                except tk.TclError:
                    # Some widgets don't have a state option, ignore
                    pass
            
            # Recursively enable children
            for child in widget.winfo_children():
                self._enable_widget_recursive(child)
        except Exception:
            # Ignore any errors during recursive enabling
            pass 