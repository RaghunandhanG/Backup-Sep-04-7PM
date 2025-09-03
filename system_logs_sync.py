#!/usr/bin/env python3
"""
System Logs Synchronization Script
==================================

This script ensures consistent logging and synchronization across the three main log tables:
- session_operations
- prediction_logs  
- inspection_logs

Features:
- Centralizes all logging operations
- Ensures data consistency across tables
- Provides real-time logging during inference
- Handles timestamp synchronization
- Provides logging analytics and health checks

Usage:
    python system_logs_sync.py
    
Author: WelVision Development Team
"""

import sys
import os
import json
import threading
import time
from datetime import datetime, timedelta
from typing import Dict, List, Optional, Any
from database import db_manager
from database_logger import DatabaseLogger

class SystemLogsSync:
    """
    Centralized system logs synchronization manager
    Ensures consistent logging across all three log tables
    """
    
    def __init__(self):
        self.db_logger = DatabaseLogger()
        self.sync_lock = threading.Lock()
        self.current_session_id = None
        self.current_employee_id = None
        
        # Initialize logging tables
        self.initialize_logging_infrastructure()
        
    def initialize_logging_infrastructure(self):
        """Initialize and verify all logging tables"""
        try:
            print("🔄 Initializing system logs synchronization...")
            
            # Ensure database connection
            if not db_manager.connect():
                raise Exception("Failed to connect to database")
            
            # Initialize logging tables through DatabaseLogger
            self.db_logger.init_logging_tables()
            
            # Verify table existence
            cursor = db_manager.connection.cursor()
            
            required_tables = [
                'session_operations',
                'prediction_logs', 
                'inspection_logs'
            ]
            
            for table in required_tables:
                cursor.execute(f"SHOW TABLES LIKE '{table}'")
                if not cursor.fetchone():
                    print(f"❌ Table {table} does not exist")
                    raise Exception(f"Required table {table} is missing")
                else:
                    print(f"✅ Table {table} verified")
            
            cursor.close()
            print("✅ System logs synchronization initialized successfully")
            
        except Exception as e:
            print(f"❌ Error initializing system logs sync: {e}")
            raise
    
    def set_current_session(self, session_id: str, employee_id: str):
        """Set current session context for logging"""
        with self.sync_lock:
            self.current_session_id = session_id
            self.current_employee_id = employee_id
            
            # Log session start
            self.log_session_operation(
                "SESSION_START",
                employee_id,
                {"session_id": session_id, "start_time": datetime.now().isoformat()},
                session_id,
                "SUCCESS"
            )
            
            print(f"📊 Session context set: {session_id} (Employee: {employee_id})")
    
    def log_session_operation(self, operation_type: str, employee_id: str, 
                            operation_details: Dict = None, session_id: str = None,
                            status: str = "SUCCESS", error_message: str = None):
        """Log session operation with synchronized timestamps"""
        try:
            with self.sync_lock:
                # Use current session context if not provided
                if not session_id:
                    session_id = self.current_session_id
                if not employee_id:
                    employee_id = self.current_employee_id
                
                # Log to session_operations table
                self.db_logger.log_session_operation(
                    operation_type=operation_type,
                    employee_id=employee_id,
                    operation_details=operation_details,
                    session_id=session_id,
                    status=status,
                    error_message=error_message
                )
                
                # Also log to system_logs for comprehensive tracking
                self.db_logger.log_system_event(
                    log_level="INFO" if status == "SUCCESS" else "ERROR",
                    category="SESSION_OPERATION",
                    message=f"Session operation: {operation_type} - Status: {status}",
                    details=operation_details,
                    employee_id=employee_id,
                    session_id=session_id
                )
                
                print(f"📋 Session operation logged: {operation_type} ({status})")
                
        except Exception as e:
            print(f"❌ Error logging session operation: {e}")
    
    def log_prediction_result(self, component_type: str, prediction_class: str, 
                            confidence: float, bounding_boxes: List = None,
                            model_used: str = None, processing_time_ms: float = None,
                            image_path: str = None):
        """Log prediction result with synchronized metadata"""
        try:
            with self.sync_lock:
                # Log to prediction_logs table
                self.db_logger.log_prediction(
                    component_type=component_type,
                    prediction_class=prediction_class,
                    confidence=confidence,
                    bounding_boxes=bounding_boxes,
                    model_used=model_used,
                    processing_time_ms=processing_time_ms,
                    session_id=self.current_session_id,
                    image_path=image_path
                )
                
                # Also log as system event
                self.db_logger.log_system_event(
                    log_level="INFO",
                    category="PREDICTION",
                    message=f"{component_type} prediction: {prediction_class} (confidence: {confidence:.2f})",
                    details={
                        "component_type": component_type,
                        "prediction_class": prediction_class,
                        "confidence": confidence,
                        "model_used": model_used,
                        "processing_time_ms": processing_time_ms
                    },
                    employee_id=self.current_employee_id,
                    session_id=self.current_session_id
                )
                
                print(f"🤖 Prediction logged: {component_type} - {prediction_class} ({confidence:.2f})")
                
        except Exception as e:
            print(f"❌ Error logging prediction: {e}")
    
    def log_inspection_result(self, component_type: str, inspection_type: str,
                            result: str, defect_types: List[str] = None,
                            confidence_score: float = None, roller_info: Dict = None,
                            notes: str = None):
        """Log inspection result with synchronized metadata"""
        try:
            with self.sync_lock:
                # Log to inspection_logs table
                self.db_logger.log_inspection(
                    component_type=component_type,
                    inspection_type=inspection_type,
                    result=result,
                    defect_types=defect_types,
                    confidence_score=confidence_score,
                    roller_info=roller_info,
                    session_id=self.current_session_id,
                    employee_id=self.current_employee_id,
                    notes=notes
                )
                
                # Also log as system event
                self.db_logger.log_system_event(
                    log_level="INFO",
                    category="INSPECTION",
                    message=f"{component_type} inspection: {result} ({inspection_type})",
                    details={
                        "component_type": component_type,
                        "inspection_type": inspection_type,
                        "result": result,
                        "defect_types": defect_types,
                        "confidence_score": confidence_score,
                        "roller_info": roller_info
                    },
                    employee_id=self.current_employee_id,
                    session_id=self.current_session_id
                )
                
                print(f"📊 Inspection logged: {component_type} - {result}")
                
        except Exception as e:
            print(f"❌ Error logging inspection: {e}")
    
    def log_real_time_inference_data(self, inference_data: Dict):
        """Log real-time inference data across all relevant tables"""
        try:
            with self.sync_lock:
                component_type = inference_data.get('component_type', 'unknown')
                
                # Log prediction if prediction data exists
                if 'prediction' in inference_data:
                    pred_data = inference_data['prediction']
                    self.log_prediction_result(
                        component_type=component_type,
                        prediction_class=pred_data.get('class', 'unknown'),
                        confidence=pred_data.get('confidence', 0.0),
                        bounding_boxes=pred_data.get('bounding_boxes'),
                        model_used=pred_data.get('model_name'),
                        processing_time_ms=pred_data.get('processing_time_ms'),
                        image_path=pred_data.get('image_path')
                    )
                
                # Log inspection if inspection data exists
                if 'inspection' in inference_data:
                    insp_data = inference_data['inspection']
                    self.log_inspection_result(
                        component_type=component_type,
                        inspection_type=insp_data.get('type', 'automatic'),
                        result=insp_data.get('result', 'unknown'),
                        defect_types=insp_data.get('defect_types', []),
                        confidence_score=insp_data.get('confidence_score'),
                        roller_info=insp_data.get('roller_info'),
                        notes=insp_data.get('notes')
                    )
                
                # Log session operation
                self.log_session_operation(
                    operation_type="REAL_TIME_INFERENCE",
                    employee_id=self.current_employee_id,
                    operation_details={
                        "component_type": component_type,
                        "timestamp": datetime.now().isoformat(),
                        "data_summary": {
                            "has_prediction": 'prediction' in inference_data,
                            "has_inspection": 'inspection' in inference_data
                        }
                    },
                    session_id=self.current_session_id,
                    status="SUCCESS"
                )
                
        except Exception as e:
            print(f"❌ Error logging real-time inference data: {e}")
    
    def verify_logs_consistency(self, hours_back: int = 24) -> Dict:
        """Verify consistency across all three log tables"""
        try:
            print(f"🔍 Verifying logs consistency for last {hours_back} hours...")
            
            cutoff_time = datetime.now() - timedelta(hours=hours_back)
            
            # Get counts from each table
            cursor = db_manager.connection.cursor()
            
            # Session operations count
            cursor.execute("SELECT COUNT(*) FROM session_operations WHERE timestamp >= %s", (cutoff_time,))
            session_ops_count = cursor.fetchone()[0]
            
            # Prediction logs count
            cursor.execute("SELECT COUNT(*) FROM prediction_logs WHERE timestamp >= %s", (cutoff_time,))
            prediction_logs_count = cursor.fetchone()[0]
            
            # Inspection logs count
            cursor.execute("SELECT COUNT(*) FROM inspection_logs WHERE timestamp >= %s", (cutoff_time,))
            inspection_logs_count = cursor.fetchone()[0]
            
            # System logs count
            cursor.execute("SELECT COUNT(*) FROM system_logs WHERE timestamp >= %s", (cutoff_time,))
            system_logs_count = cursor.fetchone()[0]
            
            cursor.close()
            
            consistency_report = {
                "time_period": f"Last {hours_back} hours",
                "cutoff_time": cutoff_time.isoformat(),
                "counts": {
                    "session_operations": session_ops_count,
                    "prediction_logs": prediction_logs_count,
                    "inspection_logs": inspection_logs_count,
                    "system_logs": system_logs_count
                },
                "total_logs": session_ops_count + prediction_logs_count + inspection_logs_count + system_logs_count,
                "timestamp": datetime.now().isoformat()
            }
            
            print(f"✅ Logs consistency report generated")
            print(f"   Session Operations: {session_ops_count}")
            print(f"   Prediction Logs: {prediction_logs_count}")
            print(f"   Inspection Logs: {inspection_logs_count}")
            print(f"   System Logs: {system_logs_count}")
            print(f"   Total: {consistency_report['total_logs']}")
            
            return consistency_report
            
        except Exception as e:
            print(f"❌ Error verifying logs consistency: {e}")
            return {"error": str(e)}
    
    def sync_missing_logs(self) -> Dict:
        """Synchronize any missing log entries between tables"""
        try:
            print("🔄 Synchronizing missing log entries...")
            sync_results = {"synchronized": 0, "errors": []}
            
            # This would contain logic to check for missing entries
            # and synchronize them between tables
            # For now, we'll just verify the structure
            
            cursor = db_manager.connection.cursor()
            
            # Check for session operations without corresponding system logs
            cursor.execute("""
                SELECT so.id, so.operation_type, so.employee_id, so.session_id, so.timestamp
                FROM session_operations so
                LEFT JOIN system_logs sl ON sl.action LIKE CONCAT('%', so.operation_type, '%')
                    AND DATE(sl.timestamp) = DATE(so.timestamp)
                WHERE sl.id IS NULL
                AND so.timestamp >= DATE_SUB(NOW(), INTERVAL 1 DAY)
            """)
            
            missing_system_logs = cursor.fetchall()
            
            for row in missing_system_logs:
                try:
                    # Create missing system log entry using the actual schema
                    cursor.execute("""
                        INSERT INTO system_logs (user_id, action, details, level, timestamp)
                        VALUES (%s, %s, %s, %s, %s)
                    """, (
                        row[2],  # employee_id as user_id
                        f"SESSION_OPERATION: {row[1]} (synchronized)",  # action
                        json.dumps({"operation_type": row[1], "synchronized": True}),  # details
                        "INFO",  # level
                        row[4]  # timestamp
                    ))
                    sync_results["synchronized"] += 1
                except Exception as e:
                    sync_results["errors"].append(f"Failed to sync session operation {row[0]}: {e}")
            
            # Commit the changes
            db_manager.connection.commit()
            cursor.close()
            
            print(f"✅ Synchronized {sync_results['synchronized']} missing log entries")
            if sync_results["errors"]:
                print(f"⚠️  {len(sync_results['errors'])} errors occurred during sync")
            
            return sync_results
            
        except Exception as e:
            print(f"❌ Error synchronizing logs: {e}")
            return {"error": str(e)}
    
    def cleanup_old_logs(self, days_to_keep: int = 30):
        """Clean up old logs from all tables"""
        try:
            print(f"🧹 Cleaning up logs older than {days_to_keep} days...")
            
            # Use DatabaseLogger's cleanup method
            self.db_logger.cleanup_old_logs(days_to_keep)
            
            print("✅ Log cleanup completed")
            
        except Exception as e:
            print(f"❌ Error cleaning up logs: {e}")
    
    def get_sync_status(self) -> Dict:
        """Get current synchronization status"""
        try:
            status = {
                "current_session_id": self.current_session_id,
                "current_employee_id": self.current_employee_id,
                "database_connected": db_manager.is_connected(),
                "timestamp": datetime.now().isoformat()
            }
            
            # Add table status
            if db_manager.is_connected():
                cursor = db_manager.connection.cursor()
                
                tables = ['session_operations', 'prediction_logs', 'inspection_logs', 'system_logs']
                status["tables"] = {}
                
                for table in tables:
                    cursor.execute(f"SELECT COUNT(*) FROM {table}")
                    count = cursor.fetchone()[0]
                    status["tables"][table] = {"total_records": count}
                
                cursor.close()
            
            return status
            
        except Exception as e:
            return {"error": str(e)}

