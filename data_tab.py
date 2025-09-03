"""
Data Tab for WelVision Application
Handles roller data management (CRUD operations)

This module provides a complete interface for managing roller information in the WelVision system.
It includes functionality for creating, reading, updating, and deleting (CRUD) roller records,
with validation, error handling, and database integration.

Key Features:
- Interactive form for roller data entry
- TreeView display for roller data visualization
- CRUD operation buttons with validation
- Mouse wheel scrolling support
- Double-click event handling for quick record loading
- Automatic database synchronization
- Super Admin roller specifications management
"""

import tkinter as tk
import tkinter.ttk as ttk
import tkinter.messagebox as messagebox

class DataTab:
    """
    Data Tab class for managing roller information in the WelVision application.
    
    This class creates and manages the UI components for roller data management,
    including input forms, data display tables, and CRUD operation buttons.
    
    Attributes:
        parent: The parent tkinter widget (typically a tab container)
        app: Reference to the main WelVision application instance
    """
    
    def __init__(self, parent, app_instance):
        """
        Initialize the Data Tab with parent widget and app instance.
        
        Args:
            parent: Parent tkinter widget where this tab will be placed
            app_instance: Reference to the main WelVision application
        """
        self.parent = parent
        self.app = app_instance
        self.setup_tab()
    
    def setup_tab(self):
        """
        Set up the complete UI layout for the data management tab.
        
        This method creates all the UI components including:
        - Scrollable main container
        - Super Admin roller specifications (if applicable)
        - Input form section for roller data entry
        - CRUD operation buttons
        - TreeView table for data display
        - Scrollbars and event bindings
        """
        # Create main container with scrollable capability
        main_container = tk.Frame(self.parent, bg="#0a2158")
        main_container.pack(fill=tk.BOTH, expand=True)
        
        # Create canvas and scrollbar for scrolling
        canvas = tk.Canvas(main_container, bg="#0a2158", highlightthickness=0)
        scrollbar = ttk.Scrollbar(main_container, orient="vertical", command=canvas.yview)
        scrollable_frame = tk.Frame(canvas, bg="#0a2158")
        
        # Configure scrollable frame to expand to canvas width
        def configure_scroll_region(event):
            canvas.configure(scrollregion=canvas.bbox("all"))
            canvas_width = event.width
            canvas.itemconfig(canvas_window, width=canvas_width)
        
        def configure_canvas(event):
            canvas.configure(scrollregion=canvas.bbox("all"))
        
        scrollable_frame.bind("<Configure>", configure_canvas)
        canvas.bind("<Configure>", configure_scroll_region)
        
        # Create window in canvas and store reference
        canvas_window = canvas.create_window((0, 0), window=scrollable_frame, anchor="nw")
        canvas.configure(yscrollcommand=scrollbar.set)
        
        # Pack canvas and scrollbar
        canvas.pack(side="left", fill="both", expand=True)
        scrollbar.pack(side="right", fill="y")
        
        # Enable mouse wheel scrolling
        def _on_mousewheel(event):
            canvas.yview_scroll(int(-1*(event.delta/120)), "units")
        
        def _bind_to_mousewheel(event):
            canvas.bind_all("<MouseWheel>", _on_mousewheel)
        
        def _unbind_from_mousewheel(event):
            canvas.unbind_all("<MouseWheel>")
        
        # Bind mouse wheel events
        canvas.bind('<Enter>', _bind_to_mousewheel)
        canvas.bind('<Leave>', _unbind_from_mousewheel)
        scrollable_frame.bind('<Enter>', _bind_to_mousewheel)
        scrollable_frame.bind('<Leave>', _unbind_from_mousewheel)
        
        # Use scrollable_frame as the data_container
        data_container = scrollable_frame
        
        # Title section
        title_label = tk.Label(data_container, text="Roller Data Management", 
                             font=("Arial", 18, "bold"), fg="white", bg="#0a2158")
        title_label.pack(pady=(20, 20))
        
        # Role-specific sections with RBAC
        try:
            from rbac_manager import get_rbac
            rbac = get_rbac()
            
            if rbac and rbac.can_modify_roller_limits():
                # Super Admin Global Limits Section
                self.create_global_limits_section(data_container)
                print("🔐 RBAC: Global limits section enabled for Super Admin")
            elif hasattr(self.app, 'current_role') and self.app.current_role in ["Admin", "User"]:
                # Admin and User Validation Information Section (read-only)
                self.create_admin_global_limits_info_section(data_container)
                print(f"🔐 RBAC: {self.app.current_role} limits info section enabled (read-only)")
            else:
                print(f"🔐 RBAC: Global limits section hidden for role: {getattr(self.app, 'current_role', 'Unknown')}")
        except Exception as e:
            print(f"⚠️ Error setting up Data tab RBAC: {e}")
            # Fallback to original logic
            if hasattr(self.app, 'current_role'):
                if self.app.current_role == "Super Admin":
                    self.create_global_limits_section(data_container)
                elif self.app.current_role in ["Admin", "User"]:
                    self.create_admin_global_limits_info_section(data_container)
        
        # Input section for roller data entry - Combined with head classification
        input_frame = tk.LabelFrame(data_container, text="Roller Information", 
                                  font=("Arial", 14, "bold"), fg="white", bg="#0a2158", bd=2)
        input_frame.pack(fill=tk.X, padx=20, pady=10)
        
        # Define all input fields for roller data including head classification
        fields = ["Roller Type", "Outer Diameter (mm)", "Dimple Diameter (mm)", "Small Diameter (mm)", "Length (mm)", "High Head (pixels)", "Down Head (pixels)"]
        self.app.data_entries = {}
        
        # Create input fields dynamically
        for i, field in enumerate(fields):
            # Individual frame for each field to maintain proper layout
            frame = tk.Frame(input_frame, bg="#0a2158")
            frame.pack(fill=tk.X, padx=10, pady=5)
            
            # Field label with consistent styling
            label = tk.Label(frame, text=field, font=("Arial", 12), 
                           fg="white", bg="#0a2158", width=18, anchor="w")
            label.pack(side=tk.LEFT, padx=5)
            
            # Input entry widget - text input for all fields
            entry = tk.Entry(frame, font=("Arial", 12), width=30)
            entry.pack(side=tk.LEFT, padx=5, fill=tk.X, expand=True)
            self.app.data_entries[field] = entry
        
        # Keep compatibility for head classification entries
        self.app.head_class_entries = {
            "High Head (pixels)": self.app.data_entries["High Head (pixels)"],
            "Down Head (pixels)": self.app.data_entries["Down Head (pixels)"]
        }
        
        # CRUD operation buttons section
        button_frame = tk.Frame(data_container, bg="#0a2158")
        button_frame.pack(fill=tk.X, padx=20, pady=10)
        
        # Create CRUD buttons with color-coded styling
        tk.Button(button_frame, text="Create", font=("Arial", 12, "bold"), 
                 bg="#28a745", fg="white", width=10, 
                 command=self.app.create_roller).pack(side=tk.LEFT, padx=5)
        tk.Button(button_frame, text="Read", font=("Arial", 12, "bold"), 
                 bg="#007bff", fg="white", width=10, 
                 command=self.app.read_roller).pack(side=tk.LEFT, padx=5)
        tk.Button(button_frame, text="Update", font=("Arial", 12, "bold"), 
                 bg="#ffc107", fg="white", width=10, 
                 command=self.app.update_roller).pack(side=tk.LEFT, padx=5)
        tk.Button(button_frame, text="Delete", font=("Arial", 12, "bold"), 
                 bg="#dc3545", fg="white", width=10, 
                 command=self.app.delete_roller).pack(side=tk.LEFT, padx=5)
        
        # Data display section with TreeView
        tree_frame = tk.LabelFrame(data_container, text="Roller Data", 
                                  font=("Arial", 14, "bold"), fg="white", bg="#0a2158", bd=2)
        tree_frame.pack(fill=tk.BOTH, expand=True, padx=20, pady=10)
        
        # TreeView widget for displaying roller data in tabular format (global limits system)
        self.app.tree = ttk.Treeview(tree_frame, columns=("ID", "Roller Type", "Outer Diameter", "Dimple Diameter", "Small Diameter", "Length", "High Head", "Down Head"), 
                                show="headings", height=10)
        
        # Configure column headings
        self.app.tree.heading("ID", text="ID")
        self.app.tree.heading("Roller Type", text="Roller Type")
        self.app.tree.heading("Outer Diameter", text="Outer Diameter (mm)")
        self.app.tree.heading("Dimple Diameter", text="Dimple Diameter (mm)")
        self.app.tree.heading("Small Diameter", text="Small Diameter (mm)")
        self.app.tree.heading("Length", text="Length (mm)")
        self.app.tree.heading("High Head", text="High Head (pixels)")
        self.app.tree.heading("Down Head", text="Down Head (pixels)")
        
        # Configure column widths for optimal display
        self.app.tree.column("ID", width=50)
        self.app.tree.column("Roller Type", width=120)
        self.app.tree.column("Outer Diameter", width=110)
        self.app.tree.column("Dimple Diameter", width=110)
        self.app.tree.column("Small Diameter", width=110)
        self.app.tree.column("Length", width=90)
        self.app.tree.column("High Head", width=110)
        self.app.tree.column("Down Head", width=110)
        
        # Pack TreeView with proper expansion settings
        self.app.tree.pack(side=tk.LEFT, fill=tk.BOTH, expand=True, padx=5, pady=5)
        
        # Vertical scrollbar for TreeView
        tree_scrollbar = ttk.Scrollbar(tree_frame, orient="vertical", command=self.app.tree.yview)
        tree_scrollbar.pack(side=tk.RIGHT, fill=tk.Y)
        self.app.tree.configure(yscrollcommand=tree_scrollbar.set)
        
        # Mouse wheel scrolling support for TreeView
        def _on_tree_mousewheel(event):
            """Handle mouse wheel scrolling for the data tree."""
            self.app.tree.yview_scroll(int(-1*(event.delta/120)), "units")
        
        # Multi-platform mouse wheel event bindings for TreeView
        self.app.tree.bind("<MouseWheel>", _on_tree_mousewheel)  # Windows
        self.app.tree.bind("<Button-4>", lambda e: self.app.tree.yview_scroll(-1, "units"))  # Linux scroll up
        self.app.tree.bind("<Button-5>", lambda e: self.app.tree.yview_scroll(1, "units"))   # Linux scroll down
        
        # Add double-click event binding for quick record loading
        self.app.tree.bind("<Double-1>", self.app.on_roller_double_click)
        
        # Make the tree widget focusable so it can receive mouse wheel events
        self.app.tree.focus_set()
        
        # Load initial data from database
        self.app.load_roller_data()

    def create_global_limits_section(self, parent):
        """
        Create the global limits management section for Super Admin.
        
        This section allows Super Admin to set global min/max limits for diameter, 
        thickness, and length that apply to ALL roller types.
        
        Args:
            parent: Parent widget where this section will be placed
        """
        # Main global limits frame
        limits_frame = tk.LabelFrame(parent, text="🌐 Global Roller Limits (Super Admin Only)", 
                                   font=("Arial", 14, "bold"), fg="white", bg="#0a2158", bd=2)
        limits_frame.pack(fill=tk.X, padx=20, pady=10)
        
        # Instructions label
        instructions_label = tk.Label(limits_frame, 
                                    text="Set minimum and maximum limits for ALL roller types to ensure quality standards",
                                    font=("Arial", 11, "bold"), fg="#ffc107", bg="#0a2158")
        instructions_label.pack(pady=5)
        
        # Current limits display
        current_limits_frame = tk.Frame(limits_frame, bg="#0a2158")
        current_limits_frame.pack(fill=tk.X, padx=10, pady=5)
        
        tk.Label(current_limits_frame, text="Current Machine range:", font=("Arial", 12, "bold"), 
                fg="white", bg="#0a2158").pack(side=tk.LEFT, padx=5)
        
        self.current_limits_label = tk.Label(current_limits_frame, text="Loading...", 
                                           font=("Arial", 10), fg="lightgray", bg="#0a2158")
        self.current_limits_label.pack(side=tk.LEFT, padx=10)
        
        # Refresh button
        tk.Button(current_limits_frame, text="🔄 Refresh", font=("Arial", 10, "bold"),
                 bg="#17a2b8", fg="white", command=self.load_current_global_limits).pack(side=tk.RIGHT, padx=5)
        
        # Global limits input frame
        limits_input_frame = tk.Frame(limits_frame, bg="#0a2158")
        limits_input_frame.pack(fill=tk.X, padx=10, pady=10)
        
        # Create input fields for global limits
        min_fields = [
            ("Min Outer Diameter (mm):", "min_outer_diameter"),
            ("Min Dimple Diameter (mm):", "min_dimple_diameter"),
            ("Min Small Diameter (mm):", "min_small_diameter"),
            ("Min Length (mm):", "min_length")
        ]
        
        max_fields = [
            ("Max Outer Diameter (mm):", "max_outer_diameter"),
            ("Max Dimple Diameter (mm):", "max_dimple_diameter"),
            ("Max Small Diameter (mm):", "max_small_diameter"),
            ("Max Length (mm):", "max_length")
        ]
        
        self.global_limits_entries = {}
        
        # Create two rows - Min values on top, Max values on bottom
        min_row_frame = tk.Frame(limits_input_frame, bg="#0a2158")
        min_row_frame.pack(fill=tk.X, pady=2)
        
        max_row_frame = tk.Frame(limits_input_frame, bg="#0a2158")
        max_row_frame.pack(fill=tk.X, pady=2)
        
        # Create Min value fields (top row)
        for label_text, field_key in min_fields:
            col_frame = tk.Frame(min_row_frame, bg="#0a2158")
            col_frame.pack(side=tk.LEFT, fill=tk.X, expand=True, padx=5)
            
            # Label
            tk.Label(col_frame, text=label_text, font=("Arial", 10, "bold"), 
                    fg="#28a745", bg="#0a2158").pack(anchor="w")
            
            # Entry
            entry = tk.Entry(col_frame, font=("Arial", 10), width=12)
            entry.pack(fill=tk.X, pady=2)
            self.global_limits_entries[field_key] = entry
        
        # Create Max value fields (bottom row)
        for label_text, field_key in max_fields:
            col_frame = tk.Frame(max_row_frame, bg="#0a2158")
            col_frame.pack(side=tk.LEFT, fill=tk.X, expand=True, padx=5)
            
            # Label
            tk.Label(col_frame, text=label_text, font=("Arial", 10, "bold"), 
                    fg="#dc3545", bg="#0a2158").pack(anchor="w")
            
            # Entry
            entry = tk.Entry(col_frame, font=("Arial", 10), width=12)
            entry.pack(fill=tk.X, pady=2)
            self.global_limits_entries[field_key] = entry
        
        # Warning message
        warning_label = tk.Label(limits_frame, 
                               text="⚠️ These limits will apply to ALL roller types. Admin users cannot create rollers outside these ranges.",
                               font=("Arial", 10, "bold"), fg="#ff6b6b", bg="#0a2158", wraplength=600)
        warning_label.pack(pady=5)
        
        # Action buttons frame
        action_frame = tk.Frame(limits_frame, bg="#0a2158")
        action_frame.pack(fill=tk.X, padx=10, pady=10)
        
        tk.Button(action_frame, text="💾 Save Machine range", font=("Arial", 11, "bold"),
                 bg="#28a745", fg="white", command=self.save_global_limits).pack(side=tk.LEFT, padx=5)
        
        tk.Button(action_frame, text="📋 Load Current", font=("Arial", 11, "bold"),
                 bg="#007bff", fg="white", command=self.load_current_global_limits).pack(side=tk.LEFT, padx=5)
        
        tk.Button(action_frame, text="🗑️ Clear Fields", font=("Arial", 11, "bold"),
                 bg="#6c757d", fg="white", command=self.clear_global_limits).pack(side=tk.LEFT, padx=5)
        
        # Load initial data
        self.load_current_global_limits()



    def load_current_global_limits(self):
        """Load current global limits from database and display them."""
        try:
            from database import db_manager
            limits = db_manager.get_global_limits()
            
            if limits:
                # Update current limits display
                limits_text = (f"OD: {limits.get('min_outer_diameter', 0)}-{limits.get('max_outer_diameter', 0)}mm, "
                             f"DD: {limits.get('min_dimple_diameter', 0)}-{limits.get('max_dimple_diameter', 0)}mm, "
                             f"SD: {limits.get('min_small_diameter', 0)}-{limits.get('max_small_diameter', 0)}mm, "
                             f"L: {limits.get('min_length', 0)}-{limits.get('max_length', 0)}mm")
                self.current_limits_label.config(text=limits_text, fg="#28a745")
                
                # Fill input fields with current values
                if hasattr(self, 'global_limits_entries'):
                    # Outer diameter
                    self.global_limits_entries['min_outer_diameter'].delete(0, tk.END)
                    self.global_limits_entries['min_outer_diameter'].insert(0, str(limits.get('min_outer_diameter', 0)))
                    
                    self.global_limits_entries['max_outer_diameter'].delete(0, tk.END)
                    self.global_limits_entries['max_outer_diameter'].insert(0, str(limits.get('max_outer_diameter', 0)))
                    
                    # Dimple diameter
                    self.global_limits_entries['min_dimple_diameter'].delete(0, tk.END)
                    self.global_limits_entries['min_dimple_diameter'].insert(0, str(limits.get('min_dimple_diameter', 0)))
                    
                    self.global_limits_entries['max_dimple_diameter'].delete(0, tk.END)
                    self.global_limits_entries['max_dimple_diameter'].insert(0, str(limits.get('max_dimple_diameter', 0)))
                    
                    # Small diameter
                    self.global_limits_entries['min_small_diameter'].delete(0, tk.END)
                    self.global_limits_entries['min_small_diameter'].insert(0, str(limits.get('min_small_diameter', 0)))
                    
                    self.global_limits_entries['max_small_diameter'].delete(0, tk.END)
                    self.global_limits_entries['max_small_diameter'].insert(0, str(limits.get('max_small_diameter', 0)))
                    
                    # Length
                    self.global_limits_entries['min_length'].delete(0, tk.END)
                    self.global_limits_entries['min_length'].insert(0, str(limits.get('min_length', 0)))
                    
                    self.global_limits_entries['max_length'].delete(0, tk.END)
                    self.global_limits_entries['max_length'].insert(0, str(limits.get('max_length', 0)))
                
                print(f"✅ Loaded global limits: {limits_text}")
            else:
                # No limits set
                self.current_limits_label.config(text="No Machine range set", fg="#ffc107")
                print("⚠️ No global limits found in database")
                
        except Exception as e:
            print(f"Error loading global limits: {e}")
            self.current_limits_label.config(text="Error loading limits", fg="#dc3545")

    def save_global_limits(self):
        """Save global limits to database with RBAC enforcement."""
        try:
            # RBAC check - only Super Admin can modify global limits
            from rbac_manager import get_rbac
            rbac = get_rbac()
            
            if not rbac or not rbac.can_modify_roller_limits():
                rbac.log_access_attempt("Save Global Limits", False) if rbac else None
                messagebox.showerror("Access Denied", 
                    "Global roller limits modification is restricted to Super Admin only.\n\n"
                    f"Your role: {getattr(self.app, 'current_role', 'Unknown')}\n"
                    "Required: Super Admin privileges\n\n"
                    "Contact your administrator for access.")
                return
            
            rbac.log_access_attempt("Save Global Limits", True)
            
            # Get values from entries
            min_outer_diameter = self.global_limits_entries['min_outer_diameter'].get().strip()
            max_outer_diameter = self.global_limits_entries['max_outer_diameter'].get().strip()
            min_dimple_diameter = self.global_limits_entries['min_dimple_diameter'].get().strip()
            max_dimple_diameter = self.global_limits_entries['max_dimple_diameter'].get().strip()
            min_small_diameter = self.global_limits_entries['min_small_diameter'].get().strip()
            max_small_diameter = self.global_limits_entries['max_small_diameter'].get().strip()
            min_length = self.global_limits_entries['min_length'].get().strip()
            max_length = self.global_limits_entries['max_length'].get().strip()
            
            # Validate inputs
            if not all([min_outer_diameter, max_outer_diameter, min_dimple_diameter, max_dimple_diameter, 
                       min_small_diameter, max_small_diameter, min_length, max_length]):
                messagebox.showwarning("Warning", "Please fill in all global limit fields")
                return
            
            try:
                min_outer_diameter = float(min_outer_diameter)
                max_outer_diameter = float(max_outer_diameter)
                min_dimple_diameter = float(min_dimple_diameter)
                max_dimple_diameter = float(max_dimple_diameter)
                min_small_diameter = float(min_small_diameter)
                max_small_diameter = float(max_small_diameter)
                min_length = float(min_length)
                max_length = float(max_length)
            except ValueError:
                messagebox.showerror("Error", "Please enter valid numeric values")
                return
            
            if any(val <= 0 for val in [min_outer_diameter, max_outer_diameter, min_dimple_diameter, max_dimple_diameter, 
                                       min_small_diameter, max_small_diameter, min_length, max_length]):
                messagebox.showerror("Error", "All values must be greater than 0")
                return
            
            # Validate min <= max for each dimension
            if min_outer_diameter > max_outer_diameter:
                messagebox.showerror("Error", "Minimum outer diameter cannot be greater than maximum outer diameter")
                return
            if min_dimple_diameter > max_dimple_diameter:
                messagebox.showerror("Error", "Minimum dimple diameter cannot be greater than maximum dimple diameter")
                return
            if min_small_diameter > max_small_diameter:
                messagebox.showerror("Error", "Minimum small diameter cannot be greater than maximum small diameter")
                return
            if min_length > max_length:
                messagebox.showerror("Error", "Minimum length cannot be greater than maximum length")
                return
            
            # Confirm with user
            confirm_message = (f"Set Machine range for ALL Roller Types?\n\n"
                             f"Outer Diameter: {min_outer_diameter} - {max_outer_diameter} mm\n"
                             f"Dimple Diameter: {min_dimple_diameter} - {max_dimple_diameter} mm\n"
                             f"Small Diameter: {min_small_diameter} - {max_small_diameter} mm\n"
                             f"Length: {min_length} - {max_length} mm\n\n"
                             f"This will affect all Admin users when creating rollers.")
            
            if not messagebox.askyesno("Confirm Machine range", confirm_message):
                return
            
            # Prepare global limits data
            limits_data = {
                'min_outer_diameter': min_outer_diameter,
                'max_outer_diameter': max_outer_diameter,
                'min_dimple_diameter': min_dimple_diameter,
                'max_dimple_diameter': max_dimple_diameter,
                'min_small_diameter': min_small_diameter,
                'max_small_diameter': max_small_diameter,
                'min_length': min_length,
                'max_length': max_length,
                'updated_by': getattr(self.app, 'current_user', 'SYSTEM')
            }
            
            # Save to database
            from database import db_manager
            success = db_manager.save_global_limits(limits_data)
            
            if success:
                messagebox.showinfo("Success", "Machine range saved successfully!")
                self.load_current_global_limits()  # Refresh display
                print(f"✅ Global limits saved by {limits_data['updated_by']}")
            else:
                messagebox.showerror("Error", "Failed to save Machine range")
                
        except Exception as e:
            print(f"Error saving global limits: {e}")
            messagebox.showerror("Error", f"Failed to save Machine range: {e}")

    def clear_global_limits(self):
        """Clear all global limits input fields with RBAC enforcement."""
        try:
            # RBAC check - only Super Admin can modify global limits
            from rbac_manager import get_rbac
            rbac = get_rbac()
            
            if not rbac or not rbac.can_modify_roller_limits():
                rbac.log_access_attempt("Clear Global Limits", False) if rbac else None
                messagebox.showerror("Access Denied", 
                    "Global roller limits modification is restricted to Super Admin only.\n\n"
                    f"Your role: {getattr(self.app, 'current_role', 'Unknown')}\n"
                    "Required: Super Admin privileges")
                return
            
            rbac.log_access_attempt("Clear Global Limits", True)
            
            if hasattr(self, 'global_limits_entries'):
                for entry in self.global_limits_entries.values():
                    entry.delete(0, tk.END)
        except Exception as e:
            print(f"⚠️ Error in clear global limits RBAC: {e}")
            # Fallback for emergency access
            if hasattr(self, 'global_limits_entries') and getattr(self.app, 'current_role', None) == "Super Admin":
                for entry in self.global_limits_entries.values():
                    entry.delete(0, tk.END)

    def create_admin_global_limits_info_section(self, parent):
        """
        Create the global limits information section for Admin and User roles.
        
        This section shows users the current global limits that apply 
        when creating new roller types.
        
        Args:
            parent: Parent widget where this section will be placed
        """
        # Main info frame
        info_frame = tk.LabelFrame(parent, text="🌐 Global Roller Limits (View Only)", 
                                  font=("Arial", 14, "bold"), fg="white", bg="#0a2158", bd=2)
        info_frame.pack(fill=tk.X, padx=20, pady=10)
        
        # Instructions label
        instructions_label = tk.Label(info_frame, 
                                    text="Machine range apply to ALL users. Only Super Admin can modify these limits.",
                                    font=("Arial", 11, "bold"), fg="#ffc107", bg="#0a2158")
        instructions_label.pack(pady=5)
        
        # Current global limits display
        current_limits_frame = tk.Frame(info_frame, bg="#0a2158")
        current_limits_frame.pack(fill=tk.X, padx=10, pady=5)
        
        tk.Label(current_limits_frame, text="Current Machine range:", font=("Arial", 12, "bold"), 
                fg="white", bg="#0a2158").pack(side=tk.LEFT, padx=5)
        
        self.admin_current_limits_label = tk.Label(current_limits_frame, text="Loading...", 
                                                 font=("Arial", 10), fg="lightgray", bg="#0a2158")
        self.admin_current_limits_label.pack(side=tk.LEFT, padx=10)
        
        # Refresh button
        tk.Button(current_limits_frame, text="🔄 Refresh", font=("Arial", 10, "bold"),
                 bg="#17a2b8", fg="white", command=self.load_admin_global_limits).pack(side=tk.RIGHT, padx=5)
        
        # Global limits display frame
        self.admin_limits_display_frame = tk.Frame(info_frame, bg="#0a2158")
        self.admin_limits_display_frame.pack(fill=tk.X, padx=10, pady=10)
        
        # Load and display initial data
        self.load_admin_global_limits()

    def load_admin_global_limits(self):
        """Load and display global limits for admin users."""
        try:
            from database import db_manager
            limits = db_manager.get_global_limits()
            
            # Clear existing display
            for widget in self.admin_limits_display_frame.winfo_children():
                widget.destroy()
            
            if limits:
                # Update current limits display
                limits_text = (f"OD: {limits.get('min_outer_diameter', 0)}-{limits.get('max_outer_diameter', 0)}mm, "
                             f"DD: {limits.get('min_dimple_diameter', 0)}-{limits.get('max_dimple_diameter', 0)}mm, "
                             f"SD: {limits.get('min_small_diameter', 0)}-{limits.get('max_small_diameter', 0)}mm, "
                             f"L: {limits.get('min_length', 0)}-{limits.get('max_length', 0)}mm")
                self.admin_current_limits_label.config(text=limits_text, fg="#28a745")
                
                # Create detailed limits display
                title_label = tk.Label(self.admin_limits_display_frame, 
                                     text="Machine range for ALL Roller Types",
                                     font=("Arial", 12, "bold"), fg="white", bg="#0a2158")
                title_label.pack(pady=(0, 10))
                
                # Create grid for limits
                limits_grid = tk.Frame(self.admin_limits_display_frame, bg="#0a2158")
                limits_grid.pack(fill=tk.X)
                
                # Headers
                tk.Label(limits_grid, text="Dimension", font=("Arial", 11, "bold"), 
                        fg="white", bg="#0a2158", width=15).grid(row=0, column=0, padx=5, pady=2)
                tk.Label(limits_grid, text="Minimum", font=("Arial", 11, "bold"), 
                        fg="white", bg="#0a2158", width=12).grid(row=0, column=1, padx=5, pady=2)
                tk.Label(limits_grid, text="Maximum", font=("Arial", 11, "bold"), 
                        fg="white", bg="#0a2158", width=12).grid(row=0, column=2, padx=5, pady=2)
                tk.Label(limits_grid, text="Valid Range", font=("Arial", 11, "bold"), 
                        fg="white", bg="#0a2158", width=20).grid(row=0, column=3, padx=5, pady=2)
                
                # Outer Diameter row
                tk.Label(limits_grid, text="Outer Diameter (mm)", font=("Arial", 10), 
                        fg="lightgray", bg="#0a2158").grid(row=1, column=0, padx=5, pady=2)
                tk.Label(limits_grid, text=f"{limits.get('min_outer_diameter', 0)}", font=("Arial", 10), 
                        fg="#28a745", bg="#0a2158").grid(row=1, column=1, padx=5, pady=2)
                tk.Label(limits_grid, text=f"{limits.get('max_outer_diameter', 0)}", font=("Arial", 10), 
                        fg="#dc3545", bg="#0a2158").grid(row=1, column=2, padx=5, pady=2)
                tk.Label(limits_grid, text=f"{limits.get('min_outer_diameter', 0)} - {limits.get('max_outer_diameter', 0)} mm", 
                        font=("Arial", 10, "bold"), fg="#ffc107", bg="#0a2158").grid(row=1, column=3, padx=5, pady=2)
                
                # Dimple Diameter row
                tk.Label(limits_grid, text="Dimple Diameter (mm)", font=("Arial", 10), 
                        fg="lightgray", bg="#0a2158").grid(row=2, column=0, padx=5, pady=2)
                tk.Label(limits_grid, text=f"{limits.get('min_dimple_diameter', 0)}", font=("Arial", 10), 
                        fg="#28a745", bg="#0a2158").grid(row=2, column=1, padx=5, pady=2)
                tk.Label(limits_grid, text=f"{limits.get('max_dimple_diameter', 0)}", font=("Arial", 10), 
                        fg="#dc3545", bg="#0a2158").grid(row=2, column=2, padx=5, pady=2)
                tk.Label(limits_grid, text=f"{limits.get('min_dimple_diameter', 0)} - {limits.get('max_dimple_diameter', 0)} mm", 
                        font=("Arial", 10, "bold"), fg="#ffc107", bg="#0a2158").grid(row=2, column=3, padx=5, pady=2)
                
                # Small Diameter row
                tk.Label(limits_grid, text="Small Diameter (mm)", font=("Arial", 10), 
                        fg="lightgray", bg="#0a2158").grid(row=3, column=0, padx=5, pady=2)
                tk.Label(limits_grid, text=f"{limits.get('min_small_diameter', 0)}", font=("Arial", 10), 
                        fg="#28a745", bg="#0a2158").grid(row=3, column=1, padx=5, pady=2)
                tk.Label(limits_grid, text=f"{limits.get('max_small_diameter', 0)}", font=("Arial", 10), 
                        fg="#dc3545", bg="#0a2158").grid(row=3, column=2, padx=5, pady=2)
                tk.Label(limits_grid, text=f"{limits.get('min_small_diameter', 0)} - {limits.get('max_small_diameter', 0)} mm", 
                        font=("Arial", 10, "bold"), fg="#ffc107", bg="#0a2158").grid(row=3, column=3, padx=5, pady=2)
                
                # Length row
                tk.Label(limits_grid, text="Length (mm)", font=("Arial", 10), 
                        fg="lightgray", bg="#0a2158").grid(row=4, column=0, padx=5, pady=2)
                tk.Label(limits_grid, text=f"{limits.get('min_length', 0)}", font=("Arial", 10), 
                        fg="#28a745", bg="#0a2158").grid(row=4, column=1, padx=5, pady=2)
                tk.Label(limits_grid, text=f"{limits.get('max_length', 0)}", font=("Arial", 10), 
                        fg="#dc3545", bg="#0a2158").grid(row=4, column=2, padx=5, pady=2)
                tk.Label(limits_grid, text=f"{limits.get('min_length', 0)} - {limits.get('max_length', 0)} mm", 
                        font=("Arial", 10, "bold"), fg="#ffc107", bg="#0a2158").grid(row=4, column=3, padx=5, pady=2)
                
                # Warning message
                warning_label = tk.Label(self.admin_limits_display_frame, 
                                       text="⚠️ ALL users (including Super Admin) must create rollers within these global ranges or they will be rejected",
                                       font=("Arial", 10, "bold"), fg="#ff6b6b", bg="#0a2158", wraplength=600)
                warning_label.pack(pady=(15, 5))
                
                # Last updated info
                if limits.get('updated_at') and limits.get('updated_by'):
                    updated_info = tk.Label(self.admin_limits_display_frame, 
                                          text=f"Last updated: {limits['updated_at']} by {limits['updated_by']}",
                                          font=("Arial", 9), fg="#b0c4de", bg="#0a2158")
                    updated_info.pack(pady=2)
                
                print(f"✅ Displayed global limits for admin: {limits_text}")
            else:
                # No global limits found
                self.admin_current_limits_label.config(text="No Machine range set", fg="#ffc107")
                no_limits_label = tk.Label(self.admin_limits_display_frame, 
                                        text="No Machine range have been set by Super Admin\n\n"
                                             "✅ You can create rollers without global restrictions\n"
                                             "Contact Super Admin to set Machine range if needed",
                                        font=("Arial", 11), fg="#28a745", bg="#0a2158", justify=tk.CENTER)
                no_limits_label.pack(pady=20)
                print("⚠️ No global limits found for admin display")
                
        except Exception as e:
            print(f"Error loading admin global limits: {e}")
            self.admin_current_limits_label.config(text="Error loading limits", fg="#dc3545")
            error_label = tk.Label(self.admin_limits_display_frame, 
                                 text=f"Error loading Machine range: {e}",
                                 font=("Arial", 11), fg="#dc3545", bg="#0a2158")
            error_label.pack(pady=20)

    def load_admin_roller_types(self):
        """Load available roller types for admin validation info."""
        try:
            # Get roller types from database
            from database import db_manager
            roller_types = db_manager.get_all_roller_types()
            
            if roller_types:
                self.admin_roller_type_combo['values'] = roller_types
                print(f"✅ Loaded {len(roller_types)} roller types for admin validation info")
            else:
                self.admin_roller_type_combo['values'] = []
                print("⚠️ No roller types found for admin validation info")
                
        except Exception as e:
            print(f"Error loading roller types for admin: {e}")
            # Fallback with sample data
            self.admin_roller_type_combo['values'] = ["RT-6300", "RT63", "RT630", "32310", "4TN1248"]

    def on_admin_roller_type_selected(self, event=None):
        """Handle admin roller type selection and display specifications."""
        selected_type = self.admin_roller_type_var.get()
        if selected_type:
            self.display_admin_specifications(selected_type)

    def display_admin_specifications(self, roller_type):
        """Display specifications for the selected roller type to admin."""
        try:
            # Clear existing display
            for widget in self.admin_specs_display_frame.winfo_children():
                widget.destroy()
            
            # Get specifications from database
            from database import db_manager
            specs = db_manager.get_roller_specifications(roller_type)
            
            if specs:
                # Create specifications display
                title_label = tk.Label(self.admin_specs_display_frame, 
                                     text=f"Specifications for '{roller_type}'",
                                     font=("Arial", 12, "bold"), fg="white", bg="#0a2158")
                title_label.pack(pady=(0, 10))
                
                # Create grid for specifications
                specs_grid = tk.Frame(self.admin_specs_display_frame, bg="#0a2158")
                specs_grid.pack(fill=tk.X)
                
                # Headers
                tk.Label(specs_grid, text="Dimension", font=("Arial", 11, "bold"), 
                        fg="white", bg="#0a2158", width=12).grid(row=0, column=0, padx=5, pady=2)
                tk.Label(specs_grid, text="Minimum", font=("Arial", 11, "bold"), 
                        fg="white", bg="#0a2158", width=12).grid(row=0, column=1, padx=5, pady=2)
                tk.Label(specs_grid, text="Maximum", font=("Arial", 11, "bold"), 
                        fg="white", bg="#0a2158", width=12).grid(row=0, column=2, padx=5, pady=2)
                tk.Label(specs_grid, text="Valid Range", font=("Arial", 11, "bold"), 
                        fg="white", bg="#0a2158", width=20).grid(row=0, column=3, padx=5, pady=2)
                
                # Diameter row
                tk.Label(specs_grid, text="Diameter (mm)", font=("Arial", 10), 
                        fg="lightgray", bg="#0a2158").grid(row=1, column=0, padx=5, pady=2)
                tk.Label(specs_grid, text=f"{specs['min_diameter']}", font=("Arial", 10), 
                        fg="#28a745", bg="#0a2158").grid(row=1, column=1, padx=5, pady=2)
                tk.Label(specs_grid, text=f"{specs['max_diameter']}", font=("Arial", 10), 
                        fg="#dc3545", bg="#0a2158").grid(row=1, column=2, padx=5, pady=2)
                tk.Label(specs_grid, text=f"{specs['min_diameter']} - {specs['max_diameter']} mm", 
                        font=("Arial", 10, "bold"), fg="#ffc107", bg="#0a2158").grid(row=1, column=3, padx=5, pady=2)
                
                # Thickness row
                tk.Label(specs_grid, text="Thickness (mm)", font=("Arial", 10), 
                        fg="lightgray", bg="#0a2158").grid(row=2, column=0, padx=5, pady=2)
                tk.Label(specs_grid, text=f"{specs['min_thickness']}", font=("Arial", 10), 
                        fg="#28a745", bg="#0a2158").grid(row=2, column=1, padx=5, pady=2)
                tk.Label(specs_grid, text=f"{specs['max_thickness']}", font=("Arial", 10), 
                        fg="#dc3545", bg="#0a2158").grid(row=2, column=2, padx=5, pady=2)
                tk.Label(specs_grid, text=f"{specs['min_thickness']} - {specs['max_thickness']} mm", 
                        font=("Arial", 10, "bold"), fg="#ffc107", bg="#0a2158").grid(row=2, column=3, padx=5, pady=2)
                
                # Length row
                tk.Label(specs_grid, text="Length (mm)", font=("Arial", 10), 
                        fg="lightgray", bg="#0a2158").grid(row=3, column=0, padx=5, pady=2)
                tk.Label(specs_grid, text=f"{specs['min_length']}", font=("Arial", 10), 
                        fg="#28a745", bg="#0a2158").grid(row=3, column=1, padx=5, pady=2)
                tk.Label(specs_grid, text=f"{specs['max_length']}", font=("Arial", 10), 
                        fg="#dc3545", bg="#0a2158").grid(row=3, column=2, padx=5, pady=2)
                tk.Label(specs_grid, text=f"{specs['min_length']} - {specs['max_length']} mm", 
                        font=("Arial", 10, "bold"), fg="#ffc107", bg="#0a2158").grid(row=3, column=3, padx=5, pady=2)
                
                # Warning message
                warning_label = tk.Label(self.admin_specs_display_frame, 
                                       text="⚠️ Your roller entries must fall within these ranges or they will be rejected",
                                       font=("Arial", 10, "bold"), fg="#ff6b6b", bg="#0a2158", wraplength=600)
                warning_label.pack(pady=(15, 5))
                
                print(f"✅ Displayed specifications for {roller_type} to admin")
            else:
                # No specifications found
                no_specs_label = tk.Label(self.admin_specs_display_frame, 
                                        text=f"No specifications found for '{roller_type}'\n\n"
                                             "✅ You can create rollers of this type without restrictions",
                                        font=("Arial", 11), fg="#28a745", bg="#0a2158", justify=tk.CENTER)
                no_specs_label.pack(pady=20)
                print(f"⚠️ No specifications found for {roller_type}")
                
        except Exception as e:
            print(f"Error displaying admin specifications: {e}")
            error_label = tk.Label(self.admin_specs_display_frame, 
                                 text=f"Error loading specifications: {e}",
                                 font=("Arial", 11), fg="#dc3545", bg="#0a2158")
            error_label.pack(pady=20)
    
    def load_head_classification_settings(self):
        """Load head classification settings from the HeadClassifier."""
        try:
            # Import here to avoid circular imports
            from head_classification import HeadClassifier
            
            classifier = HeadClassifier()
            config = classifier.get_current_config()
            
            # Update the UI fields
            self.app.head_class_entries["High Head (pixels)"].delete(0, tk.END)
            self.app.head_class_entries["High Head (pixels)"].insert(0, str(config['min_mm']))
            
            self.app.head_class_entries["Down Head (pixels)"].delete(0, tk.END)
            self.app.head_class_entries["Down Head (pixels)"].insert(0, str(config['max_mm']))
            
            # Update roller info if available
            if config['roller_type'] and config['roller_diameter']:
                self.app.data_entries["Roller Type"].delete(0, tk.END)
                self.app.data_entries["Roller Type"].insert(0, config['roller_type'])
                
                self.app.data_entries["Diameter (mm)"].delete(0, tk.END)
                self.app.data_entries["Diameter (mm)"].insert(0, str(config['roller_diameter']))
            
            messagebox.showinfo("Success", "Head classification settings loaded successfully!")
            
        except Exception as e:
            messagebox.showerror("Error", f"Failed to load head classification settings: {str(e)}")
    
    def save_head_classification_settings(self):
        """Save head classification settings to the HeadClassifier."""
        try:
            # Import here to avoid circular imports
            from head_classification import HeadClassifier
            
            # Get values from UI
            min_mm_str = self.app.head_class_entries["High Head (pixels)"].get().strip()
            max_mm_str = self.app.head_class_entries["Down Head (pixels)"].get().strip()
            roller_type = self.app.data_entries["Roller Type"].get().strip()
            diameter_str = self.app.data_entries["Diameter (mm)"].get().strip()
            
            # Validate inputs
            if not min_mm_str or not max_mm_str:
                messagebox.showerror("Error", "Please enter both minimum and maximum distance values.")
                return
            
            try:
                min_mm = float(min_mm_str)
                max_mm = float(max_mm_str)
                diameter = float(diameter_str) if diameter_str else 0.0
            except ValueError:
                messagebox.showerror("Error", "Please enter valid numerical values.")
                return
            
            # Validate threshold logic
            if min_mm < 0 or max_mm < 0:
                messagebox.showerror("Error", "Distance values cannot be negative.")
                return
            
            if min_mm >= max_mm:
                messagebox.showerror("Error", "Minimum distance must be less than maximum distance.")
                return
            
            # Create classifier and update settings
            classifier = HeadClassifier()
            classifier.update_thresholds(min_mm, max_mm)
            
            if roller_type and diameter > 0:
                classifier.update_roller_info(roller_type, diameter)
            
            # Notify inference tab to reload head classification if active
            try:
                if hasattr(self.app, 'inference_tab') and hasattr(self.app.inference_tab, 'head_classifier'):
                    if self.app.inference_tab.head_classifier is not None:
                        self.app.inference_tab.head_classifier.reload_config()
                        print("🔄 Live head classification updated with new settings")
            except Exception as e:
                print(f"⚠️ Could not update live head classification: {e}")
            
            messagebox.showinfo("Success", 
                              f"Head classification settings saved successfully!\n"
                              f"High Head: {min_mm} mm\n"
                              f"Down Head: {max_mm} mm\n"
                              f"Roller: {roller_type} ({diameter} mm)\n\n"
                              f"✅ Live processing updated!")
            
        except Exception as e:
            messagebox.showerror("Error", f"Failed to save head classification settings: {str(e)}")
    

    

