"""
Report Generator Module for WELVISION
Handles automatic generation of reports from inspection session data
"""

import threading
from datetime import datetime, timedelta
from database import db_manager

class ReportGenerator:
    """
    Handles automatic generation of reports from inspection session data.
    Converts inspection sessions into structured report entries for analysis.
    """
    
    def __init__(self):
        self.generation_lock = threading.Lock()
        self.auto_generation_enabled = True
        
    def enable_auto_generation(self):
        """Enable automatic report generation"""
        self.auto_generation_enabled = True
        print("✅ Automatic report generation enabled")
    
    def disable_auto_generation(self):
        """Disable automatic report generation"""
        self.auto_generation_enabled = False
        print("⚠️ Automatic report generation disabled")
    
    def generate_report_for_session(self, session_id, component_type=None, emp_id=None, report_types=None):
        """
        Generate reports for a specific session
        
        Args:
            session_id (str): Session ID to generate reports for
            component_type (str): Component type (from roller_informations)
            emp_id (str): Employee ID
            report_types (list): List of report types to generate ['bf', 'od', 'overall']
                                If None, will auto-detect based on available session data
        
        Returns:
            dict: Results of report generation
        """
        if not self.auto_generation_enabled:
            return {"success": False, "message": "Auto-generation is disabled"}
        
        with self.generation_lock:
            try:
                results = {}
                
                # Ensure report tables exist
                if not db_manager.create_report_tables():
                    return {"success": False, "message": "Failed to create report tables"}
                
                # Auto-detect report types if not specified
                if report_types is None:
                    report_types = self._detect_session_types(session_id)
                
                # Get component type from roller information if not provided
                if component_type is None:
                    component_type = self._get_component_type_for_session(session_id)
                
                # Generate BF report if applicable
                if 'bf' in report_types:
                    bf_success, bf_message = db_manager.generate_bf_report(
                        session_id, component_type, emp_id
                    )
                    results['bf'] = {"success": bf_success, "message": bf_message}
                
                # Generate OD report if applicable
                if 'od' in report_types:
                    od_success, od_message = db_manager.generate_od_report(
                        session_id, component_type, emp_id
                    )
                    results['od'] = {"success": od_success, "message": od_message}
                
                # Generate overall report if both BF and OD data exist or if explicitly requested
                if 'overall' in report_types or (len(report_types) > 1):
                    overall_success, overall_message = db_manager.generate_overall_report(
                        session_id, component_type, emp_id
                    )
                    results['overall'] = {"success": overall_success, "message": overall_message}
                
                # Count successful generations
                successful_reports = sum(1 for result in results.values() if result["success"])
                total_reports = len(results)
                
                if successful_reports == total_reports and total_reports > 0:
                    return {
                        "success": True,
                        "message": f"Successfully generated {successful_reports} report(s)",
                        "results": results
                    }
                elif successful_reports > 0:
                    return {
                        "success": True,
                        "message": f"Generated {successful_reports}/{total_reports} report(s)",
                        "results": results
                    }
                else:
                    return {
                        "success": False,
                        "message": "No reports were generated successfully",
                        "results": results
                    }
                
            except Exception as e:
                error_msg = f"Error generating reports for session {session_id}: {e}"
                print(f"❌ {error_msg}")
                return {"success": False, "message": error_msg}
    
    def _detect_session_types(self, session_id):
        """Detect which types of session data are available for a session ID"""
        report_types = []
        
        try:
            # Check for BF session data
            bf_session = db_manager.get_session_by_id(session_id, "BF")
            if bf_session:
                report_types.append('bf')
            
            # Check for OD session data
            od_session = db_manager.get_session_by_id(session_id, "OD")
            if od_session:
                report_types.append('od')
            
            return report_types
            
        except Exception as e:
            print(f"❌ Error detecting session types for {session_id}: {e}")
            return ['bf', 'od']  # Default to both if detection fails
    
    def _get_component_type_for_session(self, session_id):
        """Get component type from session data or roller information"""
        try:
            # Try to get from BF session first
            bf_session = db_manager.get_session_by_id(session_id, "BF")
            if bf_session and bf_session.get('roller_type'):
                return bf_session['roller_type']
            
            # Try to get from OD session
            od_session = db_manager.get_session_by_id(session_id, "OD")
            if od_session and od_session.get('roller_type'):
                return od_session['roller_type']
            
            # Default to 'Unknown' if no component type found
            return 'Unknown'
            
        except Exception as e:
            print(f"❌ Error getting component type for session {session_id}: {e}")
            return 'Unknown'
    
    def generate_batch_reports(self, session_ids, component_type=None, emp_id=None):
        """
        Generate reports for multiple sessions in batch
        
        Args:
            session_ids (list): List of session IDs
            component_type (str): Component type for all sessions
            emp_id (str): Employee ID for all sessions
            
        Returns:
            dict: Batch generation results
        """
        results = {
            "total_sessions": len(session_ids),
            "successful_sessions": 0,
            "failed_sessions": 0,
            "session_results": {}
        }
        
        for session_id in session_ids:
            try:
                session_result = self.generate_report_for_session(
                    session_id, component_type, emp_id
                )
                
                results["session_results"][session_id] = session_result
                
                if session_result["success"]:
                    results["successful_sessions"] += 1
                else:
                    results["failed_sessions"] += 1
                    
            except Exception as e:
                error_msg = f"Error processing session {session_id}: {e}"
                results["session_results"][session_id] = {
                    "success": False,
                    "message": error_msg
                }
                results["failed_sessions"] += 1
        
        return results
    
    def update_bf_head_status_and_regenerate(self, session_id, high_head=None, low_head=None, emp_id=None):
        """
        Update BF inspection session head status and regenerate report
        
        Args:
            session_id (str): Session ID to update
            high_head (str): 'yes' or 'no' for high head detection
            low_head (str): 'yes' or 'no' for low head detection
            emp_id (str): Employee ID making the update
            
        Returns:
            dict: Update and regeneration results
        """
        try:
            # Update the head status in the session
            success, message = db_manager.update_bf_inspection_session_head_status(
                session_id, high_head, low_head
            )
            
            if not success:
                return {"success": False, "message": f"Failed to update head status: {message}"}
            
            # Get component type for the session
            component_type = self._get_component_type_for_session(session_id)
            
            # Regenerate BF report with updated head status
            bf_success, bf_message = db_manager.generate_bf_report(
                session_id, component_type, emp_id
            )
            
            # Also regenerate overall report if it exists
            overall_success, overall_message = db_manager.generate_overall_report(
                session_id, component_type, emp_id
            )
            
            return {
                "success": True,
                "message": "Head status updated and reports regenerated",
                "head_status_update": {"success": success, "message": message},
                "bf_report": {"success": bf_success, "message": bf_message},
                "overall_report": {"success": overall_success, "message": overall_message}
            }
            
        except Exception as e:
            error_msg = f"Error updating head status and regenerating reports: {e}"
            print(f"❌ {error_msg}")
            return {"success": False, "message": error_msg}
    
    def generate_reports_for_date_range(self, start_date, end_date, component_type=None, emp_id=None):
        """
        Generate reports for all sessions within a date range
        
        Args:
            start_date (str): Start date in YYYY-MM-DD format
            end_date (str): End date in YYYY-MM-DD format
            component_type (str): Optional component type filter
            emp_id (str): Optional employee ID filter
            
        Returns:
            dict: Generation results for date range
        """
        try:
            # Get all sessions within the date range
            sessions = db_manager.get_inspection_sessions(
                start_date=start_date,
                end_date=end_date,
                limit=1000  # Increase limit for batch processing
            )
            
            if not sessions:
                return {
                    "success": True,
                    "message": "No sessions found in the specified date range",
                    "total_sessions": 0
                }
            
            # Extract session IDs
            session_ids = [session.get('session_id') for session in sessions if session.get('session_id')]
            
            # Generate reports in batch
            batch_results = self.generate_batch_reports(session_ids, component_type, emp_id)
            
            return {
                "success": True,
                "message": f"Processed {batch_results['total_sessions']} sessions from {start_date} to {end_date}",
                "batch_results": batch_results
            }
            
        except Exception as e:
            error_msg = f"Error generating reports for date range {start_date} to {end_date}: {e}"
            print(f"❌ {error_msg}")
            return {"success": False, "message": error_msg}
    
    def cleanup_old_reports(self, days_to_keep=90):
        """
        Clean up old report data to maintain database performance
        
        Args:
            days_to_keep (int): Number of days of report data to keep
            
        Returns:
            dict: Cleanup results
        """
        try:
            cutoff_date = datetime.now() - timedelta(days=days_to_keep)
            cutoff_date_str = cutoff_date.strftime('%Y-%m-%d')
            
            if not db_manager.connection or not db_manager.connection.is_connected():
                if not db_manager.connect():
                    return {"success": False, "message": "Database connection failed"}
            
            cursor = db_manager.connection.cursor()
            
            # Count records to be deleted
            count_queries = [
                f"SELECT COUNT(*) FROM bf_report WHERE report_date < '{cutoff_date_str}'",
                f"SELECT COUNT(*) FROM od_report WHERE report_date < '{cutoff_date_str}'",
                f"SELECT COUNT(*) FROM overall_report WHERE report_date < '{cutoff_date_str}'"
            ]
            
            total_to_delete = 0
            for query in count_queries:
                cursor.execute(query)
                result = cursor.fetchone()
                total_to_delete += result[0] if result else 0
            
            if total_to_delete == 0:
                cursor.close()
                return {
                    "success": True,
                    "message": f"No reports older than {days_to_keep} days found to clean up"
                }
            
            # Delete old records
            delete_queries = [
                f"DELETE FROM bf_report WHERE report_date < '{cutoff_date_str}'",
                f"DELETE FROM od_report WHERE report_date < '{cutoff_date_str}'",
                f"DELETE FROM overall_report WHERE report_date < '{cutoff_date_str}'"
            ]
            
            total_deleted = 0
            for query in delete_queries:
                cursor.execute(query)
                total_deleted += cursor.rowcount
            
            db_manager.connection.commit()
            cursor.close()
            
            return {
                "success": True,
                "message": f"Successfully deleted {total_deleted} old report records (older than {days_to_keep} days)",
                "deleted_count": total_deleted
            }
            
        except Exception as e:
            error_msg = f"Error cleaning up old reports: {e}"
            print(f"❌ {error_msg}")
            return {"success": False, "message": error_msg}
    
    def get_report_generation_status(self):
        """Get current status of report generation system"""
        try:
            # Check if report tables exist
            tables_exist = self._check_report_tables_exist()
            
            # Get recent report counts
            recent_counts = self._get_recent_report_counts()
            
            return {
                "auto_generation_enabled": self.auto_generation_enabled,
                "report_tables_exist": tables_exist,
                "recent_report_counts": recent_counts,
                "system_status": "Operational" if tables_exist and self.auto_generation_enabled else "Limited"
            }
            
        except Exception as e:
            error_msg = f"Error getting report generation status: {e}"
            print(f"❌ {error_msg}")
            return {
                "auto_generation_enabled": self.auto_generation_enabled,
                "system_status": "Error",
                "error": error_msg
            }
    
    def _check_report_tables_exist(self):
        """Check if all report tables exist in the database"""
        try:
            if not db_manager.connection or not db_manager.connection.is_connected():
                if not db_manager.connect():
                    return False
            
            cursor = db_manager.connection.cursor()
            
            # Check for each report table
            tables = ['bf_report', 'od_report', 'overall_report']
            for table in tables:
                cursor.execute(f"SHOW TABLES LIKE '{table}'")
                if not cursor.fetchone():
                    cursor.close()
                    return False
            
            cursor.close()
            return True
            
        except Exception as e:
            print(f"❌ Error checking report tables: {e}")
            return False
    
    def _get_recent_report_counts(self):
        """Get counts of reports generated in the last 30 days"""
        try:
            if not db_manager.connection or not db_manager.connection.is_connected():
                if not db_manager.connect():
                    return {}
            
            cursor = db_manager.connection.cursor()
            
            # Get counts for last 30 days
            thirty_days_ago = (datetime.now() - timedelta(days=30)).strftime('%Y-%m-%d')
            
            count_queries = {
                'bf_reports': f"SELECT COUNT(*) FROM bf_report WHERE report_date >= '{thirty_days_ago}'",
                'od_reports': f"SELECT COUNT(*) FROM od_report WHERE report_date >= '{thirty_days_ago}'",
                'overall_reports': f"SELECT COUNT(*) FROM overall_report WHERE report_date >= '{thirty_days_ago}'"
            }
            
            counts = {}
            for report_type, query in count_queries.items():
                try:
                    cursor.execute(query)
                    result = cursor.fetchone()
                    counts[report_type] = result[0] if result else 0
                except:
                    counts[report_type] = 0
            
            cursor.close()
            return counts
            
        except Exception as e:
            print(f"❌ Error getting recent report counts: {e}")
            return {}

