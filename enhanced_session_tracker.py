"""
Enhanced Session Tracker - Comprehensive Session Management
Handles session creation, tracking, CSV operations, and database transfers
"""

import csv
import os
import uuid
import datetime
import json
from threading import Lock
from database import db_manager
from roller_inspection_logger import roller_logger
from prediction_tracker import prediction_tracker

class EnhancedSessionTracker:
    def __init__(self):
        self.session_lock = Lock()
        self.current_session_id = None
        self.session_start_time = None
        self.session_data = {}
        
        # Session metadata file
        self.session_metadata_file = "session_metadata.json"
        self.session_log_file = "session_operations_log.csv"
        
        # Initialize session logging
        self.initialize_session_logging()
        
    def initialize_session_logging(self):
        """Initialize session operation logging"""
        try:
            # Create session operations log
            if not os.path.exists(self.session_log_file):
                with open(self.session_log_file, 'w', newline='', encoding='utf-8') as file:
                    writer = csv.writer(file)
                    writer.writerow([
                        'timestamp',
                        'operation',
                        'session_id', 
                        'employee_id',
                        'details',
                        'status'
                    ])
                print(f"✅ Created session operations log: {self.session_log_file}")
                
            # Load existing session metadata
            self.load_session_metadata()
            
        except Exception as e:
            print(f"❌ Error initializing session logging: {e}")
    
    def load_session_metadata(self):
        """Load existing session metadata from file"""
        try:
            if os.path.exists(self.session_metadata_file):
                with open(self.session_metadata_file, 'r', encoding='utf-8') as file:
                    metadata = json.load(file)
                    self.current_session_id = metadata.get('current_session_id')
                    self.session_start_time = metadata.get('session_start_time')
                    self.session_data = metadata.get('session_data', {})
                    print(f"📊 Loaded existing session metadata for session: {self.current_session_id}")
            else:
                self.start_new_session()
                
        except Exception as e:
            print(f"❌ Error loading session metadata: {e}")
            self.start_new_session()
    
    def save_session_metadata(self):
        """Save current session metadata to file"""
        try:
            metadata = {
                'current_session_id': self.current_session_id,
                'session_start_time': self.session_start_time,
                'session_data': self.session_data,
                'last_updated': datetime.datetime.now().isoformat()
            }
            
            with open(self.session_metadata_file, 'w', encoding='utf-8') as file:
                json.dump(metadata, file, indent=2)
                
        except Exception as e:
            print(f"❌ Error saving session metadata: {e}")
    
    def log_session_operation(self, operation, employee_id=None, details=None, status='SUCCESS'):
        """Log session operations for auditing"""
        try:
            with self.session_lock:
                timestamp = datetime.datetime.now().strftime('%Y-%m-%d %H:%M:%S')
                
                with open(self.session_log_file, 'a', newline='', encoding='utf-8') as file:
                    writer = csv.writer(file)
                    writer.writerow([
                        timestamp,
                        operation,
                        self.current_session_id,
                        employee_id or 'Unknown',
                        details or '',
                        status
                    ])
                    
        except Exception as e:
            print(f"❌ Error logging session operation: {e}")
    
    def start_new_session(self, employee_id=None):
        """Start a new inspection session"""
        try:
            with self.session_lock:
                self.current_session_id = str(uuid.uuid4())
                self.session_start_time = datetime.datetime.now().isoformat()
                self.session_data = {
                    'employee_id': employee_id,
                    'start_time': self.session_start_time,
                    'od_inspections': 0,
                    'bf_inspections': 0,
                    'total_inspections': 0
                }
                
                # Save metadata
                self.save_session_metadata()
                
                # Start session in roller logger
                roller_logger.start_new_session(self.current_session_id)
                
                # Log operation
                self.log_session_operation(
                    'SESSION_START',
                    employee_id,
                    f"New session started by {employee_id or 'Unknown'}"
                )
                
                print(f"🆕 Started new inspection session: {self.current_session_id}")
                return self.current_session_id
                
        except Exception as e:
            print(f"❌ Error starting new session: {e}")
            self.log_session_operation('SESSION_START', employee_id, f"Failed: {e}", 'ERROR')
            return None
    
    def end_current_session(self, employee_id=None):
        """End the current inspection session"""
        try:
            with self.session_lock:
                if not self.current_session_id:
                    print("⚠️ No active session to end")
                    return False
                
                # End session in roller logger
                roller_logger.end_session(self.current_session_id)
                
                # Update session data
                self.session_data['end_time'] = datetime.datetime.now().isoformat()
                self.save_session_metadata()
                
                # Log operation
                self.log_session_operation(
                    'SESSION_END',
                    employee_id,
                    f"Session ended by {employee_id or 'Unknown'}"
                )
                
                print(f"🏁 Ended inspection session: {self.current_session_id}")
                return True
                
        except Exception as e:
            print(f"❌ Error ending session: {e}")
            self.log_session_operation('SESSION_END', employee_id, f"Failed: {e}", 'ERROR')
            return False
    
    def transfer_all_data_to_database(self, employee_id=None):
        """Transfer all CSV data to database and clear CSV files"""
        try:
            with self.session_lock:
                # End current session first
                if self.current_session_id:
                    self.end_current_session(employee_id)
                
                # Get statistics before transfer
                session_stats = roller_logger.get_session_stats()
                prediction_stats = prediction_tracker.get_prediction_stats()
                
                # Check if there's data to transfer
                total_data = (
                    session_stats.get('total_sessions', 0) + 
                    prediction_stats.get('total_predictions', 0)
                )
                
                if total_data == 0:
                    self.log_session_operation(
                        'DATA_TRANSFER',
                        employee_id,
                        "No data to transfer - CSV files empty",
                        'INFO'
                    )
                    return True, "No data to transfer", {'sessions': 0, 'predictions': 0}
                
                # Transfer session data
                session_success, session_message, session_counts = roller_logger.transfer_to_database_and_clear_csvs(
                    session_id=self.current_session_id
                )
                
                # Transfer prediction data
                pred_success, pred_message, pred_counts = prediction_tracker.transfer_predictions_to_database_and_clear_csvs()
                
                if session_success and pred_success:
                    # Log successful transfer
                    self.log_session_operation(
                        'DATA_TRANSFER',
                        employee_id,
                        f"Transferred {session_counts.get('od', 0)} OD + {session_counts.get('bf', 0)} BF sessions, {pred_counts.get('od', 0)} OD + {pred_counts.get('bf', 0)} BF predictions",
                        'SUCCESS'
                    )
                    
                    # Start new session
                    self.start_new_session(employee_id)
                    
                    return True, f"Successfully transferred {total_data} records", {
                        'sessions': session_counts,
                        'predictions': pred_counts
                    }
                else:
                    error_msg = f"Transfer failed - Sessions: {session_message}, Predictions: {pred_message}"
                    self.log_session_operation(
                        'DATA_TRANSFER',
                        employee_id,
                        error_msg,
                        'ERROR'
                    )
                    return False, error_msg, {'sessions': {}, 'predictions': {}}
                    
        except Exception as e:
            error_msg = f"Error during data transfer: {e}"
            print(f"❌ {error_msg}")
            self.log_session_operation('DATA_TRANSFER', employee_id, error_msg, 'ERROR')
            return False, error_msg, {'sessions': {}, 'predictions': {}}
    
    def get_current_session_info(self):
        """Get current session information"""
        try:
            session_stats = roller_logger.get_session_stats()
            prediction_stats = prediction_tracker.get_prediction_stats()
            
            return {
                'session_id': self.current_session_id,
                'start_time': self.session_start_time,
                'session_data': self.session_data,
                'session_stats': session_stats,
                'prediction_stats': prediction_stats,
                'has_data': session_stats.get('total_sessions', 0) > 0 or prediction_stats.get('total_predictions', 0) > 0
            }
            
        except Exception as e:
            print(f"❌ Error getting session info: {e}")
            return {
                'session_id': self.current_session_id,
                'start_time': self.session_start_time,
                'session_data': self.session_data,
                'session_stats': {'total_sessions': 0},
                'prediction_stats': {'total_predictions': 0},
                'has_data': False
            }
    
    def repair_csv_files(self):
        """Repair corrupted CSV files by fixing headers"""
        try:
            from csv_fixer import fix_inspection_csv_files, verify_csv_integrity
            
            print("🔧 Repairing CSV files...")
            fix_inspection_csv_files()
            
            if verify_csv_integrity():
                self.log_session_operation(
                    'CSV_REPAIR',
                    None,
                    "CSV files repaired successfully",
                    'SUCCESS'
                )
                return True
            else:
                self.log_session_operation(
                    'CSV_REPAIR',
                    None,
                    "CSV repair failed verification",
                    'ERROR'
                )
                return False
                
        except Exception as e:
            error_msg = f"Error repairing CSV files: {e}"
            print(f"❌ {error_msg}")
            self.log_session_operation('CSV_REPAIR', None, error_msg, 'ERROR')
            return False

# Global instance
enhanced_session_tracker = EnhancedSessionTracker() 