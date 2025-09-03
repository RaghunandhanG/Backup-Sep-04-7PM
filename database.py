"""
Database Manager for WelVision System
Handles MySQL database operations with secure authentication using salted password hashing
"""

import mysql.connector
from mysql.connector import Error
import hashlib
import secrets
from datetime import datetime, date
from config import DB_CONFIG, DEFAULT_OD_DEFECT_THRESHOLDS, DEFAULT_BF_DEFECT_THRESHOLDS, DEFAULT_OD_DEFECT_THRESHOLDS, DEFAULT_BF_DEFECT_THRESHOLDS
import os
import json
from typing import Dict, Any, List, Optional, Tuple
import uuid

# Add monitoring system integration
def report_database_failure(operation: str, error: str, app_instance=None):
    """Report database failure to monitoring system if available"""
    try:
        if app_instance and hasattr(app_instance, 'monitoring_system'):
            app_instance.monitoring_system.report_database_failure(operation, error)
    except Exception as e:
        print(f"❌ Error reporting database failure to monitoring system: {e}")

class DatabaseManager:
    def __init__(self):
        self.connection = None
        self.salt_length = 32  # 32 bytes = 256 bits salt
    
    def connect(self):
        """
        Establish database connection with enhanced error handling and diagnostics
        
        Returns:
            bool: True if connection successful, False otherwise
        """
        try:
            self.connection = mysql.connector.connect(
                host=DB_CONFIG['HOST'],
                port=DB_CONFIG['PORT'],
                database=DB_CONFIG['DATABASE'],
                user=DB_CONFIG['USER'],
                password=DB_CONFIG['PASSWORD'],
                autocommit=True,
                connection_timeout=10  # 10 second timeout
            )
            if self.connection.is_connected():
                print("Successfully connected to MySQL database")
                return True
        except Error as e:
            error_code = str(e)
            
            # Provide specific diagnostic messages
            if "10061" in error_code or "2003" in error_code:
                print(f"❌ MySQL connection failed: {e}")
                print("🔧 SOLUTION: MySQL service is not running")
                print("   📋 Quick Fix:")
                print("   1. Run 'start_mysql_service.bat' as Administrator")
                print("   2. Or manually start MySQL93 service in Windows Services")
                print("   3. Application will continue in fallback mode")
            elif "1045" in error_code:
                print(f"❌ MySQL authentication failed: {e}")
                print("🔧 SOLUTION: Check username/password in config.py")
                print("   📋 Current config:")
                print(f"   - Host: {DB_CONFIG['HOST']}")
                print(f"   - Port: {DB_CONFIG['PORT']}")
                print(f"   - Database: {DB_CONFIG['DATABASE']}")
                print(f"   - User: {DB_CONFIG['USER']}")
            elif "1049" in error_code:
                print(f"❌ MySQL database not found: {e}")
                print("🔧 SOLUTION: Database needs to be created")
                print("   📋 Run: python init_database.py")
            else:
                print(f"❌ MySQL connection error: {e}")
                print("🔧 Check MySQL installation and configuration")
            
            return False
    
    def is_connected(self):
        """Check if database connection is active"""
        try:
            return self.connection and self.connection.is_connected()
        except:
            return False
    
    def disconnect(self):
        """Close database connection"""
        if self.connection and self.connection.is_connected():
            self.connection.close()
            print("MySQL connection closed")
    
    def generate_salt(self):
        """Generate a random salt"""
        return secrets.token_hex(self.salt_length)
    
    def hash_password(self, password, salt=None):
        """Hash password with salt using SHA-256"""
        if salt is None:
            salt = self.generate_salt()
        
        # Combine password and salt
        password_salt = f"{password}{salt}"
        
        # Hash using SHA-256
        hashed = hashlib.sha256(password_salt.encode()).hexdigest()
        
        return hashed, salt
    
    def verify_password(self, password, stored_hash, stored_salt):
        """Verify password against stored hash and salt"""
        hashed, _ = self.hash_password(password, stored_salt)
        return hashed == stored_hash
    
    def authenticate_user(self, employee_id, password, role):
        """
        Authenticate user with employee_id, password, and role
        Returns (success, message, user_data)
        
        Features:
        - Primary authentication via MySQL database
        - Fallback authentication using hardcoded credentials when DB is unavailable
        - Account locking after failed attempts (when DB is available)
        """
        # Try database authentication first
        if not self.connection:
            if not self.connect():
                print("⚠️ Database unavailable, using fallback authentication")
                return self._fallback_authenticate(employee_id, password, role)
        
        try:
            cursor = self.connection.cursor()
            
            # Get user data including salt
            query = """
            SELECT employee_id, password_hash, salt, role, is_active, failed_attempts, locked_until
            FROM users 
            WHERE employee_id = %s AND role = %s
            """
            
            cursor.execute(query, (employee_id, role))
            result = cursor.fetchone()
            
            if not result:
                print("🔍 User not found in database, trying fallback authentication")
                return self._fallback_authenticate(employee_id, password, role)
            
            emp_id, stored_hash, stored_salt, user_role, is_active, failed_attempts, locked_until = result
            
            # Check if account is locked
            if locked_until and locked_until > datetime.now():
                return False, f"Account locked until {locked_until}", None
            
            if not is_active:
                return False, "Account is deactivated", None
            
            # Verify password
            if self.verify_password(password, stored_hash, stored_salt):
                # Reset failed attempts and update last login
                self.reset_failed_attempts(employee_id)
                self.update_last_login(employee_id)
                
                user_data = {
                    'employee_id': emp_id,
                    'role': user_role
                }
                
                return True, f"Welcome {emp_id}! (Database)", user_data
            else:
                # Increment failed attempts
                self.increment_failed_attempts(employee_id)
                return False, "Invalid password", None
                
        except Error as e:
            print(f"Database authentication error: {e}")
            print("🔄 Falling back to hardcoded authentication")
            return self._fallback_authenticate(employee_id, password, role)
        finally:
            if 'cursor' in locals() and cursor:
                cursor.close()
    
    def _fallback_authenticate(self, employee_id, password, role):
        """
        Fallback authentication using hardcoded credentials when database is unavailable
        
        Args:
            employee_id: Employee ID to authenticate
            password: Password to verify
            role: Expected role
            
        Returns:
            tuple: (success, message, user_data)
        """
        try:
            from config import FALLBACK_USERS
            
            # Check if employee exists in fallback data
            if employee_id not in FALLBACK_USERS:
                return False, "Invalid employee ID", None
            
            user_data = FALLBACK_USERS[employee_id]
            
            # Verify password and role
            if user_data['password'] == password and user_data['role'] == role:
                return True, f"Welcome {employee_id}!", {
                    'employee_id': employee_id,
                    'role': role
                }
            elif user_data['password'] != password:
                return False, "Invalid password", None
            else:
                return False, "Invalid role", None
                
        except Exception as e:
            print(f"Fallback authentication error: {e}")
            return False, f"Authentication system error: {e}", None
    
    def increment_failed_attempts(self, employee_id):
        """Increment failed login attempts and lock account if necessary"""
        try:
            cursor = self.connection.cursor()
            
            # Get current failed attempts
            cursor.execute("SELECT failed_attempts FROM users WHERE employee_id = %s", (employee_id,))
            result = cursor.fetchone()
            
            if result:
                failed_attempts = result[0] + 1
                
                # Lock account after 3 failed attempts for 5 minutes
                if failed_attempts >= 3:
                    query = """
                    UPDATE users SET 
                        failed_attempts = %s, 
                        locked_until = DATE_ADD(NOW(), INTERVAL 5 MINUTE)
                    WHERE employee_id = %s
                    """
                    cursor.execute(query, (failed_attempts, employee_id))
                else:
                    cursor.execute("UPDATE users SET failed_attempts = %s WHERE employee_id = %s", 
                                 (failed_attempts, employee_id))
                
                self.connection.commit()
                
        except Error as e:
            print(f"Error updating failed attempts: {e}")
    
    def reset_failed_attempts(self, employee_id):
        """Reset failed login attempts after successful login"""
        try:
            cursor = self.connection.cursor()
            query = """
            UPDATE users SET 
                failed_attempts = 0, 
                locked_until = NULL 
            WHERE employee_id = %s
            """
            cursor.execute(query, (employee_id,))
            self.connection.commit()
        except Error as e:
            print(f"Error resetting failed attempts: {e}")
    
    def update_last_login(self, employee_id):
        """Update last login timestamp"""
        try:
            cursor = self.connection.cursor()
            query = "UPDATE users SET last_login = NOW() WHERE employee_id = %s"
            cursor.execute(query, (employee_id,))
            self.connection.commit()
        except Error as e:
            print(f"Error updating last login: {e}")
    
    def update_last_logout(self, employee_id):
        """Update last logout timestamp"""
        try:
            cursor = self.connection.cursor()
            query = "UPDATE users SET last_logout = NOW() WHERE employee_id = %s"
            cursor.execute(query, (employee_id,))
            self.connection.commit()
        except Error as e:
            print(f"Error updating last logout: {e}")
    
    def create_user(self, employee_id, email, password, role):
        """Create a new user with hashed password"""
        if not self.connection:
            if not self.connect():
                return False, "Database connection failed"
        
        try:
            cursor = self.connection.cursor()
            
            # Check if user already exists
            cursor.execute("SELECT employee_id FROM users WHERE employee_id = %s", (employee_id,))
            if cursor.fetchone():
                return False, f"Employee ID {employee_id} already exists"
            
            # Hash the password
            hashed_password, salt = self.hash_password(password)
            
            # Insert new user
            query = """
            INSERT INTO users (employee_id, email, password_hash, salt, role, created_at, is_active)
            VALUES (%s, %s, %s, %s, %s, NOW(), 1)
            """
            
            cursor.execute(query, (employee_id, email, hashed_password, salt, role))
            self.connection.commit()
            
            return True, f"User {employee_id} created successfully"
            
        except Error as e:
            report_database_failure("create_user", str(e), getattr(self, 'app_instance', None))
            return False, f"Error creating user: {e}"
        finally:
            if cursor:
                cursor.close()
    
    def log_system_event(self, user_id, action, details=None, level='INFO'):
        """Log system events for audit trail"""
        if not self.connection:
            return
        
        try:
            cursor = self.connection.cursor()
            query = """
            INSERT INTO system_logs (user_id, action, details, level, timestamp)
            VALUES (%s, %s, %s, %s, NOW())
            """
            cursor.execute(query, (user_id, action, details, level))
            self.connection.commit()
        except Error as e:
            print(f"Error logging system event: {e}")
        finally:
            if cursor:
                cursor.close()
    
    def create_roller_table(self):
        """Create roller_informations table if it doesn't exist"""
        try:
            if not self.connection or not self.connection.is_connected():
                if not self.connect():
                    return False
            
            cursor = self.connection.cursor()
            create_table_query = """
            CREATE TABLE IF NOT EXISTS roller_informations (
                id INT AUTO_INCREMENT PRIMARY KEY,
                name VARCHAR(100) NOT NULL,
                roller_type VARCHAR(50) NOT NULL,
                diameter DECIMAL(10,3) NOT NULL,
                thickness DECIMAL(10,3) NOT NULL,
                length DECIMAL(10,3) NOT NULL,
                min_distance DECIMAL(10,3) DEFAULT 0,
                max_distance DECIMAL(10,3) DEFAULT 0,
                status ENUM('Active', 'Inactive', 'Maintenance') DEFAULT 'Active',
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
                created_by VARCHAR(20),
                INDEX idx_name (name),
                INDEX idx_type (roller_type),
                INDEX idx_status (status)
            )
            """
            cursor.execute(create_table_query)
            self.connection.commit()
            cursor.close()
            
            print("✅ Roller informations table created/verified")
            return True
        except Error as e:
            print(f"❌ Error creating roller table: {e}")
            return False
    
    def _add_distance_columns_if_not_exist(self, cursor):
        """Add min_distance and max_distance columns if they don't exist"""
        try:
            # Check if columns exist
            cursor.execute("SHOW COLUMNS FROM roller_informations LIKE 'min_distance'")
            min_distance_exists = cursor.fetchone() is not None
            
            cursor.execute("SHOW COLUMNS FROM roller_informations LIKE 'max_distance'")
            max_distance_exists = cursor.fetchone() is not None
            
            # Add columns if they don't exist
            if not min_distance_exists:
                cursor.execute("ALTER TABLE roller_informations ADD COLUMN min_distance DECIMAL(10,3) DEFAULT 0")
                print("✅ Added min_distance column to roller_informations table")
            
            if not max_distance_exists:
                cursor.execute("ALTER TABLE roller_informations ADD COLUMN max_distance DECIMAL(10,3) DEFAULT 0")
                print("✅ Added max_distance column to roller_informations table")
            
            self.connection.commit()
        except Error as e:
            print(f"⚠️ Warning: Could not add distance columns: {e}")
    
    def create_roller(self, roller_type, outer_diameter, dimple_diameter, small_diameter, length, min_distance=0, max_distance=0, created_by=None):
        """
        Create a new roller record in the database.
        
        The database table has a required 'name' field that we need to populate
        along with the other roller information fields.
        
        Args:
            roller_type (str): Type of the roller
            outer_diameter (float): Roller outer diameter in mm
            dimple_diameter (float): Roller dimple diameter in mm
            small_diameter (float): Roller small diameter in mm
            length (float): Roller length in mm
            min_distance (float): Minimum distance in mm
            max_distance (float): Maximum distance in mm
            created_by (str): User who created the record
            
        Returns:
            tuple: (success: bool, message: str)
        """
        try:
            if not self.connection or not self.connection.is_connected():
                if not self.connect():
                    return False, "Database connection failed"
            
            cursor = self.connection.cursor()
            
            # Insert new roller - include 'name' field which is required by the database
            # Use roller_type as the name since they serve similar purposes
            insert_query = """
            INSERT INTO roller_informations (name, roller_type, outer_diameter, dimple_diameter, small_diameter, length, min_distance, max_distance, created_by)
            VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s)
            """
            cursor.execute(insert_query, (roller_type, roller_type, outer_diameter, dimple_diameter, small_diameter, length, min_distance, max_distance, created_by))
            self.connection.commit()
            
            roller_id = cursor.lastrowid
            cursor.close()
            
            # Log the creation
            self.log_system_event(created_by or "SYSTEM", "ROLLER_CREATED", f"Roller ID: {roller_id}, Type: {roller_type}")
            
            return True, f"Roller created successfully (ID: {roller_id})"
            
        except Error as e:
            print(f"❌ Error creating roller: {e}")
            # Report database failure to popup system if available
            try:
                import __main__
                app = getattr(__main__, 'app', None)
                if app and hasattr(app, 'popup_system'):
                    app.popup_system.report_database_failure("create_roller", str(e))
            except:
                pass
            return False, f"Database error: {e}"
    
    def get_all_rollers(self):
        """
        Retrieve all roller records from the database.
        
        Includes the 'name' field in the query to match the actual table structure.
        
        Returns:
            list: List of dictionaries containing roller data
        """
        try:
            if not self.connection or not self.connection.is_connected():
                if not self.connect():
                    return []
            
            cursor = self.connection.cursor(dictionary=True)
            query = """
            SELECT id, name, roller_type, outer_diameter, dimple_diameter, small_diameter, length, min_distance, max_distance,
                   created_at, updated_at, created_by
            FROM roller_informations
            ORDER BY id DESC
            """
            cursor.execute(query)
            rollers = cursor.fetchall()
            cursor.close()
            
            return rollers
            
        except Error as e:
            print(f"❌ Error retrieving rollers: {e}")
            return []
    
    def get_roller_by_id(self, roller_id):
        """
        Retrieve a specific roller by ID from the database.
        
        Includes the 'name' field in the query to match the actual table structure.
        
        Args:
            roller_id (int): The ID of the roller to retrieve
            
        Returns:
            dict or None: Roller data dictionary or None if not found
        """
        try:
            if not self.connection or not self.connection.is_connected():
                if not self.connect():
                    return None
            
            cursor = self.connection.cursor(dictionary=True)
            query = """
            SELECT id, name, roller_type, outer_diameter, dimple_diameter, small_diameter, length, min_distance, max_distance,
                   created_at, updated_at, created_by
            FROM roller_informations WHERE id = %s
            """
            cursor.execute(query, (roller_id,))
            roller = cursor.fetchone()
            cursor.close()
            
            return roller
            
        except Error as e:
            print(f"❌ Error retrieving roller: {e}")
            return None
    
    def update_roller(self, roller_id, roller_type, outer_diameter, dimple_diameter, small_diameter, length, min_distance=0, max_distance=0, updated_by=None):
        """
        Update an existing roller record in the database.
        
        Updates both 'name' and 'roller_type' fields to maintain consistency
        with the actual table structure.
        
        Args:
            roller_id (int): ID of the roller to update
            roller_type (str): New roller type/name
            outer_diameter (float): New outer diameter in mm
            dimple_diameter (float): New dimple diameter in mm
            small_diameter (float): New small diameter in mm
            length (float): New length in mm
            min_distance (float): Minimum distance in mm
            max_distance (float): Maximum distance in mm
            updated_by (str): User who updated the record
            
        Returns:
            tuple: (success: bool, message: str)
        """
        try:
            if not self.connection or not self.connection.is_connected():
                if not self.connect():
                    return False, "Database connection failed"
            
            cursor = self.connection.cursor()
            
            # Check if roller exists
            check_query = "SELECT id FROM roller_informations WHERE id = %s"
            cursor.execute(check_query, (roller_id,))
            result = cursor.fetchone()
            if not result:
                cursor.close()
                return False, f"Roller with ID {roller_id} not found"
            
            # Update the roller - include both 'name' and 'roller_type' fields
            update_query = """
            UPDATE roller_informations 
            SET name = %s, roller_type = %s, outer_diameter = %s, dimple_diameter = %s, small_diameter = %s, length = %s, 
                min_distance = %s, max_distance = %s, updated_at = CURRENT_TIMESTAMP
            WHERE id = %s
            """
            cursor.execute(update_query, (roller_type, roller_type, outer_diameter, dimple_diameter, small_diameter, length, min_distance, max_distance, roller_id))
            self.connection.commit()
            
            rows_affected = cursor.rowcount
            cursor.close()
            
            if rows_affected > 0:
                # Log the update
                self.log_system_event(updated_by or "SYSTEM", "ROLLER_UPDATED", f"Roller ID: {roller_id}, Type: {roller_type}")
                return True, f"Roller updated successfully (ID: {roller_id})"
            else:
                return False, "No changes made to roller"
                
        except Error as e:
            print(f"❌ Error updating roller: {e}")
            return False, f"Database error: {e}"
    
    def delete_roller(self, roller_id, deleted_by=None):
        """Delete a roller record"""
        try:
            if not self.connection or not self.connection.is_connected():
                if not self.connect():
                    return False, "Database connection failed"
            
            cursor = self.connection.cursor()
            
            # Get roller info before deletion for logging
            check_query = "SELECT roller_type FROM roller_informations WHERE id = %s"
            cursor.execute(check_query, (roller_id,))
            result = cursor.fetchone()
            if not result:
                cursor.close()
                return False, f"Roller with ID {roller_id} not found"
            
            roller_type = result[0] or "Unknown"
            
            # Delete the roller
            delete_query = "DELETE FROM roller_informations WHERE id = %s"
            cursor.execute(delete_query, (roller_id,))
            self.connection.commit()
            
            rows_affected = cursor.rowcount
            cursor.close()
            
            if rows_affected > 0:
                # Log the deletion
                self.log_system_event(deleted_by or "SYSTEM", "ROLLER_DELETED", f"Roller ID: {roller_id}, Type: {roller_type}")
                return True, f"Roller deleted successfully (ID: {roller_id})"
            else:
                return False, "Roller not found or already deleted"
                
        except Error as e:
            print(f"❌ Error deleting roller: {e}")
            return False, f"Database error: {e}"
    
    def get_roller_types(self):
        """Get unique roller types for dropdown"""
        try:
            if not self.connection or not self.connection.is_connected():
                if not self.connect():
                    return []
            
            cursor = self.connection.cursor()
            query = """
            SELECT DISTINCT roller_type 
            FROM roller_informations 
            WHERE roller_type IS NOT NULL AND roller_type != ''
            ORDER BY roller_type
            """
            cursor.execute(query)
            types = [row[0] for row in cursor.fetchall()]
            cursor.close()
            
            return types
            
        except Error as e:
            print(f"❌ Error retrieving roller types: {e}")
            return []
    
    def get_roller_by_type(self, roller_type):
        """
        Get roller information by roller type (returns first match).
        
        Searches by both 'name' and 'roller_type' fields to ensure compatibility
        with the actual table structure.
        
        Args:
            roller_type (str): The roller type to search for
            
        Returns:
            dict or None: Roller data dictionary or None if not found
        """
        try:
            if not self.connection or not self.connection.is_connected():
                if not self.connect():
                    return None
            
            cursor = self.connection.cursor(dictionary=True)
            query = """
            SELECT id, name, roller_type, outer_diameter, dimple_diameter, small_diameter, length, 
                   min_distance, max_distance, created_at, updated_at, created_by
            FROM roller_informations 
            WHERE roller_type = %s OR name = %s
            ORDER BY id DESC 
            LIMIT 1
            """
            cursor.execute(query, (roller_type, roller_type))
            roller = cursor.fetchone()
            cursor.close()
            
            return roller
            
        except Error as e:
            print(f"❌ Error retrieving roller by type: {e}")
            return None
    
    def create_threshold_tables(self):
        """Create threshold tracking tables for OD and BigFace models"""
        try:
            if not self.connection or not self.connection.is_connected():
                if not self.connect():
                    return False
            
            cursor = self.connection.cursor()
            
            # Create OD Model Threshold Tracking Table
            od_table_query = """
            CREATE TABLE IF NOT EXISTS od_threshold_history (
                id INT AUTO_INCREMENT PRIMARY KEY,
                employee_id VARCHAR(20) NOT NULL,
                rust_threshold INT DEFAULT 50,
                dent_threshold INT DEFAULT 50,
                spherical_mark_threshold INT DEFAULT 50,
                damage_threshold INT DEFAULT 50,
                flat_line_threshold INT DEFAULT 50,
                damage_on_end_threshold INT DEFAULT 50,
                roller_threshold INT DEFAULT 50,
                model_confidence_threshold DECIMAL(5,3) DEFAULT 0.25,
                change_timestamp TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                session_id VARCHAR(100),
                INDEX idx_employee (employee_id),
                INDEX idx_timestamp (change_timestamp)
            )
            """
            cursor.execute(od_table_query)
            
            # Create BigFace Model Threshold Tracking Table
            bf_table_query = """
            CREATE TABLE IF NOT EXISTS bigface_threshold_history (
                id INT AUTO_INCREMENT PRIMARY KEY,
                employee_id VARCHAR(20) NOT NULL,
                rust_threshold INT DEFAULT 50,
                dent_threshold INT DEFAULT 50,
                damage_threshold INT DEFAULT 50,
                roller_threshold INT DEFAULT 50,
                model_confidence_threshold DECIMAL(5,3) DEFAULT 0.25,
                change_timestamp TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                session_id VARCHAR(100),
                INDEX idx_employee (employee_id),
                INDEX idx_timestamp (change_timestamp)
            )
            """
            cursor.execute(bf_table_query)
            
            # Create Current Threshold Settings Table (stores latest values)
            current_thresholds_query = """
            CREATE TABLE IF NOT EXISTS current_thresholds (
                id INT AUTO_INCREMENT PRIMARY KEY,
                model_type ENUM('OD', 'BIGFACE') NOT NULL,
                threshold_data JSON NOT NULL,
                last_updated TIMESTAMP DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
                updated_by VARCHAR(20),
                UNIQUE KEY unique_model (model_type)
            )
            """
            cursor.execute(current_thresholds_query)
            
            self.connection.commit()
            cursor.close()
            
            # Initialize default threshold values if tables are empty
            self._initialize_default_thresholds()
            
            print("✅ Threshold tracking tables created/verified successfully")
            return True
            
        except Error as e:
            print(f"❌ Error creating threshold tables: {e}")
            return False
    
    def _initialize_default_thresholds(self):
        """Initialize default threshold values in current_thresholds table"""
        try:
            cursor = self.connection.cursor()
            
            # Check if default values exist
            cursor.execute("SELECT COUNT(*) FROM current_thresholds")
            count = cursor.fetchone()[0]
            
            if count == 0:
                # Insert default OD thresholds
                od_data = {
                    'rust': DEFAULT_OD_DEFECT_THRESHOLDS['Rust'],
                    'dent': DEFAULT_OD_DEFECT_THRESHOLDS['Dent'],
                    'spherical_mark': DEFAULT_OD_DEFECT_THRESHOLDS['Spherical Mark'],
                    'damage': DEFAULT_OD_DEFECT_THRESHOLDS['Damage'],
                    'flat_line': DEFAULT_OD_DEFECT_THRESHOLDS['Flat Line'],
                    'damage_on_end': DEFAULT_OD_DEFECT_THRESHOLDS['Damage on End'],
                    'roller': DEFAULT_OD_DEFECT_THRESHOLDS['Roller'],
                    'model_confidence': 0.25
                }
                
                # Insert default BigFace thresholds
                bf_data = {
                    'rust': DEFAULT_BF_DEFECT_THRESHOLDS['Rust'],
                    'dent': DEFAULT_BF_DEFECT_THRESHOLDS['Dent'],
                    'damage': DEFAULT_BF_DEFECT_THRESHOLDS['Damage'],
                    'roller': DEFAULT_BF_DEFECT_THRESHOLDS['Roller'],
                    'model_confidence': 0.25
                }
                
                import json
                
                # Insert OD defaults
                cursor.execute("""
                    INSERT INTO current_thresholds (model_type, threshold_data, updated_by)
                    VALUES (%s, %s, %s)
                """, ('OD', json.dumps(od_data), 'SYSTEM'))
                
                # Insert BigFace defaults
                cursor.execute("""
                    INSERT INTO current_thresholds (model_type, threshold_data, updated_by)
                    VALUES (%s, %s, %s)
                """, ('BIGFACE', json.dumps(bf_data), 'SYSTEM'))
                
                self.connection.commit()
                print("✅ Default threshold values initialized")
            
            cursor.close()
            
        except Error as e:
            print(f"❌ Error initializing default thresholds: {e}")
    
    def save_od_thresholds(self, employee_id, thresholds, session_id=None, model_name=None):
        """Save OD model threshold changes to history and update current values"""
        try:
            if not self.connection or not self.connection.is_connected():
                if not self.connect():
                    return False, "Database connection failed"
            
            cursor = self.connection.cursor()
            
            # Format defect thresholds for storage
            defect_threshold_str = ""
            model_threshold = thresholds.get('model_confidence', 0.25)
            
            # Create defect threshold string in required format
            defect_parts = []
            for key, value in thresholds.items():
                if key != 'model_confidence':  # Skip model confidence
                    defect_parts.append(f"{key}:{value}%")
            defect_threshold_str = " ".join(defect_parts)
            
            # Get model name from current active model if not provided
            if not model_name:
                active_od_model = self.get_active_od_model()
                model_name = active_od_model['model_name'] if active_od_model else "unknown_model"
            
            # Insert into history table using correct schema format
            history_query = """
            INSERT INTO od_threshold_history 
            (employee_id, defect_threshold, model_threshold, model_name)
            VALUES (%s, %s, %s, %s)
            """
            
            cursor.execute(history_query, (
                employee_id,
                defect_threshold_str,
                model_threshold,
                model_name
            ))
            
            # Update current thresholds (keeping standard model_type format)
            import json
            threshold_data = {
                'rust': thresholds.get('rust', 50),
                'dent': thresholds.get('dent', 50),
                'spherical_mark': thresholds.get('spherical_mark', 50),
                'damage': thresholds.get('damage', 50),
                'flat_line': thresholds.get('flat_line', 50),
                'damage_on_end': thresholds.get('damage_on_end', 50),
                'roller': thresholds.get('roller', 50),
                'model_confidence': thresholds.get('model_confidence', 0.25),
                'model_name': model_name  # Include model name in threshold data
            }
            
            # Use standard model_type (not model-specific key) to avoid ENUM issues
            cursor.execute("""
                INSERT INTO current_thresholds (model_type, threshold_data, updated_by)
                VALUES (%s, %s, %s)
                ON DUPLICATE KEY UPDATE
                threshold_data = VALUES(threshold_data),
                updated_by = VALUES(updated_by)
            """, ('OD', json.dumps(threshold_data), employee_id))
            
            self.connection.commit()
            cursor.close()
            
            # Log the change
            self.log_system_event(employee_id, "OD_THRESHOLDS_UPDATED", f"Model: {model_name}, Session: {session_id}")
            
            return True, f"OD thresholds saved successfully for model: {model_name}"
            
        except Error as e:
            print(f"❌ Error saving OD thresholds: {e}")
            return False, f"Database error: {e}"
    
    def save_bigface_thresholds(self, employee_id, thresholds, session_id=None, model_name=None):
        """Save BigFace model threshold changes to history and update current values"""
        try:
            if not self.connection or not self.connection.is_connected():
                if not self.connect():
                    return False, "Database connection failed"
            
            cursor = self.connection.cursor()
            
            # Format defect thresholds for storage
            defect_threshold_str = ""
            model_threshold = thresholds.get('model_confidence', 0.25)
            
            # Create defect threshold string in required format
            defect_parts = []
            for key, value in thresholds.items():
                if key != 'model_confidence':  # Skip model confidence
                    defect_parts.append(f"{key}:{value}%")
            defect_threshold_str = " ".join(defect_parts)
            
            # Get model name from current active model if not provided
            if not model_name:
                active_bf_model = self.get_active_bigface_model()
                model_name = active_bf_model['model_name'] if active_bf_model else "unknown_model"
            
            # Insert into history table using new schema format
            history_query = """
            INSERT INTO bf_threshold_history 
            (employee_id, defect_threshold, model_threshold, model_name)
            VALUES (%s, %s, %s, %s)
            """
            
            cursor.execute(history_query, (
                employee_id,
                defect_threshold_str,
                model_threshold,
                model_name
            ))
            
            # Update current thresholds (keeping standard model_type format)
            import json
            threshold_data = {
                'threshold': model_threshold,  # Use model_threshold instead of model_confidence
                'model_name': model_name  # Include model name
            }
            
            # Use standard model_type (not model-specific key) to avoid ENUM issues
            cursor.execute("""
                INSERT INTO current_thresholds (model_type, threshold_data, updated_by)
                VALUES (%s, %s, %s)
                ON DUPLICATE KEY UPDATE
                threshold_data = VALUES(threshold_data),
                updated_by = VALUES(updated_by)
            """, ('BIGFACE', json.dumps(threshold_data), employee_id))
            
            self.connection.commit()
            cursor.close()
            
            # Log the change
            self.log_system_event(employee_id, "BIGFACE_THRESHOLDS_UPDATED", f"Model: {model_name}, Session: {session_id}")
            
            return True, f"BigFace thresholds saved successfully for model: {model_name}"
            
        except Error as e:
            print(f"❌ Error saving BigFace thresholds: {e}")
            return False, f"Database error: {e}"
    
    def get_current_thresholds(self, model_type, model_name=None):
        """Retrieve current threshold values for specified model"""
        try:
            if not self.connection or not self.connection.is_connected():
                if not self.connect():
                    return None
            
            cursor = self.connection.cursor(dictionary=True)
            
            # First try to get model-specific thresholds from history
            if model_name:
                print(f"🔍 Looking for model-specific thresholds for {model_type} model: {model_name}")
                
                # Try to get from latest threshold history for this specific model
                if model_type == 'OD':
                    cursor.execute("""
                        SELECT defect_threshold, model_threshold FROM od_threshold_history 
                        WHERE model_name = %s ORDER BY change_timestamp DESC LIMIT 1
                    """, (model_name,))
                else:  # BIGFACE
                    cursor.execute("""
                        SELECT defect_threshold, model_threshold FROM bf_threshold_history 
                        WHERE model_name = %s ORDER BY change_timestamp DESC LIMIT 1
                    """, (model_name,))
                
                history_result = cursor.fetchone()
                if history_result:
                    defect_threshold_str, model_threshold = history_result['defect_threshold'], history_result['model_threshold']
                    
                    # Parse defect threshold string with enhanced slug-based approach
                    threshold_data = {'model_confidence': float(model_threshold)}
                    if defect_threshold_str:
                        # Import enhanced threshold mapping utilities
                        try:
                            from threshold_name_mapper import convert_db_to_gui, from_slug
                            use_enhanced_mapping = True
                            print("🔧 Using enhanced slug-based threshold parsing")
                        except ImportError:
                            print("⚠️ Enhanced threshold mapping not available, using legacy parsing")
                            use_enhanced_mapping = False
                        
                        # Use regex to find pattern "word(s):number%"
                        import re
                        pattern = r'([^:]+):(\d+)%'
                        matches = re.findall(pattern, defect_threshold_str)
                        
                        if use_enhanced_mapping:
                            # Enhanced parsing with slug conversion
                            db_thresholds = {}
                            for key, value in matches:
                                # Strip whitespace from key (in case of trailing spaces)
                                key = key.strip()
                                db_thresholds[key] = int(value)
                                print(f"🔧 Parsed DB threshold: {key} = {value}%")
                            
                            # Convert database format to GUI format
                            gui_thresholds = convert_db_to_gui(db_thresholds)
                            threshold_data.update(gui_thresholds)
                            
                            print(f"🔄 Converted to GUI format: {gui_thresholds}")
                        else:
                            # Legacy parsing method
                            for key, value in matches:
                                # Strip whitespace from key (in case of trailing spaces)
                                key = key.strip()
                                threshold_data[key] = int(value)
                                print(f"🔧 Parsed threshold: {key} = {value}%")
                    
                    cursor.close()
                    print(f"✅ Loaded {'slug-based' if use_enhanced_mapping else 'legacy'} thresholds from history for {model_type} model: {model_name}")
                    return threshold_data
                else:
                    print(f"⚠️ No model-specific thresholds found in history for {model_type} model: {model_name}")
                    cursor.close()
                    # Return None when model-specific thresholds are not found
                    # This allows the UI to handle the 50% reset
                    return None
            
            # Only check generic thresholds if no specific model_name was requested
            # or if this is a fallback case (but for our use case, we want model-specific behavior)
            if not model_name:
                # Fall back to generic model type thresholds from current_thresholds table
                cursor.execute("""
                    SELECT threshold_data, last_updated, updated_by 
                    FROM current_thresholds 
                    WHERE model_type = %s
                """, (model_type,))
                
                result = cursor.fetchone()
                cursor.close()
                
                if result:
                    import json
                    thresholds = json.loads(result['threshold_data'])
                    thresholds['last_updated'] = result['last_updated']
                    thresholds['updated_by'] = result['updated_by']
                    print(f"✅ Loaded generic thresholds for {model_type}")
                    return thresholds
                else:
                    print(f"⚠️ No thresholds found for {model_type}, using defaults")
                    # Return default values if not found
                    if model_type == 'OD':
                        return {
                            'rust': DEFAULT_OD_DEFECT_THRESHOLDS['Rust'],
                            'dent': DEFAULT_OD_DEFECT_THRESHOLDS['Dent'],
                            'spherical_mark': DEFAULT_OD_DEFECT_THRESHOLDS['Spherical Mark'],
                            'damage': DEFAULT_OD_DEFECT_THRESHOLDS['Damage'],
                            'flat_line': DEFAULT_OD_DEFECT_THRESHOLDS['Flat Line'],
                            'damage_on_end': DEFAULT_OD_DEFECT_THRESHOLDS['Damage on End'],
                            'roller': DEFAULT_OD_DEFECT_THRESHOLDS['Roller'],
                            'model_confidence': 0.25
                        }
                    else:  # BIGFACE
                        return {
                            'rust': DEFAULT_BF_DEFECT_THRESHOLDS['Rust'],
                            'dent': DEFAULT_BF_DEFECT_THRESHOLDS['Dent'],
                            'damage': DEFAULT_BF_DEFECT_THRESHOLDS['Damage'],
                            'roller': DEFAULT_BF_DEFECT_THRESHOLDS['Roller'],
                            'model_confidence': 0.25
                        }
            
        except Error as e:
            print(f"❌ Error retrieving current thresholds: {e}")
            return None
    
    def get_threshold_history(self, model_type, start_date=None, end_date=None, employee_id=None, limit=100):
        """Retrieve threshold change history for specified model"""
        try:
            if not self.connection or not self.connection.is_connected():
                if not self.connect():
                    return []
            
            cursor = self.connection.cursor(dictionary=True)
            
            # Build query based on model type using new table structure
            if model_type == 'OD':
                table_name = 'od_threshold_history'
                columns = """id, employee_id, defect_threshold, model_threshold, 
                            model_name, change_timestamp"""
            else:  # BIGFACE
                table_name = 'bf_threshold_history'
                columns = """id, employee_id, defect_threshold, model_threshold, 
                            model_name, change_timestamp"""
            
            query = f"SELECT {columns} FROM {table_name} WHERE 1=1"
            params = []
            
            # Add filters
            if start_date:
                query += " AND DATE(change_timestamp) >= %s"
                params.append(start_date)
            
            if end_date:
                query += " AND DATE(change_timestamp) <= %s"
                params.append(end_date)
            
            if employee_id:
                query += " AND employee_id = %s"
                params.append(employee_id)
            
            query += " ORDER BY change_timestamp DESC LIMIT %s"
            params.append(limit)
            
            cursor.execute(query, params)
            history = cursor.fetchall()
            cursor.close()
            
            return history
            
        except Error as e:
            print(f"❌ Error retrieving threshold history: {e}")
            return []
    
    def clear_threshold_history(self, model_type=None, confirm_deletion=False):
        """Clear threshold history records from database
        
        Args:
            model_type: 'OD', 'BIGFACE', or None for both
            confirm_deletion: Must be True to actually delete records
        
        Returns:
            tuple: (success, message, records_deleted)
        """
        try:
            if not confirm_deletion:
                return False, "Deletion not confirmed", 0
            
            if not self.connection or not self.connection.is_connected():
                if not self.connect():
                    return False, "Database connection failed", 0
            
            cursor = self.connection.cursor()
            total_deleted = 0
            
            # Clear OD history
            if model_type is None or model_type == 'OD':
                # Count records before deletion
                cursor.execute("SELECT COUNT(*) FROM od_threshold_history")
                od_count = cursor.fetchone()[0]
                
                # Delete records
                cursor.execute("DELETE FROM od_threshold_history")
                od_deleted = cursor.rowcount
                total_deleted += od_deleted
                
                print(f"🗑️ Cleared {od_deleted} OD threshold history records")
            
            # Clear BigFace history
            if model_type is None or model_type == 'BIGFACE':
                # Count records before deletion
                cursor.execute("SELECT COUNT(*) FROM bf_threshold_history")
                bf_count = cursor.fetchone()[0]
                
                # Delete records
                cursor.execute("DELETE FROM bf_threshold_history")
                bf_deleted = cursor.rowcount
                total_deleted += bf_deleted
                
                print(f"🗑️ Cleared {bf_deleted} BigFace threshold history records")
            
            self.connection.commit()
            cursor.close()
            
            # Log the deletion
            if model_type:
                log_message = f"Cleared {model_type} threshold history ({total_deleted} records)"
            else:
                log_message = f"Cleared all threshold history ({total_deleted} records)"
            
            self.log_system_event("SYSTEM", "THRESHOLD_HISTORY_CLEARED", log_message)
            
            return True, f"Successfully cleared {total_deleted} threshold history records", total_deleted
            
        except Error as e:
            print(f"❌ Error clearing threshold history: {e}")
            return False, f"Database error: {e}", 0
    
    def create_model_management_table(self):
        """Create separate tables for OD and BigFace models with simplified schema"""
        try:
            if not self.connection or not self.connection.is_connected():
                if not self.connect():
                    return False
            
            cursor = self.connection.cursor()
            
            # Create OD Models table
            od_models_query = """
            CREATE TABLE IF NOT EXISTS od_models (
                id INT AUTO_INCREMENT PRIMARY KEY,
                model_name VARCHAR(255) NOT NULL,
                model_path VARCHAR(1000) NOT NULL,
                upload_date TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                uploaded_by VARCHAR(20),
                is_active BOOLEAN DEFAULT FALSE,
                INDEX idx_upload_date (upload_date),
                INDEX idx_active (is_active)
            )
            """
            cursor.execute(od_models_query)
            
            # Create BigFace Models table
            bf_models_query = """
            CREATE TABLE IF NOT EXISTS bigface_models (
                id INT AUTO_INCREMENT PRIMARY KEY,
                model_name VARCHAR(255) NOT NULL,
                model_path VARCHAR(1000) NOT NULL,
                upload_date TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                uploaded_by VARCHAR(20),
                is_active BOOLEAN DEFAULT FALSE,
                INDEX idx_upload_date (upload_date),
                INDEX idx_active (is_active)
            )
            """
            cursor.execute(bf_models_query)
            
            self.connection.commit()
            cursor.close()
            
            print("✅ OD and BigFace model tables created/verified successfully")
            return True
            
        except Error as e:
            print(f"❌ Error creating model tables: {e}")
            return False
    
    def upload_od_model(self, model_name, model_path, uploaded_by, set_active=False):
        """Upload an OD model to database"""
        try:
            if not self.connection or not self.connection.is_connected():
                if not self.connect():
                    return False, "Database connection failed"
            
            cursor = self.connection.cursor()
            
            # Check if model with same name already exists
            cursor.execute("SELECT id FROM od_models WHERE model_name = %s", (model_name,))
            if cursor.fetchone():
                cursor.close()
                return False, f"OD model '{model_name}' already exists"
            
            # If set_active, deactivate other models first
            if set_active:
                cursor.execute("UPDATE od_models SET is_active = FALSE")
            
            # Insert new model
            cursor.execute("""
                INSERT INTO od_models (model_name, model_path, uploaded_by, is_active)
                VALUES (%s, %s, %s, %s)
            """, (model_name, model_path, uploaded_by, set_active))
            
            model_id = cursor.lastrowid
            self.connection.commit()
            cursor.close()
            
            # Log the upload
            self.log_system_event(uploaded_by, "OD_MODEL_UPLOADED", f"Model: {model_name}")
            
            print(f"✅ OD model '{model_name}' uploaded successfully (ID: {model_id})")
            return True, f"OD model uploaded successfully with ID: {model_id}"
            
        except Error as e:
            print(f"❌ Error uploading OD model: {e}")
            return False, f"Database error: {e}"
    
    def upload_bigface_model(self, model_name, model_path, uploaded_by, set_active=False):
        """Upload a BigFace model to database"""
        try:
            if not self.connection or not self.connection.is_connected():
                if not self.connect():
                    return False, "Database connection failed"
            
            cursor = self.connection.cursor()
            
            # Check if model with same name already exists
            cursor.execute("SELECT id FROM bigface_models WHERE model_name = %s", (model_name,))
            if cursor.fetchone():
                cursor.close()
                return False, f"BigFace model '{model_name}' already exists"
            
            # If set_active, deactivate other models first
            if set_active:
                cursor.execute("UPDATE bigface_models SET is_active = FALSE")
            
            # Insert new model
            cursor.execute("""
                INSERT INTO bigface_models (model_name, model_path, uploaded_by, is_active)
                VALUES (%s, %s, %s, %s)
            """, (model_name, model_path, uploaded_by, set_active))
            
            model_id = cursor.lastrowid
            self.connection.commit()
            cursor.close()
            
            # Log the upload
            self.log_system_event(uploaded_by, "BIGFACE_MODEL_UPLOADED", f"Model: {model_name}")
            
            print(f"✅ BigFace model '{model_name}' uploaded successfully (ID: {model_id})")
            return True, f"BigFace model uploaded successfully with ID: {model_id}"
            
        except Error as e:
            print(f"❌ Error uploading BigFace model: {e}")
            return False, f"Database error: {e}"
    
    def get_od_models(self):
        """Retrieve all OD models from database"""
        try:
            if not self.connection or not self.connection.is_connected():
                if not self.connect():
                    return []
            
            cursor = self.connection.cursor(dictionary=True)
            cursor.execute("""
                SELECT id, model_name, model_path, upload_date, uploaded_by, is_active
                FROM od_models 
                ORDER BY upload_date DESC
            """)
            models = cursor.fetchall()
            cursor.close()
            return models
            
        except Error as e:
            print(f"❌ Error retrieving OD models: {e}")
            return []
    
    def get_bigface_models(self):
        """Retrieve all BigFace models from database"""
        try:
            if not self.connection or not self.connection.is_connected():
                if not self.connect():
                    return []
            
            cursor = self.connection.cursor(dictionary=True)
            cursor.execute("""
                SELECT id, model_name, model_path, upload_date, uploaded_by, is_active
                FROM bigface_models 
                ORDER BY upload_date DESC
            """)
            models = cursor.fetchall()
            cursor.close()
            return models
            
        except Error as e:
            print(f"❌ Error retrieving BigFace models: {e}")
            return []
    
    def delete_od_model(self, model_id, deleted_by):
        """Delete an OD model from database"""
        try:
            if not self.connection or not self.connection.is_connected():
                if not self.connect():
                    return False, "Database connection failed"
            
            cursor = self.connection.cursor(dictionary=True)
            
            # Get model info before deletion
            cursor.execute("SELECT * FROM od_models WHERE id = %s", (model_id,))
            model = cursor.fetchone()
            
            if not model:
                cursor.close()
                return False, "OD model not found"
            
            # Delete from database
            cursor.execute("DELETE FROM od_models WHERE id = %s", (model_id,))
            
            if cursor.rowcount == 0:
                cursor.close()
                return False, "OD model not found or already deleted"
            
            self.connection.commit()
            cursor.close()
            
            # Log the deletion
            self.log_system_event(deleted_by, "OD_MODEL_DELETED", f"Model: {model['model_name']}")
            
            print(f"✅ OD model '{model['model_name']}' deleted from database")
            return True, f"OD model '{model['model_name']}' deleted successfully"
            
        except Error as e:
            print(f"❌ Error deleting OD model: {e}")
            return False, f"Database error: {e}"
    
    def delete_bigface_model(self, model_id, deleted_by):
        """Delete a BigFace model from database"""
        try:
            if not self.connection or not self.connection.is_connected():
                if not self.connect():
                    return False, "Database connection failed"
            
            cursor = self.connection.cursor(dictionary=True)
            
            # Get model info before deletion
            cursor.execute("SELECT * FROM bigface_models WHERE id = %s", (model_id,))
            model = cursor.fetchone()
            
            if not model:
                cursor.close()
                return False, "BigFace model not found"
            
            # Delete from database
            cursor.execute("DELETE FROM bigface_models WHERE id = %s", (model_id,))
            
            if cursor.rowcount == 0:
                cursor.close()
                return False, "BigFace model not found or already deleted"
            
            self.connection.commit()
            cursor.close()
            
            # Log the deletion
            self.log_system_event(deleted_by, "BIGFACE_MODEL_DELETED", f"Model: {model['model_name']}")
            
            print(f"✅ BigFace model '{model['model_name']}' deleted from database")
            return True, f"BigFace model '{model['model_name']}' deleted successfully"
            
        except Error as e:
            print(f"❌ Error deleting BigFace model: {e}")
            return False, f"Database error: {e}"
    
    def set_active_od_model(self, model_id, activated_by):
        """Set an OD model as active"""
        try:
            if not self.connection or not self.connection.is_connected():
                if not self.connect():
                    return False, "Database connection failed"
            
            cursor = self.connection.cursor()
            
            # Deactivate all OD models
            cursor.execute("UPDATE od_models SET is_active = FALSE")
            
            # Activate selected model
            cursor.execute("UPDATE od_models SET is_active = TRUE WHERE id = %s", (model_id,))
            
            if cursor.rowcount == 0:
                cursor.close()
                return False, "OD model not found"
            
            self.connection.commit()
            cursor.close()
            
            # Log the activation
            self.log_system_event(activated_by, "OD_MODEL_ACTIVATED", f"Model ID: {model_id}")
            
            print(f"✅ OD model ID {model_id} set as active")
            return True, "OD model activated successfully"
            
        except Error as e:
            print(f"❌ Error activating OD model: {e}")
            return False, f"Database error: {e}"
    
    def set_active_bigface_model(self, model_id, activated_by):
        """Set a BigFace model as active"""
        try:
            if not self.connection or not self.connection.is_connected():
                if not self.connect():
                    return False, "Database connection failed"
            
            cursor = self.connection.cursor()
            
            # Deactivate all BigFace models
            cursor.execute("UPDATE bigface_models SET is_active = FALSE")
            
            # Activate selected model
            cursor.execute("UPDATE bigface_models SET is_active = TRUE WHERE id = %s", (model_id,))
            
            if cursor.rowcount == 0:
                cursor.close()
                return False, "BigFace model not found"
            
            self.connection.commit()
            cursor.close()
            
            # Log the activation
            self.log_system_event(activated_by, "BIGFACE_MODEL_ACTIVATED", f"Model ID: {model_id}")
            
            print(f"✅ BigFace model ID {model_id} set as active")
            return True, "BigFace model activated successfully"
            
        except Error as e:
            print(f"❌ Error activating BigFace model: {e}")
            return False, f"Database error: {e}"
    
    def get_active_od_model(self):
        """Get the currently active OD model"""
        try:
            if not self.connection or not self.connection.is_connected():
                if not self.connect():
                    return None
            
            cursor = self.connection.cursor(dictionary=True)
            cursor.execute("SELECT * FROM od_models WHERE is_active = TRUE LIMIT 1")
            model = cursor.fetchone()
            cursor.close()
            return model
            
        except Error as e:
            print(f"❌ Error getting active OD model: {e}")
            return None
    
    def get_active_bigface_model(self):
        """Get the currently active BigFace model"""
        try:
            if not self.connection or not self.connection.is_connected():
                if not self.connect():
                    return None
            
            cursor = self.connection.cursor(dictionary=True)
            cursor.execute("SELECT * FROM bigface_models WHERE is_active = TRUE LIMIT 1")
            model = cursor.fetchone()
            cursor.close()
            return model
            
        except Error as e:
            print(f"❌ Error getting active BigFace model: {e}")
            return None

    def create_inspection_session_tables(self):
        """Create inspection session tables for OD and BigFace models"""
        try:
            if not self.connection or not self.connection.is_connected():
                if not self.connect():
                    return False
            
            cursor = self.connection.cursor()
            
            # Create OD inspection sessions table
            create_od_sessions_table = """
            CREATE TABLE IF NOT EXISTS od_inspection_sessions (
                id INT AUTO_INCREMENT PRIMARY KEY,
                session_id VARCHAR(100) UNIQUE NOT NULL,
                roller_type VARCHAR(50),
                employee_id VARCHAR(20),
                start_time DATETIME DEFAULT CURRENT_TIMESTAMP,
                end_time DATETIME,
                total_inspected INT DEFAULT 0,
                total_accepted INT DEFAULT 0,
                total_rejected INT DEFAULT 0,
                rust_detected INT DEFAULT 0,
                dent_detected INT DEFAULT 0,
                spherical_mark_detected INT DEFAULT 0,
                damage_detected INT DEFAULT 0,
                flat_line_detected INT DEFAULT 0,
                damage_on_end_detected INT DEFAULT 0,
                roller_detected INT DEFAULT 0,
                acceptance_rate DECIMAL(5,2) DEFAULT 0.00,
                session_status ENUM('active', 'completed', 'cancelled') DEFAULT 'active',
                created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
                updated_at DATETIME DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP
            )
            """
            
            # Create BigFace inspection sessions table
            create_bf_sessions_table = """
            CREATE TABLE IF NOT EXISTS bf_inspection_sessions (
                id INT AUTO_INCREMENT PRIMARY KEY,
                session_id VARCHAR(100) UNIQUE NOT NULL,
                roller_type VARCHAR(50),
                employee_id VARCHAR(20),
                start_time DATETIME DEFAULT CURRENT_TIMESTAMP,
                end_time DATETIME,
                total_inspected INT DEFAULT 0,
                total_accepted INT DEFAULT 0,
                total_rejected INT DEFAULT 0,
                rust_detected INT DEFAULT 0,
                dent_detected INT DEFAULT 0,
                damage_detected INT DEFAULT 0,
                roller_detected INT DEFAULT 0,
                acceptance_rate DECIMAL(5,2) DEFAULT 0.00,
                session_status ENUM('active', 'completed', 'cancelled') DEFAULT 'active',
                created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
                updated_at DATETIME DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP
            )
            """
            
            cursor.execute(create_od_sessions_table)
            cursor.execute(create_bf_sessions_table)
            
            self.connection.commit()
            cursor.close()
            
            print("✅ Inspection session tables created successfully")
            return True
            
        except Error as e:
            print(f"❌ Error creating inspection session tables: {e}")
            return False

    def create_inspection_session(self, session_id, model_type, roller_type=None, employee_id=None):
        """Create a new inspection session"""
        try:
            if not self.connection or not self.connection.is_connected():
                if not self.connect():
                    return False, "Database connection failed"
            
            cursor = self.connection.cursor()
            
            table_name = "od_inspection_sessions" if model_type.upper() == "OD" else "bf_inspection_sessions"
            
            query = f"""
            INSERT INTO {table_name} (session_id, roller_type, employee_id, start_time)
            VALUES (%s, %s, %s, NOW())
            """
            
            cursor.execute(query, (session_id, roller_type, employee_id))
            self.connection.commit()
            cursor.close()
            
            print(f"✅ {model_type} inspection session created: {session_id}")
            return True, f"Session {session_id} created successfully"
            
        except Error as e:
            print(f"❌ Error creating inspection session: {e}")
            report_database_failure("create_inspection_session", str(e), getattr(self, 'app_instance', None))
            return False, f"Database error: {e}"

    def update_inspection_session(self, session_id, model_type, **kwargs):
        """Update inspection session data"""
        try:
            if not self.connection or not self.connection.is_connected():
                if not self.connect():
                    return False, "Database connection failed"
            
            cursor = self.connection.cursor()
            
            table_name = "od_inspection_sessions" if model_type.upper() == "OD" else "bf_inspection_sessions"
            
            # Build update query dynamically based on provided kwargs
            update_fields = []
            values = []
            
            for key, value in kwargs.items():
                if key in ['total_inspected', 'total_accepted', 'total_rejected', 'acceptance_rate',
                          'rust_detected', 'dent_detected', 'damage_detected', 'roller_detected',
                          'spherical_mark_detected', 'flat_line_detected', 'damage_on_end_detected',
                          'session_status', 'end_time']:
                    update_fields.append(f"{key} = %s")
                    values.append(value)
            
            if not update_fields:
                return False, "No valid fields to update"
            
            values.append(session_id)
            query = f"UPDATE {table_name} SET {', '.join(update_fields)} WHERE session_id = %s"
            
            cursor.execute(query, values)
            self.connection.commit()
            cursor.close()
            
            print(f"✅ {model_type} inspection session updated: {session_id}")
            return True, f"Session {session_id} updated successfully"
            
        except Error as e:
            print(f"❌ Error updating inspection session: {e}")
            return False, f"Database error: {e}"

    def get_inspection_sessions(self, model_type=None, roller_type=None, employee_id=None, 
                               start_date=None, end_date=None, limit=100):
        """Retrieve inspection sessions with filtering options"""
        try:
            if not self.connection or not self.connection.is_connected():
                if not self.connect():
                    return []
            
            cursor = self.connection.cursor(dictionary=True)
            
            # If no model type specified, get from both tables
            if model_type is None:
                # Union query to get data from both tables using correct column names
                query = """
                (SELECT 'OD' as model_type, session_id, 
                 COALESCE(roller_type, 'Unknown') as roller_type, 
                 COALESCE(employee_id, 'N/A') as employee_id,
                 start_time, end_time, 
                 total_inspected, total_accepted, total_rejected,
                 rust_detected, dent_detected, 
                 damage_detected, roller_detected,
                 spherical_mark_detected, flat_line_detected, damage_on_end_detected,
                 acceptance_rate, session_status, created_at
                 FROM od_inspection_sessions WHERE 1=1
                """
                
                # Add filters for OD table
                params = []
                if start_date:
                    query += " AND DATE(start_time) >= %s"
                    params.append(start_date)
                if end_date:
                    query += " AND DATE(start_time) <= %s"
                    params.append(end_date)
                
                query += ")"
                
                # Add BigFace table
                query += """ UNION ALL
                (SELECT 'BF' as model_type, session_id,
                 COALESCE(roller_type, 'Unknown') as roller_type, 
                 COALESCE(employee_id, 'N/A') as employee_id,
                 start_time, end_time,
                 total_inspected, total_accepted, total_rejected,
                 rust_detected, dent_detected, 
                 damage_detected, roller_detected,
                 0 as spherical_mark_detected, 0 as flat_line_detected, 0 as damage_on_end_detected,
                 acceptance_rate, session_status, created_at
                 FROM bf_inspection_sessions WHERE 1=1
                """
                
                # Add same filters for BF table
                if start_date:
                    query += " AND DATE(start_time) >= %s"
                    params.append(start_date)
                if end_date:
                    query += " AND DATE(start_time) <= %s"
                    params.append(end_date)
                
                query += ") ORDER BY start_time DESC"
                
                if limit:
                    query += f" LIMIT {limit}"
                
            else:
                # Query specific model type using standard column names
                table_name = "od_inspection_sessions" if model_type.upper() == "OD" else "bf_inspection_sessions"
                
                # Use standard column names that exist in the session tables created by the system
                query = f"""
                SELECT '{model_type}' as model_type, session_id, 
                       COALESCE(roller_type, 'Unknown') as roller_type, 
                       COALESCE(employee_id, 'N/A') as employee_id,
                       start_time, end_time, 
                       total_inspected, total_accepted, total_rejected,
                       COALESCE(rust_detected, 0) as rust_detected, 
                       COALESCE(dent_detected, 0) as dent_detected, 
                       COALESCE(damage_detected, 0) as damage_detected,
                       COALESCE(roller_detected, 0) as roller_detected,
                       COALESCE(acceptance_rate, 0.0) as acceptance_rate, 
                       COALESCE(session_status, 'completed') as session_status, 
                       created_at
                FROM {table_name} WHERE 1=1
                """
                params = []
                
                # Add filters using standard column names
                if start_date:
                    query += " AND DATE(start_time) >= %s"
                    params.append(start_date)
                if end_date:
                    query += " AND DATE(start_time) <= %s"
                    params.append(end_date)
                
                query += " ORDER BY start_time DESC"
                
                if limit:
                    query += f" LIMIT {limit}"
            
            cursor.execute(query, params)
            sessions = cursor.fetchall()
            cursor.close()
            
            print(f"✅ Retrieved {len(sessions)} inspection sessions")
            return sessions
            
        except Error as e:
            print(f"❌ Error retrieving inspection sessions: {e}")
            return []

    def get_session_by_id(self, session_id, model_type=None):
        """Get a specific session by ID"""
        try:
            if not self.connection or not self.connection.is_connected():
                if not self.connect():
                    return None
            
            cursor = self.connection.cursor(dictionary=True)
            
            if model_type:
                table_name = "od_inspection_sessions" if model_type.upper() == "OD" else "bf_inspection_sessions"
                query = f"SELECT * FROM {table_name} WHERE session_id = %s"
                cursor.execute(query, (session_id,))
            else:
                # Search in both tables
                cursor.execute("SELECT * FROM od_inspection_sessions WHERE session_id = %s", (session_id,))
                result = cursor.fetchone()
                
                if not result:
                    cursor.execute("SELECT * FROM bf_inspection_sessions WHERE session_id = %s", (session_id,))
                    result = cursor.fetchone()
                
                cursor.close()
                return result
            
            result = cursor.fetchone()
            cursor.close()
            return result
            
        except Error as e:
            print(f"❌ Error retrieving session: {e}")
            return None

    def delete_inspection_session(self, session_id, model_type):
        """Delete an inspection session"""
        try:
            if not self.connection or not self.connection.is_connected():
                if not self.connect():
                    return False, "Database connection failed"
            
            cursor = self.connection.cursor()
            
            table_name = "od_inspection_sessions" if model_type.upper() == "OD" else "bf_inspection_sessions"
            
            cursor.execute(f"DELETE FROM {table_name} WHERE session_id = %s", (session_id,))
            
            if cursor.rowcount == 0:
                cursor.close()
                return False, "Session not found"
            
            self.connection.commit()
            cursor.close()
            
            print(f"✅ {model_type} inspection session deleted: {session_id}")
            return True, f"Session {session_id} deleted successfully"
            
        except Error as e:
            print(f"❌ Error deleting inspection session: {e}")
            return False, f"Database error: {e}"

    def create_roller_specifications_table(self):
        """Create roller specifications table if it doesn't exist"""
        try:
            if not self.connection or not self.connection.is_connected():
                if not self.connect():
                    return False
            
            cursor = self.connection.cursor()
            create_table_query = """
            CREATE TABLE IF NOT EXISTS roller_specifications (
                id INT AUTO_INCREMENT PRIMARY KEY,
                roller_type VARCHAR(50) NOT NULL UNIQUE,
                min_diameter DECIMAL(10,3) NOT NULL,
                max_diameter DECIMAL(10,3) NOT NULL,
                min_thickness DECIMAL(10,3) NOT NULL,
                max_thickness DECIMAL(10,3) NOT NULL,
                min_length DECIMAL(10,3) NOT NULL,
                max_length DECIMAL(10,3) NOT NULL,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
                updated_by VARCHAR(20),
                INDEX idx_roller_type (roller_type)
            )
            """
            
            # Add max columns to existing table if they don't exist
            cursor.execute(create_table_query)
            
            # Check if max columns exist and add them if they don't
            cursor.execute("SHOW COLUMNS FROM roller_specifications LIKE 'max_diameter'")
            if not cursor.fetchone():
                cursor.execute("ALTER TABLE roller_specifications ADD COLUMN max_diameter DECIMAL(10,3) NOT NULL DEFAULT 0 AFTER min_diameter")
                print("✅ Added max_diameter column to roller_specifications table")
            
            cursor.execute("SHOW COLUMNS FROM roller_specifications LIKE 'max_thickness'")
            if not cursor.fetchone():
                cursor.execute("ALTER TABLE roller_specifications ADD COLUMN max_thickness DECIMAL(10,3) NOT NULL DEFAULT 0 AFTER min_thickness")
                print("✅ Added max_thickness column to roller_specifications table")
            
            cursor.execute("SHOW COLUMNS FROM roller_specifications LIKE 'max_length'")
            if not cursor.fetchone():
                cursor.execute("ALTER TABLE roller_specifications ADD COLUMN max_length DECIMAL(10,3) NOT NULL DEFAULT 0 AFTER min_length")
                print("✅ Added max_length column to roller_specifications table")
            
            self.connection.commit()
            cursor.close()
            print("✅ Roller specifications table created/verified")
            return True
        except Error as e:
            print(f"❌ Error creating roller specifications table: {e}")
            return False

    def get_roller_specifications(self, roller_type):
        """
        Get roller specifications for a specific roller type.
        
        Args:
            roller_type (str): The roller type to get specifications for
            
        Returns:
            dict or None: Specifications data dictionary or None if not found
        """
        try:
            if not self.connection or not self.connection.is_connected():
                if not self.connect():
                    return None
            
            cursor = self.connection.cursor(dictionary=True)
            query = """
            SELECT roller_type, min_diameter, max_diameter, min_thickness, max_thickness, 
                   min_length, max_length, created_at, updated_at, updated_by
            FROM roller_specifications 
            WHERE roller_type = %s
            """
            cursor.execute(query, (roller_type,))
            specs = cursor.fetchone()
            cursor.close()
            
            return specs
            
        except Error as e:
            print(f"❌ Error retrieving roller specifications: {e}")
            return None

    def save_roller_specifications(self, specs_data):
        """
        Save or update roller specifications.
        
        Args:
            specs_data (dict): Dictionary containing specification data
                - roller_type (str): Roller type
                - min_diameter (float): Minimum diameter
                - max_diameter (float): Maximum diameter
                - min_thickness (float): Minimum thickness
                - max_thickness (float): Maximum thickness
                - min_length (float): Minimum length
                - max_length (float): Maximum length
                - updated_by (str): User who updated the specifications
                
        Returns:
            bool: True if successful, False otherwise
        """
        try:
            if not self.connection or not self.connection.is_connected():
                if not self.connect():
                    return False
            
            # Ensure the specifications table exists
            self.create_roller_specifications_table()
            
            cursor = self.connection.cursor()
            
            # Use INSERT ... ON DUPLICATE KEY UPDATE for upsert operation
            query = """
            INSERT INTO roller_specifications 
            (roller_type, min_diameter, max_diameter, min_thickness, max_thickness, min_length, max_length, updated_by)
            VALUES (%s, %s, %s, %s, %s, %s, %s, %s)
            ON DUPLICATE KEY UPDATE
            min_diameter = VALUES(min_diameter),
            max_diameter = VALUES(max_diameter),
            min_thickness = VALUES(min_thickness),
            max_thickness = VALUES(max_thickness),
            min_length = VALUES(min_length),
            max_length = VALUES(max_length),
            updated_by = VALUES(updated_by),
            updated_at = CURRENT_TIMESTAMP
            """
            
            cursor.execute(query, (
                specs_data['roller_type'],
                specs_data['min_diameter'],
                specs_data['max_diameter'],
                specs_data['min_thickness'],
                specs_data['max_thickness'],
                specs_data['min_length'],
                specs_data['max_length'],
                specs_data['updated_by']
            ))
            
            self.connection.commit()
            cursor.close()
            
            # Log the event
            self.log_system_event(
                specs_data['updated_by'],
                "ROLLER_SPECS_UPDATED",
                f"Updated specifications for {specs_data['roller_type']}: "
                f"D={specs_data['min_diameter']}-{specs_data['max_diameter']}, "
                f"T={specs_data['min_thickness']}-{specs_data['max_thickness']}, "
                f"L={specs_data['min_length']}-{specs_data['max_length']}"
            )
            
            print(f"✅ Roller specifications saved for {specs_data['roller_type']}")
            return True
            
        except Error as e:
            print(f"❌ Error saving roller specifications: {e}")
            return False

    def get_all_roller_specifications(self):
        """
        Get all roller specifications from the database.
        
        Returns:
            list: List of dictionaries containing all specifications
        """
        try:
            if not self.connection or not self.connection.is_connected():
                if not self.connect():
                    return []
            
            cursor = self.connection.cursor(dictionary=True)
            query = """
            SELECT roller_type, min_diameter, max_diameter, min_thickness, max_thickness, 
                   min_length, max_length, created_at, updated_at, updated_by
            FROM roller_specifications
            ORDER BY roller_type
            """
            cursor.execute(query)
            specs = cursor.fetchall()
            cursor.close()
            
            return specs
            
        except Error as e:
            print(f"❌ Error retrieving all roller specifications: {e}")
            return []

    def delete_roller_specifications(self, roller_type, deleted_by=None):
        """
        Delete roller specifications for a specific roller type.
        
        Args:
            roller_type (str): The roller type to delete specifications for
            deleted_by (str): User who deleted the specifications
            
        Returns:
            tuple: (success: bool, message: str)
        """
        try:
            if not self.connection or not self.connection.is_connected():
                if not self.connect():
                    return False, "Database connection failed"
            
            cursor = self.connection.cursor()
            
            # Check if specifications exist
            check_query = "SELECT roller_type FROM roller_specifications WHERE roller_type = %s"
            cursor.execute(check_query, (roller_type,))
            result = cursor.fetchone()
            if not result:
                cursor.close()
                return False, f"No specifications found for roller type: {roller_type}"
            
            # Delete the specifications
            delete_query = "DELETE FROM roller_specifications WHERE roller_type = %s"
            cursor.execute(delete_query, (roller_type,))
            self.connection.commit()
            
            rows_affected = cursor.rowcount
            cursor.close()
            
            if rows_affected > 0:
                # Log the deletion
                self.log_system_event(
                    deleted_by or "SYSTEM",
                    "ROLLER_SPECS_DELETED",
                    f"Deleted specifications for {roller_type}"
                )
                return True, f"Specifications deleted for {roller_type}"
            else:
                return False, "No specifications were deleted"
                
        except Error as e:
            print(f"❌ Error deleting roller specifications: {e}")
            return False, f"Database error: {e}"

    def validate_roller_against_specifications(self, roller_data):
        """
        Validate roller data against super admin specifications.
        
        This method checks if the provided roller dimensions fall within the 
        min/max ranges set by super admins for the specific roller type.
        
        Args:
            roller_data (dict): Dictionary containing roller data
                - roller_type (str): Roller type
                - diameter (float): Roller diameter
                - thickness (float): Roller thickness
                - length (float): Roller length
                - created_by (str): User creating the roller
        
        Returns:
            dict: Validation result with 'valid' (bool) and 'message' (str)
        """
        try:
            # Get specifications for this roller type
            specs = self.get_roller_specifications(roller_data['roller_type'])
            
            # If no specifications exist, allow creation (no restrictions)
            if not specs:
                return {
                    'valid': True,
                    'message': 'No specifications found - roller creation allowed'
                }
            
            # Validate diameter
            if roller_data['diameter'] < specs['min_diameter']:
                return {
                    'valid': False,
                    'message': f"Diameter {roller_data['diameter']}mm is below minimum {specs['min_diameter']}mm"
                }
            
            if roller_data['diameter'] > specs['max_diameter']:
                return {
                    'valid': False,
                    'message': f"Diameter {roller_data['diameter']}mm exceeds maximum {specs['max_diameter']}mm"
                }
            
            # Validate thickness
            if roller_data['thickness'] < specs['min_thickness']:
                return {
                    'valid': False,
                    'message': f"Thickness {roller_data['thickness']}mm is below minimum {specs['min_thickness']}mm"
                }
            
            if roller_data['thickness'] > specs['max_thickness']:
                return {
                    'valid': False,
                    'message': f"Thickness {roller_data['thickness']}mm exceeds maximum {specs['max_thickness']}mm"
                }
            
            # Validate length
            if roller_data['length'] < specs['min_length']:
                return {
                    'valid': False,
                    'message': f"Length {roller_data['length']}mm is below minimum {specs['min_length']}mm"
                }
            
            if roller_data['length'] > specs['max_length']:
                return {
                    'valid': False,
                    'message': f"Length {roller_data['length']}mm exceeds maximum {specs['max_length']}mm"
                }
            
            # All validations passed
            return {
                'valid': True,
                'message': f"Roller specifications valid within defined ranges"
            }
            
        except Exception as e:
            return {
                'valid': False,
                'message': f"Validation error: {e}"
            }

    def create_global_limits_table(self):
        """Create global roller limits table if it doesn't exist"""
        try:
            if not self.connection or not self.connection.is_connected():
                if not self.connect():
                    return False
            
            cursor = self.connection.cursor()
            create_table_query = """
            CREATE TABLE IF NOT EXISTS global_roller_limits (
                id INT AUTO_INCREMENT PRIMARY KEY,
                min_outer_diameter FLOAT DEFAULT 0,
                max_outer_diameter FLOAT DEFAULT 0,
                min_dimple_diameter FLOAT DEFAULT 0,
                max_dimple_diameter FLOAT DEFAULT 0,
                min_small_diameter FLOAT DEFAULT 0,
                max_small_diameter FLOAT DEFAULT 0,
                min_length DECIMAL(10,3) NOT NULL,
                max_length DECIMAL(10,3) NOT NULL,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
                updated_by VARCHAR(20)
            )
            """
            
            cursor.execute(create_table_query)
            self.connection.commit()
            cursor.close()
            print("✅ Global roller limits table created/verified")
            return True
        except Error as e:
            print(f"❌ Error creating global limits table: {e}")
            return False

    def create_application_settings_table(self):
        """Create application settings table for storing GUI title and other app configurations"""
        try:
            if not self.connection or not self.connection.is_connected():
                if not self.connect():
                    return False
            
            cursor = self.connection.cursor()
            create_table_query = """
            CREATE TABLE IF NOT EXISTS application_settings (
                id INT AUTO_INCREMENT PRIMARY KEY,
                setting_key VARCHAR(100) UNIQUE NOT NULL,
                setting_value TEXT NOT NULL,
                setting_description TEXT,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
                updated_by VARCHAR(20),
                INDEX idx_setting_key (setting_key)
            )
            """
            
            cursor.execute(create_table_query)
            
            # Insert default GUI title if it doesn't exist
            cursor.execute("""
                INSERT IGNORE INTO application_settings (setting_key, setting_value, setting_description, updated_by)
                VALUES ('gui_title', 'WELVISION', 'Application window title displayed in header', 'SYSTEM')
            """)
            
            self.connection.commit()
            cursor.close()
            print("✅ Application settings table created/verified")
            return True
        except Error as e:
            print(f"❌ Error creating application settings table: {e}")
            return False

    def get_gui_title(self):
        """Get the current GUI title from database"""
        try:
            if not self.connection or not self.connection.is_connected():
                if not self.connect():
                    return "WELVISION"  # Default fallback
            
            cursor = self.connection.cursor()
            cursor.execute("""
                SELECT setting_value FROM application_settings 
                WHERE setting_key = 'gui_title'
            """)
            
            result = cursor.fetchone()
            cursor.close()
            
            if result:
                return result[0]
            else:
                # If no title found, insert default and return it
                self.save_gui_title("WELVISION", "SYSTEM")
                return "WELVISION"
                
        except Error as e:
            print(f"❌ Error getting GUI title: {e}")
            return "WELVISION"  # Default fallback

    def save_gui_title(self, title, updated_by):
        """Save GUI title to database"""
        try:
            if not self.connection or not self.connection.is_connected():
                if not self.connect():
                    return False, "Database connection failed"
            
            cursor = self.connection.cursor()
            cursor.execute("""
                INSERT INTO application_settings (setting_key, setting_value, setting_description, updated_by)
                VALUES ('gui_title', %s, 'Application window title displayed in header', %s)
                ON DUPLICATE KEY UPDATE
                setting_value = VALUES(setting_value),
                updated_by = VALUES(updated_by),
                updated_at = CURRENT_TIMESTAMP
            """, (title, updated_by))
            
            self.connection.commit()
            cursor.close()
            
            # Log the change
            self.log_system_event(updated_by, "GUI_TITLE_CHANGED", f"New title: {title}")
            
            print(f"✅ GUI title saved to database: {title}")
            return True, "GUI title saved successfully"
            
        except Error as e:
            print(f"❌ Error saving GUI title: {e}")
            return False, f"Database error: {e}"

    def get_settings_history(self, setting_type=None, start_date=None, end_date=None):
        """Get settings change history from system logs"""
        try:
            if not self.connection or not self.connection.is_connected():
                if not self.connect():
                    return []
            
            cursor = self.connection.cursor()
            
            # Build query based on filters
            query = """
                SELECT timestamp, user_id, action, details, level
                FROM system_logs 
                WHERE action IN ('GUI_TITLE_CHANGED', 'OD_THRESHOLDS_UPDATED', 'BIGFACE_THRESHOLDS_UPDATED', 'THRESHOLD_SAVE_SUCCESS')
            """
            params = []
            
            if start_date:
                query += " AND DATE(timestamp) >= %s"
                params.append(start_date)
            
            if end_date:
                query += " AND DATE(timestamp) <= %s"
                params.append(end_date)
            
            if setting_type and setting_type != "All":
                if setting_type == "OD":
                    query += " AND action LIKE '%OD%'"
                elif setting_type == "BigFace":
                    query += " AND action LIKE '%BIGFACE%'"
                elif setting_type == "GUI":
                    query += " AND action = 'GUI_TITLE_CHANGED'"
            
            query += " ORDER BY timestamp DESC LIMIT 100"
            
            cursor.execute(query, params)
            results = cursor.fetchall()
            cursor.close()
            
            return results
            
        except Error as e:
            print(f"❌ Error getting settings history: {e}")
            return []

    def clear_settings_history(self):
        """Clear settings change history from system logs"""
        try:
            if not self.connection or not self.connection.is_connected():
                if not self.connect():
                    return False
            
            cursor = self.connection.cursor()
            cursor.execute("""
                DELETE FROM system_logs 
                WHERE action IN ('GUI_TITLE_CHANGED', 'OD_THRESHOLDS_UPDATED', 'BIGFACE_THRESHOLDS_UPDATED', 'THRESHOLD_SAVE_SUCCESS')
            """)
            
            self.connection.commit()
            cursor.close()
            
            print("✅ Settings history cleared from database")
            return True
            
        except Error as e:
            print(f"❌ Error clearing settings history: {e}")
            return False

    def save_global_limits(self, limits_data):
        """
        Save global roller limits to database.
        
        Args:
            limits_data (dict): Dictionary containing global limits data
                - min_outer_diameter (float): Global minimum outer diameter
                - max_outer_diameter (float): Global maximum outer diameter
                - min_dimple_diameter (float): Global minimum dimple diameter
                - max_dimple_diameter (float): Global maximum dimple diameter
                - min_small_diameter (float): Global minimum small diameter
                - max_small_diameter (float): Global maximum small diameter
                - min_length (float): Global minimum length
                - max_length (float): Global maximum length
                - updated_by (str): User who updated the limits
                
        Returns:
            bool: True if successful, False otherwise
        """
        try:
            if not self.connection or not self.connection.is_connected():
                if not self.connect():
                    return False
            
            # Ensure the global limits table exists
            self.create_global_limits_table()
            
            cursor = self.connection.cursor()
            
            # Clear existing limits (only one row should exist)
            cursor.execute("DELETE FROM global_roller_limits")
            
            # Insert new limits
            insert_query = """
            INSERT INTO global_roller_limits 
            (min_outer_diameter, max_outer_diameter, min_dimple_diameter, max_dimple_diameter, 
             min_small_diameter, max_small_diameter, min_length, max_length, updated_by)
            VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s)
            """
            
            cursor.execute(insert_query, (
                limits_data['min_outer_diameter'],
                limits_data['max_outer_diameter'],
                limits_data['min_dimple_diameter'],
                limits_data['max_dimple_diameter'],
                limits_data['min_small_diameter'],
                limits_data['max_small_diameter'],
                limits_data['min_length'],
                limits_data['max_length'],
                limits_data['updated_by']
            ))
            
            self.connection.commit()
            cursor.close()
            
            # Log the event
            self.log_system_event(
                limits_data['updated_by'],
                "GLOBAL_LIMITS_UPDATED",
                f"Updated global limits: "
                f"OD={limits_data['min_outer_diameter']}-{limits_data['max_outer_diameter']}, "
                f"DD={limits_data['min_dimple_diameter']}-{limits_data['max_dimple_diameter']}, "
                f"SD={limits_data['min_small_diameter']}-{limits_data['max_small_diameter']}, "
                f"L={limits_data['min_length']}-{limits_data['max_length']}"
            )
            
            print(f"✅ Global roller limits saved successfully")
            return True
            
        except Error as e:
            print(f"❌ Error saving global limits: {e}")
            return False

    def get_global_limits(self):
        """
        Get global roller limits from the database.
        
        Returns:
            dict or None: Global limits data dictionary or None if not found
        """
        try:
            if not self.connection or not self.connection.is_connected():
                if not self.connect():
                    return None
            
            cursor = self.connection.cursor(dictionary=True)
            query = """
            SELECT min_outer_diameter, max_outer_diameter, min_dimple_diameter, max_dimple_diameter,
                   min_small_diameter, max_small_diameter, min_length, max_length, 
                   created_at, updated_at, updated_by
            FROM global_roller_limits
            ORDER BY updated_at DESC
            LIMIT 1
            """
            cursor.execute(query)
            limits = cursor.fetchone()
            cursor.close()
            
            return limits
            
        except Error as e:
            print(f"❌ Error retrieving global limits: {e}")
            return None

    def validate_roller_against_global_limits(self, roller_data):
        """
        Validate roller data against global limits set by Super Admin.
        
        This method checks if the provided roller dimensions fall within the 
        global min/max ranges that apply to ALL roller types.
        
        Args:
            roller_data (dict): Dictionary containing roller data
                - roller_type (str): Roller type
                - outer_diameter (float): Roller outer diameter
                - dimple_diameter (float): Roller dimple diameter
                - small_diameter (float): Roller small diameter
                - length (float): Roller length
                - created_by (str): User creating the roller
        
        Returns:
            dict: Validation result with 'valid' (bool) and 'message' (str)
        """
        try:
            # Get global limits
            limits = self.get_global_limits()
            
            # If no global limits exist, allow creation
            if not limits:
                return {
                    'valid': True,
                    'message': 'No global limits set - roller creation allowed'
                }
            
            # Validate outer diameter
            if roller_data['outer_diameter'] < limits['min_outer_diameter']:
                return {
                    'valid': False,
                    'message': f"Outer diameter {roller_data['outer_diameter']}mm is below global minimum {limits['min_outer_diameter']}mm"
                }
            
            if roller_data['outer_diameter'] > limits['max_outer_diameter']:
                return {
                    'valid': False,
                    'message': f"Outer diameter {roller_data['outer_diameter']}mm exceeds global maximum {limits['max_outer_diameter']}mm"
                }
            
            # Validate dimple diameter
            if roller_data['dimple_diameter'] < limits['min_dimple_diameter']:
                return {
                    'valid': False,
                    'message': f"Dimple diameter {roller_data['dimple_diameter']}mm is below global minimum {limits['min_dimple_diameter']}mm"
                }
            
            if roller_data['dimple_diameter'] > limits['max_dimple_diameter']:
                return {
                    'valid': False,
                    'message': f"Dimple diameter {roller_data['dimple_diameter']}mm exceeds global maximum {limits['max_dimple_diameter']}mm"
                }
            
            # Validate small diameter
            if roller_data['small_diameter'] < limits['min_small_diameter']:
                return {
                    'valid': False,
                    'message': f"Small diameter {roller_data['small_diameter']}mm is below global minimum {limits['min_small_diameter']}mm"
                }
            
            if roller_data['small_diameter'] > limits['max_small_diameter']:
                return {
                    'valid': False,
                    'message': f"Small diameter {roller_data['small_diameter']}mm exceeds global maximum {limits['max_small_diameter']}mm"
                }
            
            # Validate length
            if roller_data['length'] < limits['min_length']:
                return {
                    'valid': False,
                    'message': f"Length {roller_data['length']}mm is below global minimum {limits['min_length']}mm"
                }
            
            if roller_data['length'] > limits['max_length']:
                return {
                    'valid': False,
                    'message': f"Length {roller_data['length']}mm exceeds global maximum {limits['max_length']}mm"
                }
            
            # All validations passed
            return {
                'valid': True,
                'message': f"Roller dimensions valid within global limits"
            }
            
        except Exception as e:
            return {
                'valid': False,
                'message': f"Validation error: {e}"
            }

    def get_all_roller_types(self):
        """
        Get all unique roller types from both roller_informations and roller_specifications tables.
        
        Returns:
            list: List of unique roller types
        """
        try:
            if not self.connection or not self.connection.is_connected():
                if not self.connect():
                    return []
            
            cursor = self.connection.cursor()
            
            # Get roller types from both tables and combine them
            query = """
            SELECT DISTINCT roller_type FROM (
                SELECT roller_type FROM roller_informations 
                WHERE roller_type IS NOT NULL AND roller_type != ''
                UNION
                SELECT roller_type FROM roller_specifications 
                WHERE roller_type IS NOT NULL AND roller_type != ''
            ) AS combined_types
            ORDER BY roller_type
            """
            cursor.execute(query)
            types = [row[0] for row in cursor.fetchall()]
            cursor.close()
            
            return types
            
        except Error as e:
            print(f"❌ Error retrieving all roller types: {e}")
            # Fallback to just roller_informations table
            return self.get_roller_types()

    # ======================================
    # REPORT TABLES MANAGEMENT METHODS
    # ======================================

    def create_report_tables(self):
        """Create all report tables with proper structure"""
        try:
            if not self.connection or not self.connection.is_connected():
                if not self.connect():
                    return False
            
            cursor = self.connection.cursor()
            
            # First, add new columns to bf_inspection_sessions if they don't exist
            try:
                cursor.execute("ALTER TABLE bf_inspection_sessions ADD COLUMN high_head VARCHAR(3) DEFAULT NULL")
                print("✅ Added high_head column to bf_inspection_sessions")
            except Error as e:
                if "Duplicate column name" not in str(e):
                    print(f"⚠️ Warning adding high_head column: {e}")
            
            try:
                cursor.execute("ALTER TABLE bf_inspection_sessions ADD COLUMN low_head VARCHAR(3) DEFAULT NULL")
                print("✅ Added low_head column to bf_inspection_sessions")
            except Error as e:
                if "Duplicate column name" not in str(e):
                    print(f"⚠️ Warning adding low_head column: {e}")
            
            # Create bf_report table
            bf_report_query = """
            CREATE TABLE IF NOT EXISTS bf_report (
                id INT AUTO_INCREMENT PRIMARY KEY,
                component_type VARCHAR(50) NOT NULL,
                report_date DATE NOT NULL,
                report_time TIME NOT NULL,
                bf_inspected INT DEFAULT 0,
                bf_accepted INT DEFAULT 0,
                bf_rejected INT DEFAULT 0,
                acceptance_rate DECIMAL(5,2) DEFAULT 0.00,
                rust INT DEFAULT 0,
                damage INT DEFAULT 0,
                dent INT DEFAULT 0,
                high_head INT DEFAULT 0,
                low_head INT DEFAULT 0,
                others INT DEFAULT 0,
                emp_id VARCHAR(20),
                session_id VARCHAR(100),
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
                
                INDEX idx_component_type (component_type),
                INDEX idx_report_date (report_date),
                INDEX idx_emp_id (emp_id),
                INDEX idx_session_id (session_id),
                INDEX idx_date_component (report_date, component_type)
            )
            """
            
            # Create od_report table
            od_report_query = """
            CREATE TABLE IF NOT EXISTS od_report (
                id INT AUTO_INCREMENT PRIMARY KEY,
                component_type VARCHAR(50) NOT NULL,
                report_date DATE NOT NULL,
                report_time TIME NOT NULL,
                od_inspected INT DEFAULT 0,
                od_accepted INT DEFAULT 0,
                od_rejected INT DEFAULT 0,
                acceptance_rate DECIMAL(5,2) DEFAULT 0.00,
                rust INT DEFAULT 0,
                damage INT DEFAULT 0,
                dent INT DEFAULT 0,
                damage_on_ends INT DEFAULT 0,
                spherical INT DEFAULT 0,
                others INT DEFAULT 0,
                emp_id VARCHAR(20),
                session_id VARCHAR(100),
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
                
                INDEX idx_component_type (component_type),
                INDEX idx_report_date (report_date),
                INDEX idx_emp_id (emp_id),
                INDEX idx_session_id (session_id),
                INDEX idx_date_component (report_date, component_type)
            )
            """
            
            # Create overall_report table
            overall_report_query = """
            CREATE TABLE IF NOT EXISTS overall_report (
                id INT AUTO_INCREMENT PRIMARY KEY,
                component_type VARCHAR(50) NOT NULL,
                report_date DATE NOT NULL,
                report_time TIME NOT NULL,
                overall_inspected INT DEFAULT 0,
                overall_accepted INT DEFAULT 0,
                overall_rejected INT DEFAULT 0,
                acceptance_rate DECIMAL(5,2) DEFAULT 0.00,
                bf_inspected INT DEFAULT 0,
                bf_accepted INT DEFAULT 0,
                bf_rejected INT DEFAULT 0,
                od_inspected INT DEFAULT 0,
                od_accepted INT DEFAULT 0,
                od_rejected INT DEFAULT 0,
                emp_id VARCHAR(20),
                session_id VARCHAR(100),
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
                
                INDEX idx_component_type (component_type),
                INDEX idx_report_date (report_date),
                INDEX idx_emp_id (emp_id),
                INDEX idx_session_id (session_id),
                INDEX idx_date_component (report_date, component_type)
            )
            """
            
            # Execute table creation queries
            cursor.execute(bf_report_query)
            cursor.execute(od_report_query)
            cursor.execute(overall_report_query)
            
            self.connection.commit()
            cursor.close()
            
            print("✅ Report tables created/verified successfully")
            return True
            
        except Error as e:
            print(f"❌ Error creating report tables: {e}")
            return False

    def generate_bf_report(self, session_id, component_type=None, emp_id=None):
        """Generate BF report entry from inspection session data"""
        try:
            if not self.connection or not self.connection.is_connected():
                if not self.connect():
                    return False, "Database connection failed"
            
            cursor = self.connection.cursor()
            
            # Check if report already exists
            cursor.execute("SELECT COUNT(*) FROM bf_report WHERE session_id = %s", (session_id,))
            if cursor.fetchone()[0] > 0:
                cursor.close()
                return True, "Report already exists for this session"
            
            # Get BF inspection session data
            cursor.execute("""
                SELECT session_id, roller_type, employee_id, start_time, 
                       total_inspected, total_accepted, total_rejected, acceptance_rate,
                       rust_detected, damage_detected, dent_detected, high_head, low_head
                FROM bf_inspection_sessions 
                WHERE session_id = %s
            """, (session_id,))
            
            session_data = cursor.fetchone()
            if not session_data:
                cursor.close()
                return False, "BF inspection session not found"
            
            # Extract data
            _, roller_type, employee_id, start_time, total_inspected, total_accepted, total_rejected, acceptance_rate, rust_detected, damage_detected, dent_detected, high_head, low_head = session_data
            
            # Calculate derived values
            high_head_count = 1 if high_head == 'yes' else 0
            low_head_count = 1 if low_head == 'yes' else 0
            others_count = max(0, total_rejected - rust_detected - damage_detected - dent_detected)
            
            # Insert report
            insert_query = """
            INSERT INTO bf_report (
                component_type, report_date, report_time, bf_inspected, bf_accepted, bf_rejected,
                acceptance_rate, rust, damage, dent, high_head, low_head, others, emp_id, session_id
            ) VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
            """
            
            cursor.execute(insert_query, (
                component_type or roller_type or 'Unknown',
                start_time.date() if start_time else None,
                start_time.time() if start_time else None,
                total_inspected,
                total_accepted,
                total_rejected,
                acceptance_rate,
                rust_detected,
                damage_detected,
                dent_detected,
                high_head_count,
                low_head_count,
                others_count,
                emp_id or employee_id,
                session_id
            ))
            
            self.connection.commit()
            cursor.close()
            
            print(f"✅ BF report generated for session: {session_id}")
            return True, "BF report generated successfully"
            
        except Error as e:
            print(f"❌ Error generating BF report: {e}")
            report_database_failure("generate_bf_report", str(e), getattr(self, 'app_instance', None))
            return False, f"Database error: {e}"

    def generate_od_report(self, session_id, component_type=None, emp_id=None):
        """Generate OD report entry from inspection session data"""
        try:
            if not self.connection or not self.connection.is_connected():
                if not self.connect():
                    return False, "Database connection failed"
            
            cursor = self.connection.cursor()
            
            # Check if report already exists
            cursor.execute("SELECT COUNT(*) FROM od_report WHERE session_id = %s", (session_id,))
            if cursor.fetchone()[0] > 0:
                cursor.close()
                return True, "Report already exists for this session"
            
            # Get OD inspection session data
            cursor.execute("""
                SELECT session_id, roller_type, employee_id, start_time, 
                       total_inspected, total_accepted, total_rejected, acceptance_rate,
                       rust_detected, damage_detected, dent_detected, 
                       damage_on_end_detected, spherical_mark_detected
                FROM od_inspection_sessions 
                WHERE session_id = %s
            """, (session_id,))
            
            session_data = cursor.fetchone()
            if not session_data:
                cursor.close()
                return False, "OD inspection session not found"
            
            # Extract data
            _, roller_type, employee_id, start_time, total_inspected, total_accepted, total_rejected, acceptance_rate, rust_detected, damage_detected, dent_detected, damage_on_end_detected, spherical_mark_detected = session_data
            
            # Calculate derived values
            others_count = max(0, total_rejected - rust_detected - damage_detected - dent_detected - damage_on_end_detected - spherical_mark_detected)
            
            # Insert report
            insert_query = """
            INSERT INTO od_report (
                component_type, report_date, report_time, od_inspected, od_accepted, od_rejected,
                acceptance_rate, rust, damage, dent, damage_on_ends, spherical, others, emp_id, session_id
            ) VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
            """
            
            cursor.execute(insert_query, (
                component_type or roller_type or 'Unknown',
                start_time.date() if start_time else None,
                start_time.time() if start_time else None,
                total_inspected,
                total_accepted,
                total_rejected,
                acceptance_rate,
                rust_detected,
                damage_detected,
                dent_detected,
                damage_on_end_detected,
                spherical_mark_detected,
                others_count,
                emp_id or employee_id,
                session_id
            ))
            
            self.connection.commit()
            cursor.close()
            
            print(f"✅ OD report generated for session: {session_id}")
            return True, "OD report generated successfully"
            
        except Error as e:
            print(f"❌ Error generating OD report: {e}")
            report_database_failure("generate_od_report", str(e), getattr(self, 'app_instance', None))
            return False, f"Database error: {e}"

    def generate_overall_report(self, session_id, component_type=None, emp_id=None):
        """Generate overall report entry combining BF and OD data"""
        try:
            if not self.connection or not self.connection.is_connected():
                if not self.connect():
                    return False, "Database connection failed"
            
            cursor = self.connection.cursor()
            
            # Check if report already exists
            cursor.execute("SELECT COUNT(*) FROM overall_report WHERE session_id = %s", (session_id,))
            if cursor.fetchone()[0] > 0:
                cursor.close()
                return True, "Report already exists for this session"
            
            # Get BF data
            cursor.execute("""
                SELECT total_inspected, total_accepted, total_rejected, start_time, roller_type, employee_id
                FROM bf_inspection_sessions 
                WHERE session_id = %s
            """, (session_id,))
            bf_data = cursor.fetchone()
            bf_inspected, bf_accepted, bf_rejected, start_time, roller_type, employee_id = bf_data or (0, 0, 0, None, None, None)
            
            # Get OD data
            cursor.execute("""
                SELECT total_inspected, total_accepted, total_rejected
                FROM od_inspection_sessions 
                WHERE session_id = %s
            """, (session_id,))
            od_data = cursor.fetchone()
            od_inspected, od_accepted, od_rejected = od_data or (0, 0, 0)
            
            # Calculate overall totals using correct mapping
            # Overall Inspected = bf_inspected only, Overall Accepted = od_accepted, Overall Rejected = bf_rejected + od_rejected
            overall_inspected = bf_inspected
            overall_accepted = od_accepted
            overall_rejected = bf_rejected + od_rejected
            
            # Calculate acceptance rate
            acceptance_rate = (overall_accepted / overall_inspected * 100) if overall_inspected > 0 else 0
            
            # Use current timestamp if no session data found
            if not start_time:
                from datetime import datetime
                start_time = datetime.now()
            
            # Insert report
            insert_query = """
            INSERT INTO overall_report (
                component_type, report_date, report_time, overall_inspected, overall_accepted, overall_rejected,
                acceptance_rate, bf_inspected, bf_accepted, bf_rejected, od_inspected, od_accepted, od_rejected,
                emp_id, session_id
            ) VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
            """
            
            cursor.execute(insert_query, (
                component_type or roller_type or 'Unknown',
                start_time.date() if start_time else None,
                start_time.time() if start_time else None,
                overall_inspected,
                overall_accepted,
                overall_rejected,
                acceptance_rate,
                bf_inspected,
                bf_accepted,
                bf_rejected,
                od_inspected,
                od_accepted,
                od_rejected,
                emp_id or employee_id,
                session_id
            ))
            
            self.connection.commit()
            cursor.close()
            
            print(f"✅ Overall report generated for session: {session_id}")
            return True, "Overall report generated successfully"
            
        except Error as e:
            print(f"❌ Error generating overall report: {e}")
            report_database_failure("generate_overall_report", str(e), getattr(self, 'app_instance', None))
            return False, f"Database error: {e}"

    def get_report_data(self, report_type="Overall", component_type=None, from_date=None, to_date=None, limit=100):
        """Get report data with filtering options"""
        try:
            if not self.connection or not self.connection.is_connected():
                if not self.connect():
                    return []
            
            cursor = self.connection.cursor(dictionary=True)
            
            # Determine table and columns based on report type
            if report_type == "BigFace" or report_type == "BF":
                table_name = "bf_report"
                columns = """
                    id, component_type, report_date, report_time, bf_inspected, bf_accepted, bf_rejected,
                    acceptance_rate, rust, damage, dent, high_head, low_head, others, emp_id, session_id,
                    created_at, updated_at
                """
            elif report_type == "OD":
                table_name = "od_report"
                columns = """
                    id, component_type, report_date, report_time, od_inspected, od_accepted, od_rejected,
                    acceptance_rate, rust, damage, dent, damage_on_ends, spherical, others, emp_id, session_id,
                    created_at, updated_at
                """
            else:  # Overall
                table_name = "overall_report"
                columns = """
                    id, component_type, report_date, report_time, overall_inspected, overall_accepted, overall_rejected,
                    acceptance_rate, bf_inspected, bf_accepted, bf_rejected, od_inspected, od_accepted, od_rejected,
                    emp_id, session_id, created_at, updated_at
                """
            
            # Build query with filters
            query = f"SELECT {columns} FROM {table_name} WHERE 1=1"
            params = []
            
            if component_type and component_type != "All":
                query += " AND component_type = %s"
                params.append(component_type)
            
            if from_date:
                query += " AND report_date >= %s"
                params.append(from_date)
            
            if to_date:
                query += " AND report_date <= %s"
                params.append(to_date)
            
            query += " ORDER BY report_date DESC, report_time DESC"
            
            if limit:
                query += f" LIMIT {limit}"
            
            cursor.execute(query, params)
            reports = cursor.fetchall()
            cursor.close()
            
            return reports
            
        except Error as e:
            print(f"❌ Error retrieving report data: {e}")
            return []

    def get_defect_wise_statistics(self, component_type=None, report_type=None, from_date=None, to_date=None):
        """Get defect-wise statistics for charts"""
        try:
            if not self.connection or not self.connection.is_connected():
                if not self.connect():
                    return {}
            
            cursor = self.connection.cursor()
            
            # Determine which table to query based on report type
            if report_type == "BigFace" or report_type == "BF":
                query = """
                SELECT 
                    SUM(rust) as rust, SUM(damage) as damage, SUM(dent) as dent,
                    SUM(high_head) as high_head, SUM(low_head) as low_head, SUM(others) as others
                FROM bf_report WHERE 1=1
                """
            elif report_type == "OD":
                query = """
                SELECT 
                    SUM(rust) as rust, SUM(damage) as damage, SUM(dent) as dent,
                    SUM(damage_on_ends) as damage_on_ends, SUM(spherical) as spherical, SUM(others) as others
                FROM od_report WHERE 1=1
                """
            else:  # Overall - combine both tables
                query = """
                SELECT 
                    (SELECT SUM(rust) FROM bf_report WHERE 1=1{bf_filters}) + 
                    (SELECT SUM(rust) FROM od_report WHERE 1=1{od_filters}) as rust,
                    (SELECT SUM(damage) FROM bf_report WHERE 1=1{bf_filters}) + 
                    (SELECT SUM(damage) FROM od_report WHERE 1=1{od_filters}) as damage,
                    (SELECT SUM(dent) FROM bf_report WHERE 1=1{bf_filters}) + 
                    (SELECT SUM(dent) FROM od_report WHERE 1=1{od_filters}) as dent,
                    (SELECT SUM(high_head) FROM bf_report WHERE 1=1{bf_filters}) as high_head,
                    (SELECT SUM(low_head) FROM bf_report WHERE 1=1{bf_filters}) as low_head,
                    (SELECT SUM(damage_on_ends) FROM od_report WHERE 1=1{od_filters}) as damage_on_ends,
                    (SELECT SUM(spherical) FROM od_report WHERE 1=1{od_filters}) as spherical,
                    (SELECT SUM(others) FROM bf_report WHERE 1=1{bf_filters}) + 
                    (SELECT SUM(others) FROM od_report WHERE 1=1{od_filters}) as others
                """
            
            # Build filter conditions
            conditions = []
            params = []
            
            if component_type and component_type != "All":
                conditions.append(" AND component_type = %s")
                params.append(component_type)
            
            if from_date:
                conditions.append(" AND report_date >= %s")
                params.append(from_date)
            
            if to_date:
                conditions.append(" AND report_date <= %s")
                params.append(to_date)
            
            filter_string = "".join(conditions)
            
            # Handle overall query with separate table filters
            if report_type is None or report_type == "Overall":
                bf_params = params.copy()
                od_params = params.copy()
                query = query.format(bf_filters=filter_string, od_filters=filter_string)
                # For overall query, we need to repeat parameters for each subquery
                all_params = params + params + params + params + params + params + params + params + params
                cursor.execute(query, all_params)
            else:
                query += filter_string
                cursor.execute(query, params)
            
            result = cursor.fetchone()
            cursor.close()
            
            if result:
                defect_data = {}
                if report_type == "BigFace" or report_type == "BF":
                    defect_data = {
                        "Rust": result[0] or 0,
                        "Damage": result[1] or 0,
                        "Dent": result[2] or 0,
                        "High Head": result[3] or 0,
                        "Low Head": result[4] or 0,
                        "Others": result[5] or 0
                    }
                elif report_type == "OD":
                    defect_data = {
                        "Rust": result[0] or 0,
                        "Damage": result[1] or 0,
                        "Dent": result[2] or 0,
                        "Damage on Ends": result[3] or 0,
                        "Spherical": result[4] or 0,
                        "Others": result[5] or 0
                    }
                else:  # Overall
                    defect_data = {
                        "Rust": result[0] or 0,
                        "Damage": result[1] or 0,
                        "Dent": result[2] or 0,
                        "High Head": result[3] or 0,
                        "Low Head": result[4] or 0,
                        "Damage on Ends": result[5] or 0,
                        "Spherical": result[6] or 0,
                        "Others": result[7] or 0
                    }
                
                return defect_data
            
            return {}
            
        except Error as e:
            print(f"❌ Error retrieving defect-wise statistics: {e}")
            return {}

    def get_monthly_report_data(self, month, year, report_type="Overall", component_type=None):
        """Get monthly report data for a specific month and year"""
        try:
            if not self.connection or not self.connection.is_connected():
                if not self.connect():
                    return {}
            
            cursor = self.connection.cursor(dictionary=True)
            
            # Determine table based on report type
            if report_type == "BigFace" or report_type == "BF":
                table_name = "bf_report"
                columns = "SUM(bf_inspected) as total_inspected, SUM(bf_accepted) as total_accepted, SUM(bf_rejected) as total_rejected"
            elif report_type == "OD":
                table_name = "od_report"
                columns = "SUM(od_inspected) as total_inspected, SUM(od_accepted) as total_accepted, SUM(od_rejected) as total_rejected"
            else:  # Overall
                table_name = "overall_report"
                columns = "SUM(overall_inspected) as total_inspected, SUM(overall_accepted) as total_accepted, SUM(overall_rejected) as total_rejected"
            
            # Build query
            query = f"""
            SELECT {columns}, COUNT(*) as session_count
            FROM {table_name}
            WHERE MONTH(report_date) = %s AND YEAR(report_date) = %s
            """
            params = [month, year]
            
            if component_type and component_type != "All":
                query += " AND component_type = %s"
                params.append(component_type)
            
            cursor.execute(query, params)
            result = cursor.fetchone()
            cursor.close()
            
            if result:
                total_inspected = result['total_inspected'] or 0
                total_accepted = result['total_accepted'] or 0
                total_rejected = result['total_rejected'] or 0
                session_count = result['session_count'] or 0
                
                acceptance_rate = (total_accepted / total_inspected * 100) if total_inspected > 0 else 0
                
                return {
                    'total_inspected': total_inspected,
                    'total_accepted': total_accepted,
                    'total_rejected': total_rejected,
                    'session_count': session_count,
                    'acceptance_rate': acceptance_rate
                }
            
            return {}
            
        except Error as e:
            print(f"❌ Error retrieving monthly report data: {e}")
            return {}

    def update_bf_inspection_session_head_status(self, session_id, high_head=None, low_head=None):
        """Update high_head and low_head status for BF inspection session"""
        try:
            if not self.connection or not self.connection.is_connected():
                if not self.connect():
                    return False, "Database connection failed"
            
            cursor = self.connection.cursor()
            
            # Build update query dynamically
            update_fields = []
            params = []
            
            if high_head is not None:
                update_fields.append("high_head = %s")
                params.append(high_head)
            
            if low_head is not None:
                update_fields.append("low_head = %s")
                params.append(low_head)
            
            if not update_fields:
                return False, "No fields to update"
            
            params.append(session_id)
            query = f"UPDATE bf_inspection_sessions SET {', '.join(update_fields)} WHERE session_id = %s"
            
            cursor.execute(query, params)
            self.connection.commit()
            cursor.close()
            
            print(f"✅ BF inspection session head status updated: {session_id}")
            return True, "Head status updated successfully"
            
        except Error as e:
            print(f"❌ Error updating BF inspection session head status: {e}")
            return False, f"Database error: {e}"
    


    def save_thresholds(self, od_thresholds=None, bf_thresholds=None, od_conf_threshold=None, bf_conf_threshold=None, employee_id=None, session_id=None):
        """
        Save both OD and BigFace thresholds in a single call
        
        Args:
            od_thresholds: Dictionary of OD defect thresholds
            bf_thresholds: Dictionary of BigFace defect thresholds  
            od_conf_threshold: OD model confidence threshold
            bf_conf_threshold: BigFace model confidence threshold
            employee_id: ID of employee making changes
            session_id: Optional session ID
            
        Returns:
            tuple: (success, message)
        """
        try:
            success_messages = []
            error_messages = []
            
            # Use a default employee_id if none provided
            if employee_id is None:
                employee_id = "SYSTEM"
            
            # Save OD thresholds if provided
            if od_thresholds is not None:
                # Prepare OD threshold data with confidence
                od_data = dict(od_thresholds)  # Copy the dictionary
                if od_conf_threshold is not None:
                    od_data['model_confidence'] = od_conf_threshold
                
                # Convert threshold names to match database schema - DYNAMIC APPROACH
                od_formatted = {}
                for key, value in od_data.items():
                    # Handle known mappings first
                    known_mappings = {
                        'Rust': 'rust',
                        'Dent': 'dent', 
                        'Spherical Mark': 'spherical_mark',
                        'Damage': 'damage',
                        'Flat Line': 'flat_line',
                        'Damage on End': 'damage_on_end',
                        'Damage On End': 'damage_on_end',  # Handle capital "On"
                        'Roller': 'roller',
                        'model_confidence': 'model_confidence'
                    }
                    
                    if key in known_mappings:
                        od_formatted[known_mappings[key]] = value
                    else:
                        # DYNAMIC HANDLING: Convert any unknown defect name to database format
                        # This handles NEW defects automatically
                        db_key = key.lower().replace(' ', '_').replace('-', '_')
                        od_formatted[db_key] = value
                        print(f"🆕 Dynamic OD defect mapping: '{key}' -> '{db_key}' = {value}")
                        
                print(f"📊 OD formatted for database: {od_formatted}")
                
                success, message = self.save_od_thresholds(employee_id, od_formatted, session_id)
                if success:
                    success_messages.append(f"OD: {message}")
                else:
                    error_messages.append(f"OD: {message}")
            
            # Save BigFace thresholds if provided
            if bf_thresholds is not None:
                # Prepare BigFace threshold data with confidence
                bf_data = dict(bf_thresholds)  # Copy the dictionary
                if bf_conf_threshold is not None:
                    bf_data['model_confidence'] = bf_conf_threshold
                
                # Convert threshold names to match database schema - DYNAMIC APPROACH
                bf_formatted = {}
                for key, value in bf_data.items():
                    # Handle known mappings first
                    known_mappings = {
                        'Rust': 'rust',
                        'Dent': 'dent',
                        'Damage': 'damage',
                        'Roller': 'roller',
                        'Black Head': 'black_head',  # Convert space to underscore
                        'model_confidence': 'model_confidence'
                    }
                    
                    if key in known_mappings:
                        bf_formatted[known_mappings[key]] = value
                    else:
                        # DYNAMIC HANDLING: Convert any unknown defect name to database format
                        # This handles NEW defects automatically
                        db_key = key.lower().replace(' ', '_').replace('-', '_')
                        bf_formatted[db_key] = value
                        print(f"🆕 Dynamic BF defect mapping: '{key}' -> '{db_key}' = {value}")
                        
                print(f"📊 BF formatted for database: {bf_formatted}")
                
                success, message = self.save_bigface_thresholds(employee_id, bf_formatted, session_id)
                if success:
                    success_messages.append(f"BigFace: {message}")
                else:
                    error_messages.append(f"BigFace: {message}")
            
            # Return combined results
            if error_messages:
                return False, "; ".join(error_messages)
            elif success_messages:
                return True, "; ".join(success_messages)
            else:
                return True, "No thresholds provided to save"
                
        except Exception as e:
            print(f"❌ Error in save_thresholds: {e}")
            return False, f"Unexpected error: {e}"

    def save_dynamic_thresholds(self, model_type, model_name, thresholds, employee_id=None):
        """
        ENHANCED: Save thresholds with complete dynamic defect support using slug method
        
        This method can handle ANY defect name, including new defects not seen before.
        It automatically converts GUI names to database slug format for consistency.
        
        Args:
            model_type: 'OD' or 'BIGFACE'
            model_name: Name of the specific model
            thresholds: Dict of defect_name: threshold_value (including confidence)
            employee_id: ID of user making changes
            
        Returns:
            tuple: (success, message)
        """
        try:
            # Import the enhanced threshold mapping utilities
            try:
                from threshold_name_mapper import convert_gui_to_db, to_slug
                use_enhanced_mapping = True
                print("🔧 Using enhanced slug-based threshold mapping")
            except ImportError:
                print("⚠️ Enhanced threshold mapping not available, using legacy method")
                use_enhanced_mapping = False
                
            if not employee_id:
                employee_id = "SYSTEM"
                
            print(f"💾 Saving ENHANCED DYNAMIC thresholds for {model_type} model: {model_name}")
            print(f"📊 Thresholds to save: {thresholds}")
            
            # Prepare dynamic threshold string and extract confidence
            defect_parts = []
            model_confidence = 0.5  # default
            
            # Convert GUI format to database format if enhanced mapping available
            if use_enhanced_mapping:
                # Separate confidence from defect thresholds
                gui_defect_thresholds = {}
                for key, value in thresholds.items():
                    if key == 'model_confidence':
                        model_confidence = float(value)
                    elif not key.startswith('last_') and key not in ['updated_by', 'model_name']:
                        gui_defect_thresholds[key] = value
                
                # Convert to database slug format
                db_defect_thresholds = convert_gui_to_db(gui_defect_thresholds)
                
                # Create defect threshold string using slug format
                for db_key, value in db_defect_thresholds.items():
                    defect_parts.append(f"{db_key}:{value}%")
                    print(f"🔧 Slug conversion: GUI '{key}' → DB '{db_key}' = {value}%")
                    
            else:
                # Legacy method - preserve exact format for parsing
                for key, value in thresholds.items():
                    if key == 'model_confidence':
                        model_confidence = float(value)
                    elif not key.startswith('last_') and key not in ['updated_by', 'model_name']:
                        # Handle ANY defect name dynamically - preserve exact format for parsing
                        defect_parts.append(f"{key}:{value}%")
            
            defect_threshold_str = " ".join(defect_parts)
            print(f"📝 {'Enhanced slug-based' if use_enhanced_mapping else 'Dynamic'} threshold string: {defect_threshold_str}")
            
            # Insert into appropriate history table
            if not self.connection or not self.connection.is_connected():
                if not self.connect():
                    return False, "Database connection failed"
                
            cursor = self.connection.cursor()
            
            # Choose appropriate table based on model type
            table_name = 'od_threshold_history' if model_type == 'OD' else 'bf_threshold_history'
            
            insert_query = f"""
                INSERT INTO {table_name} 
                (employee_id, defect_threshold, model_threshold, model_name) 
                VALUES (%s, %s, %s, %s)
            """
            
            cursor.execute(insert_query, (
                employee_id,
                defect_threshold_str,
                model_confidence,
                model_name
            ))
            
            self.connection.commit()
            cursor.close()
            
            defect_count = len(defect_parts)
            print(f"✅ Saved {'ENHANCED SLUG-BASED' if use_enhanced_mapping else 'DYNAMIC'} thresholds for {model_type} model: {model_name}")
            print(f"   - {defect_count} defect thresholds saved")
            print(f"   - Model confidence: {model_confidence}")
            print(f"   - Format: {'Slug-based' if use_enhanced_mapping else 'Legacy'}")
            
            return True, f"Successfully saved {defect_count} {'slug-based ' if use_enhanced_mapping else ''}dynamic thresholds for {model_name}"
            
        except Exception as e:
            print(f"❌ Error saving dynamic thresholds: {e}")
            import traceback
            traceback.print_exc()
            return False, f"Database error: {str(e)}"

    def run_database_migrations(self):
        """Run database migrations to add missing columns to existing tables"""
        try:
            if not self.connection or not self.connection.is_connected():
                if not self.connect():
                    return False
            
            cursor = self.connection.cursor()
            migrations_applied = 0
            
            print("🔄 Running database migrations...")
            # Migration : Delete roller_id column from od_inspection_sessions and bf_inspection_sessions table
            try:
                pass

            except Error as e:
                print(f"⚠️ Warning: Could not drop roller_id column from inspection session tables: {e}")
            
            self.connection.commit()
            cursor.close()
            
            if migrations_applied > 0:
                print(f"✅ Database migrations completed: {migrations_applied} changes applied")
            else:
                print("✅ No database migrations needed")
                
            return True
            
        except Error as e:
            print(f"❌ Error running database migrations: {e}")
            return False

    def insert_frame_report(self, frame_data, report_type='od'):
        """
        Insert frame-level report data into od_report or bf_report tables
        
        Args:
            frame_data (dict): Frame inspection data with defect information
            report_type (str): 'od' for OD frames, 'bf' for BigFace frames
            
        Returns:
            tuple: (success, message)
        """
        try:
            if not self.connection or not self.connection.is_connected():
                if not self.connect():
                    return False, "Database connection failed"
            
            cursor = self.connection.cursor()
            
            # Extract common fields
            component_type = frame_data.get('component_type', 'Unknown')
            report_date = frame_data.get('report_date')
            report_time = frame_data.get('report_time')
            emp_id = frame_data.get('emp_id')
            session_id = frame_data.get('session_id')
            
            if report_type.lower() == 'bf':
                # BigFace frame report insertion
                bf_inspected = 1  # Each frame represents 1 inspection
                bf_accepted = 1 if not frame_data.get('has_defects', False) else 0
                bf_rejected = 1 if frame_data.get('has_defects', False) else 0
                acceptance_rate = 100.0 if bf_accepted else 0.0
                
                # Extract defect flags (1 = detected, 0 = not detected)
                rust = 1 if frame_data.get('rust_detected', False) else 0
                damage = 1 if frame_data.get('damage_detected', False) else 0
                dent = 1 if frame_data.get('dent_detected', False) else 0
                high_head = 1 if frame_data.get('high_head_detected', False) else 0
                low_head = 1 if frame_data.get('low_head_detected', False) else 0
                others = 1 if frame_data.get('other_defects_detected', False) else 0
                
                insert_query = """
                INSERT INTO bf_report (
                    component_type, report_date, report_time, bf_inspected, bf_accepted, bf_rejected,
                    acceptance_rate, rust, damage, dent, high_head, low_head, others, emp_id, session_id
                ) VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
                """
                
                cursor.execute(insert_query, (
                    component_type, report_date, report_time, bf_inspected, bf_accepted, bf_rejected,
                    acceptance_rate, rust, damage, dent, high_head, low_head, others, emp_id, session_id
                ))
                
            else:  # OD frame report insertion
                od_inspected = 1  # Each frame represents 1 inspection
                od_accepted = 1 if not frame_data.get('has_defects', False) else 0
                od_rejected = 1 if frame_data.get('has_defects', False) else 0
                acceptance_rate = 100.0 if od_accepted else 0.0
                
                # Extract defect flags (1 = detected, 0 = not detected)
                rust = 1 if frame_data.get('rust_detected', False) else 0
                damage = 1 if frame_data.get('damage_detected', False) else 0
                dent = 1 if frame_data.get('dent_detected', False) else 0
                damage_on_ends = 1 if frame_data.get('damage_on_end_detected', False) else 0
                spherical = 1 if frame_data.get('spherical_mark_detected', False) else 0
                others = 1 if frame_data.get('other_defects_detected', False) else 0
                
                insert_query = """
                INSERT INTO od_report (
                    component_type, report_date, report_time, od_inspected, od_accepted, od_rejected,
                    acceptance_rate, rust, damage, dent, damage_on_ends, spherical, others, emp_id, session_id
                ) VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
                """
                
                cursor.execute(insert_query, (
                    component_type, report_date, report_time, od_inspected, od_accepted, od_rejected,
                    acceptance_rate, rust, damage, dent, damage_on_ends, spherical, others, emp_id, session_id
                ))
            
            self.connection.commit()
            cursor.close()
            
            print(f"✅ Frame report inserted successfully: {report_type.upper()} - Component: {component_type}")
            return True, f"{report_type.upper()} frame report inserted successfully"
            
        except Error as e:
            print(f"❌ Error inserting frame report: {e}")
            report_database_failure("insert_frame_report", str(e), getattr(self, 'app_instance', None))
            return False, f"Database error: {e}"

    def extract_defect_data_from_frame_results(self, detection_results, model_names, defect_names_in_frame=None):
        """
        Extract defect information from YOLO detection results
        
        Args:
            detection_results: YOLO detection results object
            model_names: Dictionary mapping class indices to class names
            defect_names_in_frame: List of defect names detected in this frame (optional)
            
        Returns:
            dict: Extracted defect data with binary flags
        """
        try:
            defect_data = {
                'has_defects': False,
                'rust_detected': False,
                'damage_detected': False,
                'dent_detected': False,
                'damage_on_end_detected': False,
                'spherical_mark_detected': False,
                'high_head_detected': False,
                'low_head_detected': False,
                'other_defects_detected': False
            }
            
            # Method 1: Use provided defect names list (preferred)
            if defect_names_in_frame:
                for defect_name in defect_names_in_frame:
                    defect_name_lower = defect_name.lower().replace(' ', '_').replace('-', '_')
                    
                    if 'rust' in defect_name_lower:
                        defect_data['rust_detected'] = True
                    elif 'damage' in defect_name_lower:
                        if 'end' in defect_name_lower:
                            defect_data['damage_on_end_detected'] = True
                        else:
                            defect_data['damage_detected'] = True
                    elif 'dent' in defect_name_lower:
                        defect_data['dent_detected'] = True
                    elif 'spherical' in defect_name_lower or 'mark' in defect_name_lower:
                        defect_data['spherical_mark_detected'] = True
                    elif 'high' in defect_name_lower and 'head' in defect_name_lower:
                        defect_data['high_head_detected'] = True
                    elif 'low' in defect_name_lower and 'head' in defect_name_lower:
                        defect_data['low_head_detected'] = True
                    else:
                        defect_data['other_defects_detected'] = True
                
                # Set overall defect flag
                defect_data['has_defects'] = any([
                    defect_data['rust_detected'],
                    defect_data['damage_detected'],
                    defect_data['dent_detected'],
                    defect_data['damage_on_end_detected'],
                    defect_data['spherical_mark_detected'],
                    defect_data['high_head_detected'],
                    defect_data['low_head_detected'],
                    defect_data['other_defects_detected']
                ])
            
            # Method 2: Extract from YOLO results (fallback)
            elif detection_results and detection_results[0].boxes.data is not None:
                for box in detection_results[0].boxes.data:
                    class_id = int(box[-1])
                    class_name = model_names.get(class_id, 'unknown').lower()
                    
                    # Skip roller class - we only care about defects
                    if 'roller' in class_name:
                        continue
                    
                    # Map class names to defect flags
                    if 'rust' in class_name:
                        defect_data['rust_detected'] = True
                    elif 'damage' in class_name:
                        if 'end' in class_name:
                            defect_data['damage_on_end_detected'] = True
                        else:
                            defect_data['damage_detected'] = True
                    elif 'dent' in class_name:
                        defect_data['dent_detected'] = True
                    elif 'spherical' in class_name or 'mark' in class_name:
                        defect_data['spherical_mark_detected'] = True
                    else:
                        defect_data['other_defects_detected'] = True
                
                # Set overall defect flag
                defect_data['has_defects'] = any([
                    defect_data['rust_detected'],
                    defect_data['damage_detected'],
                    defect_data['dent_detected'],
                    defect_data['damage_on_end_detected'],
                    defect_data['spherical_mark_detected'],
                    defect_data['other_defects_detected']
                ])
            
            return defect_data
            
        except Exception as e:
            print(f"❌ Error extracting defect data from frame results: {e}")
            return {
                'has_defects': False,
                'rust_detected': False,
                'damage_detected': False,
                'dent_detected': False,
                'damage_on_end_detected': False,
                'spherical_mark_detected': False,
                'high_head_detected': False,
                'low_head_detected': False,
                'other_defects_detected': False
            }

    # Add these new comprehensive methods after the existing report methods

    def get_bf_report_data(self, from_date=None, to_date=None, component_type=None, monthly_report=False):
        """
        Get BF report data from bf_roller_tracking table with proper aggregation
        Maps to your requirements:
        - roller_type -> Component Type
        - employee_id -> Employee ID  
        - date -> Report Date
        - start_time -> Start Time
        - stop_time -> End Time (was Report Time)
        - COUNT(*) -> BF Inspected
        - SUM(not defective) -> BF Accepted
        - SUM(defective) -> BF Rejected
        - Individual defect counts -> Rust, Dent, Damage, High Head, Low Head, Others
        """
        try:
            if not self.connection or not self.connection.is_connected():
                if not self.connect():
                    return []
            
            cursor = self.connection.cursor(dictionary=True)
            
            # Build query to select aggregated data directly from the table
            query = """
            SELECT 
                COALESCE(brt.roller_type, 'Unknown') as component_type,
                COALESCE(brt.employee_id, 'N/A') as employee_id,
                brt.report_date,
                TIME(brt.start_time) as start_time,
                TIME(brt.end_time) as end_time,
                brt.total_inspected as bf_inspected,
                brt.total_accepted as bf_accepted,
                brt.total_rejected as bf_rejected,
                brt.total_rust,
                brt.total_damage,
                brt.total_dent,
                brt.total_high_head,
                brt.total_low_head,
                brt.others
            FROM bf_roller_tracking brt
            WHERE 1=1
            """
            
            params = []
            
            # Add filters
            if from_date and not monthly_report:
                query += " AND brt.report_date >= %s"
                params.append(from_date)
            
            if to_date and not monthly_report:
                query += " AND brt.report_date <= %s"
                params.append(to_date)
            
            if component_type and component_type != "All" and not monthly_report:
                query += " AND brt.roller_type = %s"
                params.append(component_type)
            
            # For monthly report, filter only by date range (ignore component_type)
            if monthly_report:
                if from_date:
                    query += " AND brt.report_date >= %s"
                    params.append(from_date)
                if to_date:
                    query += " AND brt.report_date <= %s"
                    params.append(to_date)
            
            query += """
            ORDER BY brt.report_date DESC, brt.start_time DESC
            """
            
            cursor.execute(query, params)
            results = cursor.fetchall()
            cursor.close()
            
            print(f"✅ Retrieved {len(results)} BF report records from roller tracking")
            return results
            
        except Error as e:
            print(f"❌ Error retrieving BF report data: {e}")
            return []
    
    def get_od_report_data(self, from_date=None, to_date=None, component_type=None, monthly_report=False):
        """
        Get OD report data from od_roller_tracking table with proper aggregation
        Maps to your requirements:
        - roller_type -> Component Type
        - employee_id -> Employee ID  
        - date -> Report Date
        - start_time -> Start Time
        - stop_time -> End Time (was Report Time)
        - COUNT(*) -> OD Inspected
        - SUM(not defective) -> OD Accepted
        - SUM(defective) -> OD Rejected
        - Individual defect counts -> Rust, Dent, Damage, Damage on End, Spherical Mark, Others
        """
        try:
            if not self.connection or not self.connection.is_connected():
                if not self.connect():
                    return []
            
            cursor = self.connection.cursor(dictionary=True)
            
            # Build query to select aggregated data directly from the table
            query = """
            SELECT 
                COALESCE(ort.roller_type, 'Unknown') as component_type,
                COALESCE(ort.employee_id, 'N/A') as employee_id,
                ort.report_date,
                TIME(ort.start_time) as start_time,
                TIME(ort.end_time) as end_time,
                ort.total_inspected as od_inspected,
                ort.total_accepted as od_accepted,
                ort.total_rejected as od_rejected,
                ort.total_rust,
                ort.total_damage,
                ort.total_dent,
                ort.total_damage_on_end,
                ort.total_spherical,
                ort.others
            FROM od_roller_tracking ort
            WHERE 1=1
            """
            
            params = []
            
            # Add filters
            if from_date and not monthly_report:
                query += " AND ort.report_date >= %s"
                params.append(from_date)
            
            if to_date and not monthly_report:
                query += " AND ort.report_date <= %s"
                params.append(to_date)
            
            if component_type and component_type != "All" and not monthly_report:
                query += " AND ort.roller_type = %s"
                params.append(component_type)
            
            # For monthly report, filter only by date range (ignore component_type)
            if monthly_report:
                if from_date:
                    query += " AND ort.report_date >= %s"
                    params.append(from_date)
                if to_date:
                    query += " AND ort.report_date <= %s"
                    params.append(to_date)
            
            query += """
            ORDER BY ort.report_date DESC, ort.start_time DESC
            """
            
            cursor.execute(query, params)
            results = cursor.fetchall()
            cursor.close()
            
            print(f"✅ Retrieved {len(results)} OD report records from roller tracking")
            return results
            
        except Error as e:
            print(f"❌ Error retrieving OD report data: {e}")
            return []
            
        except Error as e:
            print(f"❌ Error retrieving OD report data: {e}")
            return []
    
    def get_overall_report_data(self, from_date=None, to_date=None, component_type=None, monthly_report=False):
        """
        Get Overall report data by joining BF and OD roller tracking tables
        Matches records by date, start_time, end_time (date/month/year/hour/min) and employee_id
        """
        try:
            # Get BF and OD data separately using existing methods
            bf_data = self.get_bf_report_data(from_date, to_date, component_type, monthly_report)
            od_data = self.get_od_report_data(from_date, to_date, component_type, monthly_report)
            
            # Create a dictionary to match records by component_type, report_date, start_time, end_time, employee_id
            bf_dict = {}
            od_dict = {}
            
            # Index BF data
            for record in bf_data:
                key = (record['component_type'], record['report_date'], record['start_time'], record['end_time'], record['employee_id'])
                bf_dict[key] = record
            
            # Index OD data
            for record in od_data:
                key = (record['component_type'], record['report_date'], record['start_time'], record['end_time'], record['employee_id'])
                od_dict[key] = record
            
            # Find matching keys (intersection of both sets)
            common_keys = set(bf_dict.keys()) & set(od_dict.keys())
            
            # Build overall report from matching records
            overall_data = []
            for key in common_keys:
                component_type, report_date, start_time, end_time, employee_id = key
                bf_record = bf_dict[key]
                od_record = od_dict[key]
                
                # Calculate overall totals as per your requirements
                overall_inspected = bf_record['bf_inspected'] + od_record['od_inspected']
                overall_accepted = bf_record['bf_accepted'] + od_record['od_accepted']
                overall_rejected = bf_record['bf_rejected'] + od_record['od_rejected']
                
                # Calculate overall acceptance rate
                acceptance_rate = round((overall_accepted / overall_inspected * 100) if overall_inspected > 0 else 0, 2)
                
                overall_record = {
                    'component_type': component_type,
                    'employee_id': employee_id,
                    'report_date': report_date,
                    'start_time': start_time,
                    'end_time': end_time,
                    'overall_inspected': overall_inspected,
                    'overall_accepted': overall_accepted,
                    'overall_rejected': overall_rejected,
                    'acceptance_rate': acceptance_rate,
                    'bf_inspected': bf_record['bf_inspected'],
                    'bf_accepted': bf_record['bf_accepted'],
                    'bf_rejected': bf_record['bf_rejected'],
                    'od_inspected': od_record['od_inspected'],
                    'od_accepted': od_record['od_accepted'],
                    'od_rejected': od_record['od_rejected']
                }
                
                overall_data.append(overall_record)
            
            # Sort by report_date and start_time (descending)
            overall_data.sort(key=lambda x: (x['report_date'], x['start_time']), reverse=True)
            
            print(f"✅ Retrieved {len(overall_data)} Overall report records from joined roller tracking")
            return overall_data
            
        except Exception as e:
            print(f"❌ Error retrieving Overall report data: {e}")
            return []
    
    def get_status_chart_data(self, report_type, from_date=None, to_date=None, component_type=None):
        """
        Get status chart data for the specified report type
        """
        try:
            data = {}
            
            if report_type == "BigFace":
                bf_data = self.get_bf_report_data(from_date, to_date, component_type)
                data = {
                    "BF Inspected": sum(record['bf_inspected'] for record in bf_data),
                    "BF Accepted": sum(record['bf_accepted'] for record in bf_data),
                    "BF Rejected": sum(record['bf_rejected'] for record in bf_data)
                }
            
            elif report_type == "OD":
                od_data = self.get_od_report_data(from_date, to_date, component_type)
                data = {
                    "OD Inspected": sum(record['od_inspected'] for record in od_data),
                    "OD Accepted": sum(record['od_accepted'] for record in od_data),
                    "OD Rejected": sum(record['od_rejected'] for record in od_data)
                }
            
            elif report_type == "Overall":
                overall_data = self.get_overall_report_data(from_date, to_date, component_type)
                data = {
                    "Overall Inspected": sum(record['overall_inspected'] for record in overall_data),
                    "Overall Accepted": sum(record['overall_accepted'] for record in overall_data),
                    "Overall Rejected": sum(record['overall_rejected'] for record in overall_data)
                }
            
            return data
            
        except Exception as e:
            print(f"❌ Error getting status chart data: {e}")
            return {}
    
    def get_defectwise_chart_data(self, report_type, from_date=None, to_date=None, component_type=None):
        """
        Get defectwise chart data for the specified report type
        """
        try:
            data = {}
            
            if report_type == "BigFace":
                bf_data = self.get_bf_report_data(from_date, to_date, component_type)
                data = {
                    "Rust": sum(record['total_rust'] for record in bf_data),
                    "Damage": sum(record['total_damage'] for record in bf_data),
                    "Dent": sum(record['total_dent'] for record in bf_data),
                    "High Head": sum(record['total_high_head'] for record in bf_data),
                    "Low Head": sum(record['total_low_head'] for record in bf_data),
                    "Others": sum(record['others'] for record in bf_data)
                }
            
            elif report_type == "OD":
                od_data = self.get_od_report_data(from_date, to_date, component_type)
                data = {
                    "Rust": sum(record['total_rust'] for record in od_data),
                    "Damage": sum(record['total_damage'] for record in od_data),
                    "Dent": sum(record['total_dent'] for record in od_data),
                    "Damage on End": sum(record['total_damage_on_end'] for record in od_data),
                    "Spherical Mark": sum(record['total_spherical'] for record in od_data),
                    "Others": sum(record['others'] for record in od_data)
                }
            
            elif report_type == "Overall":
                # For Overall defectwise chart, show BF and OD inspection breakdown
                bf_data = self.get_bf_report_data(from_date, to_date, component_type)
                od_data = self.get_od_report_data(from_date, to_date, component_type)
                
                data = {
                    "BF Inspected": sum(record['bf_inspected'] for record in bf_data),
                    "BF Accepted": sum(record['bf_accepted'] for record in bf_data),
                    "BF Rejected": sum(record['bf_rejected'] for record in bf_data),
                    "OD Inspected": sum(record['od_inspected'] for record in od_data),
                    "OD Accepted": sum(record['od_accepted'] for record in od_data),
                    "OD Rejected": sum(record['od_rejected'] for record in od_data)
                }
            
            return data
            
        except Exception as e:
            print(f"❌ Error getting defectwise chart data: {e}")
            return {}
    
    def get_component_types_for_reports(self):
        """
        Get all component types from roller_informations table for reports
        """
        try:
            if not self.connection or not self.connection.is_connected():
                if not self.connect():
                    return ["All"]
            
            cursor = self.connection.cursor()
            
            # Get unique component types from roller_informations table
            query = """
            SELECT DISTINCT roller_type 
            FROM roller_informations 
            WHERE roller_type IS NOT NULL AND roller_type != ''
            ORDER BY roller_type
            """
            
            cursor.execute(query)
            types = [row[0] for row in cursor.fetchall()]
            cursor.close()
            
            # Always include "All" as first option
            result = ["All"] + types
            return result
            
        except Error as e:
            print(f"❌ Error retrieving component types for reports: {e}")
            return ["All"]

    def create_od_roller_tracking_table(self):
        """Create od_roller_tracking table if it doesn't exist"""
        try:
            if not self.connection or not self.connection.is_connected():
                if not self.connect():
                    return False
            
            cursor = self.connection.cursor()
            create_table_query = """
            CREATE TABLE IF NOT EXISTS od_roller_tracking (
                id INT AUTO_INCREMENT PRIMARY KEY,
                employee_id VARCHAR(100),
                start_time DATETIME,
                stop_time DATETIME,
                date DATE,
                roller_type VARCHAR(100),
                roller_id INT,
                is_defective BOOLEAN,
                has_rust BOOLEAN,
                has_dent BOOLEAN,
                has_damage BOOLEAN,
                has_damage_on_end BOOLEAN,
                has_spherical BOOLEAN,
                other_defects TEXT,
                session_id VARCHAR(100)
            )
            """
            
            cursor.execute(create_table_query)
            self.connection.commit()
            cursor.close()
            
            print("✅ od_roller_tracking table created/verified")
            return True
        except Error as e:
            print(f"❌ Error creating od_roller_tracking table: {e}")
            return False

    def create_bf_roller_tracking_table(self):
        """Create bf_roller_tracking table if it doesn't exist"""
        try:
            if not self.connection or not self.connection.is_connected():
                if not self.connect():
                    return False
            
            cursor = self.connection.cursor()
            create_table_query = """
            CREATE TABLE IF NOT EXISTS bf_roller_tracking (
                id INT AUTO_INCREMENT PRIMARY KEY,
                employee_id VARCHAR(100),
                start_time DATETIME,
                stop_time DATETIME,
                date DATE,
                roller_type VARCHAR(100),
                roller_id INT,
                is_defective BOOLEAN,
                has_rust BOOLEAN,
                has_dent BOOLEAN,
                has_damage BOOLEAN,
                has_high_head BOOLEAN,
                has_down_head BOOLEAN,
                other_defects TEXT,
                session_id VARCHAR(100)
            )
            """
            
            cursor.execute(create_table_query)
            self.connection.commit()
            cursor.close()
            
            print("✅ bf_roller_tracking table created/verified")
            return True
        except Error as e:
            print(f"❌ Error creating bf_roller_tracking table: {e}")
            return False
    
    def validate_model_paths(self):
        """Validate that all model paths in database actually exist on filesystem"""
        try:
            import os
            
            # Check OD models
            od_models = self.get_od_models()
            invalid_od_models = []
            for model in od_models:
                if not os.path.exists(model['model_path']):
                    invalid_od_models.append(model)
                    print(f"⚠️ Invalid OD model path: {model['model_name']} -> {model['model_path']}")
            
            # Check BigFace models
            bf_models = self.get_bigface_models()
            invalid_bf_models = []
            for model in bf_models:
                if not os.path.exists(model['model_path']):
                    invalid_bf_models.append(model)
                    print(f"⚠️ Invalid BF model path: {model['model_name']} -> {model['model_path']}")
            
            if invalid_od_models or invalid_bf_models:
                print(f"📊 Found {len(invalid_od_models)} invalid OD models and {len(invalid_bf_models)} invalid BF models")
                return False, invalid_od_models, invalid_bf_models
            else:
                print("✅ All model paths are valid")
                return True, [], []
                
        except Exception as e:
            print(f"❌ Error validating model paths: {e}")
            return False, [], []
    
    def cleanup_invalid_models(self, auto_cleanup=False):
        """Remove models from database that don't exist on filesystem"""
        try:
            valid, invalid_od, invalid_bf = self.validate_model_paths()
            
            if not invalid_od and not invalid_bf:
                print("✅ No invalid models to clean up")
                return True
            
            if not auto_cleanup:
                print("⚠️ Invalid models found but auto_cleanup is disabled")
                return False
            
            cursor = self.connection.cursor()
            
            # Remove invalid OD models
            for model in invalid_od:
                cursor.execute("DELETE FROM od_models WHERE id = %s", (model['id'],))
                print(f"🗑️ Removed invalid OD model: {model['model_name']}")
            
            # Remove invalid BF models
            for model in invalid_bf:
                cursor.execute("DELETE FROM bigface_models WHERE id = %s", (model['id'],))
                print(f"🗑️ Removed invalid BF model: {model['model_name']}")
            
            self.connection.commit()
            cursor.close()
            
            print(f"✅ Cleaned up {len(invalid_od)} OD models and {len(invalid_bf)} BF models")
            return True
            
        except Exception as e:
            print(f"❌ Error cleaning up invalid models: {e}")
            return False

# Global database manager instance
db_manager = DatabaseManager() 