# Global instance for use across the application
system_logs_sync = SystemLogsSync()

def run_sync_verification():
    """Run comprehensive sync verification"""
    print("🔍 Running comprehensive system logs sync verification...")
    
    try:
        # Initialize sync system
        sync_system = SystemLogsSync()
        
        # Verify consistency
        consistency_report = sync_system.verify_logs_consistency(hours_back=24)
        
        # Sync missing logs
        sync_results = sync_system.sync_missing_logs()
        
        # Get current status
        status = sync_system.get_sync_status()
        
        print("\n📋 SYNC VERIFICATION RESULTS:")
        print("=" * 50)
        print(f"Database Connected: {status.get('database_connected', False)}")
        print(f"Current Session: {status.get('current_session_id', 'None')}")
        print(f"Current Employee: {status.get('current_employee_id', 'None')}")
        
        if "counts" in consistency_report:
            print(f"\nLog Counts (Last 24 hours):")
            for table, count in consistency_report["counts"].items():
                print(f"  {table}: {count}")
            print(f"  Total: {consistency_report['total_logs']}")
        
        if "synchronized" in sync_results:
            print(f"\nSynchronization:")
            print(f"  Synchronized entries: {sync_results['synchronized']}")
            print(f"  Errors: {len(sync_results.get('errors', []))}")
        
        print("\n✅ Sync verification completed")
        return True
        
    except Exception as e:
        print(f"❌ Sync verification failed: {e}")
        return False

if __name__ == "__main__":
    print("🚀 System Logs Synchronization")
    print("=" * 40)
    
    if len(sys.argv) > 1:
        command = sys.argv[1]
        
        if command == "verify":
            run_sync_verification()
        elif command == "cleanup":
            days = int(sys.argv[2]) if len(sys.argv) > 2 else 30
            system_logs_sync.cleanup_old_logs(days)
        elif command == "status":
            status = system_logs_sync.get_sync_status()
            print(json.dumps(status, indent=2))
        else:
            print("Unknown command. Available: verify, cleanup, status")
    else:
        # Run full verification by default
        run_sync_verification() 