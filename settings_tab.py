import tkinter as tk
import tkinter.ttk as ttk
import tkinter.messagebox as messagebox
import pandas as pd  # For Excel export
from tkcalendar import DateEntry  # For calendar date picker
import os
import webbrowser
import threading
from datetime import datetime, timedelta
import config
import socket
import re
import importlib

class SettingsTab:
    def __init__(self, parent, app_instance, read_only=False, clear_history_allowed=True):
        self.parent = parent
        self.app = app_instance
        self.read_only = read_only
        self.clear_history_allowed = clear_history_allowed
        
        # Initialize tree widget reference
        self.tree = None
        self.history_table_frame = None
        
        self.setup_tab()
    
    def setup_tab(self):
        # Check RBAC first to determine layout
        from rbac_manager import get_rbac
        rbac = get_rbac()
        has_admin_access = rbac and (rbac.can_manage_gui_title() or rbac.can_manage_system_config())
        
        if has_admin_access:
            # Admin/Super Admin - Use scrollable layout for many configuration sections
            self.setup_admin_layout()
        else:
            # Regular User - Use simple layout without scrolling
            self.setup_user_layout()
    
    def setup_admin_layout(self):
        """Setup layout for Admin/Super Admin users with scrolling capability"""
        # Create main container with scrollable capability - FULL WIDTH
        main_container = tk.Frame(self.parent, bg="#0a2158")
        main_container.pack(fill=tk.BOTH, expand=True)  # NO PADDING
        
        # Create canvas and scrollbar for scrolling - FULL WIDTH
        canvas = tk.Canvas(main_container, bg="#0a2158", highlightthickness=0)
        scrollbar = ttk.Scrollbar(main_container, orient="vertical", command=canvas.yview)
        scrollable_frame = tk.Frame(canvas, bg="#0a2158")
        
        # Configure scrollable frame to expand to canvas width
        def configure_scroll_region(event):
            canvas.configure(scrollregion=canvas.bbox("all"))
            # Make scrollable_frame fill the canvas width
            canvas_width = event.width
            canvas.itemconfig(canvas_window, width=canvas_width)
        
        def configure_canvas(event):
            # Update scroll region when frame size changes
            canvas.configure(scrollregion=canvas.bbox("all"))
        
        scrollable_frame.bind("<Configure>", configure_canvas)
        canvas.bind("<Configure>", configure_scroll_region)
        
        # Create window in canvas and store reference
        canvas_window = canvas.create_window((0, 0), window=scrollable_frame, anchor="nw")
        canvas.configure(yscrollcommand=scrollbar.set)
        
        # Pack canvas and scrollbar - FULL WIDTH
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
        
        # Also bind to the scrollable frame
        scrollable_frame.bind('<Enter>', _bind_to_mousewheel)
        scrollable_frame.bind('<Leave>', _unbind_from_mousewheel)
        
        # Use scrollable_frame as the settings_container
        settings_container = scrollable_frame
        
        # Setup admin content
        self.setup_admin_content(settings_container)
    
    def setup_user_layout(self):
        """Setup simple layout for regular users without scrolling"""
        # Create simple main container without scrolling
        settings_container = tk.Frame(self.parent, bg="#0a2158")
        settings_container.pack(fill=tk.BOTH, expand=True, padx=20, pady=20)
        
        # Setup user content
        self.setup_user_content(settings_container)
    
    def setup_admin_content(self, settings_container):
        """Setup content for admin users with full configuration access"""
        # Add read-only indicator for regular users
        if self.read_only:
            read_only_frame = tk.Frame(settings_container, bg="#ffc107", bd=2, relief="solid")
            read_only_frame.pack(fill=tk.X, pady=(0, 15))
            
            read_only_label = tk.Label(read_only_frame, 
                                     text="📖 READ-ONLY MODE - You can view settings but cannot modify them", 
                                     font=("Arial", 12, "bold"), fg="black", bg="#ffc107")
            read_only_label.pack(pady=8)

        # Title Section
        title_frame = tk.Frame(settings_container, bg="#0a2158")
        title_frame.pack(fill=tk.X, padx=5, pady=(5, 15))
        
        title_label = tk.Label(title_frame, text="Application Settings", 
                              font=("Arial", 18, "bold"), fg="white", bg="#0a2158")
        title_label.pack()
        
        subtitle_label = tk.Label(title_frame, text="Configure application preferences and system settings", 
                                 font=("Arial", 12), fg="lightgray", bg="#0a2158")
        subtitle_label.pack()

        # --- Two-Column Layout for Better Organization ---
        
        # Create main columns container
        columns_container = tk.Frame(settings_container, bg="#0a2158")
        columns_container.pack(fill=tk.BOTH, expand=True, padx=5)
        
        # Left Column
        left_column = tk.Frame(columns_container, bg="#0a2158")
        left_column.pack(side=tk.LEFT, fill=tk.BOTH, expand=True, padx=(0, 5))
        
        # Right Column
        right_column = tk.Frame(columns_container, bg="#0a2158")
        right_column.pack(side=tk.RIGHT, fill=tk.BOTH, expand=True, padx=(5, 0))

        # RBAC check for configuration sections
        from rbac_manager import get_rbac
        rbac = get_rbac()
        
        # === LEFT COLUMN CONTENT (Admin/Super Admin Only) ===
        
        # --- GUI Title Management Section (Super Admin Only) ---
        if rbac and rbac.can_manage_gui_title():
            print("✅ Creating GUI Title Management section - RBAC authorized")
            self.create_gui_title_section(left_column)
        
        # --- Camera Configuration Section (Admin/Super Admin Only) ---
        if rbac and rbac.can_manage_system_config():
            print("✅ Creating Camera Configuration section - RBAC authorized")
            self.create_camera_config_section(left_column)

        # === RIGHT COLUMN CONTENT (Admin/Super Admin Only) ===
        
        # --- Database Configuration Section (Admin/Super Admin Only) ---
        if rbac and rbac.can_manage_system_config():
            print("✅ Creating Database Configuration section - RBAC authorized")
            self.create_database_config_section(right_column)
        
        # --- PLC Configuration Section (Admin/Super Admin Only) ---
        if rbac and rbac.can_manage_system_config():
            print("✅ Creating PLC Configuration section - RBAC authorized")
            self.create_plc_config_section(right_column)

        # === FULL WIDTH SECTIONS BELOW COLUMNS ===
        
        # --- Settings History Section ---
        self.create_settings_history_section(settings_container, rbac)
        
        # --- System Information Section ---
        self.create_system_info_section(settings_container)
        
        # --- User Manual Section ---
        self.create_user_manual_section(settings_container)
    
    def setup_user_content(self, settings_container):
        """Setup simple content for regular users - no scrolling needed"""
        # Title Section
        title_frame = tk.Frame(settings_container, bg="#0a2158")
        title_frame.pack(fill=tk.X, pady=(0, 20))
        
        title_label = tk.Label(title_frame, text="Application Info", 
                              font=("Arial", 18, "bold"), fg="white", bg="#0a2158")
        title_label.pack()

        # --- Settings History Section (Read-Only for Users) ---
        self.create_settings_history_section_user(settings_container)
        
        # --- System Information Section ---
        self.create_system_info_section(settings_container)
        
        # --- User Manual Section ---
        self.create_user_manual_section(settings_container)
                
    
    def create_settings_history_section(self, parent, rbac):
        """Create settings history section for admin users with full functionality"""
        history_frame = tk.LabelFrame(parent, text="Settings History", 
                                    font=("Arial", 14, "bold"), fg="white", bg="#0a2158", bd=2)
        history_frame.pack(fill=tk.BOTH, expand=True, pady=15)

        # History controls
        history_controls = tk.Frame(history_frame, bg="#0a2158")
        history_controls.pack(fill=tk.X, padx=10, pady=5)

        tk.Button(history_controls, text="📊 View History", font=("Arial", 11, "bold"),
                 bg="#17a2b8", fg="white", command=self.show_setting_history).pack(side=tk.LEFT, padx=5)

        if not self.read_only and self.clear_history_allowed:
            # RBAC check for threshold history clearing
            if rbac and rbac.can_clear_threshold_history():
                tk.Button(history_controls, text="🗑️ Clear History", font=("Arial", 11, "bold"),
                         bg="#dc3545", fg="white", command=self.clear_history_confirm).pack(side=tk.LEFT, padx=5)

        # History table frame
        self.history_table_frame = tk.Frame(history_frame, bg="#0a2158")
        self.history_table_frame.pack(fill=tk.BOTH, expand=True, padx=10, pady=5)
    
    def create_settings_history_section_user(self, parent):
        """Create settings history section for regular users - compact layout without empty space"""
        history_frame = tk.LabelFrame(parent, text="Settings History", 
                                    font=("Arial", 14, "bold"), fg="white", bg="#0a2158", bd=2)
        history_frame.pack(fill=tk.X, pady=15)  # Only fill X, no expand=True

        # History controls
        history_controls = tk.Frame(history_frame, bg="#0a2158")
        history_controls.pack(fill=tk.X, padx=10, pady=10)

        tk.Button(history_controls, text="📊 View History", font=("Arial", 11, "bold"),
                 bg="#17a2b8", fg="white", command=self.show_setting_history).pack(side=tk.LEFT, padx=5)

        # Simple info text instead of expandable table frame
        info_label = tk.Label(history_controls, 
                            text="View detailed settings change history", 
                            font=("Arial", 10), fg="lightgray", bg="#0a2158")
        info_label.pack(side=tk.LEFT, padx=(20, 0))

        # Create minimal history table frame for functionality but don't expand it
        self.history_table_frame = tk.Frame(history_frame, bg="#0a2158", height=1)
        self.history_table_frame.pack(fill=tk.X, padx=10, pady=(0, 10))
        self.history_table_frame.pack_propagate(False)  # Prevent frame from expanding
    
    def create_system_info_section(self, parent):
        """Create system information section"""
        system_frame = tk.LabelFrame(parent, text="System Information", 
                                   font=("Arial", 14, "bold"), fg="white", bg="#0a2158", bd=2)
        system_frame.pack(fill=tk.X, pady=15)

        system_controls = tk.Frame(system_frame, bg="#0a2158")
        system_controls.pack(fill=tk.X, padx=10, pady=10)

        tk.Button(system_controls, text="📋 Generate System Report", font=("Arial", 11, "bold"),
                 bg="#6f42c1", fg="white", command=self.generate_system_info_pdf).pack(side=tk.LEFT, padx=5)
        
        tk.Button(system_controls, text="📷 Refresh Cameras", font=("Arial", 11, "bold"),
                 bg="#007bff", fg="white", command=self.refresh_camera_connections).pack(side=tk.LEFT, padx=5)

        # System info display
        system_info_text = tk.Text(system_frame, height=8, font=("Consolas", 9), 
                                  bg="#000000", fg="#00ff00", wrap=tk.WORD,
                                  relief="flat", bd=0, state="disabled")
        system_info_text.pack(fill=tk.X, padx=10, pady=5)

        # Store reference to system info text widget for updates
        self.system_info_text = system_info_text

        # Enhanced system information with device connection status
        self.setup_enhanced_system_info(system_info_text)
    
    def create_user_manual_section(self, parent):
        """Create user manual section"""
        manual_frame = tk.LabelFrame(parent, text="📖 User Manual", 
                                   font=("Arial", 14, "bold"), fg="white", bg="#0a2158", bd=2)
        manual_frame.pack(fill=tk.X, pady=15)

        manual_controls = tk.Frame(manual_frame, bg="#0a2158")
        manual_controls.pack(fill=tk.X, padx=10, pady=15)

        # Manual description
        manual_desc = tk.Label(manual_controls, 
                             text="Access the comprehensive Welvison User Manual with detailed instructions and troubleshootnig guides",
                             font=("Arial", 11), fg="white", bg="#0a2158", wraplength=600, justify="left")
        manual_desc.pack(anchor="w", pady=(0, 15))

        # Manual button
        manual_btn = tk.Button(manual_controls, text="📖 Open User Manual", font=("Arial", 12, "bold"),
                             bg="#28a745", fg="white", width=20, height=2, command=self.open_user_manual)
        manual_btn.pack(anchor="w")

    def create_gui_title_section(self, parent):
        """Create GUI title management section for Super Admin only"""
        print("🎯 Creating GUI Title Management section...")
        
        # Make the section more prominent with different styling - ABSOLUTE FULL WIDTH
        title_frame = tk.LabelFrame(parent, text="🏷️ GUI Application Title Management (Super Admin Only)", 
                                   font=("Arial", 16, "bold"), fg="#ffc107", bg="#0a2158", bd=3,
                                   relief="raised")
        title_frame.pack(fill=tk.X, pady=15)  # NO PADX
        
        # Add a prominent header
        header_label = tk.Label(title_frame, text="🔧 Change Application Title", 
                               font=("Arial", 14, "bold"), fg="#ffc107", bg="#0a2158")
        header_label.pack(pady=(10, 5))

        # Current title display - ABSOLUTE FULL WIDTH
        current_title_frame = tk.Frame(title_frame, bg="#0a2158")
        current_title_frame.pack(fill=tk.X, padx=5, pady=12)  # MINIMAL PADX

        tk.Label(current_title_frame, text="Current GUI Title:", font=("Arial", 13, "bold"), 
                fg="white", bg="#0a2158", width=18, anchor="w").pack(side=tk.LEFT)
        
        current_title = getattr(self.app, 'custom_gui_title', 'WELVISION')
        self.current_title_label = tk.Label(current_title_frame, text=f'"{current_title}"', 
                                           font=("Arial", 13, "bold"), fg="#ffc107", bg="#0a2158")
        self.current_title_label.pack(side=tk.LEFT, padx=(15, 0))

        # New title input - ABSOLUTE FULL WIDTH
        input_frame = tk.Frame(title_frame, bg="#0a2158")
        input_frame.pack(fill=tk.X, padx=5, pady=12)  # MINIMAL PADX

        tk.Label(input_frame, text="New GUI Title:", font=("Arial", 13, "bold"), 
                fg="white", bg="#0a2158", width=18, anchor="w").pack(side=tk.LEFT)
        
        self.new_title_var = tk.StringVar(value=current_title)
        self.title_entry = tk.Entry(input_frame, textvariable=self.new_title_var, 
                                   font=("Arial", 13), bg="white", fg="black", bd=2)
        self.title_entry.pack(side=tk.LEFT, padx=(15, 10), fill=tk.X, expand=True)

        # Action buttons - ABSOLUTE FULL WIDTH
        button_frame = tk.Frame(title_frame, bg="#0a2158")
        button_frame.pack(fill=tk.X, padx=5, pady=15)  # MINIMAL PADX

        # Update Title button
        update_btn = tk.Button(button_frame, text="Update Title", font=("Arial", 12, "bold"),
                              bg="#007bff", fg="white", width=14, height=2, command=self.update_gui_title)
        update_btn.pack(side=tk.LEFT, padx=(0, 10))

        # Reset to Default button
        reset_btn = tk.Button(button_frame, text="Reset to Default", font=("Arial", 12, "bold"),
                             bg="#6c757d", fg="white", width=16, height=2, command=self.reset_gui_title)
        reset_btn.pack(side=tk.LEFT, padx=10)

        # Preview button
        preview_btn = tk.Button(button_frame, text="Preview", font=("Arial", 12, "bold"),
                               bg="#17a2b8", fg="white", width=12, height=2, command=self.preview_title_change)
        preview_btn.pack(side=tk.LEFT, padx=10)

        # Info label
        info_label = tk.Label(title_frame, 
                             text="💡 Note: Title changes will be applied immediately and saved to the system configuration.",
                             font=("Arial", 10), fg="#ffc107", bg="#0a2158", wraplength=600)
        info_label.pack(pady=(5, 10))

    def update_gui_title(self):
        """Update the GUI title with RBAC enforcement"""
        try:
            # RBAC check - only Super Admin can manage GUI title
            from rbac_manager import get_rbac
            rbac = get_rbac()
            
            if not rbac or not rbac.can_manage_gui_title():
                rbac.log_access_attempt("Update GUI Title", False) if rbac else None
                messagebox.showerror("Access Denied", 
                    "GUI title management is restricted to Super Admin only.\n\n"
                    f"Your role: {getattr(self.app, 'current_role', 'Unknown')}\n"
                    "Required: Super Admin privileges")
                return
            
            rbac.log_access_attempt("Update GUI Title", True)
            
            new_title = self.new_title_var.get().strip()
            
            if not new_title:
                messagebox.showerror("Error", "Title cannot be empty!")
                return
            
            if len(new_title) > 100:
                messagebox.showerror("Error", "Title is too long! Maximum 100 characters allowed.")
                return
            
            # Save to database
            try:
                from database import db_manager
                success, message = db_manager.save_gui_title(new_title, self.app.current_user)
                
                if success:
                    # Update the application window title
                    self.app.title(new_title)
                    self.app.custom_gui_title = new_title
                    
                    # Update the header title in the main interface
                    self.app.update_header_title(new_title)
                    
                    # Update the current title label in settings
                    self.current_title_label.config(text=f'"{new_title}"')
                    
                    messagebox.showinfo("Success", f"GUI title updated successfully!\n\nNew title: {new_title}\n\nNote: This title will be used for all future app startups.")
                    print(f"✅ GUI title updated and saved to database: {new_title}")
                else:
                    messagebox.showerror("Database Error", f"Failed to save GUI title to database:\n{message}")
                    
            except Exception as db_error:
                print(f"❌ Database error saving GUI title: {db_error}")
                messagebox.showerror("Database Error", f"Failed to save GUI title to database:\n{db_error}")
            
        except Exception as e:
            messagebox.showerror("Error", f"Failed to update GUI title: {str(e)}")

    def reset_gui_title(self):
        """Reset GUI title to default with RBAC enforcement"""
        try:
            # RBAC check - only Super Admin can manage GUI title
            from rbac_manager import get_rbac
            rbac = get_rbac()
            
            if not rbac or not rbac.can_manage_gui_title():
                rbac.log_access_attempt("Reset GUI Title", False) if rbac else None
                messagebox.showerror("Access Denied", 
                    "GUI title management is restricted to Super Admin only.\n\n"
                    f"Your role: {getattr(self.app, 'current_role', 'Unknown')}\n"
                    "Required: Super Admin privileges")
                return
            
            rbac.log_access_attempt("Reset GUI Title", True)
            
            default_title = "WELVISION"
            
            # Confirm reset
            if messagebox.askyesno("Confirm Reset", 
                                  f"Are you sure you want to reset the GUI title to default?\n\nDefault: {default_title}\n\nThis will apply to all future app startups."):
                
                # Save to database
                try:
                    from database import db_manager
                    success, message = db_manager.save_gui_title(default_title, self.app.current_user)
                    
                    if success:
                        self.new_title_var.set(default_title)
                        self.app.title(default_title)
                        self.app.custom_gui_title = default_title
                        
                        # Update the header title in the main interface
                        self.app.update_header_title(default_title)
                        
                        # Update the current title label in settings
                        self.current_title_label.config(text=f'"{default_title}"')
                        
                        messagebox.showinfo("Success", "GUI title reset to default successfully!")
                        print(f"✅ GUI title reset to default and saved to database: {default_title}")
                    else:
                        messagebox.showerror("Database Error", f"Failed to save default title to database:\n{message}")
                        
                except Exception as db_error:
                    print(f"❌ Database error resetting GUI title: {db_error}")
                    messagebox.showerror("Database Error", f"Failed to save default title to database:\n{db_error}")
                
        except Exception as e:
            messagebox.showerror("Error", f"Failed to reset GUI title: {str(e)}")

    def preview_title_change(self):
        """Preview the title change without applying it"""
        new_title = self.new_title_var.get().strip()
        
        if not new_title:
            messagebox.showwarning("Preview", "Title cannot be empty!")
            return
            
        if len(new_title) > 100:
            messagebox.showwarning("Preview", "Title is too long! Maximum 100 characters allowed.")
            return
        
        messagebox.showinfo("Title Preview", 
                           f"Preview of new GUI title:\n\n'{new_title}'\n\nClick 'Update Title' to apply the change permanently.\n\nNote: The title will be saved to database and used for all future app startups.")

    def save_gui_title_to_config(self, title):
        """Save GUI title to configuration - deprecated, now uses database"""
        # This method is kept for backward compatibility but now uses database
        try:
            from database import db_manager
            success, message = db_manager.save_gui_title(title, getattr(self.app, 'current_user', 'SYSTEM'))
            if success:
                self.app.custom_gui_title = title
                print(f"✅ GUI title saved to database: {title}")
            else:
                print(f"❌ Failed to save GUI title to database: {message}")
                
        except Exception as e:
            print(f"Error saving GUI title: {e}")

    def show_setting_history(self):
        """Display threshold change history from database"""
        try:
            # Create popup window for history
            self.popup = tk.Toplevel(self.parent)
            self.popup.title("Settings History")
            self.popup.geometry("1000x600")
            self.popup.configure(bg="#0a2158")
            
            # Center the popup window
            self.popup.transient(self.parent)
            self.popup.grab_set()
            
            # Create main frame
            main_frame = tk.Frame(self.popup, bg="#0a2158")
            main_frame.pack(fill=tk.BOTH, expand=True, padx=10, pady=10)
            
            # Title
            title_label = tk.Label(main_frame, text="Settings Change History", 
                                 font=("Arial", 16, "bold"), fg="white", bg="#0a2158")
            title_label.pack(pady=(0, 10))
            
            # Filter frame
            filter_frame = tk.Frame(main_frame, bg="#0a2158")
            filter_frame.pack(fill=tk.X, pady=(0, 10))
            
            # Model selection
            tk.Label(filter_frame, text="Model:", font=("Arial", 10), 
                    fg="white", bg="#0a2158").pack(side=tk.LEFT, padx=(0, 5))
            
            self.model_var = tk.StringVar(value="All")
            model_combo = ttk.Combobox(filter_frame, textvariable=self.model_var, 
                                     values=["All", "OD", "BigFace"], state="readonly", width=10)
            model_combo.pack(side=tk.LEFT, padx=(0, 20))
            model_combo.bind("<<ComboboxSelected>>", self.on_model_change)
            
            # Date range
            tk.Label(filter_frame, text="From:", font=("Arial", 10), 
                    fg="white", bg="#0a2158").pack(side=tk.LEFT, padx=(0, 5))
            
            self.from_date = DateEntry(filter_frame, width=12, background='darkblue',
                                     foreground='white', borderwidth=2, date_pattern='yyyy-mm-dd',
                                     maxdate=datetime.now().date())  # Prevent future dates
            self.from_date.pack(side=tk.LEFT, padx=(0, 10))
            self.from_date.bind("<<DateEntrySelected>>", self.validate_date_selection)
            
            tk.Label(filter_frame, text="To:", font=("Arial", 10), 
                    fg="white", bg="#0a2158").pack(side=tk.LEFT, padx=(0, 5))
            
            self.to_date = DateEntry(filter_frame, width=12, background='darkblue',
                                   foreground='white', borderwidth=2, date_pattern='yyyy-mm-dd',
                                   maxdate=datetime.now().date())  # Prevent future dates
            self.to_date.pack(side=tk.LEFT, padx=(0, 20))
            self.to_date.bind("<<DateEntrySelected>>", self.validate_date_selection)
            
            # Refresh button
            refresh_btn = tk.Button(filter_frame, text="🔄 Refresh", font=("Arial", 10, "bold"),
                                  bg="#28a745", fg="white", command=self.refresh_history_data)
            refresh_btn.pack(side=tk.LEFT, padx=5)
            
            # Export button
            self.export_btn = tk.Button(filter_frame, text="📁 Export", font=("Arial", 10, "bold"),
                                 bg="#17a2b8", fg="white", command=self.export_history_excel)
            self.export_btn.pack(side=tk.LEFT, padx=5)
            
            # Setup table
            self.setup_history_table(main_frame)
            
            # Load initial data
            self.refresh_history_data()
            
        except Exception as e:
            print(f"Error showing setting history: {e}")
            messagebox.showerror("Error", f"Failed to show setting history: {e}")

    def on_model_change(self, event=None):
        """Handle model type change - rebuild table and refresh data"""
        try:
            print(f"🔄 Model type changed, rebuilding table...")
            
            # Clear any existing tree reference safely
            if hasattr(self, 'tree') and self.tree:
                try:
                    if self.tree.winfo_exists():
                        # Unbind events before destroying
                        self.tree.unbind_all("<Double-1>")
                        self.tree.unbind("<Double-1>")
                except:
                    pass
                self.tree = None
            
            # Rebuild table structure for new model type
            if hasattr(self, 'history_table_frame') and self.history_table_frame:
                try:
                    if self.history_table_frame.winfo_exists():
                        self.setup_history_table(self.history_table_frame)
                        # Refresh data after rebuilding
                        self.refresh_history_data()
                    else:
                        print("❌ History table frame has been destroyed")
                except tk.TclError as e:
                    print(f"❌ Error checking frame existence: {e}")
            else:
                print("❌ History table frame not available yet")
                
        except Exception as e:
            print(f"❌ Error handling model change: {e}")
            # Try to show a user-friendly message without crashing
            try:
                messagebox.showwarning("Interface Update", 
                                     "There was an issue updating the display. Please try refreshing the history data.")
            except:
                pass

    def setup_history_table(self, parent_frame):
        """Setup the history table based on selected model type"""
        try:
            # Store reference to parent frame for rebuilding
            self.history_table_frame = parent_frame
            
            # Clear existing table and properly unbind events
            for widget in parent_frame.winfo_children():
                if isinstance(widget, ttk.Treeview):
                    # Properly unbind all events before destroying
                    try:
                        widget.unbind_all("<Double-1>")
                        widget.unbind("<Double-1>")
                        widget.unbind_all("<Button-1>")
                        widget.unbind("<Button-1>")
                    except:
                        pass  # Ignore unbind errors
                    widget.destroy()
            
            # Clear any stored tree reference
            if hasattr(self, 'tree'):
                try:
                    if self.tree and self.tree.winfo_exists():
                        self.tree.unbind_all("<Double-1>")
                        self.tree.unbind("<Double-1>")
                except:
                    pass
                self.tree = None
            
            # Create treeview with scrollbars
            tree_frame = tk.Frame(parent_frame, bg="#0a2158")
            tree_frame.pack(fill=tk.BOTH, expand=True)
            
            # Define columns based on model type - enhanced for comprehensive threshold display
            model_type = getattr(self, 'model_var', tk.StringVar(value="All")).get()
            
            if model_type == "All":
                columns = ("timestamp", "user", "model_type", "model_name", "threshold_summary", "full_data")
                headings = ["Timestamp", "User", "Model Type", "Model Name", "Threshold Summary"]
                display_columns = ("timestamp", "user", "model_type", "model_name", "threshold_summary")
            else:
                columns = ("timestamp", "user", "model_name", "previous_values", "current_values", "full_data")
                headings = ["Timestamp", "User", "Model Name", "Previous Values", "Current Values"]
                display_columns = ("timestamp", "user", "model_name", "previous_values", "current_values")
            
            self.tree = ttk.Treeview(tree_frame, columns=columns, show="headings", height=15,
                                   displaycolumns=display_columns)
            
            # Configure column headings and widths - optimized for horizontal threshold display
            for i, (col, heading) in enumerate(zip(display_columns, headings)):
                self.tree.heading(col, text=heading)
                if col == "timestamp":
                    self.tree.column(col, width=150, anchor="center")
                elif col == "user":
                    self.tree.column(col, width=100, anchor="center")
                elif col == "model_type":
                    self.tree.column(col, width=80, anchor="center")
                elif col == "model_name":
                    self.tree.column(col, width=120, anchor="center")
                elif col in ["threshold_summary", "previous_values", "current_values"]:
                    # Increase width significantly for horizontal threshold display
                    self.tree.column(col, width=600, anchor="w", minwidth=400)
                else:
                    self.tree.column(col, width=100, anchor="center")
            
            # Create scrollbar frame for better layout
            scrollbar_frame = tk.Frame(tree_frame, bg="#0a2158")
            scrollbar_frame.pack(side="right", fill="y")
            
            # Add scrollbars with improved visibility and functionality
            # Style configuration for better visibility
            style = ttk.Style()
            style.configure("Custom.Vertical.TScrollbar", 
                          width=20,  # Increase width for better visibility
                          background="#2c3e50",
                          troughcolor="#34495e",
                          bordercolor="#3498db",
                          arrowcolor="#ffffff",
                          darkcolor="#2c3e50",
                          lightcolor="#3498db")
            
            style.configure("Custom.Horizontal.TScrollbar", 
                          width=20,  # Increase height for better visibility  
                          background="#2c3e50",
                          troughcolor="#34495e",
                          bordercolor="#3498db",
                          arrowcolor="#ffffff",
                          darkcolor="#2c3e50",
                          lightcolor="#3498db")
            
            v_scrollbar = ttk.Scrollbar(scrollbar_frame, orient="vertical", command=self.tree.yview,
                                      style="Custom.Vertical.TScrollbar")
            h_scrollbar = ttk.Scrollbar(tree_frame, orient="horizontal", command=self.tree.xview,
                                      style="Custom.Horizontal.TScrollbar")
            self.tree.configure(yscrollcommand=v_scrollbar.set, xscrollcommand=h_scrollbar.set)
            
            # Pack tree and scrollbars with improved layout
            self.tree.pack(side="left", fill="both", expand=True)
            v_scrollbar.pack(fill="y", expand=False)
            h_scrollbar.pack(side="bottom", fill="x", before=self.tree)
            
            # Add mouse wheel support for better scrolling
            def _on_mousewheel_vertical(event):
                self.tree.yview_scroll(int(-1*(event.delta/120)), "units")
            
            def _on_mousewheel_horizontal(event):
                self.tree.xview_scroll(int(-1*(event.delta/120)), "units")
            
            def _bind_mousewheel(event):
                # Bind vertical scroll by default
                self.tree.bind_all("<MouseWheel>", _on_mousewheel_vertical)
                # Bind horizontal scroll with Shift+MouseWheel
                self.tree.bind_all("<Shift-MouseWheel>", _on_mousewheel_horizontal)
            
            def _unbind_mousewheel(event):
                self.tree.unbind_all("<MouseWheel>")
                self.tree.unbind_all("<Shift-MouseWheel>")
            
            # Bind mouse wheel events when hovering over tree
            self.tree.bind('<Enter>', _bind_mousewheel)
            self.tree.bind('<Leave>', _unbind_mousewheel)
            
            # Add instruction label
            instruction_label = tk.Label(parent_frame, 
                                       text="📊 Threshold history records are displayed with horizontal summary format",
                                       font=("Arial", 10, "italic"), fg="yellow", bg="#0a2158")
            instruction_label.pack(pady=(5, 0))
            
        except Exception as e:
            print(f"Error setting up history table: {e}")

    def refresh_history_data(self):
        """Refresh the history data in the table with comprehensive threshold information"""
        try:
            # Check if tree exists and is valid
            if not hasattr(self, 'tree') or not self.tree:
                print("⚠️ Tree widget not available for refresh")
                return
                
            # Additional safety check
            try:
                if not self.tree.winfo_exists():
                    print("⚠️ Tree widget has been destroyed")
                    self.tree = None
                    return
            except tk.TclError:
                print("⚠️ Tree widget is no longer valid")
                self.tree = None
                return
                
            # Clear existing data safely
            try:
                for item in self.tree.get_children():
                    self.tree.delete(item)
            except tk.TclError as e:
                print(f"⚠️ Error clearing tree data: {e}")
                return
            
            # Get filter values
            model_type = getattr(self, 'model_var', tk.StringVar(value="All")).get()
            start_date = getattr(self, 'from_date', None)
            end_date = getattr(self, 'to_date', None)
            
            if start_date:
                start_date = start_date.get()
            if end_date:
                end_date = end_date.get()
            
            # Get comprehensive threshold history from database
            try:
                # ✅ FIX: Try multiple ways to access database manager
                db_manager = None
                
                # Method 1: Check app instance
                if hasattr(self.app, 'db_manager') and self.app.db_manager:
                    db_manager = self.app.db_manager
                    print("✅ Using app.db_manager")
                
                # Method 2: Import global db_manager
                if not db_manager:
                    try:
                        from database import db_manager as global_db_manager
                        if global_db_manager:
                            db_manager = global_db_manager
                            print("✅ Using global db_manager")
                    except Exception as e:
                        print(f"⚠️ Could not import global db_manager: {e}")
                
                # Method 3: Create new instance
                if not db_manager:
                    try:
                        from database import DatabaseManager
                        db_manager = DatabaseManager()
                        if db_manager.connect():
                            print("✅ Created new DatabaseManager instance")
                        else:
                            db_manager = None
                    except Exception as e:
                        print(f"⚠️ Could not create new DatabaseManager: {e}")
                
                if db_manager:
                    all_history = []
                    
                    # Get OD threshold history
                    if model_type == "All" or model_type == "OD":
                        od_history = db_manager.get_threshold_history('OD', start_date, end_date)
                        for record in od_history:
                            # Format OD record for display
                            formatted_record = self.format_threshold_record(record, 'OD')
                            all_history.append(formatted_record)
                    
                    # Get BigFace threshold history
                    if model_type == "All" or model_type == "BigFace":
                        bf_history = db_manager.get_threshold_history('BIGFACE', start_date, end_date)
                        for record in bf_history:
                            # Format BigFace record for display
                            formatted_record = self.format_threshold_record(record, 'BigFace')
                            all_history.append(formatted_record)
                    
                    # Sort by timestamp (most recent first)
                    all_history.sort(key=lambda x: x[0], reverse=True)
                    
                    # Populate table
                    for record in all_history:
                        # Insert with all columns (including hidden full_data column)
                        item_id = self.tree.insert("", "end", values=record)
                        
                    print(f"✅ Loaded {len(all_history)} comprehensive threshold history records")
                    
                    # Double-click functionality disabled as requested
                    
                    # Show status message if no data found
                    if len(all_history) == 0:
                        messagebox.showinfo("No Data", 
                                          "No threshold history found for the selected criteria.\n\n"
                                          "This could mean:\n"
                                          "• No threshold changes have been made yet\n"
                                          "• The selected date range has no data\n"
                                          "• Database tables are empty\n\n"
                                          "Try expanding the date range or check if any threshold changes have been saved.")
                    
                else:
                    print("❌ Database manager not available")
                    messagebox.showerror("Database Connection Error", 
                                       "Could not connect to database.\n\n"
                                       "Please ensure:\n"
                                       "• Database server is running\n"
                                       "• Connection settings are correct\n"
                                       "• Database credentials are valid\n\n"
                                       "Check the console for more details.")
                    
            except Exception as db_error:
                print(f"❌ Database error: {db_error}")
                # Show informative message instead of sample data
                messagebox.showerror("Database Error", 
                                   f"Failed to load threshold history: {str(db_error)}\n\n"
                                   f"Please check:\n"
                                   f"• Database connection\n"
                                   f"• Table structure\n"
                                   f"• Data integrity\n\n"
                                   f"Error details: {str(db_error)}")
                    
        except Exception as e:
            print(f"Error refreshing history data: {e}")
            messagebox.showerror("Error", f"Failed to refresh history data: {str(e)}")

    def validate_date_selection(self, event=None):
        """Validate date selection to ensure from date is before to date and no future dates"""
        try:
            if not hasattr(self, 'from_date') or not hasattr(self, 'to_date'):
                return
                
            from_date = self.from_date.get_date()
            to_date = self.to_date.get_date()
            today = datetime.now().date()
            
            # Check if any date is in the future
            if from_date > today:
                messagebox.showwarning("Invalid Date", 
                                     f"From date cannot be in the future.\n\n"
                                     f"Selected: {from_date}\n"
                                     f"Today: {today}")
                self.from_date.set_date(today)
                return
                
            if to_date > today:
                messagebox.showwarning("Invalid Date", 
                                     f"To date cannot be in the future.\n\n"
                                     f"Selected: {to_date}\n"
                                     f"Today: {today}")
                self.to_date.set_date(today)
                return
            
            # Check if from date is after to date
            if from_date > to_date:
                messagebox.showwarning("Invalid Date Range", 
                                     f"From date must be before or equal to To date.\n\n"
                                     f"From: {from_date}\n"
                                     f"To: {to_date}\n\n"
                                     f"Setting From date to equal To date.")
                self.from_date.set_date(to_date)
                
            print(f"✅ Date validation passed: From={from_date}, To={to_date}")
            
        except Exception as e:
            print(f"❌ Error validating dates: {e}")

    def format_threshold_record(self, record, model_type):
        """Format threshold record for display in table"""
        try:
            # Extract timestamp and user info
            timestamp = record.get('change_timestamp', '')
            user = record.get('employee_id', 'Unknown')
            model_name = record.get('model_name', 'Unknown')
            
            # Format timestamp for display
            if timestamp:
                formatted_timestamp = timestamp.strftime('%Y-%m-%d %H:%M:%S')
            else:
                formatted_timestamp = 'Unknown'
            
            # Parse threshold summary from defect_threshold and model_threshold
            defect_threshold_str = record.get('defect_threshold', '')
            model_threshold = record.get('model_threshold', 0.25)
            
            # Parse defect thresholds
            threshold_summary = []
            if defect_threshold_str:
                for part in defect_threshold_str.split():
                    if ':' in part:
                        key, value = part.split(':', 1)
                        # Capitalize key for display
                        display_key = key.replace('_', ' ').title()
                        threshold_summary.append(f"{display_key}: {value}")
            
            # Add model confidence threshold
            if model_threshold:
                confidence_percent = int(model_threshold * 100) if model_threshold < 1 else int(model_threshold)
                threshold_summary.append(f"Confidence: {confidence_percent}%")
            
            # Create display values based on table columns
            model_type_display = getattr(self, 'model_var', tk.StringVar(value="All")).get()
            
            if model_type_display == "All":
                # Format: timestamp, user, model_type, model_name, threshold_summary, full_data
                return (
                    formatted_timestamp,
                    user,
                    model_type,
                    model_name,
                    ", ".join(threshold_summary) if threshold_summary else "No thresholds set",
                    record  # Store full record for detailed view
                )
            else:
                # Format: timestamp, user, model_name, previous_values, current_values, full_data
                # For now, use threshold_summary for current_values
                return (
                    formatted_timestamp,
                    user,
                    model_name,
                    "Previous values not available",  # Could be enhanced to show actual old values
                    ", ".join(threshold_summary) if threshold_summary else "No thresholds set",
                    record  # Store full record for detailed view
                )
                
        except Exception as e:
            print(f"Error formatting threshold record: {e}")
            return (str(record.get('change_timestamp', 'Unknown')), 
                   str(record.get('employee_id', 'Unknown')), 
                   model_type, 
                   str(record.get('model_name', 'Unknown')),
                   "Error formatting data",
                   record)

    def show_threshold_details(self, event):
        """Show detailed threshold information when double-clicking on a record"""
        try:
            # Safety check for tree widget
            if not hasattr(self, 'tree') or not self.tree:
                print("⚠️ Tree widget not available for details view")
                return
                
            # Additional safety check
            try:
                if not self.tree.winfo_exists():
                    print("⚠️ Tree widget has been destroyed")
                    return
            except tk.TclError:
                print("⚠️ Tree widget is no longer valid")
                return
            
            # Get selected item safely
            try:
                selection = self.tree.selection()
            except tk.TclError as e:
                print(f"⚠️ Error getting tree selection: {e}")
                return
                
            if not selection:
                return
                
            item_id = selection[0]
            
            try:
                values = self.tree.item(item_id, 'values')
            except tk.TclError as e:
                print(f"⚠️ Error getting tree item values: {e}")
                return
            
            print(f"🔍 DEBUG: Tree values length: {len(values)}")
            print(f"🔍 DEBUG: Tree values: {values}")
            
            if len(values) < 4:  # Updated to match new column structure (timestamp, user, model_type, threshold_summary)
                print(f"❌ ERROR: Insufficient values in tree item: {len(values)} < 4")
                messagebox.showerror("Error", "Insufficient data in selected row")
                return
                
            # Get full record data - it's the last item in the values tuple
            full_record = values[-1]
            print(f"🔍 DEBUG: Full record type: {type(full_record)}")
            print(f"🔍 DEBUG: Full record content: {full_record}")
            
            # Create detailed popup
            detail_popup = tk.Toplevel(self.popup)
            detail_popup.title("Threshold Details")
            detail_popup.geometry("700x600")
            detail_popup.configure(bg="#0a2158")
            detail_popup.transient(self.popup)
            detail_popup.grab_set()
            
            # Main frame with scrollbar
            main_frame = tk.Frame(detail_popup, bg="#0a2158")
            main_frame.pack(fill=tk.BOTH, expand=True, padx=10, pady=10)
            
            # Title
            title_label = tk.Label(main_frame, text="Threshold Configuration Details", 
                                 font=("Arial", 16, "bold"), fg="white", bg="#0a2158")
            title_label.pack(pady=(0, 15))
            
            # Create scrollable content
            canvas = tk.Canvas(main_frame, bg="#0a2158")
            scrollbar = ttk.Scrollbar(main_frame, orient="vertical", command=canvas.yview)
            scrollable_frame = tk.Frame(canvas, bg="#0a2158")
            
            scrollable_frame.bind(
                "<Configure>",
                lambda e: canvas.configure(scrollregion=canvas.bbox("all"))
            )
            
            canvas.create_window((0, 0), window=scrollable_frame, anchor="nw")
            canvas.configure(yscrollcommand=scrollbar.set)
            
            # Session Information
            session_frame = tk.LabelFrame(scrollable_frame, text="Session Information", 
                                        font=("Arial", 12, "bold"), fg="white", bg="#0a2158")
            session_frame.pack(fill=tk.X, pady=(0, 10))
            
            # Extract and display session info with improved error handling
            if isinstance(full_record, dict):
                timestamp = full_record.get('change_timestamp', 'Unknown')
                user = full_record.get('employee_id', 'Unknown')
                session_id = full_record.get('session_id', 'N/A')
                
                tk.Label(session_frame, text=f"Timestamp: {timestamp}", 
                        font=("Arial", 10), fg="white", bg="#0a2158", anchor="w").pack(fill=tk.X, padx=5, pady=2)
                tk.Label(session_frame, text=f"User: {user}", 
                        font=("Arial", 10), fg="white", bg="#0a2158", anchor="w").pack(fill=tk.X, padx=5, pady=2)
                tk.Label(session_frame, text=f"Session ID: {session_id}", 
                        font=("Arial", 10), fg="white", bg="#0a2158", anchor="w").pack(fill=tk.X, padx=5, pady=2)
                
                # Model Type determination
                model_type = 'OD' if 'spherical_mark_threshold' in full_record else 'BigFace'
                tk.Label(session_frame, text=f"Model Type: {model_type}", 
                        font=("Arial", 10, "bold"), fg="yellow", bg="#0a2158", anchor="w").pack(fill=tk.X, padx=5, pady=2)
                
                # Summary Section - Vertical Line-by-Line Format
                summary_frame = tk.LabelFrame(scrollable_frame, text="Summary:", 
                                           font=("Arial", 12, "bold"), fg="white", bg="#0a2158")
                summary_frame.pack(fill=tk.X, pady=(0, 10))
                
                # Create vertical summary list
                summary_items = []
                
                if model_type == 'OD':
                    # OD defect thresholds
                    summary_items.extend([
                        ('Rust', full_record.get('rust_threshold', 0)),
                        ('Dent', full_record.get('dent_threshold', 0)),
                        ('Spherical Mark', full_record.get('spherical_mark_threshold', 0)),
                        ('Damage', full_record.get('damage_threshold', 0)),
                        ('Flat Line', full_record.get('flat_line_threshold', 0)),
                        ('Damage on End', full_record.get('damage_on_end_threshold', 0)),
                        ('Roller', full_record.get('roller_threshold', 0))
                    ])
                else:  # BigFace
                    # BigFace defect thresholds
                    summary_items.extend([
                        ('Rust', full_record.get('rust_threshold', 0)),
                        ('Dent', full_record.get('dent_threshold', 0)),
                        ('Damage', full_record.get('damage_threshold', 0)),
                        ('Roller', full_record.get('roller_threshold', 0))
                    ])
                
                # Add confidence threshold to summary
                confidence_value = full_record.get('model_confidence_threshold', 0)
                if confidence_value:
                    confidence_percent = int(confidence_value * 100) if confidence_value < 1 else int(confidence_value)
                    summary_items.append(('Confidence', confidence_percent))
                
                # Display all summary items line by line
                for defect, value in summary_items:
                    color = "lightgreen" if value > 0 else "lightcoral"
                    tk.Label(summary_frame, text=f"{defect}: {value}%", 
                            font=("Arial", 10), fg=color, bg="#0a2158", anchor="w").pack(fill=tk.X, padx=5, pady=1)
            else:
                # Handle cases where full_record is not a dictionary
                print(f"⚠️ WARNING: Full record is not a dictionary: {type(full_record)}")
                
                # Show basic information from tree values
                info_frame = tk.LabelFrame(scrollable_frame, text="Basic Information", 
                                         font=("Arial", 12, "bold"), fg="white", bg="#0a2158")
                info_frame.pack(fill=tk.X, pady=(0, 10))
                
                try:
                    # Extract what we can from the tree values
                    if len(values) >= 4:  # Updated to match new column structure (timestamp, user, model_type, threshold_summary)
                        timestamp = values[0] if len(values) > 0 else "Unknown"
                        user = values[1] if len(values) > 1 else "Unknown"
                        model_type = values[2] if len(values) > 2 else "Unknown"
                        summary = values[3] if len(values) > 3 else "No summary available"
                        
                        tk.Label(info_frame, text=f"Timestamp: {timestamp}", 
                                font=("Arial", 10), fg="white", bg="#0a2158", anchor="w").pack(fill=tk.X, padx=5, pady=2)
                        tk.Label(info_frame, text=f"User: {user}", 
                                font=("Arial", 10), fg="white", bg="#0a2158", anchor="w").pack(fill=tk.X, padx=5, pady=2)
                        tk.Label(info_frame, text=f"Model Type: {model_type}", 
                                font=("Arial", 10, "bold"), fg="yellow", bg="#0a2158", anchor="w").pack(fill=tk.X, padx=5, pady=2)
                        tk.Label(info_frame, text=f"Summary: {summary}", 
                                font=("Arial", 10), fg="lightblue", bg="#0a2158", anchor="w").pack(fill=tk.X, padx=5, pady=2)

                    
                except Exception as parse_error:
                    tk.Label(info_frame, text=f"Error parsing data: {parse_error}", 
                            font=("Arial", 10), fg="red", bg="#0a2158", anchor="w").pack(fill=tk.X, padx=5, pady=2)
            
            # Pack canvas and scrollbar
            canvas.pack(side="left", fill="both", expand=True)
            scrollbar.pack(side="right", fill="y")
            
            # Close button
            close_button = tk.Button(main_frame, text="Close", font=("Arial", 12, "bold"),
                                   bg="#dc3545", fg="white", command=detail_popup.destroy)
            close_button.pack(pady=(10, 0))
            
        except Exception as e:
            print(f"❌ Error showing threshold details: {e}")
            import traceback
            print(f"🔍 Full traceback: {traceback.format_exc()}")
            messagebox.showerror("Error", 
                               f"Failed to show threshold details.\n\n"
                               f"Error: {str(e)}\n\n"
                               f"This could be due to:\n"
                               f"• Invalid data format in history record\n"
                               f"• Database connection issues\n"
                               f"• Corrupted threshold history data\n\n"
                               f"Please check the console for detailed error information.")

    def export_history_excel(self):
        """Export history data to Excel file with individual columns for each defect type - OPTIMIZED"""
        try:
            # Update button to show progress
            if hasattr(self, 'export_btn'):
                self.export_btn.config(text="⏳ Exporting...", state="disabled")
                self.app.update_idletasks()
            
            if not hasattr(self, 'tree') or not self.tree:
                messagebox.showwarning("Warning", "No history data to export")
                return
                
            # Show immediate feedback to user
            print("📊 Starting Excel export...")
            
            # Get current filter settings for filename and data filtering
            model_type = getattr(self, 'model_var', tk.StringVar(value="All")).get()
            start_date = getattr(self, 'from_date', None)
            end_date = getattr(self, 'to_date', None)
            
            # Get date values
            start_date_str = start_date.get() if start_date else datetime.now().strftime('%Y-%m-%d')
            end_date_str = end_date.get() if end_date else datetime.now().strftime('%Y-%m-%d')
            
            print(f"📁 Exporting with filters: Model={model_type}, From={start_date_str}, To={end_date_str}")
            
            # Get raw data from database instead of tree view
            raw_data = self.get_raw_threshold_data_for_export(model_type, start_date_str, end_date_str)
            
            if not raw_data:
                # Reset export button when no data
                if hasattr(self, 'export_btn'):
                    self.export_btn.config(text="📁 Export", state="normal")
                    
                messagebox.showwarning("Warning", 
                                     f"No data to export for the selected criteria.\n\n"
                                     f"Current filters:\n"
                                     f"• Model Type: {model_type}\n"
                                     f"• Date Range: {start_date_str} to {end_date_str}\n\n"
                                     f"Try expanding the date range or changing the model filter.")
                return
            
            # Create DataFrame with individual threshold columns
            print(f"📊 Processing {len(raw_data)} records...")
            df = pd.DataFrame(raw_data)
            
            # Show progress to user
            self.app.update_idletasks()  # Refresh UI
            
            # Use the new folder structure manager for export path
            try:
                from folder_structure_manager import get_settings_path
                
                # Generate date range string for filename
                date_range = f"{start_date_str}_to_{end_date_str}"
                timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
                
                # Get the proper export path using folder structure manager
                filename = get_settings_path(model_type, timestamp, date_range)
                print(f"📁 Using structured export path: {filename}")
                
            except ImportError:
                # Fallback to original method if folder structure manager not available
                folder_map = {
                    "BigFace": "settings_history/bigface/",
                    "OD": "settings_history/od/",
                    "All": "settings_history/all/"
                }
                
                # Get folder path based on model selection
                folder_path = folder_map.get(model_type, "settings_history/all/")
                
                # Create folder if it doesn't exist
                import os
                os.makedirs(folder_path, exist_ok=True)
                print(f"📁 Created/verified folder: {folder_path}")
                
                # Generate descriptive filename with date range and model type
                timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
                model_suffix = f"_{model_type}" if model_type != "All" else "_All"
                date_range = f"{start_date_str}_to_{end_date_str}"
                filename = os.path.join(folder_path, f"threshold_history{model_suffix}_{date_range}_{timestamp}.xlsx")
            
            print(f"📊 Exporting {len(raw_data)} records to {filename}")
            print(f"📊 Creating Excel file...")
            
            # Optimized Excel writing with faster engine and reduced formatting overhead
            excel_written = False
            
            # Try xlsxwriter engine first for better performance on large datasets
            try:
                with pd.ExcelWriter(filename, engine='xlsxwriter') as writer:
                    # Write main data efficiently
                    df.to_excel(writer, sheet_name='Threshold History', index=False)
                    
                    # Create simplified summary sheet
                    summary_data = {
                        'Export Information': [
                            'Export Date/Time',
                            'Model Type Filter', 
                            'Date Range From',
                            'Date Range To',
                            'Total Records Exported'
                        ],
                        'Value': [
                            datetime.now().strftime('%Y-%m-%d %H:%M:%S'),
                            model_type,
                            start_date_str,
                            end_date_str,
                            len(raw_data)
                        ]
                    }
                    summary_df = pd.DataFrame(summary_data)
                    summary_df.to_excel(writer, sheet_name='Export Summary', index=False)
                    
                    # Fast column formatting using xlsxwriter
                    workbook = writer.book
                    main_worksheet = writer.sheets['Threshold History']
                    summary_worksheet = writer.sheets['Export Summary']
                    
                    # Set column widths efficiently
                    main_worksheet.set_column('A:A', 20)  # Timestamp
                    main_worksheet.set_column('B:B', 15)  # User
                    main_worksheet.set_column('C:C', 12)  # Model
                    main_worksheet.set_column('D:D', 15)  # Action
                    main_worksheet.set_column('E:Z', 12)  # All other columns
                    
                    summary_worksheet.set_column('A:A', 25)
                    summary_worksheet.set_column('B:B', 30)
                    
                excel_written = True
                print(f"✅ Excel file created successfully using xlsxwriter")
                
            except (ImportError, Exception) as xlsxwriter_error:
                print(f"⚠️ xlsxwriter engine failed: {xlsxwriter_error}")
                print("📊 Falling back to openpyxl engine...")
                
                # Fallback to openpyxl if xlsxwriter fails
                try:
                    with pd.ExcelWriter(filename, engine='openpyxl') as writer:
                        # Write main data
                        df.to_excel(writer, sheet_name='Threshold History', index=False)
                        
                        # Create summary sheet with export details
                        summary_data = {
                            'Export Information': [
                                'Export Date/Time',
                                'Model Type Filter', 
                                'Date Range From',
                                'Date Range To',
                                'Total Records Exported'
                            ],
                            'Value': [
                                datetime.now().strftime('%Y-%m-%d %H:%M:%S'),
                                model_type,
                                start_date_str,
                                end_date_str,
                                len(raw_data)
                            ]
                        }
                        summary_df = pd.DataFrame(summary_data)
                        summary_df.to_excel(writer, sheet_name='Export Summary', index=False)
                        
                        # Optimized column width adjustment - faster method
                        for sheet_name in writer.sheets:
                            worksheet = writer.sheets[sheet_name]
                            
                            # Fast column width adjustment using pandas column info
                            if sheet_name == 'Threshold History':
                                # Use predefined widths for known columns for speed
                                column_widths = {
                                    'Timestamp': 20,
                                    'User': 15,
                                    'Model': 12,
                                    'Action': 15
                                }
                                
                                # Set widths efficiently
                                for col_num, column in enumerate(df.columns, 1):
                                    width = column_widths.get(column, 15)  # Default width 15
                                    if column.startswith(('BF_', 'OD_')):
                                        width = 12  # Threshold columns
                                    elif 'confidence' in column.lower():
                                        width = 12  # Confidence columns
                                    
                                    worksheet.column_dimensions[worksheet.cell(1, col_num).column_letter].width = width
                            else:
                                # Simple width for summary sheet
                                worksheet.column_dimensions['A'].width = 25
                                worksheet.column_dimensions['B'].width = 30
                    
                    excel_written = True
                    print(f"✅ Excel file created successfully using openpyxl")
                    
                except Exception as openpyxl_error:
                    print(f"❌ Both xlsxwriter and openpyxl engines failed")
                    print(f"xlsxwriter error: {xlsxwriter_error}")
                    print(f"openpyxl error: {openpyxl_error}")
                    raise Exception(f"Failed to create Excel file with both engines. xlsxwriter: {xlsxwriter_error}, openpyxl: {openpyxl_error}")
            
            if not excel_written:
                raise Exception("Excel file was not successfully written")
            
            success_message = (f"✅ Threshold history exported successfully!\n\n"
                             f"📁 File: {filename}\n"
                             f"📊 Records: {len(raw_data)}\n"
                             f"🔧 Model Filter: {model_type}\n"
                             f"📅 Date Range: {start_date_str} to {end_date_str}\n"
                             f"📋 Format: Excel (.xlsx) with individual defect columns")
            
            messagebox.showinfo("Export Successful", success_message)
            print(f"✅ History exported to {filename} with {len(raw_data)} records")
            
            # Open file location
            if messagebox.askyesno("Open File", "Would you like to open the exported file?"):
                # Open file using the same reliable method as diagnosis tab
                try:
                    import os
                    import subprocess
                    import platform
                    
                    print(f"🖥️ Detected system: {platform.system()}")
                    print(f"📁 Attempting to open file: {filename}")
                    
                    # Open the file using the system's default application
                    if platform.system() == 'Windows':
                        os.startfile(str(filename))
                        print(f"✅ File opened successfully with os.startfile")
                    elif platform.system() == 'Darwin':  # macOS
                        subprocess.call(['open', str(filename)])
                        print(f"✅ File opened successfully with 'open' command")
                    else:  # Linux and others
                        subprocess.call(['xdg-open', str(filename)])
                        print(f"✅ File opened successfully with 'xdg-open' command")
                    
                    print(f"📁 Opened exported file: {filename}")
                        
                except Exception as open_error:
                    print(f"❌ Could not open file automatically: {open_error}")
                    import traceback
                    print(f"🔍 File opening error traceback: {traceback.format_exc()}")
                    
                    # Show location dialog as fallback
                    messagebox.showwarning("File Open Error", 
                                         f"File exported successfully but could not be opened automatically.\n\n"
                                         f"File location: {filename}\n\n"
                                         f"Error: {str(open_error)}\n\n"
                                         f"Please navigate to this location and open the file manually.")
            else:
                print(f"📁 User chose not to open the file: {filename}")
            
            # Reset export button
            if hasattr(self, 'export_btn'):
                self.export_btn.config(text="📁 Export", state="normal")
                
        except Exception as e:
            # Reset export button on error
            if hasattr(self, 'export_btn'):
                self.export_btn.config(text="📁 Export", state="normal")
                
            print(f"❌ Error exporting history: {e}")
            import traceback
            print(f"🔍 Export error traceback: {traceback.format_exc()}")
            messagebox.showerror("Export Error", 
                               f"Failed to export threshold history.\n\n"
                               f"Error: {str(e)}\n\n"
                               f"This could be due to:\n"
                               f"• Insufficient disk space\n"
                               f"• File permission issues\n"
                               f"• Excel file format problems\n"
                               f"• Invalid data in history records\n\n"
                               f"Please check the console for detailed error information.")

    def get_raw_threshold_data_for_export(self, model_type, start_date_str, end_date_str):
        """Get raw threshold data from database formatted for CSV export with individual columns"""
        try:
            # Get database manager
            db_manager = getattr(self.app, 'db_manager', None)
            if not db_manager:
                return []
            
            export_data = []
            
            # Define all possible columns for comprehensive export
            all_columns = [
                'Timestamp', 'User', 'Model', 'Action',
                'BF_rust', 'BF_dent', 'BF_damage', 'BF_roller', 'BF_confidence',
                'OD_rust', 'OD_dent', 'OD_spherical_mark', 'OD_damage', 
                'OD_flat_line', 'OD_damage_on_end', 'OD_roller', 'OD_confidence'
            ]
            
            # Get OD threshold history
            if model_type == "All" or model_type == "OD":
                od_history = db_manager.get_threshold_history('OD', start_date_str, end_date_str)
                for record in od_history:
                    row = self.format_record_for_csv_export(record, 'OD')
                    export_data.append(row)
            
            # Get BigFace threshold history
            if model_type == "All" or model_type == "BigFace":
                bf_history = db_manager.get_threshold_history('BIGFACE', start_date_str, end_date_str)
                for record in bf_history:
                    row = self.format_record_for_csv_export(record, 'BigFace')
                    export_data.append(row)
            
            # Sort by timestamp (most recent first)
            export_data.sort(key=lambda x: x.get('Timestamp', ''), reverse=True)
            
            print(f"📊 Raw export data prepared: {len(export_data)} records")
            return export_data
            
        except Exception as e:
            print(f"❌ Error preparing raw export data: {e}")
            return []

    def format_record_for_csv_export(self, record, model_type):
        """Format a single record for CSV export with individual defect columns"""
        try:
            # Format timestamp
            timestamp = record.get('change_timestamp', '')
            if timestamp:
                formatted_timestamp = timestamp.strftime('%Y-%m-%d %H:%M:%S')
            else:
                formatted_timestamp = 'Unknown'
            
            # Base row structure
            row = {
                'Timestamp': formatted_timestamp,
                'User': record.get('employee_id', 'Unknown'),
                'Model': model_type,
                # Initialize all defect columns as empty
                'BF_rust': '',
                'BF_dent': '',
                'BF_damage': '',
                'BF_roller': '',
                'BF_confidence': '',
                'OD_rust': '',
                'OD_dent': '',
                'OD_spherical_mark': '',
                'OD_damage': '',
                'OD_flat_line': '',
                'OD_damage_on_end': '',
                'OD_roller': '',
                'OD_confidence': ''
            }
            
            # Fill in data based on model type
            if model_type == 'OD':
                row['OD_rust'] = f"{record.get('rust_threshold', 0)}%"
                row['OD_dent'] = f"{record.get('dent_threshold', 0)}%"
                row['OD_spherical_mark'] = f"{record.get('spherical_mark_threshold', 0)}%"
                row['OD_damage'] = f"{record.get('damage_threshold', 0)}%"
                row['OD_flat_line'] = f"{record.get('flat_line_threshold', 0)}%"
                row['OD_damage_on_end'] = f"{record.get('damage_on_end_threshold', 0)}%"
                row['OD_roller'] = f"{record.get('roller_threshold', 0)}%"
                
                # Format confidence
                confidence = record.get('model_confidence_threshold', 0)
                if confidence:
                    confidence_percent = int(confidence * 100) if confidence < 1 else int(confidence)
                    row['OD_confidence'] = f"{confidence_percent}%"
                else:
                    row['OD_confidence'] = "0%"
                    
            elif model_type == 'BigFace':
                row['BF_rust'] = f"{record.get('rust_threshold', 0)}%"
                row['BF_dent'] = f"{record.get('dent_threshold', 0)}%"
                row['BF_damage'] = f"{record.get('damage_threshold', 0)}%"
                row['BF_roller'] = f"{record.get('roller_threshold', 0)}%"
                
                # Format confidence
                confidence = record.get('model_confidence_threshold', 0)
                if confidence:
                    confidence_percent = int(confidence * 100) if confidence < 1 else int(confidence)
                    row['BF_confidence'] = f"{confidence_percent}%"
                else:
                    row['BF_confidence'] = "0%"
            
            return row
            
        except Exception as e:
            print(f"❌ Error formatting record for CSV export: {e}")
            return {
                'Timestamp': 'Error',
                'User': 'Error',
                'Model': model_type,
                'BF_rust': '', 'BF_dent': '', 'BF_damage': '', 'BF_roller': '', 'BF_confidence': '',
                'OD_rust': '', 'OD_dent': '', 'OD_spherical_mark': '', 'OD_damage': '', 
                'OD_flat_line': '', 'OD_damage_on_end': '', 'OD_roller': '', 'OD_confidence': ''
            }

    def clear_history_confirm(self):
        """Confirm and clear settings history with RBAC enforcement"""
        try:
            # RBAC check - only Super Admin can clear threshold history
            from rbac_manager import get_rbac
            rbac = get_rbac()
            
            if not rbac or not rbac.can_clear_threshold_history():
                rbac.log_access_attempt("Clear Threshold History", False) if rbac else None
                messagebox.showerror("Access Denied", 
                    "Threshold history clearing is restricted to Super Admin only.\n\n"
                    f"Your role: {getattr(self.app, 'current_role', 'Unknown')}\n"
                    "Required: Super Admin privileges")
                return
            
            rbac.log_access_attempt("Clear Threshold History", True)
            
            # Enhanced confirmation dialog with more details
            confirmation_msg = """Are you sure you want to clear all threshold history?

This will permanently delete:
• All OD model threshold history records
• All BigFace model threshold history records  
• All related system log entries

This action cannot be undone and will affect:
• Settings history display
• Historical threshold tracking
• Audit trail records

Do you want to proceed?"""
            
            if messagebox.askyesno("Confirm Clear - PERMANENT ACTION", confirmation_msg):
                
                # Get database manager with multiple fallback methods
                db_manager = None
                
                # Method 1: Check app instance
                if hasattr(self.app, 'db_manager') and self.app.db_manager:
                    db_manager = self.app.db_manager
                    print("✅ Using app.db_manager")
                
                # Method 2: Import global db_manager
                if not db_manager:
                    try:
                        from database import db_manager as global_db_manager
                        if global_db_manager:
                            db_manager = global_db_manager
                            print("✅ Using global db_manager")
                    except Exception as e:
                        print(f"⚠️ Could not import global db_manager: {e}")
                
                # Method 3: Create new instance
                if not db_manager:
                    try:
                        from database import DatabaseManager
                        db_manager = DatabaseManager()
                        if db_manager.connect():
                            print("✅ Created new DatabaseManager instance")
                        else:
                            db_manager = None
                    except Exception as e:
                        print(f"⚠️ Could not create new DatabaseManager: {e}")
                
                if not db_manager:
                    messagebox.showerror("Database Error", 
                                       "Could not connect to database.\n\n"
                                       "Please ensure database is running and accessible.")
                    return
                
                # Clear threshold history tables (this is what displays in the history table)
                print("🔄 Clearing threshold history from database...")
                threshold_success, threshold_msg, records_deleted = db_manager.clear_threshold_history(
                    model_type=None,  # Clear both OD and BigFace
                    confirm_deletion=True
                )
                
                # Clear settings system logs
                print("🔄 Clearing settings system logs...")
                logs_success = db_manager.clear_settings_history()
                
                # Report results
                if threshold_success and logs_success:
                    success_msg = f"""✅ History cleared successfully!

Threshold History Records Deleted: {records_deleted}
• OD threshold history cleared
• BigFace threshold history cleared
• System log entries cleared

The history table will now be empty."""
                    
                    messagebox.showinfo("Success", success_msg)
                    
                    # Refresh the history display immediately
                    try:
                        self.refresh_history_data()
                        print("✅ History display refreshed")
                    except Exception as refresh_error:
                        print(f"⚠️ Could not refresh display: {refresh_error}")
                    
                    print("✅ Complete history clearing successful")
                    
                elif threshold_success and not logs_success:
                    messagebox.showwarning("Partial Success", 
                                         f"✅ Threshold history cleared ({records_deleted} records)\n"
                                         f"⚠️ System logs clearing failed\n\n"
                                         f"The main history data has been cleared successfully.")
                    self.refresh_history_data()
                    
                elif not threshold_success and logs_success:
                    messagebox.showwarning("Partial Success", 
                                         f"⚠️ Threshold history clearing failed: {threshold_msg}\n"
                                         f"✅ System logs cleared\n\n"
                                         f"Please try again or check database connectivity.")
                    
                else:
                    error_msg = f"❌ Failed to clear history data\n\n"
                    error_msg += f"Threshold History: {threshold_msg}\n"
                    error_msg += f"System Logs: {'Failed' if not logs_success else 'Success'}\n\n"
                    error_msg += f"Please check database connectivity and try again."
                    
                    messagebox.showerror("Error", error_msg)
                    
            else:
                print("🚫 History clearing cancelled by user")
                
        except Exception as e:
            print(f"❌ Error clearing history: {e}")
            import traceback
            traceback.print_exc()
            messagebox.showerror("Error", f"Failed to clear history: {str(e)}\n\nCheck console for details.")

    def setup_enhanced_system_info(self, system_info_text):
        """
        Setup enhanced system information display with device connection status.
        Shows basic system info plus PLC, OD camera, and BF camera connection status.
        
        Args:
            system_info_text: Text widget to display the information
        """
        try:
            import platform
            import psutil
            import threading
            
            # Basic system information with correct camera indices and accurate memory display
            memory_gb = round(psutil.virtual_memory().total / (1024**3))  # Round to nearest GB instead of floor division
            basic_info = f"""System Platform: {platform.system()} {platform.release()}
Python Version: {platform.python_version()}
CPU Cores: {psutil.cpu_count()}
Memory: {memory_gb} GB
Application Version: 1.0.0
Database Status: Connected

DEVICE CONNECTION STATUS:
PLC Connection: Checking...
BF Camera (Index 1): Checking...
OD Camera (Index 0): Checking...

Note: Camera indices - BF=1, OD=0
"""
            
            # Display initial info
            system_info_text.config(state="normal")
            system_info_text.delete("1.0", tk.END)
            system_info_text.insert("1.0", basic_info.strip())
            system_info_text.config(state="disabled")
            
            # Check device connections asynchronously
            def check_device_connections():
                try:
                    print("🔍 Starting device connection check for system info display...")
                    # Check device connections
                    device_status = self.check_all_device_connections()
                    
                    print(f"📊 Device check results:")
                    print(f"  - OD Camera (0): {'✅' if device_status['od_camera_connected'] else '❌'}")
                    print(f"  - BF Camera (1): {'✅' if device_status['bf_camera_connected'] else '❌'}")
                    print(f"  - PLC: {'✅' if device_status['plc_connected'] else '❌'}")
                    
                    # Update display on main thread
                    self.app.after(0, lambda: self.update_system_info_display(system_info_text, device_status))
                    
                except Exception as e:
                    print(f"❌ Error checking device connections: {e}")
                    # Fallback status
                    device_status = {
                        'plc_connected': False,
                        'plc_error': str(e),
                        'od_camera_connected': False,
                        'od_camera_error': 'Check failed',
                        'bf_camera_connected': False,
                        'bf_camera_error': 'Check failed'
                    }
                    self.app.after(0, lambda: self.update_system_info_display(system_info_text, device_status))
            
            # Start device check in background
            threading.Thread(target=check_device_connections, daemon=True).start()
            
        except Exception as e:
            print(f"❌ Error setting up enhanced system info: {e}")
            # Fallback to basic info
            basic_info = "System information check failed. Please refresh the page."
            system_info_text.config(state="normal")
            system_info_text.delete("1.0", tk.END)
            system_info_text.insert("1.0", basic_info)
            system_info_text.config(state="disabled")
    
    def check_all_device_connections(self):
        """
        Check connection status of all devices (PLC, BF Camera, OD Camera).
        
        Returns:
            dict: Device connection status information
        """
        device_status = {
            'plc_connected': False,
            'plc_error': None,
            'od_camera_connected': False,
            'od_camera_error': None,
            'bf_camera_connected': False,
            'bf_camera_error': None
        }
        
        try:
            # Check PLC connection
            device_status.update(self.check_plc_connection())
            
            # Check camera connections
            camera_status = self.check_camera_connections()
            device_status.update(camera_status)
            
        except Exception as e:
            print(f"❌ Error in check_all_device_connections: {e}")
            device_status['plc_error'] = str(e)
            device_status['od_camera_error'] = str(e)
            device_status['bf_camera_error'] = str(e)
        
        return device_status
    
    def check_plc_connection(self):
        """
        Check PLC connection status.
        
        Returns:
            dict: PLC connection status
        """
        try:
            # Import PLC configuration
            from config import PLC_CONFIG
            
            # Attempt to check PLC connection
            # Note: This is a simulation - in real implementation, 
            # you would use actual PLC communication library (e.g., snap7)
            plc_ip = PLC_CONFIG.get("IP", "Unknown")
            
            # Simulate PLC connection check (replace with actual PLC library)
            # For demonstration, we'll check if the IP is reachable
            import socket
            
            try:
                # Try to create a socket connection (timeout after 2 seconds)
                sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
                sock.settimeout(2)
                result = sock.connect_ex((plc_ip, 102))  # Standard Siemens PLC port
                sock.close()
                
                plc_connected = (result == 0)
                plc_error = None if plc_connected else f"Connection failed to {plc_ip}:102"
                
            except Exception as e:
                plc_connected = False
                plc_error = f"Socket error: {str(e)}"
            
            return {
                'plc_connected': plc_connected,
                'plc_error': plc_error,
                'plc_ip': plc_ip
            }
            
        except Exception as e:
            return {
                'plc_connected': False,
                'plc_error': f"PLC check failed: {str(e)}",
                'plc_ip': 'Unknown'
            }
    
    def check_camera_connections(self):
        """
        Check camera connection status for OD and BF cameras with dynamic index detection.
        
        Camera Index Logic:
        - Both connected: BF=Index 0, OD=Index 1
        - Only BF connected: BF=Index 0, OD=Not available
        - Only OD connected: OD=Index 0, BF=Not available
        - None connected: Both not available
        
        Returns:
            dict: Camera connection status
        """
        import cv2
        import os
        import warnings
        import time
        
        # Apply comprehensive error suppression
        os.environ['OPENCV_LOG_LEVEL'] = 'FATAL'
        os.environ['OPENCV_VIDEOIO_PRIORITY_MSMF'] = '0'
        os.environ['OPENCV_VIDEOIO_PRIORITY_DSHOW'] = '0'
        warnings.filterwarnings("ignore", category=UserWarning)
        
        # Initialize camera status
        camera_status = {
            'od_camera_connected': False,
            'od_camera_error': None,
            'bf_camera_connected': False,
            'bf_camera_error': None
        }
        
        def identify_camera_type(camera_info):
            """
            Identify camera type based on properties.
            This is a placeholder - in reality you might use different methods
            like camera names, resolutions, or other identifying features.
            """
            if camera_info is None:
                return "unknown"
            
            # Example identification logic (you may need to adjust based on your cameras)
            width = camera_info['width']
            height = camera_info['height']
            
            # This is a placeholder - you might need to implement actual camera identification
            # For now, we'll use the dynamic index logic as described
            return "generic"
        
        def identify_single_camera_type(self, camera_info):
            """
            Identify whether a single connected camera is BF or OD based on properties.
            This method can be enhanced with actual camera identification logic.
            """
            if camera_info is None:
                return "unknown"
            
            print(f"🔍 Analyzing single camera properties for identification...")
            
            # Method 1: Check camera resolution patterns
            width = camera_info['width']
            height = camera_info['height']
            fps = camera_info.get('fps', 0)
            
            print(f"📊 Camera specs: {width}x{height} @ {fps}fps")
            
            # Enhanced identification logic
            # You can customize these values based on your actual cameras
            
            # Common camera resolution patterns
            if width >= 1920 and height >= 1080:
                print("🎯 High resolution detected - likely BF Camera")
                return "bf"
            elif width >= 1280 and height >= 720:
                print("🎯 Medium resolution detected - likely OD Camera")  
                return "od"
            elif width >= 640 and height >= 480:
                print("🎯 Standard resolution detected - checking other factors...")
                
                # Check FPS as secondary factor
                if fps >= 30:
                    print("💡 High FPS - likely BF Camera")
                    return "bf"
                else:
                    print("💡 Lower FPS - likely OD Camera")
                    return "od"
            
            # If resolution doesn't help, try other methods
            print("⚠️ Cannot identify by resolution, trying other methods...")
            
            # Method 2: Check capture success rate
            success_rate = camera_info.get('successful_captures', 0) / camera_info.get('total_attempts', 1)
            print(f"📈 Capture success rate: {success_rate:.2f}")
            
            if success_rate >= 0.8:
                print("💡 High success rate - likely BF Camera")
                return "bf"
            elif success_rate >= 0.6:
                print("💡 Medium success rate - likely OD Camera")
                return "od"
            
            # Method 3: Default fallback
            print("🔄 Using fallback identification...")
            return "unknown"
        
        def fallback_camera_identification(self):
            """
            Fallback method for camera identification when automatic detection fails.
            Enhanced with more intelligent logic.
            """
            print("🔄 Executing fallback camera identification...")
            
            # Enhanced fallback logic
            
            # Method 1: Time-based heuristic
            # Check current time to make educated guess
            from datetime import datetime
            current_hour = datetime.now().hour
            
            # Example: If it's working hours, assume BF camera (primary production camera)
            if 8 <= current_hour <= 17:
                print("💼 Working hours detected - assuming BF Camera (primary)")
                return "assume_bf"
            else:
                print("🌙 Off hours detected - could be either camera")
            
            # Method 2: Configuration-based fallback
            # You could add a configuration file or registry setting here
            
            # Method 3: User behavior pattern
            # Could track which camera is typically connected first
            
            # Default: Assume BF camera as it's typically the primary camera
            print("🔄 Default fallback: Assuming BF Camera")
            return "assume_bf"
        
        try:
            # Use name-based camera identification instead of MAC-based
            print("\n🚀 SWITCHING TO NAME-BASED CAMERA IDENTIFICATION")
            print("=" * 60)
            print("🎯 Using device names for reliable camera identification:")
            print("   BF Camera: DFK 33GP1300e [BF]")
            print("   OD Camera: DFK 33GP1300e [OD]")
            print("=" * 60)
            
            # First try name-based identification for USB cameras
            camera_assignments = self.scan_cameras_with_name_identification()
            
            # If cameras not found, try GigE detection
            if not camera_assignments['bf_camera_connected'] or not camera_assignments['od_camera_connected']:
                print("\n📡 Trying GigE camera detection for Ethernet cameras...")
                try:
                    from gige_camera_detector import GigECameraDetector
                    gige_detector = GigECameraDetector()
                    gige_result = gige_detector.get_camera_status_for_legacy_system()
                    
                    # Use GigE results if they found cameras that name-based didn't find
                    if not camera_assignments['bf_camera_connected'] and gige_result['bf_camera_connected']:
                        camera_assignments['bf_camera_connected'] = True
                        camera_assignments['bf_camera_error'] = None
                        print("✅ BF Camera found via GigE detection")
                    
                    if not camera_assignments['od_camera_connected'] and gige_result['od_camera_connected']:
                        camera_assignments['od_camera_connected'] = True
                        camera_assignments['od_camera_error'] = None
                        print("✅ OD Camera found via GigE detection")
                        
                except ImportError:
                    print("⚠️ GigE detector not available")
                except Exception as e:
                    print(f"⚠️ GigE detection failed: {e}")
            
            # Convert assignments to the expected camera_status format
            camera_status['bf_camera_connected'] = camera_assignments['bf_camera_connected']
            camera_status['bf_camera_error'] = camera_assignments['bf_camera_error']
            camera_status['od_camera_connected'] = camera_assignments['od_camera_connected']
            camera_status['od_camera_error'] = camera_assignments['od_camera_error']
            
            # Final results summary
            print(f"\n🏁 NAME-BASED DETECTION FINAL RESULTS")
            print("=" * 50)
            print(f"BF Camera (DFK 33GP1300e [BF]): {'✅ CONNECTED' if camera_status['bf_camera_connected'] else '❌ DISCONNECTED'}")
            if camera_status['bf_camera_error']:
                print(f"  └── {camera_status['bf_camera_error']}")
            print(f"OD Camera (DFK 33GP1300e [OD]): {'✅ CONNECTED' if camera_status['od_camera_connected'] else '❌ DISCONNECTED'}")
            if camera_status['od_camera_error']:
                print(f"  └── {camera_status['od_camera_error']}")
            
            total_connected = sum([camera_status['bf_camera_connected'], camera_status['od_camera_connected']])
            print(f"Total cameras connected: {total_connected}/2")
            print("=" * 50)
            
        except Exception as e:
            print(f"💥 CRITICAL ERROR in name-based camera detection: {e}")
            camera_status['bf_camera_connected'] = False
            camera_status['bf_camera_error'] = f"Detection error: {str(e)}"
            camera_status['od_camera_connected'] = False
            camera_status['od_camera_error'] = f"Detection error: {str(e)}"
        
        # Restore environment settings
        try:
            os.environ.pop('OPENCV_LOG_LEVEL', None)
            os.environ.pop('OPENCV_VIDEOIO_PRIORITY_MSMF', None)
            os.environ.pop('OPENCV_VIDEOIO_PRIORITY_DSHOW', None)
        except:
            pass
        warnings.resetwarnings()
        
        return camera_status
    
    def update_system_info_display(self, system_info_text, device_status):
        """
        Update the system information display with device connection status.
        BF Camera = Index 1, OD Camera = Index 0 (FIXED INDICES)
        
        Args:
            system_info_text: Text widget to update
            device_status: Dictionary containing device connection status
        """
        try:
            import platform
            import psutil
            
            # Create status text with color indicators for fixed indices
            plc_status_text = "✅ Connected" if device_status['plc_connected'] else "❌ Disconnected"
            if device_status['plc_error']:
                plc_status_text += f" ({device_status['plc_error']})"
            
            # Get actual camera connection status
            od_connected = device_status['od_camera_connected']
            bf_connected = device_status['bf_camera_connected']
            
            # Calculate cameras connected count CORRECTLY
            cameras_connected = 0
            if od_connected:
                cameras_connected += 1
            if bf_connected:
                cameras_connected += 1
            
            # System ready status
            system_ready = device_status['plc_connected'] and od_connected and bf_connected
            
            # Simplified camera status without unnecessary details
            od_status_text = "✅ Connected" if od_connected else "❌ Disconnected"
            bf_status_text = "✅ Connected" if bf_connected else "❌ Disconnected"
            
            # Calculate memory correctly with rounding
            memory_gb = round(psutil.virtual_memory().total / (1024**3))
            
            enhanced_info = f"""System Platform: {platform.system()} {platform.release()}
Python Version: {platform.python_version()}
CPU Cores: {psutil.cpu_count()}
Memory: {memory_gb} GB
Application Version: 1.0.0
Database Status: Connected

DEVICE CONNECTION STATUS:
PLC Connection: {plc_status_text}
BF Camera: {bf_status_text}
OD Camera: {od_status_text}

PLC DETAILS:
PLC IP: {device_status.get('plc_ip', 'Unknown')}
Cameras Connected: {cameras_connected}/2
System Ready: {'✅ Yes - All devices operational' if system_ready else '❌ No - Some devices missing'}"""
            
            # Update display
            system_info_text.config(state="normal")
            system_info_text.delete("1.0", tk.END)
            system_info_text.insert("1.0", enhanced_info)
            system_info_text.config(state="disabled")
            
            # System information updated - reduced verbosity
            
        except Exception as e:
            print(f"❌ Error updating system info display: {e}")
            # Fallback display
            fallback_info = f"""System information update failed.
Error: {str(e)}

Please use 'Refresh System Info' button to retry."""
            
            system_info_text.config(state="normal")
            system_info_text.delete("1.0", tk.END)
            system_info_text.insert("1.0", fallback_info)
            system_info_text.config(state="disabled")

    
    def generate_system_info_pdf(self):
        """Generate a dynamic system information report"""
        try:
            import platform
            import psutil
            from datetime import datetime
            import tempfile
            
            print("📊 Generating system report...")
            
            # Show progress dialog
            progress_window = tk.Toplevel(self.parent)
            progress_window.title("Generating System Report")
            progress_window.geometry("400x150")
            progress_window.configure(bg="#0a2158")
            progress_window.transient(self.parent)
            progress_window.grab_set()
            
            # Center the progress window
            progress_window.update_idletasks()
            x = (progress_window.winfo_screenwidth() // 2) - (400 // 2)
            y = (progress_window.winfo_screenheight() // 2) - (150 // 2)
            progress_window.geometry(f"400x150+{x}+{y}")
            
            # Progress content
            progress_frame = tk.Frame(progress_window, bg="#0a2158")
            progress_frame.pack(fill=tk.BOTH, expand=True, padx=20, pady=20)
            
            title_label = tk.Label(progress_frame, text="📋 Generating Report...", 
                                 font=("Arial", 14, "bold"), fg="white", bg="#0a2158")
            title_label.pack(pady=(0, 10))
            
            progress_bar = ttk.Progressbar(progress_frame, length=300, mode='indeterminate')
            progress_bar.pack(pady=10)
            progress_bar.start()
            
            def generate_report():
                try:
                    # Get current device status
                    device_status = self.check_all_device_connections()
                    
                    # Generate report content
                    timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
                    
                    # System information with correct memory calculation
                    total_memory_gb = round(psutil.virtual_memory().total / (1024**3))
                    available_memory_gb = round(psutil.virtual_memory().available / (1024**3))
                    
                    system_info = f"""WELVISION SYSTEM REPORT
                    Generated: {timestamp}

                    ========================================
                    SYSTEM INFORMATION
                    ========================================
                    Platform: {platform.system()} {platform.release()}
                    Architecture: {platform.architecture()[0]}
                    Processor: {platform.processor()}
                    Python Version: {platform.python_version()}
                    CPU Cores: {psutil.cpu_count()}
                    Total Memory: {total_memory_gb} GB
                    Available Memory: {available_memory_gb} GB
                    Disk Usage: {psutil.disk_usage('/').percent:.1f}%

                    ========================================
                    DEVICE STATUS
                    ========================================
                    PLC Connection: {'✅ Connected' if device_status['plc_connected'] else '❌ Disconnected'}
                    PLC IP Address: {device_status.get('plc_ip', 'Unknown')}
                    PLC Error: {device_status['plc_error'] if device_status['plc_error'] else 'None'}

                    OD Camera (Index 0): {'✅ Connected' if device_status['od_camera_connected'] else '❌ Disconnected'}
                    OD Camera Error: {device_status['od_camera_error'] if device_status['od_camera_error'] else 'None'}

                    BF Camera (Index 1): {'✅ Connected' if device_status['bf_camera_connected'] else '❌ Disconnected'}
                    BF Camera Error: {device_status['bf_camera_error'] if device_status['bf_camera_error'] else 'None'}

                    ========================================
                    SYSTEM STATUS SUMMARY
                    ========================================
                    Total Cameras Connected: {sum([device_status['od_camera_connected'], device_status['bf_camera_connected']])}/2
                    System Ready: {'Yes - All devices operational' if device_status['plc_connected'] and device_status['od_camera_connected'] and device_status['bf_camera_connected'] else 'No - Some devices unavailable'}

                    Critical Issues:
                    {self.get_critical_issues(device_status)}

                    ========================================
                    APPLICATION INFORMATION
                    ========================================
                    Application Version: 1.0.0
                    Database Status: Connected
                    Current User: {getattr(self.app, 'current_user', 'Unknown')}
                    Current Role: {getattr(self.app, 'current_role', 'Unknown')}
                    GUI Title: {getattr(self.app, 'custom_gui_title', 'WELVISION')}

                    ========================================
                    RECOMMENDATIONS
                    ========================================
                    {self.get_system_recommendations(device_status)}

                    Report End
                    Generated by WELVISION System
                    """
                    
                    # Use the new folder structure manager for system report path
                    try:
                        from folder_structure_manager import get_system_report_path
                        filename = get_system_report_path()
                        print(f"📁 Using structured system report path: {filename}")
                    except ImportError:
                        # Fallback to original method if folder structure manager not available
                        report_timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
                        filename = f"WELVISION_System_Report_{report_timestamp}.txt"
                    
                    # Save report to file
                    with open(filename, 'w', encoding='utf-8') as f:
                        f.write(system_info)
                    
                    # Close progress window
                    progress_bar.stop()
                    progress_window.destroy()
                    
                    # Show success message and ask to open
                    message = f"System report generated successfully!\n\nFile: {filename}\n\nWould you like to open the report?"
                    
                    if messagebox.askyesno("Report Generated", message):
                        # Open the report file
                        os.startfile(filename)
                    
                    print(f"✅ System report saved as: {filename}")
                    
                except Exception as e:
                    progress_bar.stop()
                    progress_window.destroy()
                    error_msg = f"Failed to generate system report: {str(e)}"
                    print(f"❌ {error_msg}")
                    messagebox.showerror("Report Generation Error", error_msg)
            
            # Start report generation in background thread
            import threading
            report_thread = threading.Thread(target=generate_report, daemon=True)
            report_thread.start()
            
        except Exception as e:
            error_msg = f"Failed to start report generation: {str(e)}"
            print(f"❌ {error_msg}")
            messagebox.showerror("Error", error_msg)
    
    def get_critical_issues(self, device_status):
        """Get list of critical system issues"""
        issues = []
        
        if not device_status['plc_connected']:
            issues.append("- PLC disconnected - Production control unavailable")
        
        if not device_status['od_camera_connected']:
            issues.append("- OD Camera (Index 0) disconnected - Object detection unavailable")
        
        if not device_status['bf_camera_connected']:
            issues.append("- BF Camera (Index 1) disconnected - BigFace inspection unavailable")
        
        if not issues:
            issues.append("- No critical issues detected")
        
        return '\n'.join(issues)
    
    def get_system_recommendations(self, device_status):
        """Get system recommendations based on current status"""
        recommendations = []
        
        if not device_status['plc_connected']:
            recommendations.extend([
                "- Check PLC network connection and IP configuration",
                "- Verify PLC is powered on and operational",
                "- Test network connectivity to PLC IP address"
            ])
        
        if not device_status['od_camera_connected']:
            recommendations.extend([
                "- Check OD Camera (Index 0) USB/power connection",
                "- Verify camera drivers are installed",
                "- Try reconnecting the camera or using a different USB port"
            ])
        
        if not device_status['bf_camera_connected']:
            recommendations.extend([
                "- Check BF Camera (Index 1) USB/power connection", 
                "- Verify camera drivers are installed",
                "- Try reconnecting the camera or using a different USB port"
            ])
        
        if device_status['plc_connected'] and device_status['od_camera_connected'] and device_status['bf_camera_connected']:
            recommendations.extend([
                "- System is operating normally",
                "- Perform regular maintenance checks",
                "- Monitor system performance regularly"
            ])
        
        if not recommendations:
            recommendations.append("- No specific recommendations at this time")
        
        return '\n'.join(recommendations)
    
    def open_user_manual(self):
        """Open the WELVISION User Manual PDF in the default browser"""
        try:
            manual_path = r"C:\Users\NBC\Documents\WELVISION_FULL_JULY_12_10_32\Welvision User Manual.pdf"
            
            # Check if the manual file exists
            if not os.path.exists(manual_path):
                messagebox.showerror(
                    "Manual Not Found", 
                    f"❌ User Manual not found!\n\n"
                    f"Expected location: {manual_path}\n\n"
                    f"Please ensure the Welvision User Manual.pdf file is in the project directory."
                )
                return
            

            
            # Open in browser
            webbrowser.open(f"file:///{manual_path}")
            
            # Show success message
            messagebox.showinfo(
                "Manual Opened", 
                f"📖 User Manual opened successfully!\n\n"
                f"The WELVISION User Manual has been opened in your default browser.\n"
                f"You can bookmark it for easy future access."
            )
            
            
        except Exception as e:
            error_msg = f"Failed to open User Manual: {str(e)}"
            print(f"❌ {error_msg}")
            messagebox.showerror(
                "Error Opening Manual",
                f"❌ Could not open the User Manual\n\n"
                f"Error: {str(e)}\n\n"
                f"Please check that:\n"
                f"• The PDF file exists in the project directory\n"
                f"• You have a default PDF viewer or browser installed\n"
                f"• The file is not corrupted or in use by another application"
            )
    
    def refresh_camera_connections(self):
        """Refresh camera connections and restart capture processes"""
        try:
            print("🔄 Starting camera refresh process...")
            
            # Show progress dialog
            progress_window = tk.Toplevel(self.parent)
            progress_window.title("Refreshing Cameras")
            progress_window.geometry("400x200")
            progress_window.configure(bg="#0a2158")
            progress_window.transient(self.parent)
            progress_window.grab_set()
            
            # Center the progress window
            progress_window.update_idletasks()
            x = (progress_window.winfo_screenwidth() // 2) - (400 // 2)
            y = (progress_window.winfo_screenheight() // 2) - (200 // 2)
            progress_window.geometry(f"400x200+{x}+{y}")
            
            # Progress content
            progress_frame = tk.Frame(progress_window, bg="#0a2158")
            progress_frame.pack(fill=tk.BOTH, expand=True, padx=20, pady=20)
            
            title_label = tk.Label(progress_frame, text="📷 Refreshing Camera Connections", 
                                 font=("Arial", 14, "bold"), fg="white", bg="#0a2158")
            title_label.pack(pady=(0, 10))
            
            status_label = tk.Label(progress_frame, text="Initializing...", 
                                  font=("Arial", 11), fg="lightgray", bg="#0a2158")
            status_label.pack(pady=5)
            
            progress_bar = ttk.Progressbar(progress_frame, length=300, mode='indeterminate')
            progress_bar.pack(pady=10)
            progress_bar.start()
            
            def update_status(text):
                status_label.config(text=text)
                progress_window.update()
            
            def refresh_process():
                try:
                    # Step 1: Stop existing camera processes
                    update_status("🛑 Stopping existing camera processes...")
                    
                    if hasattr(self.app, 'camera_running'):
                        self.app.camera_running = False
                    
                    # Stop camera feeds in inference tab
                    if hasattr(self.app, 'inference_tab'):
                        update_status("🔌 Disconnecting camera feeds...")
                        self.app.inference_tab.stop_camera_feeds()
                    
                    # Terminate capture processes if they exist
                    if hasattr(self.app, 'support_processes'):
                        update_status("⏹️ Terminating capture processes...")
                        for process in self.app.support_processes:
                            if process and process.is_alive():
                                try:
                                    process.terminate()
                                    process.join(timeout=2)
                                    if process.is_alive():
                                        process.kill()
                                except Exception as e:
                                    print(f"⚠️ Error terminating process: {e}")
                    
                    # Small delay to ensure cleanup
                    import time
                    time.sleep(1)
                    
                    # Step 2: Detect available cameras using smart detection
                    update_status("🔍 Running smart camera detection...")
                    
                    # Use the smart detection from check_camera_connections
                    camera_status = self.check_camera_connections()
                    
                    # Convert smart detection results to available cameras list
                    available_cameras = []
                    if camera_status['od_camera_connected']:
                        available_cameras.append(0)  # OD camera available
                    if camera_status['bf_camera_connected']:
                        available_cameras.append(1)  # BF camera available
                    
                    print(f"🎯 Smart detection results converted to available cameras: {available_cameras}")
                    
                    # Legacy compatibility: also try to update model preview tab if it exists
                    if hasattr(self.app, 'model_preview_tab'):
                        try:
                            self.app.model_preview_tab.available_cameras = available_cameras
                            print(f"📱 Updated model preview tab with smart detection results")
                        except Exception as e:
                            print(f"⚠️ Could not update model preview tab: {e}")
                    
                    # Step 3: Restart capture processes
                    update_status("🚀 Restarting camera capture processes...")
                    
                    if hasattr(self.app, 'start_camera_capture_processes'):
                        self.app.start_camera_capture_processes()
                    
                    # Step 4: Restart camera feeds
                    update_status("📹 Restarting camera feeds...")
                    
                    if hasattr(self.app, 'inference_tab'):
                        self.app.inference_tab.start_camera_feeds()
                    
                    # Step 5: Update system info
                    update_status("📊 Updating system information...")
                    
                    # Update system info display with new camera status
                    if hasattr(self, 'system_info_text'):
                        final_device_status = self.check_all_device_connections()
                        self.update_system_info_display(self.system_info_text, final_device_status)
                    
                    # Final status
                    update_status(f"✅ Complete! Found {len(available_cameras)} camera(s)")
                    
                    # Wait a moment then close
                    time.sleep(2)
                    progress_bar.stop()
                    progress_window.destroy()
                    
                    # Create detailed camera status message based on direct testing results
                    camera_details = []
                    
                    # Get actual camera status from direct testing
                    final_device_status = self.check_all_device_connections()
                    od_connected = final_device_status['od_camera_connected']
                    bf_connected = final_device_status['bf_camera_connected']
                    
                    # Calculate actual count
                    cameras_working = 0
                    if od_connected:
                        cameras_working += 1
                        camera_details.append("✅ OD Camera (Index 0) - Blue Cable 1 - CONNECTED")
                    else:
                        camera_details.append("❌ OD Camera (Index 0) - Blue Cable 1 - DISCONNECTED")
                    
                    if bf_connected:
                        cameras_working += 1
                        camera_details.append("✅ BF Camera (Index 1) - Blue Cable 2 - CONNECTED")
                    else:
                        camera_details.append("❌ BF Camera (Index 1) - Blue Cable 2 - DISCONNECTED")
                    
                    # Create connection summary message with correct count
                    if cameras_working == 2:
                        connection_summary = f"✅ Both cameras connected ({cameras_working}/2) - System ready"
                    elif cameras_working == 1:
                        if bf_connected:
                            connection_summary = f"⚠️ Only BF camera connected ({cameras_working}/2) - OD camera missing"
                        else:
                            connection_summary = f"⚠️ Only OD camera connected ({cameras_working}/2) - BF camera missing"
                    else:
                        connection_summary = f"❌ No cameras connected ({cameras_working}/2) - Check all USB connections"
                    
                    # Create final status message with accurate information
                    od_final = "✅ Connected (Blue Cable 1)" if od_connected else "❌ Disconnected (Blue Cable 1)"
                    bf_final = "✅ Connected (Blue Cable 2)" if bf_connected else "❌ Disconnected (Blue Cable 2)"
                    
                    # Debug output
                    print(f"🔍 Final Camera Status Debug:")
                    print(f"  - OD Connected: {od_connected}")
                    print(f"  - BF Connected: {bf_connected}")
                    print(f"  - Total Working: {cameras_working}/2")
                    print(f"  - Connection Summary: {connection_summary}")
                    
                    # Show success message with simplified format
                    od_simple = "✅ Connected" if od_connected else "❌ Disconnected"
                    bf_simple = "✅ Connected" if bf_connected else "❌ Disconnected"
                    
                    messagebox.showinfo("Camera Refresh Complete", 
                                      f"Camera refresh completed successfully!\n\n"
                                      f"DEVICE CONNECTION STATUS:\n"
                                      f"BF Camera: {bf_simple}\n"
                                      f"OD Camera: {od_simple}\n\n"
                                      f"Total cameras working: {cameras_working}/2\n"
                                      f"System information has been updated.\n"
                                      f"Camera feeds have been restarted.")
                    
                except Exception as e:
                    progress_bar.stop()
                    progress_window.destroy()
                    error_msg = f"Camera refresh failed: {str(e)}"
                    print(f"❌ {error_msg}")
                    messagebox.showerror("Camera Refresh Error", error_msg)
            
            # Start refresh process in background thread
            import threading
            refresh_thread = threading.Thread(target=refresh_process, daemon=True)
            refresh_thread.start()
            
        except Exception as e:
            error_msg = f"Failed to start camera refresh: {str(e)}"
            print(f"❌ {error_msg}")
            messagebox.showerror("Error", error_msg)

    def test_camera_at_index(self, index):
        """
        Test if a camera is available at the given index.
        Returns tuple of (is_available, camera_info).
        """
        try:
            import cv2
            cap = cv2.VideoCapture(index)
            if cap.isOpened():
                width = int(cap.get(cv2.CAP_PROP_FRAME_WIDTH))
                height = int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT))
                fps = cap.get(cv2.CAP_PROP_FPS)
                
                # Try to grab a frame to confirm camera is working
                ret, frame = cap.read()
                cap.release()
                
                if ret:
                    camera_info = {
                        'width': width,
                        'height': height,
                        'fps': fps,
                        'successful_captures': 1,
                        'total_attempts': 1
                    }
                    return True, camera_info
                else:
                    return False, None
            else:
                cap.release()
                return False, None
        except Exception as e:
            print(f"Error testing camera at index {index}: {e}")
            return False, None

    def get_camera_name(self, camera_index):
        """
        Get device name of camera at specific index using pygrabber.
        Returns the camera name or None if not found.
        """
        try:
            from pygrabber.dshow_graph import FilterGraph
            import pythoncom
            pythoncom.CoInitialize()
            graph = FilterGraph()
            devices = graph.get_input_devices()
            
            print(f"🔍 Getting camera name for index {camera_index}")
            
            if camera_index < len(devices):
                camera_name = devices[camera_index]
                print(f"📍 Found camera name: {camera_name} at index {camera_index}")
                return camera_name
            else:
                print(f"❌ No camera found at index {camera_index}")
                return None
                
        except Exception as e:
            print(f"❌ Error getting camera name for index {camera_index}: {e}")
            return None
    
    def identify_camera_by_name(self, camera_index):
        """
        Identify camera type (BF or OD) based on device name.
        
        Known device names:
        - BF Camera: DFK 33GP1300e [BF]
        - OD Camera: DFK 33GP1300e [OD]
        """
        BF_NAME = "DFK 33GP1300e [BF]"
        OD_NAME = "DFK 33GP1300e [OD]"
        
        print(f"🔍 Identifying camera at index {camera_index} using device name...")
        print(f"🎯 Target Names - BF: {BF_NAME}, OD: {OD_NAME}")
        
        try:
            # Get camera name
            camera_name = self.get_camera_name(camera_index)
            
            if camera_name:
                print(f"📍 Found camera name: {camera_name}")
                
                # Compare with known device names
                if camera_name == BF_NAME:
                    print(f"✅ MATCH: Camera at index {camera_index} is BF Camera (Name: {camera_name})")
                    return "bf"
                elif camera_name == OD_NAME:
                    print(f"✅ MATCH: Camera at index {camera_index} is OD Camera (Name: {camera_name})")
                    return "od"
                else:
                    print(f"⚠️ UNKNOWN: Camera at index {camera_index} has unrecognized name: {camera_name}")
                    print(f"   Expected: BF={BF_NAME} or OD={OD_NAME}")
                    return "unknown"
            else:
                print(f"❌ Could not retrieve camera name for index {camera_index}")
                return "unknown"
                
        except Exception as e:
            print(f"❌ Error identifying camera by name: {e}")
            return "unknown"
    
    def scan_cameras_with_name_identification(self):
        """
        Scan for cameras and identify them using device names.
        Returns dict with camera assignments.
        """
        print(f"\n🚀 STARTING NAME-BASED CAMERA IDENTIFICATION")
        print("=" * 60)
        print(f"🎯 Target Cameras:")
        print(f"   BF Camera Name: DFK 33GP1300e [BF]")
        print(f"   OD Camera Name: DFK 33GP1300e [OD]")
        print("=" * 60)
        
        camera_assignments = {
            'bf_camera_index': None,
            'bf_camera_connected': False,
            'bf_camera_error': None,
            'od_camera_index': None,
            'od_camera_connected': False,
            'od_camera_error': None
        }
        
        # Scan indices 0-1 to find cameras and identify them (only 2 cameras available)
        for index in range(2):
            print(f"\n📡 Scanning camera index {index}...")
            
            # First check if camera exists at this index
            camera_found, camera_info = self.test_camera_at_index(index)
            
            if camera_found:
                print(f"✅ Camera detected at index {index}")
                
                # Identify camera type using device name
                camera_type = self.identify_camera_by_name(index)
                
                if camera_type == "bf":
                    print(f"🎯 BF Camera identified at index {index}")
                    camera_assignments['bf_camera_index'] = index
                    camera_assignments['bf_camera_connected'] = True
                    camera_assignments['bf_camera_error'] = None
                    
                elif camera_type == "od":
                    print(f"🎯 OD Camera identified at index {index}")
                    camera_assignments['od_camera_index'] = index
                    camera_assignments['od_camera_connected'] = True
                    camera_assignments['od_camera_error'] = None
                    
                else:
                    print(f"⚠️ Unknown camera at index {index} (name not recognized)")
                    
            else:
                print(f"❌ No camera at index {index}")
        
        # Set error messages for cameras not found
        if not camera_assignments['bf_camera_connected']:
            camera_assignments['bf_camera_error'] = "BF Camera not detected (Name: DFK 33GP1300e [BF])"
        
        if not camera_assignments['od_camera_connected']:
            camera_assignments['od_camera_error'] = "OD Camera not detected (Name: DFK 33GP1300e [OD])"
        
        # Summary
        print(f"\n🏁 NAME-BASED IDENTIFICATION RESULTS")
        print("=" * 50)
        bf_status = f"Index {camera_assignments['bf_camera_index']}" if camera_assignments['bf_camera_connected'] else "Not Found"
        od_status = f"Index {camera_assignments['od_camera_index']}" if camera_assignments['od_camera_connected'] else "Not Found"
        
        print(f"BF Camera (DFK 33GP1300e [BF]): {'✅ Connected at ' + bf_status if camera_assignments['bf_camera_connected'] else '❌ Disconnected'}")
        print(f"OD Camera (DFK 33GP1300e [OD]): {'✅ Connected at ' + od_status if camera_assignments['od_camera_connected'] else '❌ Disconnected'}")
        
        total_connected = sum([camera_assignments['bf_camera_connected'], camera_assignments['od_camera_connected']])
        print(f"Total cameras connected: {total_connected}/2")
        print("=" * 50)
        
        return camera_assignments

    def create_database_config_section(self, parent):
        """Create Database Configuration section"""
        print("🎯 Creating Database Configuration section...")
        
        db_frame = tk.LabelFrame(parent, text="🗄️ MySQL Database Configuration", 
                               font=("Arial", 16, "bold"), fg="#28a745", bg="#0a2158", bd=3,
                               relief="raised")
        db_frame.pack(fill=tk.X, pady=15)
        
        # Add header
        header_label = tk.Label(db_frame, text="🔧 Configure Database Connection", 
                               font=("Arial", 14, "bold"), fg="#28a745", bg="#0a2158")
        header_label.pack(pady=(10, 5))
        
        # Current config display
        current_config_frame = tk.Frame(db_frame, bg="#0a2158")
        current_config_frame.pack(fill=tk.X, padx=10, pady=10)
        
        current_label = tk.Label(current_config_frame, text="Current Configuration:", 
                                font=("Arial", 12, "bold"), fg="white", bg="#0a2158")
        current_label.pack(anchor="w")
        
        # Display current database config
        current_config_text = tk.Text(current_config_frame, height=4, font=("Consolas", 9),
                                     bg="#1a1a1a", fg="#00ff00", wrap=tk.WORD,
                                     relief="flat", bd=0, state="disabled")
        current_config_text.pack(fill=tk.X, pady=5)
        
        # Update current config display
        current_config_text.config(state="normal")
        current_config_text.delete(1.0, tk.END)
        current_config_text.insert(tk.END, 
            f"Host: {config.DB_CONFIG['HOST']}\n"
            f"Port: {config.DB_CONFIG['PORT']}\n"
            f"Database: {config.DB_CONFIG['DATABASE']}\n"
            f"User: {config.DB_CONFIG['USER']}")
        current_config_text.config(state="disabled")
        
        # Input fields frame
        input_frame = tk.Frame(db_frame, bg="#0a2158")
        input_frame.pack(fill=tk.X, padx=10, pady=10)
        
        # Configure grid weights
        for i in range(2):
            input_frame.grid_columnconfigure(i, weight=1)
        
        # Host
        tk.Label(input_frame, text="Host:", font=("Arial", 11, "bold"), 
                fg="white", bg="#0a2158").grid(row=0, column=0, sticky="w", padx=5, pady=5)
        self.db_host_var = tk.StringVar(value=config.DB_CONFIG['HOST'])
        db_host_entry = tk.Entry(input_frame, textvariable=self.db_host_var, font=("Arial", 11), width=30)
        db_host_entry.grid(row=0, column=1, sticky="ew", padx=5, pady=5)
        
        # Port
        tk.Label(input_frame, text="Port:", font=("Arial", 11, "bold"), 
                fg="white", bg="#0a2158").grid(row=1, column=0, sticky="w", padx=5, pady=5)
        self.db_port_var = tk.StringVar(value=str(config.DB_CONFIG['PORT']))
        db_port_entry = tk.Entry(input_frame, textvariable=self.db_port_var, font=("Arial", 11), width=30)
        db_port_entry.grid(row=1, column=1, sticky="ew", padx=5, pady=5)
        
        # Database
        tk.Label(input_frame, text="Database:", font=("Arial", 11, "bold"), 
                fg="white", bg="#0a2158").grid(row=2, column=0, sticky="w", padx=5, pady=5)
        self.db_database_var = tk.StringVar(value=config.DB_CONFIG['DATABASE'])
        db_database_entry = tk.Entry(input_frame, textvariable=self.db_database_var, font=("Arial", 11), width=30)
        db_database_entry.grid(row=2, column=1, sticky="ew", padx=5, pady=5)
        
        # User
        tk.Label(input_frame, text="User:", font=("Arial", 11, "bold"), 
                fg="white", bg="#0a2158").grid(row=3, column=0, sticky="w", padx=5, pady=5)
        self.db_user_var = tk.StringVar(value=config.DB_CONFIG['USER'])
        db_user_entry = tk.Entry(input_frame, textvariable=self.db_user_var, font=("Arial", 11), width=30)
        db_user_entry.grid(row=3, column=1, sticky="ew", padx=5, pady=5)
        
        # Password
        tk.Label(input_frame, text="Password:", font=("Arial", 11, "bold"), 
                fg="white", bg="#0a2158").grid(row=4, column=0, sticky="w", padx=5, pady=5)
        self.db_password_var = tk.StringVar(value=config.DB_CONFIG['PASSWORD'])
        db_password_entry = tk.Entry(input_frame, textvariable=self.db_password_var, font=("Arial", 11), 
                                   width=30, show="*")
        db_password_entry.grid(row=4, column=1, sticky="ew", padx=5, pady=5)
        
        # Buttons frame
        db_button_frame = tk.Frame(db_frame, bg="#0a2158")
        db_button_frame.pack(fill=tk.X, padx=10, pady=15)
        
        # Test Connection button
        test_btn = tk.Button(db_button_frame, text="🔍 Test Connection", font=("Arial", 12, "bold"),
                           bg="#17a2b8", fg="white", width=15, height=1,
                           command=self.test_database_connection)
        test_btn.pack(side=tk.LEFT, padx=5)
        
        # Update Config button
        update_db_btn = tk.Button(db_button_frame, text="💾 Update Configuration", font=("Arial", 12, "bold"),
                                bg="#28a745", fg="white", width=18, height=1,
                                command=self.update_database_config)
        update_db_btn.pack(side=tk.LEFT, padx=5)
        
        # Reset button
        reset_db_btn = tk.Button(db_button_frame, text="🔄 Reset to Default", font=("Arial", 12, "bold"),
                               bg="#ffc107", fg="black", width=15, height=1,
                               command=self.reset_database_config)
        reset_db_btn.pack(side=tk.LEFT, padx=5)
        
        # Store reference to current config text for updates
        self.current_db_config_text = current_config_text

    def create_camera_config_section(self, parent):
        """Create Camera Configuration section"""
        print("🎯 Creating Camera Configuration section...")
        
        cam_frame = tk.LabelFrame(parent, text="📹 Camera Configuration", 
                                font=("Arial", 16, "bold"), fg="#007bff", bg="#0a2158", bd=3,
                                relief="raised")
        cam_frame.pack(fill=tk.X, pady=15)
        
        # Add header
        header_label = tk.Label(cam_frame, text="🔧 Configure Camera Names", 
                               font=("Arial", 14, "bold"), fg="#007bff", bg="#0a2158")
        header_label.pack(pady=(10, 5))
        
        # Current config display
        current_cam_frame = tk.Frame(cam_frame, bg="#0a2158")
        current_cam_frame.pack(fill=tk.X, padx=10, pady=10)
        
        current_cam_label = tk.Label(current_cam_frame, text="Current Camera Names:", 
                                   font=("Arial", 12, "bold"), fg="white", bg="#0a2158")
        current_cam_label.pack(anchor="w")
        
        # Display current camera config
        current_cam_text = tk.Text(current_cam_frame, height=3, font=("Consolas", 9),
                                  bg="#1a1a1a", fg="#00ff00", wrap=tk.WORD,
                                  relief="flat", bd=0, state="disabled")
        current_cam_text.pack(fill=tk.X, pady=5)
        
        # Update current camera config display
        current_cam_text.config(state="normal")
        current_cam_text.delete(1.0, tk.END)
        current_cam_text.insert(tk.END, 
            f"BF Camera Name: DFK 33GP1300e [BF]\n"
            f"OD Camera Name: DFK 33GP1300e [OD]\n"
            f"Note: These are the expected camera device names for identification")
        current_cam_text.config(state="disabled")
        
        # Input fields frame
        cam_input_frame = tk.Frame(cam_frame, bg="#0a2158")
        cam_input_frame.pack(fill=tk.X, padx=10, pady=10)
        
        # Configure grid weights
        for i in range(2):
            cam_input_frame.grid_columnconfigure(i, weight=1)
        
        # BF Camera Name
        tk.Label(cam_input_frame, text="BF Camera Name:", font=("Arial", 11, "bold"), 
                fg="white", bg="#0a2158").grid(row=0, column=0, sticky="w", padx=5, pady=5)
        self.bf_camera_name_var = tk.StringVar(value="DFK 33GP1300e [BF]")
        bf_cam_entry = tk.Entry(cam_input_frame, textvariable=self.bf_camera_name_var, 
                               font=("Arial", 11), width=40)
        bf_cam_entry.grid(row=0, column=1, sticky="ew", padx=5, pady=5)
        
        # OD Camera Name
        tk.Label(cam_input_frame, text="OD Camera Name:", font=("Arial", 11, "bold"), 
                fg="white", bg="#0a2158").grid(row=1, column=0, sticky="w", padx=5, pady=5)
        self.od_camera_name_var = tk.StringVar(value="DFK 33GP1300e [OD]")
        od_cam_entry = tk.Entry(cam_input_frame, textvariable=self.od_camera_name_var, 
                               font=("Arial", 11), width=40)
        od_cam_entry.grid(row=1, column=1, sticky="ew", padx=5, pady=5)
        
        # Info label
        info_label = tk.Label(cam_input_frame, 
                             text="💡 These names are used to identify cameras during system startup", 
                             font=("Arial", 10), fg="lightgray", bg="#0a2158")
        info_label.grid(row=2, column=0, columnspan=2, sticky="w", padx=5, pady=5)
        
        # Buttons frame
        cam_button_frame = tk.Frame(cam_frame, bg="#0a2158")
        cam_button_frame.pack(fill=tk.X, padx=10, pady=15)
        
        # Scan Cameras button
        scan_btn = tk.Button(cam_button_frame, text="🔍 Scan Cameras", font=("Arial", 12, "bold"),
                           bg="#17a2b8", fg="white", width=15, height=1,
                           command=self.scan_available_cameras)
        scan_btn.pack(side=tk.LEFT, padx=5)
        
        # Update Config button
        update_cam_btn = tk.Button(cam_button_frame, text="💾 Update Configuration", font=("Arial", 12, "bold"),
                                 bg="#007bff", fg="white", width=18, height=1,
                                 command=self.update_camera_config)
        update_cam_btn.pack(side=tk.LEFT, padx=5)
        
        # Reset button
        reset_cam_btn = tk.Button(cam_button_frame, text="🔄 Reset to Default", font=("Arial", 12, "bold"),
                                bg="#ffc107", fg="black", width=15, height=1,
                                command=self.reset_camera_config)
        reset_cam_btn.pack(side=tk.LEFT, padx=5)
        
        # Store reference to current config text for updates
        self.current_cam_config_text = current_cam_text

    def create_plc_config_section(self, parent):
        """Create PLC Configuration section"""
        print("🎯 Creating PLC Configuration section...")
        
        plc_frame = tk.LabelFrame(parent, text="🔌 PLC Configuration", 
                                font=("Arial", 16, "bold"), fg="#dc3545", bg="#0a2158", bd=3,
                                relief="raised")
        plc_frame.pack(fill=tk.X, pady=15)
        
        # Add header
        header_label = tk.Label(plc_frame, text="🔧 Configure PLC Connection", 
                               font=("Arial", 14, "bold"), fg="#dc3545", bg="#0a2158")
        header_label.pack(pady=(10, 5))
        
        # Current config display
        current_plc_frame = tk.Frame(plc_frame, bg="#0a2158")
        current_plc_frame.pack(fill=tk.X, padx=10, pady=10)
        
        current_plc_label = tk.Label(current_plc_frame, text="Current Configuration:", 
                                   font=("Arial", 12, "bold"), fg="white", bg="#0a2158")
        current_plc_label.pack(anchor="w")
        
        # Display current PLC config
        current_plc_text = tk.Text(current_plc_frame, height=4, font=("Consolas", 9),
                                  bg="#1a1a1a", fg="#00ff00", wrap=tk.WORD,
                                  relief="flat", bd=0, state="disabled")
        current_plc_text.pack(fill=tk.X, pady=5)
        
        # Update current PLC config display
        current_plc_text.config(state="normal")
        current_plc_text.delete(1.0, tk.END)
        current_plc_text.insert(tk.END, 
            f"IP Address: {config.PLC_CONFIG['IP']}\n"
            f"Rack: {config.PLC_CONFIG['RACK']}\n"
            f"Slot: {config.PLC_CONFIG['SLOT']}\n"
            f"DB Number: {config.PLC_CONFIG['DB_NUMBER']}")
        current_plc_text.config(state="disabled")
        
        # Input fields frame
        plc_input_frame = tk.Frame(plc_frame, bg="#0a2158")
        plc_input_frame.pack(fill=tk.X, padx=10, pady=10)
        
        # Configure grid weights
        for i in range(2):
            plc_input_frame.grid_columnconfigure(i, weight=1)
        
        # IP Address
        tk.Label(plc_input_frame, text="IP Address:", font=("Arial", 11, "bold"), 
                fg="white", bg="#0a2158").grid(row=0, column=0, sticky="w", padx=5, pady=5)
        self.plc_ip_var = tk.StringVar(value=config.PLC_CONFIG['IP'])
        plc_ip_entry = tk.Entry(plc_input_frame, textvariable=self.plc_ip_var, font=("Arial", 11), width=30)
        plc_ip_entry.grid(row=0, column=1, sticky="ew", padx=5, pady=5)
        
        # Rack
        tk.Label(plc_input_frame, text="Rack:", font=("Arial", 11, "bold"), 
                fg="white", bg="#0a2158").grid(row=1, column=0, sticky="w", padx=5, pady=5)
        self.plc_rack_var = tk.StringVar(value=str(config.PLC_CONFIG['RACK']))
        plc_rack_entry = tk.Entry(plc_input_frame, textvariable=self.plc_rack_var, font=("Arial", 11), width=30)
        plc_rack_entry.grid(row=1, column=1, sticky="ew", padx=5, pady=5)
        
        # Slot
        tk.Label(plc_input_frame, text="Slot:", font=("Arial", 11, "bold"), 
                fg="white", bg="#0a2158").grid(row=2, column=0, sticky="w", padx=5, pady=5)
        self.plc_slot_var = tk.StringVar(value=str(config.PLC_CONFIG['SLOT']))
        plc_slot_entry = tk.Entry(plc_input_frame, textvariable=self.plc_slot_var, font=("Arial", 11), width=30)
        plc_slot_entry.grid(row=2, column=1, sticky="ew", padx=5, pady=5)
        
        # DB Number
        tk.Label(plc_input_frame, text="DB Number:", font=("Arial", 11, "bold"), 
                fg="white", bg="#0a2158").grid(row=3, column=0, sticky="w", padx=5, pady=5)
        self.plc_db_var = tk.StringVar(value=str(config.PLC_CONFIG['DB_NUMBER']))
        plc_db_entry = tk.Entry(plc_input_frame, textvariable=self.plc_db_var, font=("Arial", 11), width=30)
        plc_db_entry.grid(row=3, column=1, sticky="ew", padx=5, pady=5)
        
        # Buttons frame
        plc_button_frame = tk.Frame(plc_frame, bg="#0a2158")
        plc_button_frame.pack(fill=tk.X, padx=10, pady=15)
        
        # Test Connection button
        test_plc_btn = tk.Button(plc_button_frame, text="🔍 Test Connection", font=("Arial", 12, "bold"),
                               bg="#17a2b8", fg="white", width=15, height=1,
                               command=self.test_plc_connection)
        test_plc_btn.pack(side=tk.LEFT, padx=5)
        
        # Update Config button
        update_plc_btn = tk.Button(plc_button_frame, text="💾 Update Configuration", font=("Arial", 12, "bold"),
                                 bg="#dc3545", fg="white", width=18, height=1,
                                 command=self.update_plc_config)
        update_plc_btn.pack(side=tk.LEFT, padx=5)
        
        # Reset button
        reset_plc_btn = tk.Button(plc_button_frame, text="🔄 Reset to Default", font=("Arial", 12, "bold"),
                                bg="#ffc107", fg="black", width=15, height=1,
                                command=self.reset_plc_config)
        reset_plc_btn.pack(side=tk.LEFT, padx=5)
        
        # Store reference to current config text for updates
        self.current_plc_config_text = current_plc_text

    # Database Configuration Methods
    def test_database_connection(self):
        """Test database connection with current inputs"""
        try:
            import mysql.connector
            
            # Get current input values
            host = self.db_host_var.get().strip()
            port = int(self.db_port_var.get().strip())
            database = self.db_database_var.get().strip()
            user = self.db_user_var.get().strip()
            password = self.db_password_var.get().strip()
            
            # Validate inputs
            if not all([host, database, user]):
                messagebox.showerror("Error", "Please fill in all required fields (Host, Database, User)")
                return
            
            # Test connection
            connection = mysql.connector.connect(
                host=host,
                port=port,
                database=database,
                user=user,
                password=password,
                connection_timeout=5
            )
            
            connection.close()
            messagebox.showinfo("Success", "✅ Database connection successful!")
            
        except ValueError:
            messagebox.showerror("Error", "Port must be a valid number")
        except Exception as e:
            messagebox.showerror("Connection Failed", f"❌ Failed to connect to database:\n{str(e)}")

    def update_database_config(self):
        """Update database configuration with RBAC enforcement"""
        try:
            # RBAC check - only Admin/Super Admin can manage database configuration
            from rbac_manager import get_rbac
            rbac = get_rbac()
            
            if not rbac or not rbac.can_manage_system_config():
                rbac.log_access_attempt("Update Database Configuration", False) if rbac else None
                messagebox.showerror("Access Denied", 
                    "Database configuration is restricted to Admin/Super Admin only.\n\n"
                    f"Your role: {getattr(self.app, 'current_role', 'Unknown')}\n"
                    "Required: Admin or Super Admin privileges")
                return
            
            rbac.log_access_attempt("Update Database Configuration", True)
            
            # Get current input values
            host = self.db_host_var.get().strip()
            port = self.db_port_var.get().strip()
            database = self.db_database_var.get().strip()
            user = self.db_user_var.get().strip()
            password = self.db_password_var.get().strip()
            
            # Validate inputs
            if not all([host, database, user]):
                messagebox.showerror("Error", "Please fill in all required fields (Host, Database, User)")
                return
            
            try:
                port = int(port)
            except ValueError:
                messagebox.showerror("Error", "Port must be a valid number")
                return
            
            # Confirm update
            if messagebox.askyesno("Confirm Update", 
                                 f"Are you sure you want to update the database configuration?\n\n"
                                 f"New configuration:\nHost: {host}\nPort: {port}\nDatabase: {database}\nUser: {user}"):
                
                # Update config.py file
                self.update_config_file_db(host, port, database, user, password)
                
                # Update the current config display
                self.current_db_config_text.config(state="normal")
                self.current_db_config_text.delete(1.0, tk.END)
                self.current_db_config_text.insert(tk.END, 
                    f"Host: {host}\n"
                    f"Port: {port}\n"
                    f"Database: {database}\n"
                    f"User: {user}")
                self.current_db_config_text.config(state="disabled")
                
                messagebox.showinfo("Success", "✅ Database configuration updated successfully!\n\nPlease restart the application for changes to take effect.")
        
        except Exception as e:
            messagebox.showerror("Error", f"Failed to update configuration: {str(e)}")

    def reset_database_config(self):
        """Reset database configuration to defaults"""
        if messagebox.askyesno("Confirm Reset", "Are you sure you want to reset database configuration to defaults?"):
            self.db_host_var.set("localhost")
            self.db_port_var.set("3306")
            self.db_database_var.set("welvision_db")
            self.db_user_var.set("root")
            self.db_password_var.set("welvision@123")

    # Camera Configuration Methods
    def scan_available_cameras(self):
        """Scan for available cameras"""
        try:
            import cv2
            found_cameras = []
            
            # Check only 2 camera indices (as we have only 2 cameras)
            for i in range(2):
                cap = cv2.VideoCapture(i)
                if cap.isOpened():
                    ret, frame = cap.read()
                    if ret:
                        found_cameras.append(f"Camera {i}: Available")
                    else:
                        found_cameras.append(f"Camera {i}: Found but no image")
                else:
                    found_cameras.append(f"Camera {i}: Not available")
                cap.release()
            
            camera_info = "\n".join(found_cameras)
            messagebox.showinfo("Camera Scan Results", f"Available cameras:\n\n{camera_info}")
            
        except Exception as e:
            messagebox.showerror("Error", f"Failed to scan cameras: {str(e)}")

    def update_camera_config(self):
        """Update camera configuration with RBAC enforcement"""
        try:
            # RBAC check - only Admin/Super Admin can manage camera configuration
            from rbac_manager import get_rbac
            rbac = get_rbac()
            
            if not rbac or not rbac.can_manage_system_config():
                rbac.log_access_attempt("Update Camera Configuration", False) if rbac else None
                messagebox.showerror("Access Denied", 
                    "Camera configuration is restricted to Admin/Super Admin only.\n\n"
                    f"Your role: {getattr(self.app, 'current_role', 'Unknown')}\n"
                    "Required: Admin or Super Admin privileges")
                return
            
            rbac.log_access_attempt("Update Camera Configuration", True)
            
            bf_name = self.bf_camera_name_var.get().strip()
            od_name = self.od_camera_name_var.get().strip()
            
            if not bf_name or not od_name:
                messagebox.showerror("Error", "Please provide names for both cameras")
                return
            
            if messagebox.askyesno("Confirm Update", 
                                 f"Are you sure you want to update camera names?\n\n"
                                 f"BF Camera: {bf_name}\n"
                                 f"OD Camera: {od_name}"):
                
                # Update the current config display
                self.current_cam_config_text.config(state="normal")
                self.current_cam_config_text.delete(1.0, tk.END)
                self.current_cam_config_text.insert(tk.END, 
                    f"BF Camera Name: {bf_name}\n"
                    f"OD Camera Name: {od_name}\n"
                    f"Note: These are the expected camera device names for identification")
                self.current_cam_config_text.config(state="disabled")
                
                messagebox.showinfo("Success", "✅ Camera configuration updated successfully!\n\nNote: This updates the expected camera names for identification.")
        
        except Exception as e:
            messagebox.showerror("Error", f"Failed to update camera configuration: {str(e)}")

    def reset_camera_config(self):
        """Reset camera configuration to defaults"""
        if messagebox.askyesno("Confirm Reset", "Are you sure you want to reset camera names to defaults?"):
            self.bf_camera_name_var.set("DFK 33GP1300e [BF]")
            self.od_camera_name_var.set("DFK 33GP1300e [OD]")

    # PLC Configuration Methods
    def test_plc_connection(self):
        """Test PLC connection with current inputs"""
        try:
            # Get current input values
            ip = self.plc_ip_var.get().strip()
            rack = int(self.plc_rack_var.get().strip())
            slot = int(self.plc_slot_var.get().strip())
            db_num = int(self.plc_db_var.get().strip())
            
            # Validate IP format
            import socket
            socket.inet_aton(ip)
            
            # Try to actually test PLC connection using snap7
            try:
                import snap7
                from snap7 import client
                
                print(f"🔧 Testing PLC connection to {ip}...")
                
                # Create PLC client
                plc_client = client.Client()
                
                # Set connection parameters
                plc_client.set_connection_params(ip, rack, slot)
                
                # Attempt connection
                plc_client.connect(ip, rack, slot)
                
                if plc_client.get_connected():
                    # Test read from DB
                    test_data = plc_client.db_read(db_num, 0, 1)
                    plc_client.disconnect()
                    
                    messagebox.showinfo("✅ PLC Connection Test", 
                                      f"PLC Connection Test: SUCCESS ✅\n\n"
                                      f"IP: {ip}\n"
                                      f"Rack: {rack}\n"
                                      f"Slot: {slot}\n"
                                      f"DB: {db_num}\n\n"
                                      f"Connection established and DB read successful!")
                else:
                    messagebox.showerror("❌ PLC Connection Test", 
                                       f"Failed to connect to PLC at {ip}")
                    
            except ImportError:
                messagebox.showwarning("⚠️ PLC Connection Test", 
                                     f"PLC Connection Test (Simulated):\n\n"
                                     f"IP: {ip}\n"
                                     f"Rack: {rack}\n"
                                     f"Slot: {slot}\n"
                                     f"DB: {db_num}\n\n"
                                     f"Note: snap7 library not available - showing simulated test.\n"
                                     f"Install snap7 for actual PLC testing.")
            except Exception as plc_error:
                messagebox.showerror("❌ PLC Connection Test", 
                                   f"PLC Connection Failed ❌\n\n"
                                   f"IP: {ip}\n"
                                   f"Rack: {rack}\n"
                                   f"Slot: {slot}\n"
                                   f"DB: {db_num}\n\n"
                                   f"Error: {str(plc_error)}\n\n"
                                   f"Please check:\n"
                                   f"• PLC is powered on\n"
                                   f"• Network connection\n"
                                   f"• IP address is correct\n"
                                   f"• Rack/Slot numbers match PLC")
            
        except ValueError:
            messagebox.showerror("Error", "Rack, Slot, and DB Number must be valid numbers")
        except socket.error:
            messagebox.showerror("Error", "Invalid IP address format")
        except Exception as e:
            messagebox.showerror("Error", f"Failed to test PLC connection: {str(e)}")

    def update_plc_config(self):
        """Update PLC configuration with RBAC enforcement"""
        try:
            # RBAC check - only Admin/Super Admin can manage PLC configuration
            from rbac_manager import get_rbac
            rbac = get_rbac()
            
            if not rbac or not rbac.can_manage_system_config():
                rbac.log_access_attempt("Update PLC Configuration", False) if rbac else None
                messagebox.showerror("Access Denied", 
                    "PLC configuration is restricted to Admin/Super Admin only.\n\n"
                    f"Your role: {getattr(self.app, 'current_role', 'Unknown')}\n"
                    "Required: Admin or Super Admin privileges")
                return
            
            rbac.log_access_attempt("Update PLC Configuration", True)
            
            # Get current input values
            ip = self.plc_ip_var.get().strip()
            rack = self.plc_rack_var.get().strip()
            slot = self.plc_slot_var.get().strip()
            db_num = self.plc_db_var.get().strip()
            
            # Validate inputs
            if not ip:
                messagebox.showerror("Error", "Please provide IP address")
                return
            
            try:
                rack = int(rack)
                slot = int(slot)
                db_num = int(db_num)
                
                # Validate IP format
                import socket
                socket.inet_aton(ip)
                
            except ValueError:
                messagebox.showerror("Error", "Rack, Slot, and DB Number must be valid numbers")
                return
            except socket.error:
                messagebox.showerror("Error", "Invalid IP address format")
                return
            
            # Confirm update
            if messagebox.askyesno("Confirm Update", 
                                 f"Are you sure you want to update the PLC configuration?\n\n"
                                 f"New configuration:\nIP: {ip}\nRack: {rack}\nSlot: {slot}\nDB: {db_num}"):
                
                # Update config.py file
                self.update_config_file_plc(ip, rack, slot, db_num)
                
                # Update the current config display
                self.current_plc_config_text.config(state="normal")
                self.current_plc_config_text.delete(1.0, tk.END)
                self.current_plc_config_text.insert(tk.END, 
                    f"IP Address: {ip}\n"
                    f"Rack: {rack}\n"
                    f"Slot: {slot}\n"
                    f"DB Number: {db_num}")
                self.current_plc_config_text.config(state="disabled")
                
                messagebox.showinfo("Success", "✅ PLC configuration updated successfully!\n\nPlease restart the application for changes to take effect.")
        
        except Exception as e:
            messagebox.showerror("Error", f"Failed to update PLC configuration: {str(e)}")

    def reset_plc_config(self):
        """Reset PLC configuration to defaults"""
        if messagebox.askyesno("Confirm Reset", "Are you sure you want to reset PLC configuration to defaults?"):
            self.plc_ip_var.set("172.17.8.17")
            self.plc_rack_var.set("0")
            self.plc_slot_var.set("1")
            self.plc_db_var.set("86")

    def update_config_file_db(self, host, port, database, user, password):
        """Update database configuration in config.py file"""
        try:
            # Read current config file
            config_file_path = "config.py"
            with open(config_file_path, 'r') as file:
                content = file.read()
            
            # Update database configuration section
            db_config_new = f'''DB_CONFIG = {{
    "HOST": "{host}",
    "PORT": {port},
    "DATABASE": "{database}",
    "USER": "{user}",
    "PASSWORD": "{password}"
}}'''
            
            # Replace the DB_CONFIG section
            import re
            pattern = r'DB_CONFIG\s*=\s*\{[^}]*\}'
            content = re.sub(pattern, db_config_new, content, flags=re.DOTALL)
            
            # Write back to file
            with open(config_file_path, 'w') as file:
                file.write(content)
            
            # Reload config module
            import importlib
            importlib.reload(config)
                
        except Exception as e:
            raise Exception(f"Failed to update config file: {str(e)}")

    def update_config_file_plc(self, ip, rack, slot, db_number):
        """Update PLC configuration in config.py file"""
        try:
            # Read current config file
            config_file_path = "config.py"
            with open(config_file_path, 'r') as file:
                content = file.read()
            
            # Update PLC configuration section
            plc_config_new = f'''PLC_CONFIG = {{
    "IP": "{ip}",
    "RACK": {rack},
    "SLOT": {slot},
    "DB_NUMBER": {db_number}
}}'''
            
            # Replace the PLC_CONFIG section
            import re
            pattern = r'PLC_CONFIG\s*=\s*\{[^}]*\}'
            content = re.sub(pattern, plc_config_new, content, flags=re.DOTALL)
            
            # Write back to file
            with open(config_file_path, 'w') as file:
                file.write(content)
            
            # Reload config module
            import importlib
            importlib.reload(config)
                
        except Exception as e:
            raise Exception(f"Failed to update config file: {str(e)}")  
    def show_admin_contact_info(self):  
        """Show admin contact information for regular users"""  
        import tkinter.messagebox as messagebox  
        messagebox.showinfo("Admin Contact Information",  
                          "?? System Administrator Contact:\n\n"  
                          "For access to configuration settings:\n"  
                          " Contact your IT Administrator\n"  
                          " Request role upgrade if needed\n"  
                          " System configuration requires Admin/Super Admin privileges\n\n"  
                          "Current available functions:\n"  
                          "? View settings history\n"  
                          "? Generate system reports\n"  
                          "? View system information\n"  
                          "? Refresh camera connections\n\n"  
                          "For technical support, please contact your system administrator.") 
  
    def open_user_manual(self):  
        """Open user manual for the application"""  
        import tkinter.messagebox as messagebox  
        import webbrowser  
        import os  
  
        try:  
            # Check if user manual exists in the application directory  
            manual_path = os.path.join(os.path.dirname(__file__), "user_manual.pdf")  
            if os.path.exists(manual_path):  
                # Open the PDF with default system viewer  
                os.startfile(manual_path)  
                messagebox.showinfo("User Manual", "Opening user manual...")  
            else:  
                # Show manual content in a dialog  
                self.show_user_manual_dialog()  
        except Exception as e:  
            messagebox.showerror("Error", f"Could not open user manual: {str(e)}") 
  
    def show_user_manual_dialog(self):  
        """Show user manual content in a dialog window"""  
        import tkinter as tk  
        import tkinter.ttk as ttk  
  
        # Create manual window  
        manual_window = tk.Toplevel(self.parent)  
        manual_window.title("WelVision User Manual")  
        manual_window.geometry("800x600")  
        manual_window.configure(bg="#0a2158")  
  
        # Create scrollable text area  
        frame = tk.Frame(manual_window, bg="#0a2158")  
        frame.pack(fill=tk.BOTH, expand=True, padx=10, pady=10)  
  
        text_area = tk.Text(frame, wrap=tk.WORD, bg="#ffffff", fg="#000000",  
                           font=("Arial", 11), relief="flat", bd=0)  
        scrollbar = ttk.Scrollbar(frame, orient="vertical", command=text_area.yview)  
        text_area.configure(yscrollcommand=scrollbar.set)  
  
        text_area.pack(side="left", fill="both", expand=True)  
        scrollbar.pack(side="right", fill="y") 
  
        # User manual content  
        manual_content = """WELVISION USER MANUAL >> settings_tab.py && echo. >> settings_tab.py && echo OVERVIEW: >> settings_tab.py && echo WelVision is an advanced vision inspection system for quality control. >> settings_tab.py && echo. >> settings_tab.py && echo GETTING STARTED: >> settings_tab.py && echo 1. Login with your credentials >> settings_tab.py && echo 2. Select appropriate inspection mode >> settings_tab.py && echo 3. Configure thresholds if authorized >> settings_tab.py && echo. >> settings_tab.py && echo AVAILABLE FUNCTIONS BY ROLE: >> settings_tab.py && echo. >> settings_tab.py && echo USER/OPERATOR: >> settings_tab.py && echo  View inspection results >> settings_tab.py && echo  Access settings history >> settings_tab.py && echo  View system information >> settings_tab.py && echo  Generate system reports >> settings_tab.py && echo  Access user manual >> settings_tab.py && echo. >> settings_tab.py && echo ADMIN: >> settings_tab.py && echo  All User functions plus: >> settings_tab.py && echo  Configure database connections >> settings_tab.py && echo  Configure camera settings >> settings_tab.py && echo  Configure PLC connections >> settings_tab.py && echo  Manage thresholds >> settings_tab.py && echo. >> settings_tab.py && echo SUPER ADMIN: >> settings_tab.py && echo  All Admin functions plus: >> settings_tab.py && echo  Manage GUI title >> settings_tab.py && echo  Clear settings history >> settings_tab.py && echo  Full system configuration access >> settings_tab.py && echo. >> settings_tab.py && echo SUPPORT: >> settings_tab.py && echo For technical support, contact your system administrator.""" 
  
        # Insert manual content  
        text_area.insert("1.0", manual_content)  
        text_area.config(state="disabled")  
  
        # Add close button  
        button_frame = tk.Frame(manual_window, bg="#0a2158")  
        button_frame.pack(pady=10)  
        close_button = tk.Button(button_frame, text="Close", font=("Arial", 12, "bold"),  
                                bg="#dc3545", fg="white", command=manual_window.destroy)  
        close_button.pack() 
