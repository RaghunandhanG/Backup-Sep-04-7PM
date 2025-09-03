"""
Database Logger System
Replaces all CSV and log file storage with direct database operations
"""

from database import db_manager
from datetime import datetime, timedelta
import json
from typing import Dict, List, Optional, Any

class DatabaseLogger:
    """
    Centralized database logger that replaces all CSV and log file operations.
    Stores everything directly in the database for better data integrity and querying.
    """
    
    def __init__(self):
        self.db = db_manager
        self.init_logging_tables()
    
    def init_logging_tables(self):
        """Initialize database tables for logging if they don't exist"""
        try:
            if not self.db.is_connected():
                if not self.db.connect():
                    print("❌ Cannot initialize logging tables: Database not connected")
                    return
            
            cursor = self.db.connection.cursor()
            
            # Create inspection logs table
            create_inspection_logs = """
            CREATE TABLE IF NOT EXISTS inspection_logs (
                id INT AUTO_INCREMENT PRIMARY KEY,
                timestamp DATETIME DEFAULT CURRENT_TIMESTAMP,
                component_type ENUM('BF', 'OD') NOT NULL,
                inspection_type VARCHAR(50) NOT NULL,
                result ENUM('ACCEPT', 'REJECT') NOT NULL,
                defect_types JSON,
                confidence_score FLOAT,
                roller_info JSON,
                session_id VARCHAR(100),
                employee_id VARCHAR(50),
                notes TEXT,
                INDEX idx_timestamp (timestamp),
                INDEX idx_component_type (component_type),
                INDEX idx_result (result),
                INDEX idx_session_id (session_id)
            )
            """
            
            # Create prediction logs table
            create_prediction_logs = """
            CREATE TABLE IF NOT EXISTS prediction_logs (
                id INT AUTO_INCREMENT PRIMARY KEY,
                timestamp DATETIME DEFAULT CURRENT_TIMESTAMP,
                component_type ENUM('BF', 'OD') NOT NULL,
                prediction_class VARCHAR(50) NOT NULL,
                confidence FLOAT NOT NULL,
                bounding_boxes JSON,
                model_used VARCHAR(100),
                processing_time_ms FLOAT,
                session_id VARCHAR(100),
                image_path VARCHAR(255),
                INDEX idx_timestamp (timestamp),
                INDEX idx_component_type (component_type),
                INDEX idx_session_id (session_id)
            )
            """
            
            # Create system logs table (replaces .log files)
            create_system_logs = """
            CREATE TABLE IF NOT EXISTS system_logs (
                id INT AUTO_INCREMENT PRIMARY KEY,
                timestamp DATETIME DEFAULT CURRENT_TIMESTAMP,
                log_level ENUM('DEBUG', 'INFO', 'WARNING', 'ERROR', 'CRITICAL') NOT NULL,
                category VARCHAR(50) NOT NULL,
                message TEXT NOT NULL,
                details JSON,
                employee_id VARCHAR(50),
                session_id VARCHAR(100),
                INDEX idx_timestamp (timestamp),
                INDEX idx_log_level (log_level),
                INDEX idx_category (category)
            )
            """
            
            # Create session operations table
            create_session_operations = """
            CREATE TABLE IF NOT EXISTS session_operations (
                id INT AUTO_INCREMENT PRIMARY KEY,
                timestamp DATETIME DEFAULT CURRENT_TIMESTAMP,
                operation_type VARCHAR(50) NOT NULL,
                employee_id VARCHAR(50) NOT NULL,
                session_id VARCHAR(100),
                operation_details JSON,
                status ENUM('SUCCESS', 'FAILED', 'PENDING') DEFAULT 'SUCCESS',
                error_message TEXT,
                INDEX idx_timestamp (timestamp),
                INDEX idx_employee_id (employee_id),
                INDEX idx_session_id (session_id)
            )
            """
            
            # Execute table creation
            cursor.execute(create_inspection_logs)
            cursor.execute(create_prediction_logs)
            cursor.execute(create_system_logs)
            cursor.execute(create_session_operations)
            
            cursor.close()
            print("✅ Database logging tables initialized successfully")
            
        except Exception as e:
            print(f"❌ Error initializing logging tables: {e}")
    
    def log_inspection(self, component_type: str, inspection_type: str, result: str, 
                      defect_types: List[str] = None, confidence_score: float = None,
                      roller_info: Dict = None, session_id: str = None, 
                      employee_id: str = None, notes: str = None):
        """Log inspection result to database (replaces CSV defect logs)"""
        try:
            if not self.db.is_connected():
                if not self.db.connect():
                    print("❌ Cannot log inspection: Database not connected")
                    return
            
            cursor = self.db.connection.cursor()
            
            query = """
            INSERT INTO inspection_logs 
            (component_type, inspection_type, result, defect_types, confidence_score, 
             roller_info, session_id, employee_id, notes)
            VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s)
            """
            
            params = (
                component_type.upper(),
                inspection_type,
                result.upper(),
                json.dumps(defect_types) if defect_types else None,
                confidence_score,
                json.dumps(roller_info) if roller_info else None,
                session_id,
                employee_id,
                notes
            )
            
            cursor.execute(query, params)
            cursor.close()
            print(f"📊 Logged {component_type} inspection: {result}")
            
        except Exception as e:
            print(f"❌ Error logging inspection: {e}")
    
    def log_prediction(self, component_type: str, prediction_class: str, confidence: float,
                      bounding_boxes: List = None, model_used: str = None,
                      processing_time_ms: float = None, session_id: str = None,
                      image_path: str = None):
        """Log prediction result to database (replaces CSV prediction logs)"""
        try:
            if not self.db.is_connected():
                if not self.db.connect():
                    print("❌ Cannot log prediction: Database not connected")
                    return
            
            cursor = self.db.connection.cursor()
            
            query = """
            INSERT INTO prediction_logs 
            (component_type, prediction_class, confidence, bounding_boxes, model_used,
             processing_time_ms, session_id, image_path)
            VALUES (%s, %s, %s, %s, %s, %s, %s, %s)
            """
            
            params = (
                component_type.upper(),
                prediction_class,
                confidence,
                json.dumps(bounding_boxes) if bounding_boxes else None,
                model_used,
                processing_time_ms,
                session_id,
                image_path
            )
            
            cursor.execute(query, params)
            cursor.close()
            print(f"🤖 Logged {component_type} prediction: {prediction_class} ({confidence:.2f})")
            
        except Exception as e:
            print(f"❌ Error logging prediction: {e}")
    
    def log_system_event(self, log_level: str, category: str, message: str,
                        details: Dict = None, employee_id: str = None,
                        session_id: str = None):
        """Log system event to database (replaces .log files)"""
        try:
            if not self.db.is_connected():
                if not self.db.connect():
                    print("❌ Cannot log system event: Database not connected")
                    return
            
            cursor = self.db.connection.cursor()
            
            query = """
            INSERT INTO system_logs 
            (log_level, category, message, details, employee_id, session_id)
            VALUES (%s, %s, %s, %s, %s, %s)
            """
            
            params = (
                log_level.upper(),
                category,
                message,
                json.dumps(details) if details else None,
                employee_id,
                session_id
            )
            
            cursor.execute(query, params)
            cursor.close()
            
        except Exception as e:
            print(f"❌ Error logging system event: {e}")
    
    def log_session_operation(self, operation_type: str, employee_id: str,
                             operation_details: Dict = None, session_id: str = None,
                             status: str = "SUCCESS", error_message: str = None):
        """Log session operation to database (replaces session CSV logs)"""
        try:
            if not self.db.is_connected():
                if not self.db.connect():
                    print("❌ Cannot log session operation: Database not connected")
                    return
            
            cursor = self.db.connection.cursor()
            
            query = """
            INSERT INTO session_operations 
            (operation_type, employee_id, session_id, operation_details, status, error_message)
            VALUES (%s, %s, %s, %s, %s, %s)
            """
            
            params = (
                operation_type,
                employee_id,
                session_id,
                json.dumps(operation_details) if operation_details else None,
                status.upper(),
                error_message
            )
            
            cursor.execute(query, params)
            cursor.close()
            
        except Exception as e:
            print(f"❌ Error logging session operation: {e}")
    
    def get_inspection_logs(self, component_type: str = None, start_date: str = None,
                           end_date: str = None, limit: int = 1000) -> List[Dict]:
        """Retrieve inspection logs from database"""
        try:
            if not self.db.is_connected():
                if not self.db.connect():
                    print("❌ Cannot get inspection logs: Database not connected")
                    return []
            
            cursor = self.db.connection.cursor()
            
            query = "SELECT * FROM inspection_logs WHERE 1=1"
            params = []
            
            if component_type:
                query += " AND component_type = %s"
                params.append(component_type.upper())
            
            if start_date:
                query += " AND timestamp >= %s"
                params.append(start_date)
            
            if end_date:
                query += " AND timestamp <= %s"
                params.append(end_date)
            
            query += " ORDER BY timestamp DESC LIMIT %s"
            params.append(limit)
            
            cursor.execute(query, params)
            result = cursor.fetchall()
            cursor.close()
            
            return result
            
        except Exception as e:
            print(f"❌ Error retrieving inspection logs: {e}")
            return []
    
    def get_prediction_logs(self, component_type: str = None, start_date: str = None,
                           end_date: str = None, limit: int = 1000) -> List[Dict]:
        """Retrieve prediction logs from database"""
        try:
            if not self.db.is_connected():
                if not self.db.connect():
                    print("❌ Cannot get prediction logs: Database not connected")
                    return []
            
            cursor = self.db.connection.cursor()
            
            query = "SELECT * FROM prediction_logs WHERE 1=1"
            params = []
            
            if component_type:
                query += " AND component_type = %s"
                params.append(component_type.upper())
            
            if start_date:
                query += " AND timestamp >= %s"
                params.append(start_date)
            
            if end_date:
                query += " AND timestamp <= %s"
                params.append(end_date)
            
            query += " ORDER BY timestamp DESC LIMIT %s"
            params.append(limit)
            
            cursor.execute(query, params)
            result = cursor.fetchall()
            cursor.close()
            
            return result
            
        except Exception as e:
            print(f"❌ Error retrieving prediction logs: {e}")
            return []
    
    def get_system_logs(self, log_level: str = None, category: str = None,
                       start_date: str = None, end_date: str = None,
                       limit: int = 1000) -> List[Dict]:
        """Retrieve system logs from database"""
        try:
            if not self.db.is_connected():
                if not self.db.connect():
                    print("❌ Cannot get system logs: Database not connected")
                    return []
            
            cursor = self.db.connection.cursor()
            
            query = "SELECT * FROM system_logs WHERE 1=1"
            params = []
            
            if log_level:
                query += " AND log_level = %s"
                params.append(log_level.upper())
            
            if category:
                query += " AND category = %s"
                params.append(category)
            
            if start_date:
                query += " AND timestamp >= %s"
                params.append(start_date)
            
            if end_date:
                query += " AND timestamp <= %s"
                params.append(end_date)
            
            query += " ORDER BY timestamp DESC LIMIT %s"
            params.append(limit)
            
            cursor.execute(query, params)
            result = cursor.fetchall()
            cursor.close()
            
            return result
            
        except Exception as e:
            print(f"❌ Error retrieving system logs: {e}")
            return []
    
    def cleanup_old_logs(self, days_to_keep: int = 30):
        """Clean up old logs to maintain database performance"""
        try:
            if not self.db.is_connected():
                if not self.db.connect():
                    print("❌ Cannot cleanup logs: Database not connected")
                    return
            
            cutoff_date = datetime.now() - timedelta(days=days_to_keep)
            
            # Clean up old logs
            tables = ['inspection_logs', 'prediction_logs', 'system_logs', 'session_operations']
            
            cursor = self.db.connection.cursor()
            
            for table in tables:
                query = f"DELETE FROM {table} WHERE timestamp < %s"
                cursor.execute(query, (cutoff_date,))
            
            cursor.close()
            print(f"🧹 Cleaned up logs older than {days_to_keep} days")
            
        except Exception as e:
            print(f"❌ Error cleaning up old logs: {e}")

# Global instance for use throughout the application
database_logger = DatabaseLogger() 