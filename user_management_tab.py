"""
User Management Tab for WelVision Application
"""

import tkinter as tk
import tkinter.ttk as ttk
import tkinter.messagebox as messagebox

class UserManagementTab:
    def __init__(self, parent, app_instance):
        self.parent = parent
        self.app = app_instance
        self.setup_tab()
    
    def setup_tab(self):
        """Setup the User Management tab with responsive layout and scrollable content"""
        # Create main container with scrollable capability for full screen compatibility
        main_container = tk.Frame(self.parent, bg="#0a2158")
        main_container.pack(fill=tk.BOTH, expand=True)
        
        # Create canvas and scrollbar for scrolling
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
        
        # Use scrollable_frame as the container with proper padding
        container = tk.Frame(scrollable_frame, bg="#0a2158")
        container.pack(fill=tk.BOTH, expand=True, padx=15, pady=15)
        
        # Check access rights
        if not self.check_access_rights():
            self.show_access_denied(container)
            return
        
        # Title section
        self.setup_title_section(container)
        
        # Content container with notebook for tabs
        content_container = tk.Frame(container, bg="#0a2158")
        content_container.pack(fill=tk.BOTH, expand=True, pady=10)
        
        # Create notebook for tabbed interface
        self.notebook = ttk.Notebook(content_container)
        self.notebook.pack(fill=tk.BOTH, expand=True)
        
        # User Management Tab
        user_tab = tk.Frame(self.notebook, bg="#0a2158")
        self.notebook.add(user_tab, text="👥 User Accounts")
        
        # Setup User Management Tab
        self.setup_user_management_tab(user_tab)
        
        # Load data initially (with delay to ensure widgets are created)
        self.parent.after(100, self.refresh_user_list)
    
    def check_access_rights(self):
        """Check if current user has access to user management using RBAC"""
        from rbac_manager import get_rbac
        rbac = get_rbac()
        
        if rbac:
            return rbac.can_access_user_management()
        
        # Fallback to direct role check if RBAC unavailable
        if not hasattr(self.app, 'current_role'):
            return False
        return self.app.current_role in ['Admin', 'Super Admin']
    
    def show_access_denied(self, parent):
        """Show access denied message"""
        access_frame = tk.Frame(parent, bg="#0a2158")
        access_frame.pack(fill=tk.BOTH, expand=True)
        
        # Center the access denied message
        center_frame = tk.Frame(access_frame, bg="#0a2158")
        center_frame.place(relx=0.5, rely=0.5, anchor="center")
        
        # Access denied icon and message
        tk.Label(center_frame, text="🚫", font=("Arial", 48), 
                fg="#dc3545", bg="#0a2158").pack(pady=(0, 20))
        
        tk.Label(center_frame, text="Access Denied", font=("Arial", 24, "bold"), 
                fg="#dc3545", bg="#0a2158").pack(pady=(0, 10))
        
        tk.Label(center_frame, text="User Management requires Administrator privileges", 
                font=("Arial", 14), fg="white", bg="#0a2158").pack(pady=(0, 20))
        
        tk.Label(center_frame, text="Please contact your system administrator", 
                font=("Arial", 12), fg="#b0c4de", bg="#0a2158").pack()
    
    def setup_user_management_tab(self, parent):
        """Setup the User Management tab content with compact layout"""
        # Content container with two panels
        content_container = tk.Frame(parent, bg="#0a2158")
        content_container.pack(fill=tk.BOTH, expand=True, padx=5, pady=5)
        
        # Left Panel - User List (more space)
        left_panel = tk.Frame(content_container, bg="#0a2158")
        left_panel.pack(side=tk.LEFT, fill=tk.BOTH, expand=True, padx=(0, 5))
        
        self.setup_user_list_panel(left_panel)
        
        # Right Panel - User Details/Form (fixed width)
        right_panel = tk.Frame(content_container, bg="#0a2158")
        right_panel.pack(side=tk.RIGHT, fill=tk.Y, padx=(5, 0))
        
        self.setup_user_form_panel(right_panel)
        
        # Bottom Panel - User Action Buttons (reduced padding)
        bottom_panel = tk.Frame(parent, bg="#0a2158")
        bottom_panel.pack(fill=tk.X, padx=5, pady=5)
        
        self.setup_action_buttons(bottom_panel)
    
    def setup_roller_management_tab(self, parent):
        """Setup the Roller Management tab content"""
        # Content container with two panels
        content_container = tk.Frame(parent, bg="#0a2158")
        content_container.pack(fill=tk.BOTH, expand=True, padx=10, pady=10)
        
        # Left Panel - Roller List
        left_panel = tk.Frame(content_container, bg="#0a2158")
        left_panel.pack(side=tk.LEFT, fill=tk.BOTH, expand=True, padx=(0, 10))
        
        self.setup_roller_list_panel(left_panel)
        
        # Right Panel - Roller Details/Form
        right_panel = tk.Frame(content_container, bg="#0a2158")
        right_panel.pack(side=tk.RIGHT, fill=tk.Y, padx=(10, 0))
        
        self.setup_roller_form_panel(right_panel)
        
        # Bottom Panel - Roller Action Buttons
        bottom_panel = tk.Frame(parent, bg="#0a2158")
        bottom_panel.pack(fill=tk.X, padx=10, pady=(10, 0))
        
        self.setup_roller_action_buttons(bottom_panel)
    
    def setup_title_section(self, parent):
        """Setup the title section"""
        title_frame = tk.Frame(parent, bg="#0a2158")
        title_frame.pack(fill=tk.X, pady=(0, 10))
        
        title_label = tk.Label(title_frame, text="👥 User Management System", 
                              font=("Arial", 20, "bold"), fg="white", bg="#0a2158")
        title_label.pack()
        
        subtitle_label = tk.Label(title_frame, text="Manage user accounts, roles, and passwords", 
                                 font=("Arial", 12), fg="#b0c4de", bg="#0a2158")
        subtitle_label.pack(pady=(5, 0))
        
        # Add help text with warning icon for navigation
        scroll_help = tk.Label(title_frame, text="⚠ Use mouse wheel, arrow keys, or Page Up/Down to scroll", 
                              font=("Arial", 10), fg="#ffc107", bg="#0a2158")
        scroll_help.pack(pady=(5, 0))
    
    def setup_user_list_panel(self, parent):
        """Setup the user list panel"""
        # User List Frame
        list_frame = tk.LabelFrame(parent, text="📊 Current Users", font=("Arial", 12, "bold"), 
                                  fg="white", bg="#1a2b4c", bd=2, relief="groove")
        list_frame.pack(fill=tk.BOTH, expand=True)
        
        # Search frame
        search_frame = tk.Frame(list_frame, bg="#0a2158")
        search_frame.pack(fill=tk.X, padx=10, pady=10)
        
        tk.Label(search_frame, text="🔍 Search:", font=("Arial", 10), 
                fg="white", bg="#0a2158").pack(side=tk.LEFT, padx=(0, 5))
        
        self.search_var = tk.StringVar()
        search_entry = tk.Entry(search_frame, textvariable=self.search_var, font=("Arial", 10), width=30)
        search_entry.pack(side=tk.LEFT, padx=(0, 10))
        search_entry.bind('<KeyRelease>', self.filter_users)
        
        refresh_btn = tk.Button(search_frame, text="🔄", font=("Arial", 10), 
                               command=self.refresh_user_list, bg="#28a745", fg="white")
        refresh_btn.pack(side=tk.LEFT)
        
        # Treeview for user list
        tree_frame = tk.Frame(list_frame, bg="#0a2158")
        tree_frame.pack(fill=tk.BOTH, expand=True, padx=10, pady=(0, 10))
        
        columns = ("Employee ID", "Email", "Role", "Status", "Created")
        self.user_tree = ttk.Treeview(tree_frame, columns=columns, show="headings", height=15)
        
        # Configure columns to match old layout headers
        self.user_tree.heading("Employee ID", text="👤 Employee ID", anchor="w")
        self.user_tree.heading("Email", text="✉ Email Address", anchor="w")
        self.user_tree.heading("Role", text="🎯 Role", anchor="w")
        self.user_tree.heading("Status", text="🔒 Status", anchor="w")
        self.user_tree.heading("Created", text="📅 Created", anchor="w")
        
        # Set column widths for better scaling
        self.user_tree.column("Employee ID", width=120, minwidth=100)
        self.user_tree.column("Email", width=250, minwidth=200)
        self.user_tree.column("Role", width=120, minwidth=100)
        self.user_tree.column("Status", width=100, minwidth=80)
        self.user_tree.column("Created", width=120, minwidth=100)
        
        # No scrollbars for cleaner responsive layout
        # Pack treeview without scrollbars
        self.user_tree.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        
        # Enable mouse wheel scrolling for the user tree
        def _on_mousewheel(event):
            """Handle mouse wheel scrolling for the user tree"""
            self.user_tree.yview_scroll(int(-1*(event.delta/120)), "units")
        
        # Bind mouse wheel events (Windows and Linux)
        self.user_tree.bind("<MouseWheel>", _on_mousewheel)  # Windows
        self.user_tree.bind("<Button-4>", lambda e: self.user_tree.yview_scroll(-1, "units"))  # Linux scroll up
        self.user_tree.bind("<Button-5>", lambda e: self.user_tree.yview_scroll(1, "units"))   # Linux scroll down
        
        # Make the tree widget focusable so it can receive mouse wheel events
        self.user_tree.focus_set()
        
        # Bind selection event
        self.user_tree.bind('<<TreeviewSelect>>', self.on_user_select)
    
    def setup_user_form_panel(self, parent):
        """Setup the user form panel"""
        form_frame = tk.LabelFrame(parent, text="👤 User Details", font=("Arial", 12, "bold"), 
                                  fg="white", bg="#1a2b4c", bd=2, relief="groove")
        form_frame.pack(fill=tk.Y, expand=False)
        
        # Create regular frame for form (no scrolling)
        form_scrollable = tk.Frame(form_frame, bg="#0a2158")
        form_scrollable.pack(fill="both", expand=True, padx=15, pady=10)
        
        # Form fields
        self.form_vars = {}
        
        # Employee ID
        tk.Label(form_scrollable, text="👤 Employee ID:", font=("Arial", 11, "bold"), 
                fg="white", bg="#0a2158").pack(anchor="w", padx=15, pady=(15, 3))
        self.form_vars['employee_id'] = tk.StringVar()
        tk.Entry(form_scrollable, textvariable=self.form_vars['employee_id'], 
                font=("Arial", 11), width=30).pack(anchor="w", padx=15, pady=(0, 15))
        
        # Email
        tk.Label(form_scrollable, text="📧 Email Address:", font=("Arial", 11, "bold"), 
                fg="white", bg="#0a2158").pack(anchor="w", padx=15, pady=(0, 3))
        self.form_vars['email'] = tk.StringVar()
        tk.Entry(form_scrollable, textvariable=self.form_vars['email'], 
                font=("Arial", 11), width=30).pack(anchor="w", padx=15, pady=(0, 15))
        
        # Role
        tk.Label(form_scrollable, text="🎭 Role:", font=("Arial", 11, "bold"), 
                fg="white", bg="#0a2158").pack(anchor="w", padx=15, pady=(0, 3))
        self.form_vars['role'] = tk.StringVar()
        role_combo = ttk.Combobox(form_scrollable, textvariable=self.form_vars['role'], 
                                 font=("Arial", 11), width=28, state="readonly")
        role_combo['values'] = ('Operator', 'Admin', 'Super Admin')
        role_combo.pack(anchor="w", padx=15, pady=(0, 15))
        
        # Password section
        password_section = tk.LabelFrame(form_scrollable, text="🔑 Password", font=("Arial", 11, "bold"), 
                                        fg="white", bg="#0a2158")
        password_section.pack(fill=tk.X, padx=15, pady=15)
        
        # New password with checkbox icon for confirmation
        tk.Label(password_section, text="New Password:", font=("Arial", 10), 
                fg="white", bg="#0a2158").pack(anchor="w", padx=10, pady=(10, 3))
        self.form_vars['password'] = tk.StringVar()
        tk.Entry(password_section, textvariable=self.form_vars['password'], 
                font=("Arial", 10), width=30, show="*").pack(anchor="w", padx=10, pady=(0, 10))
        
        # Confirm password with checkmark
        tk.Label(password_section, text="Confirm Password:", font=("Arial", 10), 
                fg="white", bg="#0a2158").pack(anchor="w", padx=10, pady=(0, 3))
        self.form_vars['confirm_password'] = tk.StringVar()
        tk.Entry(password_section, textvariable=self.form_vars['confirm_password'], 
                font=("Arial", 10), width=30, show="*").pack(anchor="w", padx=10, pady=(0, 10))
        
        # Status section
        status_section = tk.LabelFrame(form_scrollable, text="🅾 Account Status", font=("Arial", 11, "bold"), 
                                      fg="white", bg="#0a2158")
        status_section.pack(fill=tk.X, padx=15, pady=15)
        
        self.form_vars['is_active'] = tk.BooleanVar(value=True)
        status_frame = tk.Frame(status_section, bg="#0a2158")
        status_frame.pack(anchor="w", padx=10, pady=10)
        
        tk.Radiobutton(status_frame, text="Active", variable=self.form_vars['is_active'], 
                      value=True, fg="white", bg="#0a2158", selectcolor="#0a2158", 
                      font=("Arial", 10)).pack(side=tk.LEFT, padx=(0, 20))
        tk.Radiobutton(status_frame, text="Inactive", variable=self.form_vars['is_active'], 
                      value=False, fg="white", bg="#0a2158", selectcolor="#0a2158", 
                      font=("Arial", 10)).pack(side=tk.LEFT)
        
        # Add some bottom padding
        tk.Label(form_scrollable, text="", bg="#0a2158").pack(pady=20)
    
    def setup_action_buttons(self, parent):
        """Setup action buttons with responsive layout for full-screen compatibility"""
        # Create a container for buttons with better spacing
        button_container = tk.Frame(parent, bg="#0a2158")
        button_container.pack(fill=tk.X, padx=5, pady=5)
        
        # Create button frame for horizontal layout
        button_frame = tk.Frame(button_container, bg="#0a2158")
        button_frame.pack(anchor="center")  # Center the buttons horizontally
        
        # Use smaller buttons with reduced width and height for better fit
        button_width = 18
        button_height = 2
        button_padx = 2
        
        # Add New User button (Green)
        add_btn = tk.Button(button_frame, text="➕ Add New User", 
                           font=("Arial", 10, "bold"),
                           bg="#28a745", fg="white", 
                           command=self.add_user, 
                           width=button_width, height=button_height,
                           cursor="hand2",
                           relief="raised", bd=2)
        add_btn.pack(side=tk.LEFT, padx=button_padx)
        
        # Read User button (Light Blue)
        read_btn = tk.Button(button_frame, text="📖 Read User", 
                            font=("Arial", 10, "bold"),
                            bg="#17a2b8", fg="white", 
                            command=self.read_user, 
                            width=button_width, height=button_height,
                            cursor="hand2",
                            relief="raised", bd=2)
        read_btn.pack(side=tk.LEFT, padx=button_padx)
        
        # Update User button (Blue)
        update_btn = tk.Button(button_frame, text="📝 Update User", 
                              font=("Arial", 10, "bold"),
                              bg="#007bff", fg="white", 
                              command=self.update_user, 
                              width=button_width, height=button_height,
                              cursor="hand2",
                              relief="raised", bd=2)
        update_btn.pack(side=tk.LEFT, padx=button_padx)
        
        # Change Password button (Yellow/Gold)
        change_pwd_btn = tk.Button(button_frame, text="🔑 Change Password", 
                                  font=("Arial", 10, "bold"),
                                  bg="#ffc107", fg="black", 
                                  command=self.change_password_dialog, 
                                  width=button_width, height=button_height,
                                  cursor="hand2",
                                  relief="raised", bd=2)
        change_pwd_btn.pack(side=tk.LEFT, padx=button_padx)
        
        # Delete User button (Red)
        delete_btn = tk.Button(button_frame, text="🗑️ Delete User", 
                              font=("Arial", 10, "bold"),
                              bg="#dc3545", fg="white", 
                              command=self.delete_user, 
                              width=button_width, height=button_height,
                              cursor="hand2",
                              relief="raised", bd=2)
        delete_btn.pack(side=tk.LEFT, padx=button_padx)
        
        # Clear Form button (Gray)
        clear_btn = tk.Button(button_frame, text="🔄 Clear Form", 
                             font=("Arial", 10, "bold"),
                             bg="#6c757d", fg="white", 
                             command=self.clear_form, 
                             width=button_width, height=button_height,
                             cursor="hand2",
                             relief="raised", bd=2)
        clear_btn.pack(side=tk.LEFT, padx=button_padx)
        
        # Status label in a separate frame below buttons for better layout
        status_container = tk.Frame(button_container, bg="#0a2158")
        status_container.pack(fill=tk.X, pady=(10, 0))
        
        self.status_label = tk.Label(status_container, text="Ready", 
                                    font=("Arial", 12), 
                                    fg="#b0c4de", bg="#0a2158")
        self.status_label.pack()
    
    def refresh_user_list(self):
        """Refresh the user list from database"""
        try:
            if hasattr(self, 'status_label'):
                self.status_label.config(text="🔄 Refreshing...", fg="yellow")
            
            from password_manager import password_manager
            
            # Clear existing items
            for item in self.user_tree.get_children():
                self.user_tree.delete(item)
            
            # Get users from database
            users = password_manager.get_all_users()
            
            if not users:
                if hasattr(self, 'status_label'):
                    self.status_label.config(text="⚠️ No users found", fg="orange")
                return
            
            for user in users:
                employee_id, email, role, created_at, is_active = user
                
                status = "Active" if is_active else "Inactive"
                created_str = str(created_at).split()[0] if created_at else "N/A"
                
                values = (employee_id, email, role, status, created_str)
                self.user_tree.insert("", tk.END, values=values)
            
            if hasattr(self, 'status_label'):
                self.status_label.config(text=f"✅ {len(users)} users loaded", fg="#28a745")
                self.parent.after(3000, lambda: self.status_label.config(text="Ready", fg="#b0c4de"))
                
        except Exception as e:
            error_msg = f"Failed to refresh user list: {str(e)}"
            if hasattr(self, 'status_label'):
                self.status_label.config(text="❌ Failed to load users", fg="red")
            messagebox.showerror("Error", error_msg)
    
    def filter_users(self, event=None):
        """Filter users based on search term"""
        search_term = self.search_var.get().lower()
        
        # If search is empty, refresh full list
        if not search_term:
            self.refresh_user_list()
            return
        
        # Clear current items
        for item in self.user_tree.get_children():
            self.user_tree.delete(item)
        
        try:
            from password_manager import password_manager
            users = password_manager.get_all_users()
            
            for user in users:
                employee_id, email, role, created_at, is_active = user
                
                # Check if search term matches any field
                if (search_term in employee_id.lower() or 
                    search_term in email.lower() or 
                    search_term in role.lower()):
                    
                    status = "Active" if is_active else "Inactive"
                    created_str = str(created_at).split()[0] if created_at else "N/A"
                    
                    self.user_tree.insert("", tk.END, values=(
                        employee_id, email, role, status, created_str
                    ))
                    
        except Exception as e:
            messagebox.showerror("Error", f"Failed to filter users: {str(e)}")
    
    def on_user_select(self, event):
        """Handle user selection in the tree - just highlight, don't auto-load"""
        selection = self.user_tree.selection()
        if not selection:
            return
        
        # Update status to show which user is selected
        item = self.user_tree.item(selection[0])
        values = item['values']
        
        if values and hasattr(self, 'status_label'):
            self.status_label.config(text=f"📋 Selected: {values[0]} ({values[1]})", fg="#17a2b8")
    
    def read_user(self):
        """Read/Load selected user data into the form"""
        selection = self.user_tree.selection()
        if not selection:
            messagebox.showwarning("Warning", "Please select a user from the table to read their information")
            return
        
        try:
            item = self.user_tree.item(selection[0])
            values = item['values']
            
            if values:
                # Check if this is a Super Admin record and current user is not Super Admin
                is_super_admin_record = values[2] == 'Super Admin'
                current_user_is_super_admin = self.app.current_role == 'Super Admin'
                
                # Fill form with selected user data
                self.form_vars['employee_id'].set(values[0])
                self.form_vars['email'].set(values[1])
                self.form_vars['role'].set(values[2])
                self.form_vars['is_active'].set("Active" in values[3])
                
                # Clear password fields when reading existing user
                self.form_vars['password'].set("")
                self.form_vars['confirm_password'].set("")
                
                # Update status
                if hasattr(self, 'status_label'):
                    self.status_label.config(text=f"📖 Loaded: {values[0]} data into form", fg="#28a745")
                    self.parent.after(3000, lambda: self.status_label.config(text="Ready", fg="#b0c4de"))
                
                # Show appropriate message based on Super Admin status
                if is_super_admin_record and not current_user_is_super_admin:
                    messagebox.showinfo("User Loaded (Read-Only)", 
                                      f"🔒 Super Admin Record Loaded\n\n"
                                      f"User information for '{values[0]}' has been loaded into the form.\n\n"
                                      f"Employee ID: {values[0]}\n"
                                      f"Email: {values[1]}\n"
                                      f"Role: {values[2]} 🛡️\n"
                                      f"Status: {values[3]}\n\n"
                                      f"⚠️ READ-ONLY ACCESS: Only Super Admin users can modify Super Admin records.\n"
                                      f"Your role: {self.app.current_role}")
                else:
                    messagebox.showinfo("User Loaded", 
                                      f"User information for '{values[0]}' has been loaded into the form.\n\n"
                                      f"Employee ID: {values[0]}\n"
                                      f"Email: {values[1]}\n"
                                      f"Role: {values[2]}\n"
                                      f"Status: {values[3]}\n\n"
                                      f"You can now make changes and click 'Update User' to save them.")
            else:
                messagebox.showerror("Error", "Unable to read user data from selection")
                
        except Exception as e:
            messagebox.showerror("Error", f"Failed to read user data: {str(e)}")
    
    def clear_form(self):
        """Clear all form fields"""
        for var in self.form_vars.values():
            if isinstance(var, tk.BooleanVar):
                var.set(True)
            else:
                var.set("")
    
    def check_admin_access(self):
        """Check if current user has admin access using RBAC"""
        from rbac_manager import get_rbac
        rbac = get_rbac()
        
        if rbac:
            if not rbac.can_access_user_management():
                messagebox.showerror("Access Denied", 
                    "This operation requires Administrator privileges.\n\n"
                    f"Your role: {getattr(self.app, 'current_role', 'Unknown')}\n"
                    "Required: Admin or Super Admin privileges")
                return False
            return True
        
        # Fallback if RBAC unavailable
        if not hasattr(self.app, 'current_role'):
            messagebox.showerror("Access Denied", "User role not identified")
            return False
        
        if self.app.current_role not in ['Admin', 'Super Admin']:
            messagebox.showerror("Access Denied", "This operation requires Administrator privileges")
            return False
        
        return True
    
    def is_super_admin_record(self, employee_id=None, role=None):
        """Check if the given user record is a Super Admin"""
        if role:
            return role == 'Super Admin'
        
        if employee_id:
            # Get user role from database or user tree
            selection = self.user_tree.selection()
            if selection:
                item = self.user_tree.item(selection[0])
                values = item['values']
                if len(values) >= 3:  # Assuming role is at index 2
                    return values[2] == 'Super Admin'
        
        return False
    
    def check_super_admin_operation_allowed(self, operation, target_employee_id=None, target_role=None):
        """Check if the current user can perform operations on Super Admin records"""
        # Only Super Admin can modify other Super Admin records
        if self.app.current_role == 'Super Admin':
            return True
        
        # Check if target is Super Admin
        if self.is_super_admin_record(target_employee_id, target_role):
            messagebox.showerror("Access Denied", 
                f"⚠️ Super Admin Protection\n\n"
                f"Operation: {operation}\n"
                f"Target: Super Admin record\n\n"
                f"Only Super Admin users can {operation.lower()} Super Admin records.\n\n"
                f"Your role: {self.app.current_role}\n"
                f"Required: Super Admin privileges")
            return False
        
        return True
    
    def add_user(self):
        """Add a new user"""
        if not self.check_admin_access():
            return
        
        try:
            if not self.validate_form(require_password=True):
                return
            
            # Check Super Admin constraint before showing confirmation
            role = self.form_vars['role'].get()
            if role == 'Super Admin':
                from password_manager import password_manager
                super_admin_count = password_manager.get_super_admin_count()
                if super_admin_count > 0:
                    super_admin_info = password_manager.get_super_admin_info()
                    if super_admin_info:
                        messagebox.showerror("Super Admin Constraint", 
                                           f"⚠️ Only one Super Admin is allowed in the system.\n\n"
                                           f"Current Super Admin: {super_admin_info[0]} ({super_admin_info[1]})\n"
                                           f"Created: {super_admin_info[2]}\n\n"
                                           f"Please select a different role (Operator or Admin).")
                    else:
                        messagebox.showerror("Super Admin Constraint", 
                                           "⚠️ Only one Super Admin is allowed in the system.\n"
                                           "Please select a different role (Operator or Admin).")
                    return
            
            if messagebox.askyesno("Confirm Add User", 
                                  f"Add new user '{self.form_vars['employee_id'].get()}' "
                                  f"with role '{self.form_vars['role'].get()}'?"):
                
                from password_manager import password_manager
                
                success, message = password_manager.create_user(
                    employee_id=self.form_vars['employee_id'].get(),
                    email=self.form_vars['email'].get(),
                    password=self.form_vars['password'].get(),
                    role=self.form_vars['role'].get()
                )
                
                if success:
                    messagebox.showinfo("Success", message)
                    self.refresh_user_list()
                    self.clear_form()
                    if hasattr(self, 'status_label'):
                        self.status_label.config(text="✅ User added successfully", fg="#28a745")
                        self.parent.after(3000, lambda: self.status_label.config(text="Ready", fg="#b0c4de"))
                else:
                    messagebox.showerror("Error", message)
                    if hasattr(self, 'status_label'):
                        self.status_label.config(text="❌ Failed to add user", fg="red")
                
        except Exception as e:
            messagebox.showerror("Error", f"Failed to add user: {str(e)}")
            if hasattr(self, 'status_label'):
                self.status_label.config(text="❌ Error adding user", fg="red")
    
    def update_user(self):
        """Update user with form data"""
        if not self.check_admin_access():
            return
        
        # Check if form has data
        if not self.form_vars['employee_id'].get():
            messagebox.showwarning("Warning", 
                                 "No user data in form. Please:\n"
                                 "1. Select a user from the table\n"
                                 "2. Click 'Read User' to load their data\n"
                                 "3. Make your changes\n"
                                 "4. Click 'Update User' to save")
            return
        
        # Find the original user in the table to get the original employee_id
        selection = self.user_tree.selection()
        if not selection:
            messagebox.showwarning("Warning", 
                                 "Please select the user from the table that you want to update")
            return
        
        item = self.user_tree.item(selection[0])
        original_employee_id = item['values'][0]
        original_role = item['values'][2] if len(item['values']) > 2 else None
        
        # Check Super Admin protection
        if not self.check_super_admin_operation_allowed("UPDATE", original_employee_id, original_role):
            return
        
        try:
            # Validate form data
            if not self.form_vars['email'].get():
                messagebox.showerror("Error", "Email is required")
                return
            
            if not self.form_vars['role'].get():
                messagebox.showerror("Error", "Role is required")
                return
            
            email = self.form_vars['email'].get()
            if '@' not in email or '.' not in email:
                messagebox.showerror("Error", "Please enter a valid email address")
                return
            
            # Show confirmation with changes
            current_employee_id = self.form_vars['employee_id'].get()
            current_email = self.form_vars['email'].get()
            current_role = self.form_vars['role'].get()
            current_status = "Active" if self.form_vars['is_active'].get() else "Inactive"
            
            confirm_msg = (f"Update user '{original_employee_id}' with the following changes?\n\n"
                          f"Employee ID: {current_employee_id}\n"
                          f"Email: {current_email}\n"
                          f"Role: {current_role}\n"
                          f"Status: {current_status}")
            
            if messagebox.askyesno("Confirm Update", confirm_msg):
                
                from password_manager import password_manager
                
                success, message = password_manager.update_user(
                    employee_id=original_employee_id,
                    email=current_email,
                    role=current_role,
                    is_active=self.form_vars['is_active'].get()
                )
                
                if success:
                    messagebox.showinfo("Success", f"✅ {message}")
                    self.refresh_user_list()
                    self.clear_form()
                    
                    # Update status
                    if hasattr(self, 'status_label'):
                        self.status_label.config(text=f"✅ Updated: {original_employee_id}", fg="#28a745")
                        self.parent.after(3000, lambda: self.status_label.config(text="Ready", fg="#b0c4de"))
                else:
                    messagebox.showerror("Error", f"❌ {message}")
            
        except Exception as e:
            messagebox.showerror("Error", f"Failed to update user: {str(e)}")
    
    def delete_user(self):
        """Delete selected user with enhanced error handling and dependency confirmation"""
        # RBAC check - only Admin or Super Admin can delete users  
        if not self.check_admin_access():
            return
        
        selection = self.user_tree.selection()
        if not selection:
            messagebox.showwarning("Warning", "Please select a user to delete")
            return
        
        item = self.user_tree.item(selection[0])
        employee_id = item['values'][0]
        user_role = item['values'][2]
        
        # Check Super Admin protection
        if not self.check_super_admin_operation_allowed("DELETE", employee_id, user_role):
            return
        
        if hasattr(self.app, 'current_user') and employee_id == self.app.current_user:
            messagebox.showerror("Error", "You cannot delete your own account")
            return
        
        try:
            from password_manager import password_manager
            
            # First check if user has dependent records
            dependencies = password_manager.get_user_dependencies(employee_id)
            
            if dependencies:
                # Show confirmation dialog with dependency information
                dependency_list = "\n• ".join(dependencies)
                
                confirm_msg = (f"⚠️ USER DELETION CONFIRMATION ⚠️\n\n"
                              f"User: {employee_id} ({user_role})\n"
                              f"Email: {item['values'][1]}\n\n"
                              f"This user has dependent records in the following tables:\n"
                              f"• {dependency_list}\n\n"
                              f"Do you want to delete the user and ALL their data?\n\n"
                              f"⚠️ This action CANNOT be undone!\n\n"
                              f"Choose 'Yes' to delete user and all data\n"
                              f"Choose 'No' to cancel")
                
                result = messagebox.askyesno("Confirm Deletion with Data", confirm_msg)
                
                if result:
                    # User confirmed - delete with all dependent data
                    success, message = password_manager.delete_user_with_dependencies(employee_id)
                    
                    if success:
                        messagebox.showinfo("✅ Success", f"User {employee_id} and all dependent data deleted successfully.\n\n{message}")
                        self.refresh_user_list()
                        self.clear_form()
                        if hasattr(self, 'status_label'):
                            self.status_label.config(text=f"✅ Deleted user {employee_id} with data", fg="#28a745")
                    else:
                        messagebox.showerror("Deletion Failed", f"❌ Failed to delete user with dependencies:\n\n{message}")
                        if hasattr(self, 'status_label'):
                            self.status_label.config(text="❌ Deletion failed", fg="red")
                else:
                    # User cancelled
                    if hasattr(self, 'status_label'):
                        self.status_label.config(text="Deletion cancelled by user", fg="#ffc107")
            else:
                # No dependencies - simple deletion with confirmation
                warning_msg = (f"⚠️ DELETE USER CONFIRMATION ⚠️\n\n"
                              f"User: {employee_id} ({user_role})\n"
                              f"Email: {item['values'][1]}\n\n"
                              f"This user has no dependent data records.\n\n"
                              f"Are you sure you want to delete this user?\n\n"
                              f"This action cannot be undone.")
                
                if messagebox.askyesno("⚠️ CONFIRM USER DELETION", warning_msg):
                    success, message = password_manager.delete_user(employee_id)
                    
                    if success:
                        messagebox.showinfo("✅ Success", f"User {employee_id} deleted successfully.\n\n{message}")
                        self.refresh_user_list()
                        self.clear_form()
                        if hasattr(self, 'status_label'):
                            self.status_label.config(text=f"✅ Deleted user {employee_id}", fg="#28a745")
                    else:
                        messagebox.showerror("Deletion Failed", f"❌ Failed to delete user:\n\n{message}")
                        if hasattr(self, 'status_label'):
                            self.status_label.config(text="❌ Deletion failed", fg="red")
                
        except Exception as e:
            error_msg = f"❌ System Error\n\nFailed to delete user: {str(e)}\n\n💡 Try using 'Deactivate User' instead."
            messagebox.showerror("System Error", error_msg)
            if hasattr(self, 'status_label'):
                self.status_label.config(text="❌ System error", fg="red")
    

    
    def change_password_dialog(self):
        """Open change password dialog with role hierarchy enforcement"""
        selection = self.user_tree.selection()
        if not selection:
            messagebox.showwarning("Warning", "Please select a user to change password")
            return
        
        item = self.user_tree.item(selection[0])
        employee_id = item['values'][0]
        target_role = item['values'][2]  # Role is in column 2
        
        is_own_password = hasattr(self.app, 'current_user') and employee_id == self.app.current_user
        current_role = getattr(self.app, 'current_role', None)
        
        # Enforce role hierarchy for password changes
        if not is_own_password:
            if not current_role or current_role not in ['Admin', 'Super Admin']:
                messagebox.showerror("Access Denied", "You can only change your own password or need admin privileges")
                return
            
            # Admin can only change Operator passwords
            if current_role == 'Admin' and target_role != 'Operator':
                messagebox.showerror("Access Denied", f"Admin can only change Operator passwords, not {target_role} passwords")
                return
            
            # Super Admin can change Admin and Operator passwords, but not other Super Admin
            if current_role == 'Super Admin' and target_role == 'Super Admin' and employee_id != self.app.current_user:
                messagebox.showerror("Access Denied", "Cannot change another Super Admin's password")
                return
        
        # Create password change dialog
        dialog = tk.Toplevel(self.app)
        dialog.title(f"🔑 Change Password - {employee_id}")
        dialog.configure(bg="#0a2158")
        dialog.geometry("400x300")
        dialog.resizable(False, False)
        dialog.transient(self.app)
        dialog.grab_set()
        
        # Center dialog
        dialog.update_idletasks()
        x = (dialog.winfo_screenwidth() // 2) - (400 // 2)
        y = (dialog.winfo_screenheight() // 2) - (300 // 2)
        dialog.geometry(f"400x300+{x}+{y}")
        
        # Dialog content
        title_text = f"Change Password for {employee_id} ({target_role})"
        if employee_id == self.app.current_user:
            title_text += " (Your Account)"
        elif current_role in ['Admin', 'Super Admin']:
            title_text += f" ({current_role} Override)"
        
        tk.Label(dialog, text=title_text, 
                font=("Arial", 14, "bold"), fg="white", bg="#0a2158").pack(pady=20)
        
        # Old password (for current user only)
        if employee_id == self.app.current_user:
            tk.Label(dialog, text="🔑 Current Password:", font=("Arial", 10), 
                    fg="white", bg="#0a2158").pack(anchor="w", padx=50, pady=(10, 2))
            old_password_var = tk.StringVar()
            tk.Entry(dialog, textvariable=old_password_var, font=("Arial", 10), 
                    width=30, show="*").pack(padx=50, pady=(0, 10))
        else:
            old_password_var = None
        
        # New password
        tk.Label(dialog, text="New Password:", font=("Arial", 10), 
                fg="white", bg="#0a2158").pack(anchor="w", padx=50, pady=(10, 2))
        new_password_var = tk.StringVar()
        tk.Entry(dialog, textvariable=new_password_var, font=("Arial", 10), 
                width=30, show="*").pack(padx=50, pady=(0, 10))
        
        # Confirm password
        tk.Label(dialog, text="Confirm Password:", font=("Arial", 10), 
                fg="white", bg="#0a2158").pack(anchor="w", padx=50, pady=(0, 2))
        confirm_password_var = tk.StringVar()
        tk.Entry(dialog, textvariable=confirm_password_var, font=("Arial", 10), 
                width=30, show="*").pack(padx=50, pady=(0, 20))
        
        # Buttons
        button_frame = tk.Frame(dialog, bg="#0a2158")
        button_frame.pack(pady=10)
        
        def change_password():
            try:
                new_pass = new_password_var.get()
                confirm_pass = confirm_password_var.get()
                
                if not new_pass:
                    messagebox.showerror("Error", "Please enter a new password")
                    return
                
                if new_pass != confirm_pass:
                    messagebox.showerror("Error", "Passwords do not match")
                    return
                
                # Password length validation removed as requested
                
                from password_manager import password_manager
                
                if old_password_var:
                    old_pass = old_password_var.get()
                    if not old_pass:
                        messagebox.showerror("Error", "Please enter your current password")
                        return
                    
                    success, message = password_manager.change_password(
                        employee_id, old_pass, new_pass
                    )
                else:
                    if hasattr(self.app, 'current_user'):
                        success, message = password_manager.admin_change_password(
                            self.app.current_user, employee_id, new_pass
                        )
                    else:
                        messagebox.showerror("Error", "Current user not identified")
                        return
                
                if success:
                    messagebox.showinfo("Success", message)
                    dialog.destroy()
                else:
                    messagebox.showerror("Error", message)
                    
            except Exception as e:
                messagebox.showerror("Error", f"Failed to change password: {str(e)}")
        
        tk.Button(button_frame, text="✅ Change Password", font=("Arial", 10, "bold"), 
                 bg="#28a745", fg="white", command=change_password).pack(side=tk.LEFT, padx=10)
        
        tk.Button(button_frame, text="❌ Cancel", font=("Arial", 10, "bold"), 
                 bg="#dc3545", fg="white", command=dialog.destroy).pack(side=tk.LEFT, padx=10)
    
    def validate_form(self, require_password=True):
        """Validate form fields"""
        if not self.form_vars['employee_id'].get():
            messagebox.showerror("Error", "Employee ID is required")
            return False
        
        if not self.form_vars['email'].get():
            messagebox.showerror("Error", "Email is required")
            return False
        
        if not self.form_vars['role'].get():
            messagebox.showerror("Error", "Role is required")
            return False
        
        email = self.form_vars['email'].get()
        if '@' not in email or '.' not in email:
            messagebox.showerror("Error", "Please enter a valid email address")
            return False
        
        if require_password:
            password = self.form_vars['password'].get()
            confirm_password = self.form_vars['confirm_password'].get()
            
            if not password:
                messagebox.showerror("Error", "Password is required")
                return False
            
            if password != confirm_password:
                messagebox.showerror("Error", "Passwords do not match")
                return False
            
            # Password length validation removed as requested
        
        return True

        