# Global report generator instance
report_generator = ReportGenerator()

# Convenience functions for easy access
def generate_session_reports(session_id, component_type=None, emp_id=None, report_types=None):
    """Convenience function to generate reports for a session"""
    return report_generator.generate_report_for_session(session_id, component_type, emp_id, report_types)

def update_head_status_and_regenerate(session_id, high_head=None, low_head=None, emp_id=None):
    """Convenience function to update head status and regenerate reports"""
    return report_generator.update_bf_head_status_and_regenerate(session_id, high_head, low_head, emp_id)

def generate_reports_for_date_range(start_date, end_date, component_type=None, emp_id=None):
    """Convenience function to generate reports for a date range"""
    return report_generator.generate_reports_for_date_range(start_date, end_date, component_type, emp_id)

def cleanup_old_reports(days_to_keep=90):
    """Convenience function to clean up old reports"""
    return report_generator.cleanup_old_reports(days_to_keep)

def get_report_status():
    """Convenience function to get report generation status"""
    return report_generator.get_report_generation_status()

if __name__ == "__main__":
    # Test the report generator
    print("🧪 Testing Report Generator...")
    
    # Check status
    status = get_report_status()
    print(f"Report Generator Status: {status}")
    
    # Test table creation
    if db_manager.create_report_tables():
        print("✅ Report tables created/verified")
    else:
        print("❌ Failed to create report tables") 