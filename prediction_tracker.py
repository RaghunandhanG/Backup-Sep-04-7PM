"""
Enhanced Prediction Tracker - Direct Database Storage
Stores every model prediction with detailed defect information and acceptance status
No CSV files - all data goes directly to the database
"""

import datetime
import uuid
import json
from threading import Lock
from database import db_manager

class PredictionTracker:
    def __init__(self):
        self.db_lock = Lock()
        self.init_database_tables()
    
    def init_database_tables(self):
        """Initialize database tables for prediction storage"""
        try:
            print("✅ Prediction database storage initialized (CSV storage removed)")
            # Database tables are already created by the schema restructure
            return True
        except Exception as e:
            print(f"❌ Error initializing prediction database tables: {e}")
            return False
    
    def log_prediction(self, component_type, predictions, session_id, roller_type=None, employee_id=None):
        """
        Log a single prediction with detailed defect information directly to database
        
        Args:
            component_type: 'od' or 'bf'
            predictions: List of prediction dictionaries [{'class_name': str, 'confidence': float}]
            session_id: Current session identifier
            roller_type: Type of roller being inspected
            employee_id: ID of the employee performing inspection
            
        Returns:
            dict: Prediction summary with acceptance status and defect counts
        """
        try:
            with self.db_lock:
                prediction_id = str(uuid.uuid4())
                timestamp = datetime.datetime.now()
                
                # Analyze predictions
                analysis = self._analyze_predictions(predictions, component_type)
                
                # Determine acceptance status
                status = 'ACCEPTED' if analysis['is_accepted'] else 'REJECTED'
                
                # Store directly in database
                success = self._store_prediction_to_database(
                    prediction_id=prediction_id,
                    component_type=component_type,
                    session_id=session_id,
                    timestamp=timestamp,
                    roller_type=roller_type,
                    employee_id=employee_id,
                    status=status,
                    analysis=analysis,
                    raw_predictions=predictions
                )
                
                if success:
                    print(f"📝 Logged {component_type.upper()} prediction to database: {prediction_id} - {status}")
                    
                    # Return summary for UI updates
                    return {
                        'prediction_id': prediction_id,
                        'status': status,
                        'is_accepted': analysis['is_accepted'],
                        'defect_counts': analysis['defect_counts'],
                        'total_detections': analysis['total_detections'],
                        'confidence_stats': {
                            'model_confidence': analysis['model_confidence']
                        }
                    }
                else:
                    print(f"❌ Failed to store {component_type} prediction to database")
                    return None
                
        except Exception as e:
            print(f"❌ Error logging {component_type} prediction: {e}")
            return None
    
    def _analyze_predictions(self, predictions, component_type):
        """
        Analyze predictions to extract defect counts and acceptance status
        
        Args:
            predictions: List of prediction dictionaries
            component_type: 'od' or 'bf'
            
        Returns:
            dict: Analysis results with defect counts and acceptance status
        """
        defect_counts = {}
        confidences = []
        
        # Count each type of defect
        for pred in predictions:
            class_name = pred.get('class_name', '').lower()
            confidence = pred.get('confidence', 0.0)
            confidences.append(confidence)
            
            # Normalize class names and count
            if class_name in ['rust']:
                defect_counts['rust'] = defect_counts.get('rust', 0) + 1
            elif class_name in ['dent']:
                defect_counts['dent'] = defect_counts.get('dent', 0) + 1
            elif class_name in ['damage']:
                defect_counts['damage'] = defect_counts.get('damage', 0) + 1
            elif class_name in ['spherical_mark', 'spherical mark']:
                defect_counts['spherical_mark'] = defect_counts.get('spherical_mark', 0) + 1
            elif class_name in ['flat_line', 'flat line']:
                defect_counts['flat_line'] = defect_counts.get('flat_line', 0) + 1
            elif class_name in ['damage_on_end', 'damage on end']:
                defect_counts['damage_on_end'] = defect_counts.get('damage_on_end', 0) + 1
            elif class_name in ['roller']:
                defect_counts['roller'] = defect_counts.get('roller', 0) + 1
        
        # Calculate statistics
        total_detections = len(predictions)
        # Calculate a single representative confidence metric (average)
        model_confidence = sum(confidences) / len(confidences) if confidences else 0.0
        
        # Determine acceptance (simple logic: no defects = accepted)
        # This can be made more sophisticated based on business rules
        defect_types = ['rust', 'dent', 'damage', 'spherical_mark', 'flat_line', 'damage_on_end']
        total_defects = sum(defect_counts.get(defect, 0) for defect in defect_types)
        is_accepted = total_defects == 0
        
        return {
            'defect_counts': defect_counts,
            'total_detections': total_detections,
            'model_confidence': model_confidence,
            'is_accepted': is_accepted,
            'total_defects': total_defects
        }
    
    def _store_prediction_to_database(self, prediction_id, component_type, session_id, timestamp, 
                                    roller_type, employee_id, status, analysis, raw_predictions):
        """
        Store prediction data directly to database
        
        Args:
            prediction_id: Unique prediction identifier
            component_type: 'od' or 'bf'
            session_id: Session identifier
            timestamp: Prediction timestamp
            roller_type: Type of roller
            employee_id: Employee ID
            status: 'ACCEPTED' or 'REJECTED'
            analysis: Analysis results dictionary
            raw_predictions: Raw prediction data
            
        Returns:
            bool: Success status
        """
        try:
            if not db_manager.connection or not db_manager.connection.is_connected():
                if not db_manager.connect():
                    return False
            
            cursor = db_manager.connection.cursor()
            
            # Prepare data based on component type
            if component_type.lower() == 'od':
                table_name = 'od_predictions'
                insert_query = """
                INSERT INTO od_predictions (
                    prediction_id, session_id, timestamp, roller_type, employee_id, status,
                    total_detections, rust_count, dent_count, spherical_mark_count, damage_count,
                    flat_line_count, damage_on_end_count, roller_count, model_confidence,
                    raw_predictions
                ) VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
                """
                
                values = (
                    prediction_id, session_id, timestamp, roller_type or 'Unknown', employee_id or 'Unknown',
                    status, analysis['total_detections'], analysis['defect_counts'].get('rust', 0),
                    analysis['defect_counts'].get('dent', 0), analysis['defect_counts'].get('spherical_mark', 0),
                    analysis['defect_counts'].get('damage', 0), analysis['defect_counts'].get('flat_line', 0),
                    analysis['defect_counts'].get('damage_on_end', 0), analysis['defect_counts'].get('roller', 0),
                    analysis['model_confidence'], json.dumps(raw_predictions)
                )
            else:  # bf
                table_name = 'bf_predictions'
                insert_query = """
                INSERT INTO bf_predictions (
                    prediction_id, session_id, timestamp, roller_type, employee_id, status,
                    total_detections, rust_count, dent_count, damage_count, roller_count,
                    model_confidence, raw_predictions
                ) VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
                """
                
                values = (
                    prediction_id, session_id, timestamp, roller_type or 'Unknown', employee_id or 'Unknown',
                    status, analysis['total_detections'], analysis['defect_counts'].get('rust', 0),
                    analysis['defect_counts'].get('dent', 0), analysis['defect_counts'].get('damage', 0),
                    analysis['defect_counts'].get('roller', 0), analysis['model_confidence'],
                    json.dumps(raw_predictions)
                )
            
            cursor.execute(insert_query, values)
            db_manager.connection.commit()
            cursor.close()
            
            return True
            
        except Exception as e:
            print(f"❌ Error storing {component_type} prediction to database: {e}")
            return False
    
    def get_prediction_stats(self):
        """
        Get prediction statistics from database
        
        Returns:
            dict: Statistics for both OD and BF predictions
        """
        try:
            stats = {
                'od': self._get_prediction_component_stats('od'),
                'bf': self._get_prediction_component_stats('bf')
            }
            
            # Calculate combined stats
            stats['total_predictions'] = stats['od']['total'] + stats['bf']['total']
            stats['total_accepted'] = stats['od']['accepted'] + stats['bf']['accepted']
            stats['total_rejected'] = stats['od']['rejected'] + stats['bf']['rejected']
            
            return stats
            
        except Exception as e:
            print(f"❌ Error getting prediction stats: {e}")
            return {'od': {'total': 0, 'accepted': 0, 'rejected': 0}, 
                   'bf': {'total': 0, 'accepted': 0, 'rejected': 0},
                   'total_predictions': 0, 'total_accepted': 0, 'total_rejected': 0}
    
    def _get_prediction_component_stats(self, component_type):
        """
        Get prediction statistics for a specific component type from database
        
        Args:
            component_type: 'od' or 'bf'
            
        Returns:
            dict: Component-specific statistics
        """
        try:
            if not db_manager.connection or not db_manager.connection.is_connected():
                if not db_manager.connect():
                    return {'total': 0, 'accepted': 0, 'rejected': 0}
            
            cursor = db_manager.connection.cursor()
            table_name = f'{component_type}_predictions'
            
            # Get total counts
            cursor.execute(f"SELECT COUNT(*) FROM {table_name}")
            total = cursor.fetchone()[0] or 0
            
            # Get accepted counts
            cursor.execute(f"SELECT COUNT(*) FROM {table_name} WHERE status = 'ACCEPTED'")
            accepted = cursor.fetchone()[0] or 0
            
            # Get rejected counts
            cursor.execute(f"SELECT COUNT(*) FROM {table_name} WHERE status = 'REJECTED'")
            rejected = cursor.fetchone()[0] or 0
            
            cursor.close()
            
            return {
                'total': total,
                'accepted': accepted,
                'rejected': rejected
            }
            
        except Exception as e:
            print(f"❌ Error getting {component_type} prediction stats: {e}")
            return {'total': 0, 'accepted': 0, 'rejected': 0}
    
    def get_recent_predictions(self, component_type, limit=10):
        """
        Get recent predictions from database
        
        Args:
            component_type: 'od' or 'bf'
            limit: Maximum number of predictions to return
            
        Returns:
            list: List of recent predictions
        """
        try:
            if not db_manager.connection or not db_manager.connection.is_connected():
                if not db_manager.connect():
                    return []
            
            cursor = db_manager.connection.cursor(dictionary=True)
            table_name = f'{component_type}_predictions'
            
            cursor.execute(f"""
                SELECT * FROM {table_name}
                ORDER BY timestamp DESC
                LIMIT %s
            """, (limit,))
            
            predictions = cursor.fetchall()
            cursor.close()
            
            return predictions
            
        except Exception as e:
            print(f"❌ Error getting recent {component_type} predictions: {e}")
            return []


# Create a global instance
prediction_tracker = PredictionTracker() 