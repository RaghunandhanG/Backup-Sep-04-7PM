"""
Role-Based Access Control (RBAC) Manager for WelVision Application
Centralized access control logic for different user roles
"""

class RBACManager:
    """Centralized role-based access control manager"""
    
    def __init__(self, app_instance):
        self.app = app_instance
        
    @property
    def current_role(self):
        """Get current user role"""
        return getattr(self.app, 'current_role', None)
    
    @property
    def current_user(self):
        """Get current user"""
        return getattr(self.app, 'current_user', None)
    
    def has_role(self, required_roles):
        """Check if current user has any of the required roles"""
        if isinstance(required_roles, str):
            required_roles = [required_roles]
        return self.current_role in required_roles
    
    def is_super_admin(self):
        """Check if current user is Super Admin"""
        return self.current_role == "Super Admin"
    
    def is_admin(self):
        """Check if current user is Admin or Super Admin"""
        return self.current_role in ["Admin", "Super Admin"]
    
    def is_user(self):
        """Check if current user is User/Operator"""
        return self.current_role in ["User", "Operator"]
    
    # === PAGE ACCESS CONTROLS ===
    
    def can_access_model_management(self):
        """Check if user can access Model Management page"""
        # Restricted: Users cannot access Model Management
        return self.current_role in ["Admin", "Super Admin"]
    
    def can_access_user_management(self):
        """Check if user can access User Management page"""
        # Restricted: Users cannot access User Management
        return self.current_role in ["Admin", "Super Admin"]
    
    # === INFERENCE PAGE CONTROLS ===
    
    def can_use_allow_all_images(self):
        """Check if user can use Allow All Images functionality"""
        # Restricted: Only Super Admin can use Allow All Images
        return self.current_role == "Super Admin"
    
    # === DATA PAGE CONTROLS ===
    
    def can_modify_roller_limits(self):
        """Check if user can perform CRUD operations on roller limits"""
        # Restricted: Users and Admins cannot modify global roller limits
        return self.current_role == "Super Admin"
    
    def can_create_rollers(self):
        """Check if user can create new rollers"""
        # All users can create rollers (within global limits)
        return True
    
    def can_edit_rollers(self):
        """Check if user can edit existing rollers"""
        # All users can edit rollers (within global limits)
        return True
    
    def can_delete_rollers(self):
        """Check if user can delete rollers"""
        # All users can delete rollers
        return True
    
    # === INFO PAGE CONTROLS ===
    
    def can_manage_gui_title(self):
        """Check if user can manage GUI title"""
        # Restricted: Only Super Admin can manage GUI title
        return self.current_role == "Super Admin"
    
    def can_clear_threshold_history(self):
        """Check if user can clear threshold history"""
        # Restricted: Only Super Admin can clear threshold history
        return self.current_role == "Super Admin"
    
    def can_manage_system_config(self):
        """Check if user can manage system configuration (Database, PLC, Camera)"""
        # Restricted: Only Admin and Super Admin can manage system configuration
        return self.current_role in ["Admin", "Super Admin"]
    
    # === USER MANAGEMENT CONTROLS ===
    
    def can_create_super_admin(self):
        """Check if user can create Super Admin accounts"""
        # Restricted: Only Super Admin can create other Super Admin accounts
        return self.current_role == "Super Admin"
    
    def can_modify_super_admin(self):
        """Check if user can modify Super Admin accounts"""
        # Restricted: Only Super Admin can modify other Super Admin accounts
        return self.current_role == "Super Admin"
    
    def can_delete_super_admin(self):
        """Check if user can delete Super Admin accounts"""
        # Restricted: Only Super Admin can delete other Super Admin accounts
        return self.current_role == "Super Admin"
    
    # === HELPER METHODS ===
    
    def get_access_denied_message(self, functionality):
        """Get appropriate access denied message"""
        role_name = self.current_role or "Unknown"
        return f"Access Denied: {functionality} requires higher privileges.\n\nYour role: {role_name}\n\nContact your administrator for access."
    
    def log_access_attempt(self, functionality, allowed=False):
        """Log access attempts for auditing"""
        status = "ALLOWED" if allowed else "DENIED"
        user = self.current_user or "Unknown"
        role = self.current_role or "Unknown"
        print(f"🔐 RBAC {status}: User '{user}' ({role}) attempted to access '{functionality}'")
    
    def enforce_access(self, functionality, check_function, *args, **kwargs):
        """Enforce access control with logging"""
        allowed = check_function(*args, **kwargs)
        self.log_access_attempt(functionality, allowed)
        
        if not allowed:
            from tkinter import messagebox
            messagebox.showerror("Access Denied", self.get_access_denied_message(functionality))
        
        return allowed

# Global RBAC instance - will be initialized when app starts
rbac = None

def initialize_rbac(app_instance):
    """Initialize the global RBAC manager"""
    global rbac
    rbac = RBACManager(app_instance)
    return rbac

def get_rbac():
    """Get the global RBAC manager instance"""
    return rbac
