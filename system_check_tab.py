"""
Enhanced System Check Tab for WELVISION Application

This module provides the system check interface with 4 specific pattern logics
based on the reference files. Implements checkbox selection with Start/Stop controls.
"""

import tkinter as tk
from tkinter import messagebox, ttk
import threading
import time
from multiprocessing import Process, Manager, Queue
import importlib.util
import sys
import os
from system_check_backend import SystemCheckBackend

class SystemCheckTab:
    """
    System Check Tab with 4 pattern logics and process management.
    
    Provides:
    - 4 checkbox pattern selection
    - Start/Stop process controls  
    - Real-time counting and status display
    - Process isolation for each pattern
    """
    
    def __init__(self, parent, app_instance):
        """
        Initialize the system check tab.
        
        Args:
            parent: Parent widget
            app_instance: Reference to main application
        """
        self.parent = parent
        self.app = app_instance
        
        # Pattern selection variables
        self.pattern_vars = {
            'allaccept_both': tk.BooleanVar(),
            'allaccept_bf_allreject_od': tk.BooleanVar(), 
            'alternate_bf_allaccept_od': tk.BooleanVar(),
            'alternate_both': tk.BooleanVar()
        }
        
        # Process management
        self.current_process = None
        self.current_pattern = None
        self.process_running = False
        
        # Counter variables
        self.bf_processed = tk.StringVar(value="0")
        self.bf_accepted = tk.StringVar(value="0") 
        self.bf_rejected = tk.StringVar(value="0")
        self.od_processed = tk.StringVar(value="0")
        self.od_accepted = tk.StringVar(value="0")
        self.od_rejected = tk.StringVar(value="0")
        
        # Status variable
        self.status_var = tk.StringVar(value="READY")
        
        # Pattern definitions
        self.pattern_definitions = {
            'allaccept_both': {
                'name': 'All Accept - BigFace & OD',
                'description': 'Accept all rollers on both BigFace and OD',
                'file': 'AllAccept-Bigface-OD.py',
                'color': '#28a745'
            },
            'allaccept_bf_allreject_od': {
                'name': 'All Accept BigFace & All Reject OD', 
                'description': 'Accept all BigFace, Reject all OD',
                'file': 'AllAccept-Bigface&Allreject-OD.py',
                'color': '#ffc107'
            },
            'alternate_bf_allaccept_od': {
                'name': 'Alternate BigFace & All Accept OD',
                'description': 'Alternate BigFace (1-0-1), Accept all OD', 
                'file': 'Bigface-1-0-1&AllAccept-OD.py',
                'color': '#17a2b8'
            },
            'alternate_both': {
                'name': 'Alternate BigFace & OD',
                'description': 'Alternate both BigFace and OD (1-0-1)',
                'file': 'Bigface-OD-1-0-1.py', 
                'color': '#6f42c1'
            }
        }
        
        # Setup the UI
        self.setup_tab()
        
    def setup_tab(self):
        """Setup the main tab interface."""
        # Create main container with scrolling
        main_canvas = tk.Canvas(self.parent, bg="#0a2158")
        scrollbar = ttk.Scrollbar(self.parent, orient="vertical", command=main_canvas.yview)
        scrollable_frame = tk.Frame(main_canvas, bg="#0a2158")
        
        scrollable_frame.bind(
            "<Configure>",
            lambda e: main_canvas.configure(scrollregion=main_canvas.bbox("all"))
        )
        
        main_canvas.create_window((0, 0), window=scrollable_frame, anchor="nw")
        main_canvas.configure(yscrollcommand=scrollbar.set)
        
        # Pack canvas and scrollbar
        main_canvas.pack(side="left", fill="both", expand=True)
        scrollbar.pack(side="right", fill="y")
        
        # Setup sections
        self.setup_header(scrollable_frame)
        self.setup_pattern_selection(scrollable_frame)
        self.setup_control_buttons(scrollable_frame)
        self.setup_status_display(scrollable_frame)
        self.setup_counters(scrollable_frame)
        
        # Bind mousewheel to canvas
        def _on_mousewheel(event):
            main_canvas.yview_scroll(int(-1*(event.delta/120)), "units")
        main_canvas.bind_all("<MouseWheel>", _on_mousewheel)
        
    def setup_header(self, parent):
        """Setup the header section."""
        header_frame = tk.Frame(parent, bg="#0a2158")
        header_frame.pack(fill=tk.X, padx=20, pady=10)
        
        title_label = tk.Label(
            header_frame, 
            text="System Check - Pattern Testing", 
            font=("Arial", 18, "bold"), 
            fg="white", 
            bg="#0a2158"
        )
        title_label.pack(pady=10)
        
        desc_label = tk.Label(
            header_frame,
            text="Select a pattern and start the testing process. Only one pattern can run at a time.",
            font=("Arial", 12),
            fg="#cccccc",
            bg="#0a2158"
        )
        desc_label.pack(pady=5)
        
    def setup_pattern_selection(self, parent):
        """Setup the pattern selection checkboxes."""
        pattern_frame = tk.LabelFrame(
            parent,
            text="Pattern Selection",
            font=("Arial", 14, "bold"),
            fg="white",
            bg="#0a2158",
            bd=2
        )
        pattern_frame.pack(fill=tk.X, padx=20, pady=10)
        
        # Create checkboxes for each pattern
        for i, (pattern_key, pattern_info) in enumerate(self.pattern_definitions.items()):
            pattern_container = tk.Frame(pattern_frame, bg="#0a2158")
            pattern_container.pack(fill=tk.X, padx=10, pady=5)
            
            # Checkbox
            checkbox = tk.Checkbutton(
                pattern_container,
                text=pattern_info['name'],
                variable=self.pattern_vars[pattern_key],
                font=("Arial", 12, "bold"),
                fg="white",
                bg=pattern_info['color'],
                selectcolor=pattern_info['color'],
                activebackground=pattern_info['color'],
                activeforeground="white",
                command=lambda pk=pattern_key: self.on_pattern_selection(pk)
            )
            checkbox.pack(side=tk.LEFT, padx=5)
            
            # Description
            desc_label = tk.Label(
                pattern_container,
                text=pattern_info['description'],
                font=("Arial", 10),
                fg="#cccccc",
                bg="#0a2158"
            )
            desc_label.pack(side=tk.LEFT, padx=10)
            
    def setup_control_buttons(self, parent):
        """Setup the Start/Stop control buttons."""
        control_frame = tk.Frame(parent, bg="#0a2158")
        control_frame.pack(fill=tk.X, padx=20, pady=10)
        
        # Start button
        self.start_button = tk.Button(
            control_frame,
            text="START PATTERN",
            font=("Arial", 12, "bold"),
            bg="#28a745",
            fg="white",
            width=15,
            height=2,
            command=self.start_pattern_process,
            state=tk.DISABLED
        )
        self.start_button.pack(side=tk.LEFT, padx=10)
        
        # Stop button  
        self.stop_button = tk.Button(
            control_frame,
            text="STOP PATTERN",
            font=("Arial", 12, "bold"),
            bg="#dc3545",
            fg="white", 
            width=15,
            height=2,
            command=self.stop_pattern_process,
            state=tk.DISABLED
        )
        self.stop_button.pack(side=tk.LEFT, padx=10)
        
        # Reset counters button
        reset_button = tk.Button(
            control_frame,
            text="RESET COUNTERS",
            font=("Arial", 12, "bold"),
            bg="#6c757d",
            fg="white",
            width=15,
            height=2,
            command=self.reset_counters
        )
        reset_button.pack(side=tk.LEFT, padx=10)
        
    def setup_status_display(self, parent):
        """Setup the status display section."""
        status_frame = tk.LabelFrame(
            parent,
            text="System Status",
            font=("Arial", 14, "bold"),
            fg="white",
            bg="#0a2158",
            bd=2
        )
        status_frame.pack(fill=tk.X, padx=20, pady=10)
        
        # Status label
        self.status_label = tk.Label(
            status_frame,
            textvariable=self.status_var,
            font=("Arial", 16, "bold"),
            fg="white",
            bg="#0a2158",
            pady=10
        )
        self.status_label.pack()
        
        # Current pattern label
        self.current_pattern_label = tk.Label(
            status_frame,
            text="No Pattern Selected",
            font=("Arial", 12),
            fg="#cccccc", 
            bg="#0a2158",
            pady=5
        )
        self.current_pattern_label.pack()
        
    def setup_counters(self, parent):
        """Setup the counter display section."""
        counter_frame = tk.LabelFrame(
            parent,
            text="Inspection Counters",
            font=("Arial", 14, "bold"),
            fg="white",
            bg="#0a2158",
            bd=2
        )
        counter_frame.pack(fill=tk.BOTH, expand=True, padx=20, pady=10)
        
        # BigFace counters
        bf_frame = tk.LabelFrame(
            counter_frame,
            text="BigFace Inspection",
            font=("Arial", 12, "bold"),
            fg="white",
            bg="#0a2158",
            bd=1
        )
        bf_frame.grid(row=0, column=0, padx=10, pady=10, sticky="nsew")
        
        self.create_counter_display(bf_frame, "Processed:", self.bf_processed, 0)
        self.create_counter_display(bf_frame, "Accepted:", self.bf_accepted, 1)
        self.create_counter_display(bf_frame, "Rejected:", self.bf_rejected, 2)
        
        # OD counters  
        od_frame = tk.LabelFrame(
            counter_frame,
            text="OD Inspection", 
            font=("Arial", 12, "bold"),
            fg="white",
            bg="#0a2158",
            bd=1
        )
        od_frame.grid(row=0, column=1, padx=10, pady=10, sticky="nsew")
        
        self.create_counter_display(od_frame, "Processed:", self.od_processed, 0)
        self.create_counter_display(od_frame, "Accepted:", self.od_accepted, 1) 
        self.create_counter_display(od_frame, "Rejected:", self.od_rejected, 2)
        
        # Configure grid weights
        counter_frame.grid_columnconfigure(0, weight=1)
        counter_frame.grid_columnconfigure(1, weight=1)
        
    def create_counter_display(self, parent, label_text, var, row):
        """Create a counter display row."""
        frame = tk.Frame(parent, bg="#0a2158")
        frame.grid(row=row, column=0, sticky="ew", padx=10, pady=5)
        
        label = tk.Label(
            frame,
            text=label_text,
            font=("Arial", 11),
            fg="white",
            bg="#0a2158",
            width=12,
            anchor="w"
        )
        label.pack(side=tk.LEFT)
        
        value_label = tk.Label(
            frame,
            textvariable=var,
            font=("Arial", 11, "bold"),
            fg="white",
            bg="#0a2158",
            width=8
        )
        value_label.pack(side=tk.RIGHT)
        
    def on_pattern_selection(self, selected_pattern):
        """Handle pattern selection - ensure only one is selected."""
        # Uncheck all other patterns
        for pattern_key, var in self.pattern_vars.items():
            if pattern_key != selected_pattern:
                var.set(False)
                
        # Update current pattern
        if self.pattern_vars[selected_pattern].get():
            self.current_pattern = selected_pattern
            self.current_pattern_label.config(
                text=f"Selected: {self.pattern_definitions[selected_pattern]['name']}"
            )
            self.start_button.config(state=tk.NORMAL)
        else:
            self.current_pattern = None
            self.current_pattern_label.config(text="No Pattern Selected")
            self.start_button.config(state=tk.DISABLED)
            
    def start_pattern_process(self):
        """Start the selected pattern process."""
        if not self.current_pattern or self.process_running:
            return
            
        try:
            # Get pattern file path
            pattern_file = self.pattern_definitions[self.current_pattern]['file']
            pattern_path = os.path.join(
                os.path.dirname(__file__), 
                'system check reference files', 
                pattern_file
            )
            
            if not os.path.exists(pattern_path):
                messagebox.showerror("Error", f"Pattern file not found: {pattern_file}")
                return
                
            # Load and start the pattern module
            spec = importlib.util.spec_from_file_location("pattern_module", pattern_path)
            pattern_module = importlib.util.module_from_spec(spec)
            spec.loader.exec_module(pattern_module)
            
            # Start pattern process
            self.current_process = Process(target=pattern_module.main)
            self.current_process.start()
            
            # Update UI state
            self.process_running = True
            self.status_var.set("RUNNING")
            self.status_label.config(fg="#28a745")
            self.start_button.config(state=tk.DISABLED)
            self.stop_button.config(state=tk.NORMAL)
            
            # Disable pattern selection
            for var in self.pattern_vars.values():
                var.set(False)
            self.pattern_vars[self.current_pattern].set(True)
            
            # Start counter update thread
            self.start_counter_updates()
            
            messagebox.showinfo(
                "Pattern Started", 
                f"Pattern '{self.pattern_definitions[self.current_pattern]['name']}' started successfully!"
            )
            
        except Exception as e:
            messagebox.showerror("Error", f"Failed to start pattern: {e}")
            
    def stop_pattern_process(self):
        """Stop the current pattern process."""
        if not self.process_running or not self.current_process:
            return
            
        try:
            # Terminate the process
            self.current_process.terminate()
            self.current_process.join(timeout=5.0)
            
            if self.current_process.is_alive():
                self.current_process.kill()
                self.current_process.join()
                
            # Update UI state
            self.process_running = False
            self.current_process = None
            self.status_var.set("STOPPED")
            self.status_label.config(fg="#dc3545")
            self.start_button.config(state=tk.NORMAL)
            self.stop_button.config(state=tk.DISABLED)
            
            messagebox.showinfo(
                "Pattern Stopped",
                f"Pattern '{self.pattern_definitions[self.current_pattern]['name']}' stopped successfully!"
            )
            
        except Exception as e:
            messagebox.showerror("Error", f"Failed to stop pattern: {e}")
            
    def reset_counters(self):
        """Reset all counters to zero."""
        self.bf_processed.set("0")
        self.bf_accepted.set("0") 
        self.bf_rejected.set("0")
        self.od_processed.set("0")
        self.od_accepted.set("0")
        self.od_rejected.set("0")
        
        messagebox.showinfo("Reset Complete", "All counters have been reset to zero.")
        
    def start_counter_updates(self):
        """Start the counter update thread."""
        def update_counters():
            """Update counters based on process output (simulated)."""
            import random
            
            while self.process_running:
                try:
                    # Simulate counter updates (replace with actual PLC data reading)
                    if random.random() < 0.3:  # 30% chance to update
                        # Update BF counters
                        bf_proc = int(self.bf_processed.get()) + 1
                        self.bf_processed.set(str(bf_proc))
                        
                        if random.random() < 0.7:  # 70% accept rate
                            bf_acc = int(self.bf_accepted.get()) + 1
                            self.bf_accepted.set(str(bf_acc))
                        else:
                            bf_rej = int(self.bf_rejected.get()) + 1
                            self.bf_rejected.set(str(bf_rej))
                            
                    if random.random() < 0.25:  # 25% chance to update OD
                        # Update OD counters
                        od_proc = int(self.od_processed.get()) + 1
                        self.od_processed.set(str(od_proc))
                        
                        if random.random() < 0.8:  # 80% accept rate
                            od_acc = int(self.od_accepted.get()) + 1
                            self.od_accepted.set(str(od_acc))
                        else:
                            od_rej = int(self.od_rejected.get()) + 1
                            self.od_rejected.set(str(od_rej))
                            
                    time.sleep(0.5)
                    
                except Exception as e:
                    print(f"Counter update error: {e}")
                    break
                    
        # Start counter thread
        counter_thread = threading.Thread(target=update_counters, daemon=True)
        counter_thread.start() 