"""
Roller Inspection Database Logger - Direct Database Storage
Tracks roller acceptance/rejection with detailed defect counts for each component
No CSV files - all data goes directly to the database
"""

import datetime
import uuid
from threading import Lock
from database import db_manager

class RollerInspectionLogger:
    def __init__(self):
        self.od_csv_file = "od_session_summaries.csv"  # Changed from od_inspection_sessions.csv
        self.bf_csv_file = "bf_session_summaries.csv"  # Changed from bf_inspection_sessions.csv
        self.csv_lock = Lock()
        self.init_database_tables()
        
    def init_database_tables(self):
        """Initialize database tables for inspection session storage"""
        try:
            print("✅ Roller inspection database storage initialized (CSV storage removed)")
            # Database tables are already created by the schema restructure
            return True
        except Exception as e:
            print(f"❌ Error initializing roller inspection database tables: {e}")
            return False
    
    def start_session(self, component_type, session_id=None, employee_id=None, roller_type=None):
        """
        Start a new inspection session in the database
        
        Args:
            component_type: 'od' or 'bf'
            session_id: Session identifier (auto-generated if not provided)
            employee_id: Employee performing the inspection
            roller_type: Type of roller being inspected
            
        Returns:
            str: Session ID
        """
        try:
            with self.db_lock:
                if not session_id:
                    session_id = str(uuid.uuid4())
                
                if not db_manager.connection or not db_manager.connection.is_connected():
                    if not db_manager.connect():
                        return None
                
                cursor = db_manager.connection.cursor()
                table_name = f'{component_type}_inspection_sessions'
                
                insert_query = f"""
                INSERT INTO {table_name} (
                    session_id, start_of_session, employee_id, roller_type, total_inspected,
                    total_accepted, total_rejected, rust_detections, dent_detections,
                    {('spherical_mark_detections, damage_detections, flat_line_detections, damage_on_end_detections, ' if component_type == 'od' else '')}
                    {'damage_detections, ' if component_type == 'bf' else ''}
                    roller_detections
                ) VALUES (
                    %s, %s, %s, %s, %s, %s, %s, %s, %s, 
                    {('%s, %s, %s, %s, ' if component_type == 'od' else '')}
                    {('%s, ' if component_type == 'bf' else '')}
                    %s
                )
                """
                
                if component_type == 'od':
                    values = (
                        session_id, datetime.datetime.now(), employee_id or 'Unknown', roller_type or 'Unknown',
                        0, 0, 0, 0, 0, 0, 0, 0, 0, 0
                    )
                else:  # bf
                    values = (
                        session_id, datetime.datetime.now(), employee_id or 'Unknown', roller_type or 'Unknown',
                        0, 0, 0, 0, 0, 0, 0
                    )
                
                cursor.execute(insert_query, values)
                db_manager.connection.commit()
                cursor.close()
                
                print(f"✅ Started {component_type.upper()} inspection session: {session_id}")
                return session_id
                
        except Exception as e:
            print(f"❌ Error starting {component_type} inspection session: {e}")
            return None
    
    def log_inspection_result(self, component_type, session_id, result, defect_counts=None):
        """
        Log an inspection result directly to the database
        
        Args:
            component_type: 'od' or 'bf'
            session_id: Session identifier
            result: 'ACCEPTED' or 'REJECTED'
            defect_counts: Dictionary of defect counts
            
        Returns:
            bool: Success status
        """
        try:
            with self.db_lock:
                if not db_manager.connection or not db_manager.connection.is_connected():
                    if not db_manager.connect():
                        return False
                
                cursor = db_manager.connection.cursor()
                table_name = f'{component_type}_inspection_sessions'
                
                # Get current session data
                cursor.execute(f"SELECT * FROM {table_name} WHERE session_id = %s", (session_id,))
                session_data = cursor.fetchone()
                
                if not session_data:
                    print(f"❌ Session {session_id} not found in {table_name}")
                    cursor.close()
                    return False
                
                # Update counters
                if component_type == 'od':
                    # For OD: id, session_id, start_of_session, employee_id, roller_type, total_inspected, total_accepted, total_rejected, rust_detections, dent_detections, spherical_mark_detections, damage_detections, flat_line_detections, damage_on_end_detections, roller_detections
                    current_inspected = session_data[5] or 0
                    current_accepted = session_data[6] or 0
                    current_rejected = session_data[7] or 0
                    current_rust = session_data[8] or 0
                    current_dent = session_data[9] or 0
                    current_spherical = session_data[10] or 0
                    current_damage = session_data[11] or 0
                    current_flat_line = session_data[12] or 0
                    current_damage_on_end = session_data[13] or 0
                    current_roller = session_data[14] or 0
                    
                    new_inspected = current_inspected + 1
                    new_accepted = current_accepted + (1 if result == 'ACCEPTED' else 0)
                    new_rejected = current_rejected + (1 if result == 'REJECTED' else 0)
                    
                    # Add defect counts
                    if defect_counts:
                        new_rust = current_rust + defect_counts.get('rust', 0)
                        new_dent = current_dent + defect_counts.get('dent', 0)
                        new_spherical = current_spherical + defect_counts.get('spherical_mark', 0)
                        new_damage = current_damage + defect_counts.get('damage', 0)
                        new_flat_line = current_flat_line + defect_counts.get('flat_line', 0)
                        new_damage_on_end = current_damage_on_end + defect_counts.get('damage_on_end', 0)
                        new_roller = current_roller + defect_counts.get('roller', 0)
                    else:
                        new_rust = current_rust
                        new_dent = current_dent
                        new_spherical = current_spherical
                        new_damage = current_damage
                        new_flat_line = current_flat_line
                        new_damage_on_end = current_damage_on_end
                        new_roller = current_roller
                    
                    update_query = f"""
                    UPDATE {table_name} SET
                        total_inspected = %s, total_accepted = %s, total_rejected = %s,
                        rust_detections = %s, dent_detections = %s, spherical_mark_detections = %s,
                        damage_detections = %s, flat_line_detections = %s, damage_on_end_detections = %s,
                        roller_detections = %s
                    WHERE session_id = %s
                    """
                    
                    values = (
                        new_inspected, new_accepted, new_rejected,
                        new_rust, new_dent, new_spherical, new_damage, new_flat_line, new_damage_on_end, new_roller,
                        session_id
                    )
                    
                else:  # bf
                    # For BF: id, session_id, start_of_session, employee_id, roller_type, total_inspected, total_accepted, total_rejected, rust_detections, dent_detections, damage_detections, roller_detections
                    current_inspected = session_data[5] or 0
                    current_accepted = session_data[6] or 0
                    current_rejected = session_data[7] or 0
                    current_rust = session_data[8] or 0
                    current_dent = session_data[9] or 0
                    current_damage = session_data[10] or 0
                    current_roller = session_data[11] or 0
                    
                    new_inspected = current_inspected + 1
                    new_accepted = current_accepted + (1 if result == 'ACCEPTED' else 0)
                    new_rejected = current_rejected + (1 if result == 'REJECTED' else 0)
                    
                    # Add defect counts
                    if defect_counts:
                        new_rust = current_rust + defect_counts.get('rust', 0)
                        new_dent = current_dent + defect_counts.get('dent', 0)
                        new_damage = current_damage + defect_counts.get('damage', 0)
                        new_roller = current_roller + defect_counts.get('roller', 0)
                    else:
                        new_rust = current_rust
                        new_dent = current_dent
                        new_damage = current_damage
                        new_roller = current_roller
                    
                    update_query = f"""
                    UPDATE {table_name} SET
                        total_inspected = %s, total_accepted = %s, total_rejected = %s,
                        rust_detections = %s, dent_detections = %s, damage_detections = %s,
                        roller_detections = %s
                    WHERE session_id = %s
                    """
                    
                    values = (
                        new_inspected, new_accepted, new_rejected,
                        new_rust, new_dent, new_damage, new_roller,
                        session_id
                    )
                
                cursor.execute(update_query, values)
                db_manager.connection.commit()
                cursor.close()
                
                print(f"✅ Logged {component_type.upper()} inspection result: {result}")
                return True
                
        except Exception as e:
            print(f"❌ Error logging {component_type} inspection result: {e}")
            return False
    
    def end_session(self, component_type, session_id):
        """
        End an inspection session in the database
        
        Args:
            component_type: 'od' or 'bf'
            session_id: Session identifier
            
        Returns:
            bool: Success status
        """
        try:
            with self.db_lock:
                if not db_manager.connection or not db_manager.connection.is_connected():
                    if not db_manager.connect():
                        return False
                
                cursor = db_manager.connection.cursor()
                table_name = f'{component_type}_inspection_sessions'
                
                update_query = f"""
                UPDATE {table_name} SET
                    end_of_session = %s
                WHERE session_id = %s
                """
                
                cursor.execute(update_query, (datetime.datetime.now(), session_id))
                db_manager.connection.commit()
                cursor.close()
                
                print(f"✅ Ended {component_type.upper()} inspection session: {session_id}")
                return True
                
        except Exception as e:
            print(f"❌ Error ending {component_type} inspection session: {e}")
            return False
    
    def get_session_stats(self, component_type=None):
        """
        Get inspection session statistics from database
        
        Args:
            component_type: 'od', 'bf', or None for both
            
        Returns:
            dict: Session statistics
        """
        try:
            stats = {}
            
            if component_type is None:
                # Get stats for both components
                stats['od'] = self._get_component_session_stats('od')
                stats['bf'] = self._get_component_session_stats('bf')
                
                # Calculate combined stats
                stats['total_sessions'] = stats['od']['total_sessions'] + stats['bf']['total_sessions']
                stats['total_inspected'] = stats['od']['total_inspected'] + stats['bf']['total_inspected']
                stats['total_accepted'] = stats['od']['total_accepted'] + stats['bf']['total_accepted']
                stats['total_rejected'] = stats['od']['total_rejected'] + stats['bf']['total_rejected']
            else:
                stats = self._get_component_session_stats(component_type)
            
            return stats
            
        except Exception as e:
            print(f"❌ Error getting session stats: {e}")
            return {}
    
    def _get_component_session_stats(self, component_type):
        """
        Get session statistics for a specific component type from database
        
        Args:
            component_type: 'od' or 'bf'
            
        Returns:
            dict: Component-specific statistics
        """
        try:
            if not db_manager.connection or not db_manager.connection.is_connected():
                if not db_manager.connect():
                    return {'total_sessions': 0, 'total_inspected': 0, 'total_accepted': 0, 'total_rejected': 0}
            
            cursor = db_manager.connection.cursor()
            table_name = f'{component_type}_inspection_sessions'
            
            # Get total sessions
            cursor.execute(f"SELECT COUNT(*) FROM {table_name}")
            total_sessions = cursor.fetchone()[0] or 0
            
            # Get aggregate stats
            cursor.execute(f"""
                SELECT 
                    SUM(total_inspected) as total_inspected,
                    SUM(total_accepted) as total_accepted,
                    SUM(total_rejected) as total_rejected
                FROM {table_name}
            """)
            
            result = cursor.fetchone()
            total_inspected = result[0] or 0
            total_accepted = result[1] or 0
            total_rejected = result[2] or 0
            
            cursor.close()
            
            return {
                'total_sessions': total_sessions,
                'total_inspected': total_inspected,
                'total_accepted': total_accepted,
                'total_rejected': total_rejected
            }
            
        except Exception as e:
            print(f"❌ Error getting {component_type} session stats: {e}")
            return {'total_sessions': 0, 'total_inspected': 0, 'total_accepted': 0, 'total_rejected': 0}
    
    def get_recent_sessions(self, component_type, limit=10):
        """
        Get recent inspection sessions from database
        
        Args:
            component_type: 'od' or 'bf'
            limit: Maximum number of sessions to return
            
        Returns:
            list: List of recent sessions
        """
        try:
            if not db_manager.connection or not db_manager.connection.is_connected():
                if not db_manager.connect():
                    return []
            
            cursor = db_manager.connection.cursor(dictionary=True)
            table_name = f'{component_type}_inspection_sessions'
            
            cursor.execute(f"""
                SELECT * FROM {table_name}
                ORDER BY start_of_session DESC
                LIMIT %s
            """, (limit,))
            
            sessions = cursor.fetchall()
            cursor.close()
            
            return sessions
            
        except Exception as e:
            print(f"❌ Error getting recent {component_type} sessions: {e}")
            return []
    
    def get_session_by_id(self, component_type, session_id):
        """
        Get a specific session by ID from database
        
        Args:
            component_type: 'od' or 'bf'
            session_id: Session identifier
            
        Returns:
            dict: Session data or None if not found
        """
        try:
            if not db_manager.connection or not db_manager.connection.is_connected():
                if not db_manager.connect():
                    return None
            
            cursor = db_manager.connection.cursor(dictionary=True)
            table_name = f'{component_type}_inspection_sessions'
            
            cursor.execute(f"SELECT * FROM {table_name} WHERE session_id = %s", (session_id,))
            session = cursor.fetchone()
            cursor.close()
            
            return session
            
        except Exception as e:
            print(f"❌ Error getting {component_type} session {session_id}: {e}")
            return None


# Create a global instance
roller_logger = RollerInspectionLogger() 