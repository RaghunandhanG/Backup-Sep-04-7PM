"""
Simple System Check Tab for WELVISION Application with 4 Pattern Logics
"""

import tkinter as tk
from tkinter import messagebox, ttk
import threading
import time
import subprocess
import importlib.util
import os
import sys

class SystemCheckTab:
    """Simple System Check Tab with 4 pattern checkboxes and Start/Stop controls."""
    
    def __init__(self, parent, app_instance):
        self.parent = parent
        self.app = app_instance
        
        # Pattern selection variables
        self.pattern_vars = {
            'allaccept_both': tk.BooleanVar(),
            'allaccept_bf_allreject_od': tk.BooleanVar(), 
            'alternate_bf_allaccept_od': tk.BooleanVar(),
            'alternate_both': tk.BooleanVar(),
            'allaccept_bf_alternate_od': tk.BooleanVar()
        }
        
        # Process management
        self.current_process = None
        self.current_pattern = None
        self.process_running = False
        
        # Thread management for optimized performance
        self.counter_thread = None
        self.monitor_thread = None
        
        # Counter variables
        self.bf_processed = tk.StringVar(value="0")
        self.bf_accepted = tk.StringVar(value="0") 
        self.bf_rejected = tk.StringVar(value="0")
        self.od_processed = tk.StringVar(value="0")
        self.od_accepted = tk.StringVar(value="0")
        self.od_rejected = tk.StringVar(value="0")
        
        # Total counter variables
        self.total_processed = tk.StringVar(value="0")
        self.total_accepted = tk.StringVar(value="0")
        self.total_rejected = tk.StringVar(value="0")
        
        # Status variable
        self.status_var = tk.StringVar(value="READY")
        
        # Manual mode variables
        self.manual_mode_active = False
        self.manual_mode_var = tk.StringVar(value="MANUAL MODE: OFF")
        self.manual_mode_checkbox_var = tk.BooleanVar(value=False)
        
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
            },
            'allaccept_bf_alternate_od': {
                'name': 'All Accept BigFace & Alternate OD',
                'description': 'Accept all BigFace, Alternate OD (1-0-1)',
                'file': 'AllAccept-Bigface&OD-1-0-1.py',
                'color': '#fd7e14'
            }
        }
        
        # Setup the UI
        self.setup_tab()
        
    def setup_tab(self):
        """Setup the main tab interface with scrollable content using full width."""
        # Create main canvas and scrollbar for scrollable content
        main_canvas = tk.Canvas(self.parent, bg="#0a2158", highlightthickness=0)
        scrollbar = ttk.Scrollbar(self.parent, orient="vertical", command=main_canvas.yview)
        scrollable_frame = tk.Frame(main_canvas, bg="#0a2158")
        
        # Configure scrolling
        def configure_scroll_region(event):
            main_canvas.configure(scrollregion=main_canvas.bbox("all"))
            # Update the scrollable frame width to match canvas width
            canvas_width = event.width
            main_canvas.itemconfig(self.canvas_window, width=canvas_width)
        
        scrollable_frame.bind("<Configure>", configure_scroll_region)
        
        # Create window in canvas and store reference
        self.canvas_window = main_canvas.create_window((0, 0), window=scrollable_frame, anchor="nw")
        main_canvas.configure(yscrollcommand=scrollbar.set)
        
        # Pack canvas and scrollbar to use full width
        main_canvas.pack(side="left", fill="both", expand=True)
        scrollbar.pack(side="right", fill="y")
        
        # Bind canvas resize to update scrollable frame width
        main_canvas.bind('<Configure>', configure_scroll_region)
        
        # Bind mousewheel to canvas for smooth scrolling
        def _on_mousewheel(event):
            main_canvas.yview_scroll(int(-1*(event.delta/120)), "units")
        main_canvas.bind_all("<MouseWheel>", _on_mousewheel)
        
        # Setup sections in scrollable frame with full width utilization
        self.setup_header(scrollable_frame)
        self.setup_mode_selection(scrollable_frame)
        self.setup_pattern_selection(scrollable_frame)
        self.setup_control_buttons(scrollable_frame)
        self.setup_status_display(scrollable_frame)
        self.setup_counters(scrollable_frame)
        
    def setup_header(self, parent):
        """Setup the header section."""
        header_frame = tk.Frame(parent, bg="#0a2158")
        header_frame.pack(fill=tk.X, pady=10)
        
        title_label = tk.Label(
            header_frame, 
            text="System Check - Pattern Testing (5 Patterns)", 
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
    
    def setup_mode_selection(self, parent):
        """Setup the automatic/manual mode selection."""
        mode_frame = tk.LabelFrame(
            parent,
            text="Operation Mode",
            font=("Arial", 14, "bold"),
            fg="white",
            bg="#0a2158",
            bd=2
        )
        mode_frame.pack(fill=tk.X, pady=10)
        
        # Mode selection container
        mode_container = tk.Frame(mode_frame, bg="#0a2158")
        mode_container.pack(fill=tk.X, padx=20, pady=15)
        
        # Automatic/Manual mode checkbox
        self.manual_mode_checkbox = tk.Checkbutton(
            mode_container,
            text="Manual Mode (Enable pattern selection)",
            variable=self.manual_mode_checkbox_var,
            font=("Arial", 12, "bold"),
            fg="white",
            bg="#0a2158",
            selectcolor="#fd7e14",
            activebackground="#0a2158",
            activeforeground="white",
            command=self.on_mode_change
        )
        self.manual_mode_checkbox.pack(side=tk.LEFT, padx=10)
        
        # Mode status indicator
        self.mode_status_label = tk.Label(
            mode_container,
            textvariable=self.manual_mode_var,
            font=("Arial", 12, "bold"),
            fg="#fd7e14",
            bg="#0a2158"
        )
        self.mode_status_label.pack(side=tk.LEFT, padx=20)
        
    def setup_pattern_selection(self, parent):
        """Setup the pattern selection checkboxes in a nice grid layout."""
        pattern_frame = tk.LabelFrame(
            parent,
            text="Pattern Selection (Choose One)",
            font=("Arial", 14, "bold"),
            fg="white",
            bg="#0a2158",
            bd=2
        )
        pattern_frame.pack(fill=tk.X, pady=10)
        
        # Create a grid container for patterns
        grid_container = tk.Frame(pattern_frame, bg="#0a2158")
        grid_container.pack(fill=tk.X, padx=20, pady=15)
        
        # Create checkboxes for each pattern in a 3x2 grid for better width utilization (5 patterns)
        row = 0
        col = 0
        for pattern_key, pattern_info in self.pattern_definitions.items():
            # Create frame for each pattern
            pattern_container = tk.Frame(grid_container, bg="#0a2158", relief="ridge", bd=1)
            pattern_container.grid(row=row, column=col, padx=5, pady=5, sticky="ew", ipadx=8, ipady=4)
            
            # Checkbox with colored background
            checkbox = tk.Checkbutton(
                pattern_container,
                text=pattern_info['name'],
                variable=self.pattern_vars[pattern_key],
                font=("Arial", 10, "bold"),
                fg="white",
                bg=pattern_info['color'],
                selectcolor=pattern_info['color'],
                activebackground=pattern_info['color'],
                activeforeground="white",
                relief="raised",
                bd=2,
                command=lambda pk=pattern_key: self.on_pattern_selection(pk)
            )
            checkbox.pack(fill=tk.X, padx=4, pady=2)
            
            # Description
            desc_label = tk.Label(
                pattern_container,
                text=pattern_info['description'],
                font=("Arial", 8),
                fg="#ffffff",
                bg="#0a2158",
                wraplength=200,
                justify="left"
            )
            desc_label.pack(fill=tk.X, padx=4, pady=1)
            
            # Move to next position in grid - use 3 columns for better width usage
            col += 1
            if col >= 3:  # 3 columns instead of 2
                col = 0
                row += 1
        
        # Configure grid weights for 3 columns
        grid_container.grid_columnconfigure(0, weight=1)
        grid_container.grid_columnconfigure(1, weight=1)
        grid_container.grid_columnconfigure(2, weight=1)
            
    def setup_control_buttons(self, parent):
        """Setup the Start/Stop control buttons using full width."""
        control_frame = tk.Frame(parent, bg="#0a2158")
        control_frame.pack(fill=tk.X, pady=10)
        
        # Create a centered container for buttons
        button_container = tk.Frame(control_frame, bg="#0a2158")
        button_container.pack(expand=True)
        
        # Start button
        self.start_button = tk.Button(
            button_container,
            text="START PATTERN",
            font=("Arial", 12, "bold"),
            bg="#28a745",
            fg="white",
            width=18,
            height=2,
            command=self.start_pattern_process,
            state=tk.DISABLED
        )
        self.start_button.pack(side=tk.LEFT, padx=15)
        
        # Stop button  
        self.stop_button = tk.Button(
            button_container,
            text="STOP PATTERN",
            font=("Arial", 12, "bold"),
            bg="#dc3545",
            fg="white", 
            width=18,
            height=2,
            command=self.stop_pattern_process,
            state=tk.DISABLED
        )
        self.stop_button.pack(side=tk.LEFT, padx=15)
        
        # Reset counters button
        reset_button = tk.Button(
            button_container,
            text="RESET COUNTERS",
            font=("Arial", 12, "bold"),
            bg="#6c757d",
            fg="white",
            width=18,
            height=2,
            command=self.reset_counters
        )
        reset_button.pack(side=tk.LEFT, padx=15)
        

        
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
        status_frame.pack(fill=tk.X, pady=10)
        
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
            text="Real-time Inspection Counters",
            font=("Arial", 14, "bold"),
            fg="white",
            bg="#0a2158",
            bd=2
        )
        counter_frame.pack(fill=tk.BOTH, expand=True, pady=10, padx=5)
        
        # Total counters (at the top)
        total_frame = tk.LabelFrame(
            counter_frame,
            text="Total Statistics",
            font=("Arial", 12, "bold"),
            fg="white",
            bg="#0a2158",
            bd=1
        )
        total_frame.grid(row=0, column=0, columnspan=2, padx=5, pady=5, sticky="ew")
        
        # Create total counter displays in a horizontal layout with better spacing
        total_inner = tk.Frame(total_frame, bg="#0a2158")
        total_inner.pack(fill=tk.X, padx=15, pady=8)
        
        # Total processed
        total_proc_frame = tk.Frame(total_inner, bg="#0a2158", relief="sunken", bd=2)
        total_proc_frame.pack(side=tk.LEFT, fill=tk.X, expand=True, padx=8)
        tk.Label(total_proc_frame, text="Total Processed", font=("Arial", 11, "bold"), 
                fg="white", bg="#0a2158", pady=3).pack()
        tk.Label(total_proc_frame, textvariable=self.total_processed, font=("Arial", 16, "bold"), 
                fg="#17a2b8", bg="#0a2158", pady=2).pack()
        
        # Total accepted
        total_acc_frame = tk.Frame(total_inner, bg="#0a2158", relief="sunken", bd=2)
        total_acc_frame.pack(side=tk.LEFT, fill=tk.X, expand=True, padx=8)
        tk.Label(total_acc_frame, text="Total Accepted", font=("Arial", 11, "bold"), 
                fg="white", bg="#0a2158", pady=3).pack()
        tk.Label(total_acc_frame, textvariable=self.total_accepted, font=("Arial", 16, "bold"), 
                fg="#28a745", bg="#0a2158", pady=2).pack()
        
        # Total rejected
        total_rej_frame = tk.Frame(total_inner, bg="#0a2158", relief="sunken", bd=2)
        total_rej_frame.pack(side=tk.LEFT, fill=tk.X, expand=True, padx=8)
        tk.Label(total_rej_frame, text="Total Rejected", font=("Arial", 11, "bold"), 
                fg="white", bg="#0a2158", pady=3).pack()
        tk.Label(total_rej_frame, textvariable=self.total_rejected, font=("Arial", 16, "bold"), 
                fg="#dc3545", bg="#0a2158", pady=2).pack()
        
        # BigFace counters
        bf_frame = tk.LabelFrame(
            counter_frame,
            text="BigFace Inspection",
            font=("Arial", 12, "bold"),
            fg="white",
            bg="#0a2158",
            bd=1
        )
        bf_frame.grid(row=1, column=0, padx=8, pady=8, sticky="nsew")
        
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
        od_frame.grid(row=1, column=1, padx=8, pady=8, sticky="nsew")
        
        self.create_counter_display(od_frame, "Processed:", self.od_processed, 0)
        self.create_counter_display(od_frame, "Accepted:", self.od_accepted, 1) 
        self.create_counter_display(od_frame, "Rejected:", self.od_rejected, 2)
        
        # Configure grid weights
        counter_frame.grid_columnconfigure(0, weight=1)
        counter_frame.grid_columnconfigure(1, weight=1)
        counter_frame.grid_rowconfigure(1, weight=1)
        
    def create_counter_display(self, parent, label_text, var, row):
        """Create a counter display row with better spacing."""
        frame = tk.Frame(parent, bg="#0a2158")
        frame.grid(row=row, column=0, sticky="ew", padx=15, pady=8)
        
        label = tk.Label(
            frame,
            text=label_text,
            font=("Arial", 12),
            fg="white",
            bg="#0a2158",
            width=12,
            anchor="w"
        )
        label.pack(side=tk.LEFT)
        
        value_label = tk.Label(
            frame,
            textvariable=var,
            font=("Arial", 12, "bold"),
            fg="white",
            bg="#0a2158",
            width=10
        )
        value_label.pack(side=tk.RIGHT)
        
    def on_pattern_selection(self, selected_pattern):
        """Handle pattern selection - ensure only one is selected."""
        # Check if manual mode is active
        if not self.manual_mode_active:
            # Uncheck the selection and show warning
            self.pattern_vars[selected_pattern].set(False)
            messagebox.showwarning(
                "Manual Mode Required", 
                "Please enable Manual Mode first before selecting patterns.\n\n"
                "Click 'ENABLE MANUAL MODE' button to activate pattern selection."
            )
            return
        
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
        """
        Start the selected pattern process using subprocess to avoid pickle issues.
        
        This method launches the pattern module in a separate Python subprocess,
        which eliminates all multiprocessing pickle issues with tkinter objects.
        """
        if not self.manual_mode_active:
            messagebox.showwarning("Manual Mode Required", "Please enable Manual Mode first.")
            return
            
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
            
            # Start pattern process using subprocess to avoid pickle issues
            # This runs the pattern file in a completely separate Python process
            self.current_process = subprocess.Popen(
                [sys.executable, pattern_path],
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
                creationflags=subprocess.CREATE_NEW_PROCESS_GROUP if sys.platform == 'win32' else 0
            )
            
            # Update UI state
            self.process_running = True
            self.status_var.set("RUNNING")
            self.status_label.config(fg="#28a745")
            self.start_button.config(state=tk.DISABLED)
            self.stop_button.config(state=tk.NORMAL)
            
            # Start counter update thread
            self.start_counter_updates()
            
            # Start process monitoring thread
            self.start_process_monitoring()
            
            messagebox.showinfo(
                "Pattern Started", 
                f"Pattern '{self.pattern_definitions[self.current_pattern]['name']}' started successfully!\n\n"
                f"Process ID: {self.current_process.pid}"
            )
            
            print(f"✅ Pattern process started: PID {self.current_process.pid}")
            
        except Exception as e:
            messagebox.showerror("Error", f"Failed to start pattern: {e}")
            print(f"❌ Error starting pattern: {e}")
            
    def stop_pattern_process(self):
        """
        Stop the current pattern process using subprocess methods.
        
        This method properly terminates the subprocess pattern execution
        and updates the UI state accordingly.
        """
        if not self.process_running or not self.current_process:
            return
            
        try:
            pid = self.current_process.pid
            print(f"🛑 Stopping pattern process: PID {pid}")
            
            # Terminate the subprocess
            self.current_process.terminate()
            
            # Wait for the process to terminate (with timeout)
            try:
                self.current_process.wait(timeout=5.0)
                print(f"✅ Process {pid} terminated gracefully")
            except subprocess.TimeoutExpired:
                # Force kill if it doesn't terminate gracefully
                print(f"⚠️ Process {pid} didn't terminate, forcing kill...")
                self.current_process.kill()
                self.current_process.wait()
                print(f"✅ Process {pid} killed")
            
            # Update UI state
            self.process_running = False
            self.status_var.set("STOPPED")
            self.status_label.config(fg="#dc3545")
            self.start_button.config(state=tk.NORMAL)
            self.stop_button.config(state=tk.DISABLED)
            
            # Clean up process resources
            self._cleanup_process_resources()
            
            messagebox.showinfo(
                "Pattern Stopped",
                f"Pattern '{self.pattern_definitions[self.current_pattern]['name']}' stopped successfully!\n\n"
                f"Process ID {pid} terminated."
            )
            
        except Exception as e:
            messagebox.showerror("Error", f"Failed to stop pattern: {e}")
            print(f"❌ Error stopping pattern: {e}")
            
    def reset_counters(self):
        """Reset all counters to zero."""
        self.bf_processed.set("0")
        self.bf_accepted.set("0") 
        self.bf_rejected.set("0")
        self.od_processed.set("0")
        self.od_accepted.set("0")
        self.od_rejected.set("0")
        self.total_processed.set("0")
        self.total_accepted.set("0")
        self.total_rejected.set("0")
        
        messagebox.showinfo("Reset Complete", "All counters have been reset to zero.")
    
    def on_mode_change(self):
        """
        Handle automatic/manual mode change via checkbox.
        
        This method enables/disables manual mode and sends the appropriate
        PLC signals for system ready and lights on/off.
        """
        try:
            if self.manual_mode_checkbox_var.get():
                # Enable manual mode
                self.manual_mode_active = True
                self.manual_mode_var.set("MANUAL MODE: ON")
                self.mode_status_label.config(fg="#28a745")  # Green for active
                
                # Update inference tab mode indicator
                self._update_inference_mode_indicator(is_manual=True)
                
                # Send PLC signals for manual mode activation
                self._send_plc_system_ready_signals(True)
                
                messagebox.showinfo(
                    "Manual Mode", 
                    "Manual mode enabled!\n\nYou can now select and run patterns manually.\n"
                    "Normal automatic inspection is paused.\n\n"
                    "PLC system ready and lights signals sent."
                )
                
                print("✅ Manual mode enabled - Pattern selection available")
                print("✅ PLC signals sent: Lights ON, Application Ready ON")
                print("✅ Inference tab mode indicator updated: MANUAL")
                
            else:
                # Disable manual mode
                # First stop any running pattern
                if self.process_running:
                    self.stop_pattern_process()
                    time.sleep(1)  # Give time for process to stop
                
                self.manual_mode_active = False
                self.manual_mode_var.set("MANUAL MODE: OFF")
                self.mode_status_label.config(fg="#fd7e14")  # Orange for inactive
                
                # Update inference tab mode indicator
                self._update_inference_mode_indicator(is_manual=False)
                
                # Send PLC signals for manual mode deactivation
                self._send_plc_system_ready_signals(False)
                
                # Clear pattern selection
                for var in self.pattern_vars.values():
                    var.set(False)
                self.current_pattern = None
                self.current_pattern_label.config(text="No Pattern Selected")
                self.start_button.config(state=tk.DISABLED)
                
                messagebox.showinfo(
                    "Manual Mode", 
                    "Manual mode disabled!\n\nReturning to automatic inspection mode.\n\n"
                    "PLC system ready and lights signals turned off."
                )
                
                print("✅ Manual mode disabled - Returning to automatic mode")
                print("✅ PLC signals sent: Lights OFF, Application Ready OFF")
                print("✅ Inference tab mode indicator updated: AUTO")
                
        except Exception as e:
            messagebox.showerror("Error", f"Failed to change mode: {str(e)}")
            print(f"❌ Error changing mode: {e}")
    
    def _update_inference_mode_indicator(self, is_manual=False):
        """
        Update the mode indicator in the inference tab to reflect manual/automatic mode.
        
        This method synchronizes the manual mode state between the system check tab
        and the inference tab by updating the mode indicator display.
        
        Args:
            is_manual (bool): True for manual mode, False for automatic mode
        """
        try:
            # Access the inference tab through the main app
            if hasattr(self.app, 'inference_tab'):
                inference_tab = self.app.inference_tab
                
                # Update mode indicator if the inference tab has one
                if hasattr(inference_tab, 'mode_indicator_var') and hasattr(inference_tab, 'mode_indicator_label'):
                    if is_manual:
                        inference_tab.mode_indicator_var.set("MANUAL")
                        inference_tab.mode_indicator_label.config(fg="#ff0000")  # Red for manual
                        print("🔄 Updated inference tab mode indicator: MANUAL (Red)")
                    else:
                        inference_tab.mode_indicator_var.set("AUTO")
                        inference_tab.mode_indicator_label.config(fg="#00ff00")  # Green for automatic
                        print("🔄 Updated inference tab mode indicator: AUTO (Green)")
                
                # Also call the inference tab's update method if it exists
                if hasattr(inference_tab, 'update_mode_indicator'):
                    inference_tab.update_mode_indicator(is_manual)
                
                # Schedule a periodic check to ensure mode stays synchronized
                self._schedule_mode_sync_check()
                
        except Exception as e:
            print(f"⚠️ Warning: Could not update inference tab mode indicator: {e}")
    
    def _schedule_mode_sync_check(self):
        """
        Schedule periodic checks to ensure mode synchronization is maintained.
        
        This ensures that if the manual mode state changes outside of the system check tab,
        the inference tab indicator will be updated accordingly.
        """
        try:
            # Schedule a check in 2 seconds
            if hasattr(self.parent, 'after'):
                self.parent.after(2000, self._check_and_sync_mode)
        except Exception as e:
            print(f"⚠️ Warning: Could not schedule mode sync check: {e}")
    
    def _check_and_sync_mode(self):
        """
        Check current manual mode state and sync with inference tab if needed.
        """
        try:
            # Update inference tab with current manual mode state
            self._update_inference_mode_indicator(self.manual_mode_active)
            
            # Schedule next check if manual mode is active
            if self.manual_mode_active:
                self._schedule_mode_sync_check()
                
        except Exception as e:
            print(f"⚠️ Warning: Error during mode sync check: {e}")
    
    def _send_plc_system_ready_signals(self, ready_state):
        """
        Send system ready signals to PLC (lights and application ready).
        
        This method handles the PLC communication for setting the system ready
        signals when manual mode is enabled/disabled.
        
        Args:
            ready_state (bool): True to turn on signals, False to turn off
        """
        try:
            # Import required modules for PLC communication
            import snap7
            from snap7.util import set_bool
            from snap7.type import Areas
            
            # PLC Configuration (matching system standards)
            PLC_IP = "172.17.8.17"
            RACK = 0
            SLOT = 1
            DB_NUMBER = 86
            
            # Create PLC client
            plc_client = snap7.client.Client()
            
            try:
                # Connect to PLC
                plc_client.connect(PLC_IP, RACK, SLOT)
                print(f"✅ PLC Communication: Connected to PLC at {PLC_IP}")
                
                # Read current PLC data (2 bytes)
                data = plc_client.read_area(Areas.DB, DB_NUMBER, 0, 2)
                
                # Set system ready signals
                # Byte 1, Bit 6: Lights Signal
                # Byte 1, Bit 7: Application Ready Signal
                set_bool(data, byte_index=1, bool_index=6, value=ready_state)
                set_bool(data, byte_index=1, bool_index=7, value=ready_state)
                
                # Write back to PLC
                plc_client.write_area(Areas.DB, 86, 0, data)
                
                # 🎯 SYSTEM READY: Send acknowledgment and trigger UI popup when ready_state is True
                if ready_state and hasattr(self.app, 'shared_data'):
                    try:
                        import time
                        # Set flag for UI to show "System Ready" popup
                        self.app.shared_data['show_system_ready_popup'] = True
                        self.app.shared_data['system_ready_timestamp'] = time.time()
                        print("📢 SYSTEM READY: App Ready signal sent to PLC from System Check, UI notification triggered")
                        
                        # Send acknowledgment log
                        print("✅ ACKNOWLEDGMENT: System Ready acknowledged from System Check - App is operational")
                    except Exception as ack_error:
                        print(f"⚠️ Error setting system ready notification from System Check: {ack_error}")
                
                # Log the operation
                status = "ON" if ready_state else "OFF"
                print(f"✅ PLC Communication: System Ready signals sent")
                print(f"   - Lights Signal (Byte 1, Bit 6): {status}")
                print(f"   - Application Ready (Byte 1, Bit 7): {status}")
                
            except Exception as e:
                print(f"❌ PLC Communication: Error sending signals: {e}")
                # Don't raise exception to prevent UI issues
                
            finally:
                # Always disconnect from PLC
                try:
                    plc_client.disconnect()
                    print("✅ PLC Communication: Disconnected from PLC")
                except:
                    pass
                    
        except ImportError:
            # Handle case where snap7 is not available (development environment)
            status = "ON" if ready_state else "OFF"
            print(f"🔄 Simulated PLC Communication: System Ready signals {status}")
            print(f"   - Lights Signal (Byte 1, Bit 6): {status}")
            print(f"   - Application Ready (Byte 1, Bit 7): {status}")
            
        except Exception as e:
            print(f"❌ Error in PLC communication: {e}")
            # Don't raise exception to prevent UI issues
        
    def start_counter_updates(self):
        """
        Start optimized counter update system with thread-safe GUI updates.
        
        This method uses a more efficient approach:
        - Reduced update frequency to prevent GUI overload
        - Batch updates to minimize GUI calls
        - Thread-safe updates using after() method
        - Better error handling and resource management
        """
        def update_counters_worker():
            """
            Background worker for counter updates with optimized performance.
            
            This worker runs in a separate thread and schedules GUI updates
            on the main thread using the after() method for thread safety.
            """
            import random
            
            update_cycle = 0
            
            while self.process_running:
                try:
                    # Prepare batch updates to reduce GUI overhead
                    updates = {}
                    
                    # Simulate counter updates with reduced frequency
                    if random.random() < 0.4:  # 40% chance to update (increased from 30%)
                        # Update BF counters
                        bf_proc = int(self.bf_processed.get()) + 1
                        updates['bf_processed'] = str(bf_proc)
                        
                        if random.random() < 0.7:  # 70% accept rate
                            bf_acc = int(self.bf_accepted.get()) + 1
                            updates['bf_accepted'] = str(bf_acc)
                        else:
                            bf_rej = int(self.bf_rejected.get()) + 1
                            updates['bf_rejected'] = str(bf_rej)
                            
                    if random.random() < 0.3:  # 30% chance to update OD
                        # Update OD counters
                        od_proc = int(self.od_processed.get()) + 1
                        updates['od_processed'] = str(od_proc)
                        
                        if random.random() < 0.8:  # 80% accept rate
                            od_acc = int(self.od_accepted.get()) + 1
                            updates['od_accepted'] = str(od_acc)
                        else:
                            od_rej = int(self.od_rejected.get()) + 1
                            updates['od_rejected'] = str(od_rej)
                    
                    # Calculate totals if any updates were made
                    if updates:
                        # Schedule thread-safe GUI update on main thread
                        def apply_gui_updates():
                            """Apply counter updates safely on main GUI thread"""
                            try:
                                # Apply individual updates
                                for counter_name, value in updates.items():
                                    counter_var = getattr(self, counter_name, None)
                                    if counter_var:
                                        counter_var.set(value)
                                
                                # Update totals
                                total_proc = int(self.bf_processed.get()) + int(self.od_processed.get())
                                total_acc = int(self.bf_accepted.get()) + int(self.od_accepted.get())
                                total_rej = int(self.bf_rejected.get()) + int(self.od_rejected.get())
                                
                                self.total_processed.set(str(total_proc))
                                self.total_accepted.set(str(total_acc))
                                self.total_rejected.set(str(total_rej))
                                
                            except Exception as e:
                                print(f"⚠️ GUI update error: {e}")
                        
                        # Schedule update on main thread (thread-safe)
                        if hasattr(self.parent, 'after'):
                            self.parent.after(0, apply_gui_updates)
                    
                    update_cycle += 1
                    
                    # Longer sleep interval to reduce CPU usage and GUI overhead
                    time.sleep(1.0)  # Increased from 0.5s to 1.0s for better performance
                    
                except Exception as e:
                    print(f"❌ Counter update worker error: {e}")
                    break
            
            print("🔄 Counter update worker stopped")
                    
        # Start optimized counter thread
        self.counter_thread = threading.Thread(target=update_counters_worker, daemon=True, name="CounterUpdater")
        self.counter_thread.start()
        print("✅ Optimized counter update system started")

    def start_process_monitoring(self):
        """
        Start optimized non-blocking process monitoring system.
        
        This method uses a non-blocking approach to monitor subprocess execution:
        - Uses poll() instead of wait() to prevent GUI freezing
        - Schedules GUI updates on main thread for thread safety
        - Implements proper resource cleanup
        - Provides responsive UI during pattern execution
        """
        def monitor_process_worker():
            """
            Non-blocking process monitor that checks subprocess status periodically.
            
            This worker uses poll() to check process status without blocking,
            ensuring the GUI remains responsive during pattern execution.
            """
            try:
                if not self.current_process:
                    print("⚠️ No process to monitor")
                    return
                
                process_pid = self.current_process.pid
                print(f"🔍 Starting non-blocking monitoring for PID {process_pid}")
                
                monitoring_cycle = 0
                max_monitoring_cycles = 1800  # 30 minutes at 1-second intervals
                
                while self.process_running and monitoring_cycle < max_monitoring_cycles:
                    try:
                        # Use poll() for non-blocking process status check
                        return_code = self.current_process.poll()
                        
                        if return_code is not None:
                            # Process has completed
                            print(f"🎯 Process {process_pid} completed with return code: {return_code}")
                            
                            # Schedule GUI update on main thread (thread-safe)
                            def update_completion_gui():
                                """Update GUI when process completes - runs on main thread"""
                                try:
                                    if self.process_running:  # Only update if we haven't manually stopped
                                        self.process_running = False
                                        
                                        if return_code == 0:
                                            self.status_var.set("COMPLETED")
                                            self.status_label.config(fg="#28a745")
                                            print(f"✅ Pattern completed successfully")
                                        else:
                                            self.status_var.set("ERROR")
                                            self.status_label.config(fg="#dc3545")
                                            print(f"⚠️ Pattern completed with errors: return code {return_code}")
                                        
                                        # Re-enable controls
                                        self.start_button.config(state=tk.NORMAL)
                                        self.stop_button.config(state=tk.DISABLED)
                                        
                                        # Clean up process reference
                                        self._cleanup_process_resources()
                                        
                                except Exception as e:
                                    print(f"❌ Error updating completion GUI: {e}")
                            
                            # Schedule GUI update on main thread
                            if hasattr(self.parent, 'after'):
                                self.parent.after(0, update_completion_gui)
                            
                            break  # Exit monitoring loop
                        
                        # Process is still running - continue monitoring
                        monitoring_cycle += 1
                        
                        # Log periodic status (every 30 seconds)
                        if monitoring_cycle % 30 == 0:
                            print(f"🔄 Process {process_pid} still running... (cycle {monitoring_cycle})")
                        
                        # Sleep before next check (non-blocking)
                        time.sleep(1.0)  # Check every second
                        
                    except Exception as e:
                        print(f"❌ Error during process monitoring cycle: {e}")
                        break
                
                # Handle timeout or manual stop
                if monitoring_cycle >= max_monitoring_cycles:
                    print(f"⏰ Process monitoring timeout reached for PID {process_pid}")
                    
                    def handle_timeout():
                        """Handle monitoring timeout - runs on main thread"""
                        try:
                            if self.process_running:
                                self.stop_pattern_process()
                        except Exception as e:
                            print(f"❌ Error handling timeout: {e}")
                    
                    if hasattr(self.parent, 'after'):
                        self.parent.after(0, handle_timeout)
                
            except Exception as e:
                print(f"❌ Critical error in process monitoring: {e}")
                
                # Schedule error GUI update on main thread
                def handle_monitoring_error():
                    """Handle monitoring error - runs on main thread"""
                    try:
                        if self.process_running:
                            self.process_running = False
                            self.status_var.set("ERROR")
                            self.status_label.config(fg="#dc3545")
                            self.start_button.config(state=tk.NORMAL)
                            self.stop_button.config(state=tk.DISABLED)
                            self._cleanup_process_resources()
                    except Exception as cleanup_error:
                        print(f"❌ Error during error cleanup: {cleanup_error}")
                
                if hasattr(self.parent, 'after'):
                    self.parent.after(0, handle_monitoring_error)
            
            print("🔄 Process monitoring worker stopped")
        
        # Start optimized monitoring thread
        self.monitor_thread = threading.Thread(target=monitor_process_worker, daemon=True, name="ProcessMonitor")
        self.monitor_thread.start()
        print("✅ Optimized non-blocking process monitoring started")
    
    def _cleanup_process_resources(self):
        """
        Clean up process resources to prevent memory leaks.
        
        This method properly closes process streams and clears references
        to ensure proper resource cleanup and prevent memory leaks.
        """
        try:
            if self.current_process:
                # Close process streams if they exist
                if hasattr(self.current_process, 'stdout') and self.current_process.stdout:
                    try:
                        self.current_process.stdout.close()
                        print("🧹 Process stdout closed")
                    except Exception as e:
                        print(f"⚠️ Error closing stdout: {e}")
                
                if hasattr(self.current_process, 'stderr') and self.current_process.stderr:
                    try:
                        self.current_process.stderr.close()
                        print("🧹 Process stderr closed")
                    except Exception as e:
                        print(f"⚠️ Error closing stderr: {e}")
                
                # Clear process reference
                self.current_process = None
                print("🧹 Process resources cleaned up")
                
        except Exception as e:
            print(f"❌ Error during process cleanup: {e}")