"""
Comprehensive Date & Time-Based Report Tab for WelVision Application
Handles BigFace (BF), OD, and Overall report generation with advanced filtering,
charting, and export capabilities.

Features:
- BigFace Report: Field mapping, defect aggregation, validation
- OD Report: Field mapping, defect aggregation, validation  
- Overall Report: BF+OD matching by datetime and employee_id
- Status Charts: Bar charts showing inspection statistics
- Defectwise Charts: Bar charts showing defect breakdowns
- Export to Excel: Comprehensive data export with formatting
- Save Chart: Save charts as images to /plots/ directory
- Filtering: Component type, date range, report type
- Monthly Reports: Special filtering for monthly analysis
"""

import tkinter as tk
import tkinter.ttk as ttk
import tkinter.messagebox as messagebox
from tkcalendar import DateEntry
from datetime import datetime, timedelta
import pandas as pd
import matplotlib.pyplot as plt
from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg
import matplotlib.patches as patches
from PIL import Image, ImageTk
import os
from database import db_manager

class DiagnosisTab:
    def __init__(self, parent, app_instance):
        """
        Initialize the comprehensive report tab
        
        Args:
            parent: Parent tkinter widget
            app_instance: Reference to main WelVision application
        """
        self.parent = parent
        self.app = app_instance
        
        # Initialize variables
        self.current_report_data = []
        self.status_chart_figure = None
        self.defectwise_chart_figure = None
        
        # Setup the complete tab interface
        self.setup_tab()
        
        # Load initial data and populate component types
        self.load_component_types()
        self.generate_initial_report()
    
    def setup_tab(self):
        """Setup the complete tab interface with all components"""
        # Main container
        main_container = tk.Frame(self.parent, bg="#0a2158")
        main_container.pack(fill=tk.BOTH, expand=True, padx=20, pady=20)
        
        # Title
        title_label = tk.Label(main_container, text="Date & Time-Based Report Sheet", 
                              font=("Arial", 18, "bold"), fg="white", bg="#0a2158")
        title_label.pack(pady=(0, 20))
        
        # Top section: Controls, Actions, and Report Table
        top_frame = tk.Frame(main_container, bg="#0a2158")
        top_frame.pack(fill=tk.X, pady=(0, 20))
        
        # Setup controls and actions panels (right side)
        self.setup_controls_and_actions_panel(top_frame)
        
        # Setup report table (left side)
        self.setup_report_table(top_frame)
        
        # Bottom section: Charts (much larger)
        charts_frame = tk.Frame(main_container, bg="#0a2158")
        charts_frame.pack(fill=tk.BOTH, expand=True)
        
        # Setup charts
        self.setup_charts_section(charts_frame)
    
    def setup_controls_and_actions_panel(self, parent_frame):
        """Setup the controls and actions panels side by side"""
        # Right side container for Controls and Actions
        right_container = tk.Frame(parent_frame, bg="#0a2158")
        right_container.pack(side=tk.RIGHT, fill=tk.Y, padx=(20, 0))
        
        # Controls frame (left in right container)
        self.controls_frame = tk.LabelFrame(right_container, text="Controls", 
                                           font=("Arial", 12, "bold"), 
                                           fg="white", bg="#0a2158", bd=2)
        self.controls_frame.pack(side=tk.LEFT, fill=tk.Y, padx=(0, 10))
        
        # Actions frame (right in right container)
        self.actions_frame = tk.LabelFrame(right_container, text="Actions", 
                                          font=("Arial", 12, "bold"), 
                                          fg="white", bg="#0a2158", bd=2)
        self.actions_frame.pack(side=tk.LEFT, fill=tk.Y)
        
        # Setup Controls section
        self.setup_controls_section()
        
        # Setup Actions section
        self.setup_actions_section()
    
    def setup_controls_section(self):
        """Setup the controls section with filters"""
        # Report Type and Component Type Selection
        type_frame = tk.Frame(self.controls_frame, bg="#0a2158")
        type_frame.pack(fill=tk.X, padx=10, pady=10)
        
        # Report Type
        tk.Label(type_frame, text="Report Type", font=("Arial", 10, "bold"), 
                fg="white", bg="#0a2158").pack(anchor="w")
        self.report_type_var = tk.StringVar(value="Overall")
        self.report_type_combobox = ttk.Combobox(type_frame, textvariable=self.report_type_var,
                                                values=["BigFace", "OD", "Overall"], 
                                                state="readonly", width=15)
        self.report_type_combobox.pack(fill=tk.X, pady=(2, 10))
        self.report_type_combobox.bind('<<ComboboxSelected>>', self.on_report_type_change)
        
        # Component Type
        tk.Label(type_frame, text="Component Type", font=("Arial", 10, "bold"), 
                fg="white", bg="#0a2158").pack(anchor="w")
        self.component_type_var = tk.StringVar(value="All")
        self.component_type_combobox = ttk.Combobox(type_frame, textvariable=self.component_type_var,
                                                   state="readonly", width=15)
        self.component_type_combobox.pack(fill=tk.X, pady=(2, 0))
        self.component_type_combobox.bind('<<ComboboxSelected>>', self.on_filter_change)
        
        # Date Range Selection
        date_frame = tk.LabelFrame(self.controls_frame, text="Date Range", 
                                  font=("Arial", 10, "bold"), 
                                  fg="white", bg="#0a2158", bd=2)
        date_frame.pack(fill=tk.X, padx=10, pady=10)
        
        # From Date
        tk.Label(date_frame, text="From Date", font=("Arial", 9), 
                fg="white", bg="#0a2158").pack(anchor="w", padx=5, pady=(5, 0))
        self.from_date_var = tk.StringVar(value=(datetime.now() - timedelta(days=30)).strftime("%Y-%m-%d"))
        self.from_date_entry = DateEntry(date_frame, textvariable=self.from_date_var, 
                                        width=12, background='darkblue', 
                                        foreground='white', date_pattern='yyyy-mm-dd',
                                        maxdate=datetime.now().date())  # Prevent future dates
        self.from_date_entry.pack(fill=tk.X, padx=5, pady=(2, 5))
        self.from_date_entry.bind('<<DateEntrySelected>>', self.validate_and_filter_change)
        
        # To Date
        tk.Label(date_frame, text="To Date", font=("Arial", 9), 
                fg="white", bg="#0a2158").pack(anchor="w", padx=5)
        self.to_date_var = tk.StringVar(value=datetime.now().strftime("%Y-%m-%d"))
        self.to_date_entry = DateEntry(date_frame, textvariable=self.to_date_var, 
                                      width=12, background='darkblue', 
                                      foreground='white', date_pattern='yyyy-mm-dd',
                                      maxdate=datetime.now().date())  # Prevent future dates
        self.to_date_entry.pack(fill=tk.X, padx=5, pady=(2, 5))
        self.to_date_entry.bind('<<DateEntrySelected>>', self.validate_and_filter_change)
    
    def setup_actions_section(self):
        """Setup the actions section with operation buttons"""
        # Generate Report button
        tk.Button(self.actions_frame, text="Generate Report", font=("Arial", 10, "bold"), 
                 width=20, bg="#28a745", fg="white", 
                 command=lambda: self.generate_report(show_popup=True)).pack(pady=(10, 5), padx=10)
        
        # # Generate Monthly Report button
        # tk.Button(self.actions_frame, text="Generate Monthly Report", font=("Arial", 10, "bold"), 
        #          width=20, bg="#17a2b8", fg="white", 
        #          command=lambda: self.generate_monthly_report(show_popup=True)).pack(pady=5, padx=10)
        
        # Save Chart button
        tk.Button(self.actions_frame, text="Save Chart", font=("Arial", 10, "bold"), 
                 width=20, bg="#ffc107", fg="black", 
                 command=self.save_charts).pack(pady=5, padx=10)
        
        # Export to Excel button
        tk.Button(self.actions_frame, text="Export to Excel", font=("Arial", 10, "bold"), 
                 width=20, bg="#dc3545", fg="white", 
                 command=self.export_to_excel).pack(pady=(5, 10), padx=10)
    
    def setup_charts_section(self, parent_frame):
        """Setup the charts section with much larger Status and Defectwise charts with scrollbars"""
        # Status Chart (Left) - With scrollbars
        status_frame = tk.LabelFrame(parent_frame, text="Status Chart", 
                                    font=("Arial", 14, "bold"), 
                                    fg="white", bg="#0a2158", bd=2)
        status_frame.pack(side=tk.LEFT, fill=tk.BOTH, expand=True, padx=(0, 2.5))
        
        # Create status chart container with scrollbars
        status_container = tk.Frame(status_frame, bg="white")
        status_container.pack(fill=tk.BOTH, expand=True, padx=5, pady=5)
        
        # Create matplotlib figure for status chart - Same size as defectwise
        self.status_figure = plt.Figure(figsize=(9,4), dpi=100)
        self.status_figure.patch.set_facecolor('white')
        self.status_figure.subplots_adjust(bottom=0.15, left=0.1, right=0.95, top=0.9)
        self.status_canvas = FigureCanvasTkAgg(self.status_figure, status_container)
        
        # Create scrollbars for status chart
        status_v_scrollbar = tk.Scrollbar(status_container, orient="vertical")
        status_h_scrollbar = tk.Scrollbar(status_container, orient="horizontal")
        
        # Configure canvas scrolling for status chart
        status_canvas_widget = self.status_canvas.get_tk_widget()
        status_canvas_widget.configure(
            yscrollcommand=status_v_scrollbar.set,
            xscrollcommand=status_h_scrollbar.set,
            scrollregion=status_canvas_widget.bbox("all")
        )
        
        # Configure scrollbar commands
        status_v_scrollbar.config(command=status_canvas_widget.yview)
        status_h_scrollbar.config(command=status_canvas_widget.xview)
        
        # Pack status chart components
        status_v_scrollbar.pack(side=tk.RIGHT, fill=tk.Y)
        status_h_scrollbar.pack(side=tk.BOTTOM, fill=tk.X)
        status_canvas_widget.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        
        # Defectwise Chart (Right) - With scrollbars
        defect_frame = tk.LabelFrame(parent_frame, text="Defectwise Chart", 
                                    font=("Arial", 14, "bold"), 
                                    fg="white", bg="#0a2158", bd=2)
        defect_frame.pack(side=tk.LEFT, fill=tk.BOTH, expand=True, padx=(2.5, 0))
        
        # Create defectwise chart container with scrollbars
        defect_container = tk.Frame(defect_frame, bg="white")
        defect_container.pack(fill=tk.BOTH, expand=True, padx=5, pady=5)
        
        # Create matplotlib figure for defectwise chart - Same size as status
        self.defect_figure = plt.Figure(figsize=(9,4), dpi=100)
        self.defect_figure.patch.set_facecolor('white')
        self.defect_figure.subplots_adjust(bottom=0.15, left=0.1, right=0.95, top=0.9)
        self.defect_canvas = FigureCanvasTkAgg(self.defect_figure, defect_container)
        
        # Create scrollbars for defectwise chart
        defect_v_scrollbar = tk.Scrollbar(defect_container, orient="vertical")
        defect_h_scrollbar = tk.Scrollbar(defect_container, orient="horizontal")
        
        # Configure canvas scrolling for defectwise chart
        defect_canvas_widget = self.defect_canvas.get_tk_widget()
        defect_canvas_widget.configure(
            yscrollcommand=defect_v_scrollbar.set,
            xscrollcommand=defect_h_scrollbar.set,
            scrollregion=defect_canvas_widget.bbox("all")
        )
        
        # Configure scrollbar commands
        defect_v_scrollbar.config(command=defect_canvas_widget.yview)
        defect_h_scrollbar.config(command=defect_canvas_widget.xview)
        
        # Pack defectwise chart components
        defect_v_scrollbar.pack(side=tk.RIGHT, fill=tk.Y)
        defect_h_scrollbar.pack(side=tk.BOTTOM, fill=tk.X)
        defect_canvas_widget.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        
        # Enable mouse wheel scrolling for both charts
        self.enable_chart_mouse_scrolling()
    
    def enable_chart_mouse_scrolling(self):
        """Enable mouse wheel scrolling for both charts"""
        def on_mousewheel_status(event):
            """Handle mouse wheel scrolling for status chart"""
            status_canvas_widget = self.status_canvas.get_tk_widget()
            status_canvas_widget.yview_scroll(int(-1*(event.delta/120)), "units")
        
        def on_mousewheel_defect(event):
            """Handle mouse wheel scrolling for defectwise chart"""
            defect_canvas_widget = self.defect_canvas.get_tk_widget()
            defect_canvas_widget.yview_scroll(int(-1*(event.delta/120)), "units")
        
        # Bind mouse wheel events to both charts
        self.status_canvas.get_tk_widget().bind("<MouseWheel>", on_mousewheel_status)
        self.defect_canvas.get_tk_widget().bind("<MouseWheel>", on_mousewheel_defect)
        
        # Bind horizontal scrolling (Shift + mouse wheel)
        def on_horizontal_scroll_status(event):
            status_canvas_widget = self.status_canvas.get_tk_widget()
            status_canvas_widget.xview_scroll(int(-1*(event.delta/120)), "units")
            
        def on_horizontal_scroll_defect(event):
            defect_canvas_widget = self.defect_canvas.get_tk_widget()
            defect_canvas_widget.xview_scroll(int(-1*(event.delta/120)), "units")
        
        self.status_canvas.get_tk_widget().bind("<Shift-MouseWheel>", on_horizontal_scroll_status)
        self.defect_canvas.get_tk_widget().bind("<Shift-MouseWheel>", on_horizontal_scroll_defect)
    
    def update_chart_scroll_regions(self):
        """Update scroll regions for both charts after drawing"""
        try:
            # Update scroll region for status chart
            status_canvas_widget = self.status_canvas.get_tk_widget()
            status_canvas_widget.configure(scrollregion=status_canvas_widget.bbox("all"))
            
            # Update scroll region for defectwise chart  
            defect_canvas_widget = self.defect_canvas.get_tk_widget()
            defect_canvas_widget.configure(scrollregion=defect_canvas_widget.bbox("all"))
            
        except Exception as e:
            print(f"❌ Error updating chart scroll regions: {e}")
    
    def setup_report_table(self, parent_frame):
        """Setup the report table with dynamic columns based on report type"""
        # Table frame (left side)
        self.table_frame = tk.LabelFrame(parent_frame, text="Report Data", 
                                        font=("Arial", 12, "bold"), 
                                        fg="white", bg="#0a2158", bd=2)
        self.table_frame.pack(side=tk.LEFT, fill=tk.BOTH, expand=True, padx=(0, 20))
        
        # Define column structures for each report type (updated as per requirements)
        self.report_columns = {
            "BigFace": [
                ("Component Type", "component_type", 120),
                ("Employee ID", "employee_id", 100),
                ("Report Date", "report_date", 100),
                ("Start Time", "start_time", 100),
                ("End Time", "end_time", 100),
                ("BF Inspected", "bf_inspected", 100),
                ("BF Accepted", "bf_accepted", 100),
                ("BF Rejected", "bf_rejected", 100),
                ("Rust", "total_rust", 60),
                ("Dent", "total_dent", 60),
                ("Damage", "total_damage", 70),
                ("High Head", "total_high_head", 80),
                ("Low Head", "total_low_head", 80),
                ("Others", "others", 70)
            ],
            "OD": [
                ("Component Type", "component_type", 120),
                ("Employee ID", "employee_id", 100),
                ("Report Date", "report_date", 100),
                ("Start Time", "start_time", 100),
                ("End Time", "end_time", 100),
                ("OD Inspected", "od_inspected", 100),
                ("OD Accepted", "od_accepted", 100),
                ("OD Rejected", "od_rejected", 100),
                ("Rust", "total_rust", 60),
                ("Dent", "total_dent", 60),
                ("Damage", "total_damage", 70),
                ("Damage on End", "total_damage_on_end", 120),
                ("Spherical Mark", "total_spherical", 100),
                ("Others", "others", 70)
            ],
            "Overall": [
                ("Component Type", "component_type", 120),
                ("Employee ID", "employee_id", 100),
                ("Report Date", "report_date", 100),
                ("Start Time", "start_time", 100),
                ("End Time", "end_time", 100),
                ("Overall Inspected", "overall_inspected", 120),
                ("Overall Accepted", "overall_accepted", 120),
                ("Overall Rejected", "overall_rejected", 120),
                ("Acceptance Rate", "acceptance_rate", 110),
                ("BF Inspected", "bf_inspected", 100),
                ("BF Accepted", "bf_accepted", 100),
                ("BF Rejected", "bf_rejected", 100),
                ("OD Inspected", "od_inspected", 100),
                ("OD Accepted", "od_accepted", 100),
                ("OD Rejected", "od_rejected", 100)
            ]
        }
        
        # Create initial table
        self.setup_table_columns()
    
    def setup_table_columns(self):
        """Setup table columns based on current report type"""
        try:
            # Get current report type
            report_type = self.report_type_var.get()
            
            # Get column configuration
            columns_config = self.report_columns.get(report_type, self.report_columns["Overall"])
            
            # Destroy existing components if they exist
            if hasattr(self, 'report_tree'):
                self.report_tree.destroy()
            if hasattr(self, 'table_v_scrollbar'):
                self.table_v_scrollbar.destroy()
            if hasattr(self, 'table_h_scrollbar'):
                self.table_h_scrollbar.destroy()
            if hasattr(self, 'table_container'):
                self.table_container.destroy()
            
            # Create table container
            self.table_container = tk.Frame(self.table_frame, bg="#0a2158")
            self.table_container.pack(fill=tk.BOTH, expand=True, padx=10, pady=10)
            
            # Create treeview with dynamic columns
            column_ids = [col[1] for col in columns_config]
            self.report_tree = ttk.Treeview(self.table_container, columns=column_ids, 
                                           show="headings", height=8)  # Reduced from 12 to 8
            
            # Configure columns
            for col_name, col_id, col_width in columns_config:
                self.report_tree.heading(col_id, text=col_name)
                self.report_tree.column(col_id, width=col_width, anchor="center")
            
            # Create scrollbars
            self.table_v_scrollbar = ttk.Scrollbar(self.table_container, orient="vertical", 
                                                  command=self.report_tree.yview)
            self.table_h_scrollbar = ttk.Scrollbar(self.table_container, orient="horizontal", 
                                                  command=self.report_tree.xview)
            
            # Configure tree scrolling
            self.report_tree.configure(yscrollcommand=self.table_v_scrollbar.set,
                                      xscrollcommand=self.table_h_scrollbar.set)
            
            # Pack components
            self.table_v_scrollbar.pack(side=tk.RIGHT, fill=tk.Y)
            self.table_h_scrollbar.pack(side=tk.BOTTOM, fill=tk.X)
            self.report_tree.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
            
            print(f"✅ Table columns setup for {report_type} report")
            
        except Exception as e:
            print(f"❌ Error setting up table columns: {e}")
    

    
    def load_component_types(self):
        """Load component types from database"""
        try:
            component_types = db_manager.get_component_types_for_reports()
            self.component_type_combobox['values'] = component_types
            print(f"✅ Loaded {len(component_types)} component types")
        except Exception as e:
            print(f"❌ Error loading component types: {e}")
            self.component_type_combobox['values'] = ["All"]
    
    def on_report_type_change(self, event=None):
        """Handle report type change"""
        try:
            # Update table columns
            self.setup_table_columns()
            
            # Regenerate report with new type
            self.generate_report()
            
        except Exception as e:
            print(f"❌ Error handling report type change: {e}")
    
    def validate_and_filter_change(self, event=None):
        """Validate date selection and then handle filter change"""
        try:
            # First validate the dates
            self.validate_date_selection()
            # Then proceed with filter change
            self.on_filter_change(event)
        except Exception as e:
            print(f"❌ Error in validate_and_filter_change: {e}")
    
    def validate_date_selection(self, event=None):
        """Validate date selection to ensure from date is before to date and no future dates"""
        try:
            if not hasattr(self, 'from_date_entry') or not hasattr(self, 'to_date_entry'):
                return
                
            from_date = self.from_date_entry.get_date()
            to_date = self.to_date_entry.get_date()
            today = datetime.now().date()
            
            # Check if any date is in the future
            if from_date > today:
                messagebox.showwarning("Invalid Date", 
                                     f"From date cannot be in the future.\n\n"
                                     f"Selected: {from_date}\n"
                                     f"Today: {today}")
                self.from_date_entry.set_date(today)
                self.from_date_var.set(today.strftime("%Y-%m-%d"))
                return
                
            if to_date > today:
                messagebox.showwarning("Invalid Date", 
                                     f"To date cannot be in the future.\n\n"
                                     f"Selected: {to_date}\n"
                                     f"Today: {today}")
                self.to_date_entry.set_date(today)
                self.to_date_var.set(today.strftime("%Y-%m-%d"))
                return
            
            # Check if from date is after to date
            if from_date > to_date:
                messagebox.showwarning("Invalid Date Range", 
                                     f"From date must be before or equal to To date.\n\n"
                                     f"From: {from_date}\n"
                                     f"To: {to_date}\n\n"
                                     f"Setting From date to equal To date.")
                self.from_date_entry.set_date(to_date)
                self.from_date_var.set(to_date.strftime("%Y-%m-%d"))
                
            print(f"✅ Date validation passed: From={from_date}, To={to_date}")
            
        except Exception as e:
            print(f"❌ Error validating dates: {e}")
    
    def on_filter_change(self, event=None):
        """Handle filter changes (component type, dates)"""
        try:
            # Regenerate report with current filters
            self.generate_report()
        except Exception as e:
            print(f"❌ Error handling filter change: {e}")
    
    def generate_report(self, show_popup=False):
        """Generate report based on selected criteria with component type and date filtering"""
        try:
            # Clear existing data
            self.clear_table()
            
            # Get filter values
            report_type = self.report_type_var.get()
            component_type = self.component_type_var.get()
            from_date = self.from_date_var.get()
            to_date = self.to_date_var.get()
            
            print(f"🔍 Generating {report_type} report: Component={component_type}, From={from_date}, To={to_date}")
            
            # Get data based on report type
            if report_type == "BigFace":
                self.current_report_data = db_manager.get_bf_report_data(
                    from_date=from_date, to_date=to_date, 
                    component_type=component_type, monthly_report=False
                )
            elif report_type == "OD":
                self.current_report_data = db_manager.get_od_report_data(
                    from_date=from_date, to_date=to_date, 
                    component_type=component_type, monthly_report=False
                )
            else:  # Overall
                self.current_report_data = db_manager.get_overall_report_data(
                    from_date=from_date, to_date=to_date, 
                    component_type=component_type, monthly_report=False
                )
            
            # Populate table
            self.populate_table()
            
            # Update charts
            self.update_charts()
            
            print(f"✅ Generated {report_type} report with {len(self.current_report_data)} records")
            
            # Show popup message only when manually triggered (button click)
            if show_popup:
                messagebox.showinfo("Report Generated", 
                                   f"✅ {report_type} Report Generated Successfully!\n\n"
                                   f"📊 Records found: {len(self.current_report_data)}\n"
                                   f"📅 Date range: {from_date} to {to_date}\n"
                                   f"🔧 Component: {component_type}\n\n"
                                   f"📋 Report is displayed in the table below.\n"
                                   f"💾 Use 'Export to Excel' button to save to file.\n"
                                   f"📊 Charts are updated automatically.")
            
        except Exception as e:
            print(f"❌ Error generating report: {e}")
            messagebox.showerror("Report Error", f"Error generating report: {e}")
    
    def generate_monthly_report(self, show_popup=False):
        """Generate monthly report (filters only by date range, ignores component type)"""
        try:
            # Clear existing data
            self.clear_table()
            
            # Get filter values
            report_type = self.report_type_var.get()
            from_date = self.from_date_var.get()
            to_date = self.to_date_var.get()
            
            print(f"📅 Generating {report_type} monthly report: From={from_date}, To={to_date}")
            
            # Get data based on report type (monthly_report=True ignores component_type)
            if report_type == "BigFace":
                self.current_report_data = db_manager.get_bf_report_data(
                    from_date=from_date, to_date=to_date, 
                    component_type=None, monthly_report=True
                )
            elif report_type == "OD":
                self.current_report_data = db_manager.get_od_report_data(
                    from_date=from_date, to_date=to_date, 
                    component_type=None, monthly_report=True
                )
            else:  # Overall
                self.current_report_data = db_manager.get_overall_report_data(
                    from_date=from_date, to_date=to_date, 
                    component_type=None, monthly_report=True
                )
            
            # Populate table
            self.populate_table()
            
            # Update charts
            self.update_charts()
            
            print(f"✅ Generated {report_type} monthly report with {len(self.current_report_data)} records")
            
            # Show success popup only when manually triggered (button click)
            if show_popup:
                messagebox.showinfo("Monthly Report Generated", 
                                   f"✅ Monthly Report Generated Successfully!\n\n"
                                   f"📊 Report Type: {report_type}\n"
                                   f"📅 Date range: {from_date} to {to_date}\n\n"
                                   f"📋 Report is displayed in the table below.\n"
                                   f"💾 Use 'Export to Excel' button to save to file.\n"
                                   f"📊 Charts are updated automatically.")
            
        except Exception as e:
            print(f"❌ Error generating monthly report: {e}")
            messagebox.showerror("Monthly Report Error", f"Error generating monthly report: {e}")
    
    def clear_table(self):
        """Clear all data from the table"""
        try:
            if hasattr(self, 'report_tree'):
                for item in self.report_tree.get_children():
                    self.report_tree.delete(item)
        except Exception as e:
            print(f"❌ Error clearing table: {e}")
    
    def populate_table(self):
        """Populate table with current report data"""
        try:
            if not self.current_report_data:
                print("ℹ️ No data to display")
                return
            
            # Get column configuration for current report type
            report_type = self.report_type_var.get()
            columns_config = self.report_columns.get(report_type, self.report_columns["Overall"])
            column_keys = [col[1] for col in columns_config]
            
            # Insert data into table
            for record in self.current_report_data:
                # Format values for display
                values = []
                for key in column_keys:
                    value = record.get(key, '')
                    
                    # Format specific fields
                    if key == 'acceptance_rate' and value:
                        values.append(f"{value}%")
                    elif key in ['report_date'] and value:
                        if hasattr(value, 'strftime'):
                            values.append(value.strftime('%Y-%m-%d'))
                        else:
                            values.append(str(value))
                    elif key in ['start_time', 'end_time'] and value:
                        if hasattr(value, 'strftime'):
                            values.append(value.strftime('%H:%M:%S'))
                        else:
                            values.append(str(value))
                    else:
                        values.append(str(value) if value is not None else '0')
                
                self.report_tree.insert('', 'end', values=values)
            
            print(f"✅ Populated table with {len(self.current_report_data)} records")
            
        except Exception as e:
            print(f"❌ Error populating table: {e}")
    
    def update_charts(self):
        """Update both Status and Defectwise charts"""
        try:
            # Get current filter values
            report_type = self.report_type_var.get()
            component_type = self.component_type_var.get()
            from_date = self.from_date_var.get()
            to_date = self.to_date_var.get()
            
            # Update Status Chart
            self.update_status_chart(report_type, from_date, to_date, component_type)
            
            # Update Defectwise Chart
            self.update_defectwise_chart(report_type, from_date, to_date, component_type)
            
        except Exception as e:
            print(f"❌ Error updating charts: {e}")
    
    def update_status_chart(self, report_type, from_date, to_date, component_type):
        """Update the status chart based on report type"""
        try:
            # Clear previous chart
            self.status_figure.clear()
            
            # Get status data
            status_data = db_manager.get_status_chart_data(
                report_type=report_type,
                from_date=from_date,
                to_date=to_date,
                component_type=component_type if component_type != "All" else None
            )
            
            if not status_data:
                # Show empty chart message
                ax = self.status_figure.add_subplot(111)
                ax.text(0.5, 0.5, 'No data available', ha='center', va='center', 
                       transform=ax.transAxes, fontsize=12)
                ax.set_title(f'{report_type} Status Chart')
                self.status_canvas.draw()
                self.update_chart_scroll_regions()
                return
            
            # Create bar chart
            ax = self.status_figure.add_subplot(111)
            
            # Define colors for different categories
            colors = ['#28a745', '#ffc107', '#dc3545']  # Green, Yellow, Red
            
            labels = list(status_data.keys())
            values = list(status_data.values())
            
            bars = ax.bar(labels, values, color=colors[:len(labels)])
            
            # Add value labels on bars
            for bar, value in zip(bars, values):
                height = bar.get_height()
                ax.text(bar.get_x() + bar.get_width()/2., height,
                       f'{int(value)}', ha='center', va='bottom', fontsize=10)
            
            ax.set_title(f'{report_type} Status Chart')
            ax.set_ylabel('Count')
            
            # Set y-axis minimum to 0 to prevent negative values
            ax.set_ylim(bottom=0)
            
            # Add more space at the bottom for labels
            ax.margins(x=0.1)
            
            # Rotate labels if needed
            if len(max(labels, key=len)) > 8:
                plt.setp(ax.get_xticklabels(), rotation=45, ha='right', fontsize=10)
            else:
                plt.setp(ax.get_xticklabels(), fontsize=10)
            
            # Adjust layout
            self.status_figure.tight_layout(pad=1.5)
            self.status_canvas.draw()
            
            # Update scroll region for the chart
            self.update_chart_scroll_regions()
            
            print(f"✅ Updated status chart for {report_type}")
            
        except Exception as e:
            print(f"❌ Error updating status chart: {e}")
    
    def update_defectwise_chart(self, report_type, from_date, to_date, component_type):
        """Update the defectwise chart based on report type"""
        try:
            # Clear previous chart
            self.defect_figure.clear()
            
            # Get defectwise data
            defect_data = db_manager.get_defectwise_chart_data(
                report_type=report_type,
                from_date=from_date,
                to_date=to_date,
                component_type=component_type if component_type != "All" else None
            )
            
            if not defect_data:
                # Show empty chart message
                ax = self.defect_figure.add_subplot(111)
                ax.text(0.5, 0.5, 'No data available', ha='center', va='center', 
                       transform=ax.transAxes, fontsize=12)
                ax.set_title(f'{report_type} Defectwise Chart')
                self.defect_canvas.draw()
                self.update_chart_scroll_regions()
                return
            
            # Create bar chart
            ax = self.defect_figure.add_subplot(111)
            
            # Define colors for different defects - Enhanced with more color variations
            color_map = {
                # BF Defects - Distinct colors
                'Rust': '#dc3545',        # Red
                'Damage': '#fd7e14',      # Orange
                'Dent': '#6f42c1',       # Purple
                'High Head': '#198754',   # Green
                'Low Head': '#0dcaf0',    # Light Blue
                'Others': '#6c757d',      # Gray
                
                # OD Defects - Distinct colors
                'Damage on Ends': '#e83e8c',    # Pink
                'Damage on End': '#e83e8c',     # Alternative naming
                'Spherical': '#20c997',         # Teal
                'Spherical Mark': '#20c997',    # Alternative naming
                
                # Status-based colors
                'BF Inspected': '#0d6efd',      # Blue
                'BF Accepted': '#198754',       # Green
                'BF Rejected': '#dc3545',       # Red
                'OD Inspected': '#0dcaf0',      # Light Blue
                'OD Accepted': '#20c997',       # Teal
                'OD Rejected': '#fd7e14',       # Orange
                
                # Overall report combinations
                'Overall Inspected': '#495057', # Dark Gray
                'Overall Accepted': '#28a745',  # Success Green
                'Overall Rejected': '#dc3545',  # Danger Red
                
                # Additional defect variations
                'Flat Line': '#17a2b8',         # Info Blue
                'Surface Damage': '#ffc107',    # Warning Yellow
                'Crack': '#6610f2',             # Indigo
                'Scratch': '#e83e8c',           # Pink
                'Corrosion': '#fd7e14',         # Orange variant
                'Deformation': '#20c997',       # Teal variant
            }
            
            labels = list(defect_data.keys())
            values = list(defect_data.values())
            
            # Enhanced color assignment with fallback colors
            colors = []
            fallback_colors = ['#007bff', '#28a745', '#dc3545', '#ffc107', '#17a2b8', '#6f42c1', '#e83e8c', '#fd7e14', '#20c997', '#6c757d']
            
            for i, label in enumerate(labels):
                if label in color_map:
                    colors.append(color_map[label])
                else:
                    # Use fallback color instead of gray
                    fallback_color = fallback_colors[i % len(fallback_colors)]
                    colors.append(fallback_color)
                    print(f"⚠️ Using fallback color {fallback_color} for unmapped defect: {label}")
            
            print(f"🎨 Chart colors assigned: {dict(zip(labels, colors))}")
            
            bars = ax.bar(labels, values, color=colors)
            
            # Add value labels on bars
            for bar, value in zip(bars, values):
                height = bar.get_height()
                if height > 0:  # Only show label if value > 0
                    ax.text(bar.get_x() + bar.get_width()/2., height,
                           f'{int(value)}', ha='center', va='bottom', fontsize=10)
            
            ax.set_title(f'{report_type} Defectwise Chart')
            ax.set_ylabel('Count')
            
            # Set y-axis minimum to 0 to prevent negative values
            ax.set_ylim(bottom=0)
            
            # Add more space at the bottom for labels
            ax.margins(x=0.1)
            
            # Enhance bar appearance with borders
            for bar in bars:
                bar.set_edgecolor('black')
                bar.set_linewidth(0.5)
            
            # Rotate labels if needed - same as status chart
            if len(max(labels, key=len)) > 8:  # Only rotate if labels are long
                plt.setp(ax.get_xticklabels(), rotation=45, ha='right', fontsize=10)
            else:
                plt.setp(ax.get_xticklabels(), fontsize=10)
            
            # Adjust layout
            self.defect_figure.tight_layout(pad=1.5)
            self.defect_canvas.draw()
            
            # Update scroll region for the chart
            self.update_chart_scroll_regions()
            
            print(f"✅ Updated defectwise chart for {report_type}")
            
        except Exception as e:
            print(f"❌ Error updating defectwise chart: {e}")
    
    def save_charts(self):
        """Save both Status and Defectwise charts as images using structured folder system"""
        try:
            # Generate timestamp for unique filenames
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            report_type = self.report_type_var.get()
            component_type = self.component_type_var.get()
            
            # Use the new folder structure manager for chart paths
            try:
                from folder_structure_manager import get_chart_path
                
                # Save Status Chart
                status_filename = get_chart_path(report_type.lower(), "status_chart", component_type, timestamp)
                self.status_figure.savefig(status_filename, dpi=300, bbox_inches='tight')
                
                # Save Defectwise Chart
                defect_filename = get_chart_path(report_type.lower(), "defectwise_chart", component_type, timestamp)
                self.defect_figure.savefig(defect_filename, dpi=300, bbox_inches='tight')
                
                print(f"✅ Charts saved using structured folders:")
                print(f"   Status Chart: {status_filename}")
                print(f"   Defectwise Chart: {defect_filename}")
                
            except ImportError:
                # Fallback to original method if folder structure manager not available
                # Create plots directory if it doesn't exist
                plots_dir = "plots"
                if not os.path.exists(plots_dir):
                    os.makedirs(plots_dir)
                    print(f"✅ Created plots directory: {plots_dir}")
                
                # Save Status Chart
                status_filename = f"{plots_dir}/status_chart_{report_type}_{component_type}_{timestamp}.png"
                self.status_figure.savefig(status_filename, dpi=300, bbox_inches='tight')
                
                # Save Defectwise Chart
                defect_filename = f"{plots_dir}/defectwise_chart_{report_type}_{component_type}_{timestamp}.png"
                self.defect_figure.savefig(defect_filename, dpi=300, bbox_inches='tight')
                
                print(f"✅ Charts saved (fallback method):")
                print(f"   Status Chart: {status_filename}")
                print(f"   Defectwise Chart: {defect_filename}")
            
            messagebox.showinfo("Charts Saved", 
                               f"Charts saved successfully:\n\n"
                               f"Status Chart: {status_filename}\n"
                               f"Defectwise Chart: {defect_filename}")
            
        except Exception as e:
            print(f"❌ Error saving charts: {e}")
            messagebox.showerror("Save Error", f"Error saving charts: {e}")
    
    def export_to_excel(self):
        """Export current report data to Excel with proper formatting using structured folders"""
        try:
            if not self.current_report_data:
                messagebox.showwarning("No Data", "No data to export. Please generate a report first.")
                return
            
            # Get report details
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            report_type = self.report_type_var.get()
            component_type = self.component_type_var.get()
            
            # Use the new folder structure manager for Excel export path
            try:
                from folder_structure_manager import folder_manager
                
                # Map report types to folder names
                report_folder_map = {
                    "Overall": "overall",
                    "BigFace": "bigface", 
                    "OD": "od"
                }
                
                # Get the appropriate folder for this report type
                folder_name = report_folder_map.get(report_type, "all")
                
                # Create the Excel file path in the correct report folder
                if folder_name == "overall":
                    excel_folder = folder_manager.get_folder_path('diagnosis_reports', 'overall', 'overall_report')
                elif folder_name == "bigface":
                    excel_folder = folder_manager.get_folder_path('diagnosis_reports', 'bigface', 'bigface_report')
                elif folder_name == "od":
                    excel_folder = folder_manager.get_folder_path('diagnosis_reports', 'od', 'od_report')
                else:
                    excel_folder = folder_manager.get_folder_path('diagnosis_reports', 'all', 'all_report')
                
                # Ensure folder exists
                excel_folder.mkdir(parents=True, exist_ok=True)
                
                # Generate filename
                filename = excel_folder / f"{report_type}_Report_{component_type}_{timestamp}.xlsx"
                print(f"📁 EXCEL EXPORT: Using structured folder path: {filename}")
                
            except ImportError:
                # Fallback to original method if folder structure manager not available
                filename = f"{report_type}_Report_{component_type}_{timestamp}.xlsx"
                print(f"📁 EXCEL EXPORT: Using fallback path: {filename}")
            
            # Convert data to DataFrame
            df = pd.DataFrame(self.current_report_data)
            
            # Format columns based on report type
            report_type = self.report_type_var.get()
            columns_config = self.report_columns.get(report_type, self.report_columns["Overall"])
            
            # Create mapping of database fields to display names
            column_mapping = {col[1]: col[0] for col in columns_config}
            
            # Rename columns to display names
            df_export = df.rename(columns=column_mapping)
            
            # Select only the columns that are displayed in the table
            display_columns = [col[0] for col in columns_config]
            df_export = df_export[[col for col in display_columns if col in df_export.columns]]
            
            # Format specific columns
            if 'Acceptance Rate' in df_export.columns:
                df_export['Acceptance Rate'] = df_export['Acceptance Rate'].apply(
                    lambda x: f"{x}%" if pd.notnull(x) else "0%"
                )
            
            # Write to Excel with formatting
            with pd.ExcelWriter(filename, engine='openpyxl') as writer:
                df_export.to_excel(writer, index=False, sheet_name=f'{report_type} Report')
                
                # Get the workbook and worksheet
                workbook = writer.book
                worksheet = writer.sheets[f'{report_type} Report']
                
                # Auto-adjust column widths
                for column in worksheet.columns:
                    max_length = 0
                    column_letter = column[0].column_letter
                    for cell in column:
                        try:
                            if len(str(cell.value)) > max_length:
                                max_length = len(str(cell.value))
                        except:
                            pass
                    adjusted_width = min(max_length + 2, 20)
                    worksheet.column_dimensions[column_letter].width = adjusted_width
            
            print(f"✅ Data exported successfully: {filename}")
            
            # Show confirmation dialog asking if user wants to open the file
            open_file = messagebox.askyesno("Export Successful", 
                                           f"Data exported successfully:\n{filename}\n\n"
                                           f"Records exported: {len(df_export)}\n\n"
                                           f"Would you like to open the exported file?")
            
            if open_file:
                try:
                    import os
                    import subprocess
                    import platform
                    
                    # Open the file using the system's default application
                    if platform.system() == 'Windows':
                        os.startfile(str(filename))
                    elif platform.system() == 'Darwin':  # macOS
                        subprocess.call(['open', str(filename)])
                    else:  # Linux and others
                        subprocess.call(['xdg-open', str(filename)])
                    
                    print(f"📁 Opened exported file: {filename}")
                except Exception as open_error:
                    print(f"⚠️ Could not open file automatically: {open_error}")
                    messagebox.showwarning("File Open Error", 
                                         f"File exported successfully but could not be opened automatically.\n"
                                         f"Please navigate to: {filename}")
            
        except Exception as e:
            print(f"❌ Error exporting to Excel: {e}")
            messagebox.showerror("Export Error", f"Error exporting data: {e}")
    
    def generate_initial_report(self):
        """Generate initial report on tab load"""
        try:
            # Give the GUI time to initialize
            self.parent.after(100, self.generate_report)
        except Exception as e:
            print(f"❌ Error generating initial report: {e}") 