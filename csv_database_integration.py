#!/usr/bin/env python3
"""
CSV to Database Integration Script
==================================

This script automatically syncs CSV file data with MySQL database tables.
It handles all inspection data, predictions, and session tracking.

Features:
- Syncs defect logs, predictions, and session data
- Prevents duplicate entries
- Handles both OD and BigFace data
- Can run automatically or on-demand
- Provides detailed logging

Usage:
    python csv_database_integration.py
    
Author: WelVision Development Team
"""

import csv
import json
import ast
import os
import sys
from datetime import datetime
from database import DatabaseManager
from config import DB_CONFIG

class CSVDatabaseIntegrator:
    def __init__(self):
        self.db_manager = DatabaseManager()
        self.processed_records = set()
        
        # CSV file mappings
        self.csv_files = {
            'od_defects_log': 'od_defects_log.csv',
            'bf_defects_log': 'bigface_defects_log.csv',
            'od_sessions': 'od_inspection_sessions.csv',
            'bf_sessions': 'bf_inspection_sessions.csv',
            'od_predictions': 'od_predictions.csv',
            'bf_predictions': 'bf_predictions.csv'
        }
        
        print("🚀 CSV Database Integrator initialized")
    
    def connect_database(self):
        """Establish database connection"""
        if self.db_manager.connect():
            print("✅ Database connection established")
            return True
        else:
            print("❌ Failed to connect to database")
            return False
    
    def sync_defect_logs(self):
        """Sync defect log CSV files with database"""
        print("\n📊 Syncing defect logs...")
        
        # Sync OD defects
        if os.path.exists(self.csv_files['od_defects_log']):
            self._sync_od_defects()
        else:
            print(f"⚠️  OD defects log file not found: {self.csv_files['od_defects_log']}")
        
        # Sync BigFace defects
        if os.path.exists(self.csv_files['bf_defects_log']):
            self._sync_bf_defects()
        else:
            print(f"⚠️  BigFace defects log file not found: {self.csv_files['bf_defects_log']}")
    
    def _sync_od_defects(self):
        """Sync OD defect log data"""
        try:
            with open(self.csv_files['od_defects_log'], 'r', newline='') as csvfile:
                reader = csv.reader(csvfile)
                cursor = self.db_manager.connection.cursor()
                
                # Create defect details table if not exists
                self._create_defect_details_table()
                
                synced_count = 0
                for row in reader:
                    if len(row) >= 4:
                        roller_id, defect_status, plc_status, defect_data = row[:4]
                        
                        # Parse defect data (it's a string representation of a dictionary)
                        try:
                            defect_dict = ast.literal_eval(defect_data)
                            defect_names = defect_dict.get('defect_names', [])
                            
                            # Count each defect type
                            defect_counts = self._count_defects(defect_names)
                            
                            # Create a unique record identifier
                            record_id = f"od_{roller_id}_{defect_status}_{hash(defect_data)}"
                            
                            if record_id not in self.processed_records:
                                # Insert into defect details table
                                insert_query = """
                                INSERT INTO od_defect_details (
                                    roller_id, defect_status, plc_status, 
                                    rust_count, dent_count, spherical_mark_count,
                                    damage_count, flat_line_count, damage_on_end_count,
                                    roller_count, total_defects, defect_names_json,
                                    inspection_timestamp
                                ) VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, NOW())
                                """
                                
                                values = (
                                    roller_id, defect_status, plc_status,
                                    defect_counts.get('rust', 0),
                                    defect_counts.get('dent', 0), 
                                    defect_counts.get('Spherical Mark', 0),
                                    defect_counts.get('damage', 0),
                                    defect_counts.get('Flat_line', 0),
                                    defect_counts.get('Damage on End', 0),
                                    defect_counts.get('Roller', 0),
                                    len([d for d in defect_names if d != 'No defect']),
                                    json.dumps(defect_names)
                                )
                                
                                cursor.execute(insert_query, values)
                                self.processed_records.add(record_id)
                                synced_count += 1
                        
                        except (ValueError, SyntaxError) as e:
                            print(f"⚠️  Error parsing defect data for roller {roller_id}: {e}")
                            continue
                
                self.db_manager.connection.commit()
                cursor.close()
                print(f"✅ Synced {synced_count} OD defect records")
                
        except Exception as e:
            print(f"❌ Error syncing OD defects: {e}")
    
    def _sync_bf_defects(self):
        """Sync BigFace defect log data"""
        try:
            with open(self.csv_files['bf_defects_log'], 'r', newline='') as csvfile:
                reader = csv.reader(csvfile)
                cursor = self.db_manager.connection.cursor()
                
                # Create defect details table if not exists
                self._create_bf_defect_details_table()
                
                synced_count = 0
                for row in reader:
                    if len(row) >= 3:
                        roller_id, defect_status, plc_status = row[:3]
                        
                        # Create a unique record identifier
                        record_id = f"bf_{roller_id}_{defect_status}_{plc_status}"
                        
                        if record_id not in self.processed_records:
                            # Insert into BigFace defect details table
                            insert_query = """
                            INSERT INTO bf_defect_details (
                                roller_id, defect_status, plc_status, 
                                inspection_timestamp
                            ) VALUES (%s, %s, %s, NOW())
                            """
                            
                            cursor.execute(insert_query, (roller_id, defect_status, plc_status))
                            self.processed_records.add(record_id)
                            synced_count += 1
                
                self.db_manager.connection.commit()
                cursor.close()
                print(f"✅ Synced {synced_count} BigFace defect records")
                
        except Exception as e:
            print(f"❌ Error syncing BigFace defects: {e}")
    
    def sync_inspection_sessions(self):
        """Sync inspection session CSV files with database"""
        print("\n📋 Syncing inspection sessions...")
        
        # Sync OD sessions
        if os.path.exists(self.csv_files['od_sessions']):
            self._sync_od_sessions()
        else:
            print(f"⚠️  OD sessions file not found: {self.csv_files['od_sessions']}")
        
        # Sync BigFace sessions
        if os.path.exists(self.csv_files['bf_sessions']):
            self._sync_bf_sessions()
        else:
            print(f"⚠️  BigFace sessions file not found: {self.csv_files['bf_sessions']}")
    
    def _sync_od_sessions(self):
        """Sync OD inspection sessions"""
        try:
            with open(self.csv_files['od_sessions'], 'r', newline='') as csvfile:
                reader = csv.reader(csvfile)
                cursor = self.db_manager.connection.cursor()
                
                synced_count = 0
                for row in reader:
                    if len(row) >= 12:  # Ensure we have all required columns
                        session_id = row[0]
                        start_time = row[1] if row[1] else None
                        end_time = row[2] if row[2] else None
                        
                        # Check if session already exists
                        cursor.execute("SELECT id FROM od_inspection_sessions WHERE session_id = %s", (session_id,))
                        if cursor.fetchone():
                            continue  # Skip existing records
                        
                        # Convert empty strings to 0 for numeric fields
                        numeric_fields = [int(field) if field.isdigit() else 0 for field in row[3:12]]
                        
                        insert_query = """
                        INSERT INTO od_inspection_sessions (
                            session_id, start_of_session, end_of_session,
                            total_inspected, total_accepted, total_rejected,
                            rust_detections, dent_detections, spherical_mark_detections,
                            damage_detections, flat_line_detections, damage_on_end_detections,
                            roller_detections
                        ) VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
                        """
                        
                        values = [session_id, start_time, end_time] + numeric_fields
                        cursor.execute(insert_query, values)
                        synced_count += 1
                
                self.db_manager.connection.commit()
                cursor.close()
                print(f"✅ Synced {synced_count} OD inspection sessions")
                
        except Exception as e:
            print(f"❌ Error syncing OD sessions: {e}")
    
    def _sync_bf_sessions(self):
        """Sync BigFace inspection sessions"""
        try:
            with open(self.csv_files['bf_sessions'], 'r', newline='') as csvfile:
                reader = csv.reader(csvfile)
                cursor = self.db_manager.connection.cursor()
                
                synced_count = 0
                for row in reader:
                    if len(row) >= 9:  # Ensure we have all required columns
                        session_id = row[0]
                        start_time = row[1] if row[1] else None
                        end_time = row[2] if row[2] else None
                        
                        # Check if session already exists
                        cursor.execute("SELECT id FROM bf_inspection_sessions WHERE session_id = %s", (session_id,))
                        if cursor.fetchone():
                            continue  # Skip existing records
                        
                        # Convert empty strings to 0 for numeric fields
                        numeric_fields = [int(field) if field.isdigit() else 0 for field in row[3:9]]
                        
                        insert_query = """
                        INSERT INTO bf_inspection_sessions (
                            session_id, start_of_session, end_of_session,
                            total_inspected, total_accepted, total_rejected,
                            rust_detections, dent_detections, damage_detections,
                            roller_detections
                        ) VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
                        """
                        
                        values = [session_id, start_time, end_time] + numeric_fields
                        cursor.execute(insert_query, values)
                        synced_count += 1
                
                self.db_manager.connection.commit()
                cursor.close()
                print(f"✅ Synced {synced_count} BigFace inspection sessions")
                
        except Exception as e:
            print(f"❌ Error syncing BigFace sessions: {e}")
    
    def sync_predictions(self):
        """Sync prediction CSV files with database"""
        print("\n🔮 Syncing predictions...")
        
        # Sync OD predictions
        if os.path.exists(self.csv_files['od_predictions']):
            self._sync_od_predictions()
        else:
            print(f"⚠️  OD predictions file not found: {self.csv_files['od_predictions']}")
        
        # Sync BigFace predictions
        if os.path.exists(self.csv_files['bf_predictions']):
            self._sync_bf_predictions()
        else:
            print(f"⚠️  BigFace predictions file not found: {self.csv_files['bf_predictions']}")
    
    def _sync_od_predictions(self):
        """Sync OD predictions"""
        try:
            with open(self.csv_files['od_predictions'], 'r', newline='') as csvfile:
                reader = csv.reader(csvfile)
                cursor = self.db_manager.connection.cursor()
                
                synced_count = 0
                for row in reader:
                    if len(row) >= 13:  # Ensure we have all required columns
                        prediction_id = row[0]
                        
                        # Check if prediction already exists
                        cursor.execute("SELECT id FROM od_predictions WHERE prediction_id = %s", (prediction_id,))
                        if cursor.fetchone():
                            continue  # Skip existing records
                        
                        # Parse prediction data
                        session_id = row[1]
                        timestamp = row[2]
                        roller_type = row[3]
                        employee_id = row[4]
                        status = row[5]
                        
                        # Parse prediction details
                        raw_predictions = row[12] if len(row) > 12 else '[]'
                        
                        insert_query = """
                        INSERT INTO od_predictions (
                            prediction_id, session_id, timestamp, roller_type,
                            employee_id, status, total_detections, rust_count,
                            dent_count, spherical_mark_count, damage_count,
                            flat_line_count, damage_on_end_count, roller_count,
                            model_confidence, raw_predictions
                        ) VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
                        """
                        
                        # Convert numeric fields
                        numeric_values = []
                        for i in range(6, 14):  # Defect counts + roller_count
                            numeric_values.append(int(row[i]) if i < len(row) and row[i].isdigit() else 0)
                        
                        # Model confidence (we take the first confidence value if available, otherwise 0.0)
                        try:
                            model_confidence = float(row[14]) if len(row) > 14 else 0.0
                        except ValueError:
                            model_confidence = 0.0
                        
                        values = [
                            prediction_id, session_id, timestamp, roller_type,
                            employee_id, status
                        ] + numeric_values + [model_confidence, raw_predictions]
                        
                        cursor.execute(insert_query, values)
                        synced_count += 1
                
                self.db_manager.connection.commit()
                cursor.close()
                print(f"✅ Synced {synced_count} OD predictions")
                
        except Exception as e:
            print(f"❌ Error syncing OD predictions: {e}")
    
    def _sync_bf_predictions(self):
        """Sync BigFace predictions"""
        try:
            with open(self.csv_files['bf_predictions'], 'r', newline='') as csvfile:
                reader = csv.reader(csvfile)
                cursor = self.db_manager.connection.cursor()
                
                synced_count = 0
                for row in reader:
                    if len(row) >= 10:  # Ensure we have all required columns
                        prediction_id = row[0]
                        
                        # Check if prediction already exists
                        cursor.execute("SELECT id FROM bf_predictions WHERE prediction_id = %s", (prediction_id,))
                        if cursor.fetchone():
                            continue  # Skip existing records
                        
                        # Parse prediction data
                        session_id = row[1]
                        timestamp = row[2]
                        roller_type = row[3]
                        employee_id = row[4]
                        status = row[5]
                        
                        # Parse BigFace specific fields
                        total_detections = int(row[6]) if row[6].isdigit() else 0
                        rust_count = int(row[7]) if len(row) > 7 and row[7].isdigit() else 0
                        dent_count = int(row[8]) if len(row) > 8 and row[8].isdigit() else 0
                        damage_count = int(row[9]) if len(row) > 9 and row[9].isdigit() else 0
                        roller_count = int(row[10]) if len(row) > 10 and row[10].isdigit() else 0
                        
                        # Model confidence (use the first confidence value if available)
                        try:
                            model_confidence = float(row[11]) if len(row) > 11 else 0.0
                        except ValueError:
                            model_confidence = 0.0
                        
                        raw_predictions = row[14] if len(row) > 14 else '[]'
                        
                        insert_query = """
                        INSERT INTO bf_predictions (
                            prediction_id, session_id, timestamp, roller_type,
                            employee_id, status, total_detections, rust_count,
                            dent_count, damage_count, roller_count,
                            model_confidence, raw_predictions
                        ) VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
                        """
                        
                        values = [
                            prediction_id, session_id, timestamp, roller_type,
                            employee_id, status, total_detections, rust_count,
                            dent_count, damage_count, roller_count,
                            model_confidence, raw_predictions
                        ]
                        
                        cursor.execute(insert_query, values)
                        synced_count += 1
                
                self.db_manager.connection.commit()
                cursor.close()
                print(f"✅ Synced {synced_count} BigFace predictions")
                
        except Exception as e:
            print(f"❌ Error syncing BigFace predictions: {e}")
    
    def _count_defects(self, defect_names):
        """Count occurrences of each defect type"""
        defect_counts = {}
        for defect in defect_names:
            if defect != 'No defect':
                defect_counts[defect] = defect_counts.get(defect, 0) + 1
        return defect_counts
    
    def _create_defect_details_table(self):
        """Create OD defect details table if it doesn't exist"""
        try:
            cursor = self.db_manager.connection.cursor()
            create_table_query = """
            CREATE TABLE IF NOT EXISTS od_defect_details (
                id INT AUTO_INCREMENT PRIMARY KEY,
                roller_id INT NOT NULL,
                session_id VARCHAR(100) DEFAULT NULL,
                employee_id VARCHAR(20) DEFAULT NULL,
                defect_status VARCHAR(50) NOT NULL,
                plc_status VARCHAR(50) NOT NULL,
                rust_count INT DEFAULT 0,
                dent_count INT DEFAULT 0,
                spherical_mark_count INT DEFAULT 0,
                damage_count INT DEFAULT 0,
                flat_line_count INT DEFAULT 0,
                damage_on_end_count INT DEFAULT 0,
                roller_count INT DEFAULT 0,
                total_defects INT DEFAULT 0,
                defect_names_json TEXT,
                inspection_timestamp TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                INDEX idx_roller_id (roller_id),
                INDEX idx_defect_status (defect_status),
                INDEX idx_inspection_timestamp (inspection_timestamp)
            )
            """
            cursor.execute(create_table_query)
            self.db_manager.connection.commit()
            cursor.close()
        except Exception as e:
            print(f"❌ Error creating OD defect details table: {e}")
    
    def _create_bf_defect_details_table(self):
        """Create BigFace defect details table if it doesn't exist"""
        try:
            cursor = self.db_manager.connection.cursor()
            create_table_query = """
            CREATE TABLE IF NOT EXISTS bf_defect_details (
                id INT AUTO_INCREMENT PRIMARY KEY,
                roller_id INT NOT NULL,
                session_id VARCHAR(100) DEFAULT NULL,
                employee_id VARCHAR(20) DEFAULT NULL,
                defect_status VARCHAR(50) NOT NULL,
                plc_status VARCHAR(50) NOT NULL,
                inspection_timestamp TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                INDEX idx_roller_id (roller_id),
                INDEX idx_defect_status (defect_status),
                INDEX idx_inspection_timestamp (inspection_timestamp)
            )
            """
            cursor.execute(create_table_query)
            self.db_manager.connection.commit()
            cursor.close()
        except Exception as e:
            print(f"❌ Error creating BigFace defect details table: {e}")
    
    def run_full_sync(self):
        """Run complete CSV to database synchronization"""
        print("🔄 Starting full CSV to database synchronization...")
        print(f"⏰ Timestamp: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
        
        if not self.connect_database():
            return False
        
        try:
            # Sync all data types
            self.sync_defect_logs()
            self.sync_inspection_sessions()
            self.sync_predictions()
            
            print("\n✅ Full synchronization completed successfully!")
            return True
            
        except Exception as e:
            print(f"\n❌ Synchronization failed: {e}")
            return False
        
        finally:
            if self.db_manager.connection and self.db_manager.connection.is_connected():
                self.db_manager.disconnect()
    
    def monitor_csv_files(self):
        """Monitor CSV files for changes and sync automatically"""
        print("👁️  Starting CSV file monitoring...")
        print("Press Ctrl+C to stop monitoring")
        
        try:
            import time
            file_timestamps = {}
            
            # Initialize file timestamps
            for file_type, filename in self.csv_files.items():
                if os.path.exists(filename):
                    file_timestamps[filename] = os.path.getmtime(filename)
            
            while True:
                changes_detected = False
                
                for file_type, filename in self.csv_files.items():
                    if os.path.exists(filename):
                        current_time = os.path.getmtime(filename)
                        
                        if filename not in file_timestamps or current_time > file_timestamps[filename]:
                            print(f"📁 Change detected in {filename}")
                            file_timestamps[filename] = current_time
                            changes_detected = True
                
                if changes_detected:
                    print("🔄 Running incremental sync...")
                    if self.connect_database():
                        try:
                            self.sync_defect_logs()
                            self.sync_inspection_sessions() 
                            self.sync_predictions()
                            print("✅ Incremental sync completed")
                        except Exception as e:
                            print(f"❌ Incremental sync failed: {e}")
                        finally:
                            if self.db_manager.connection and self.db_manager.connection.is_connected():
                                self.db_manager.disconnect()
                
                time.sleep(5)  # Check every 5 seconds
                
        except KeyboardInterrupt:
            print("\n⏹️  File monitoring stopped")

def main():
    """Main function"""
    print("=" * 60)
    print("WelVision CSV Database Integration Tool")
    print("=" * 60)
    
    integrator = CSVDatabaseIntegrator()
    
    if len(sys.argv) > 1:
        if sys.argv[1] == "--monitor":
            integrator.monitor_csv_files()
        elif sys.argv[1] == "--help":
            print_help()
        else:
            print("❌ Unknown argument. Use --help for usage information.")
    else:
        # Run full sync
        integrator.run_full_sync()

def print_help():
    """Print help information"""
    print("""
Usage:
    python csv_database_integration.py           # Run full sync once
    python csv_database_integration.py --monitor # Monitor files and sync automatically
    python csv_database_integration.py --help    # Show this help

Description:
    This script syncs CSV files with MySQL database tables:
    - od_defects_log.csv → od_defect_details table
    - bigface_defects_log.csv → bf_defect_details table
    - od_inspection_sessions.csv → od_inspection_sessions table
    - bf_inspection_sessions.csv → bf_inspection_sessions table
    - od_predictions.csv → od_predictions table
    - bf_predictions.csv → bf_predictions table

Features:
    - Prevents duplicate entries
    - Creates tables if they don't exist
    - Provides detailed logging
    - Can run continuously or on-demand
    """)

if __name__ == "__main__":
    main() 