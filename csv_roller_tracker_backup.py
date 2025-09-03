"""
CSV Roller Tracking System
Tracks individual rollers in CSV files during inspection and converts to database on reset
"""

import csv
import os
import json
from datetime import datetime
from typing import Dict, List, Optional, Tuple, Any
from database import db_manager
import pandas as pd
import shutil

class CSVRollerTracker:
    """
    Manages CSV-based roller tracking for BF and OD inspections
    Logs each roller to CSV during inspection and converts to DB on reset
    """
    
    def __init__(self):
        # Use the new folder structure manager for CSV paths
        try:
            from folder_structure_manager import get_tracking_csv_path
            self.bf_csv_file = get_tracking_csv_path('bigface')
            self.od_csv_file = get_tracking_csv_path('od')
            print(f"📁 Using structured CSV paths:")
            print(f"   BF CSV: {self.bf_csv_file}")
            print(f"   OD CSV: {self.od_csv_file}")
        except ImportError:
            # Fallback to original paths if folder structure manager not available
            self.bf_csv_file = "bf_inspection_sessions.csv"
            self.od_csv_file = "od_inspection_sessions.csv"
            print(f"📁 Using fallback CSV paths (folder structure manager not available)")
        
        self.session_start_time = None
        self.current_session_id = None
        self.current_employee_id = None
        self.current_roller_type = None
        
        # Initialize CSV files with headers
        self.initialize_csv_files()
    
    def initialize_csv_files(self):
        """Initialize CSV files with proper headers if they don't exist"""
        try:
            # Only create files if they don't exist (for initial setup)
            # During session start, files will be deleted and recreated
            if not os.path.exists(self.bf_csv_file) or not os.path.exists(self.od_csv_file):
                print("📁 Initializing CSV files for first time...")
                self.create_csv_files_with_headers()
            else:
                print("📁 CSV files already exist, skipping initialization")
                
        except Exception as e:
            print(f"❌ Error initializing CSV files: {e}")
    
    def start_session(self, session_id: str, employee_id: str, roller_type: str):
        """Start a new tracking session - deletes existing CSV files and creates new ones"""
        try:
            self.current_session_id = session_id
            self.current_employee_id = employee_id
            self.current_roller_type = roller_type
            self.session_start_time = datetime.now()
            
            print(f"🔄 CSV Tracking Session Started:")
            print(f"   Session ID: {session_id}")
            print(f"   Employee ID: {employee_id}")
            print(f"   Roller Type: {roller_type}")
            print(f"   Start Time: {self.session_start_time}")
            
            # Delete existing CSV files and create new ones with proper schema
            self.delete_and_recreate_csv_files()
            
        except Exception as e:
            print(f"❌ Error starting CSV tracking session: {e}")
    
    def delete_and_recreate_csv_files(self):
        """Delete existing CSV files and create new ones with the correct schema"""
        try:
            print("🗑️ Deleting existing CSV files and creating new ones...")
            
            # Delete existing CSV files if they exist
            if os.path.exists(self.bf_csv_file):
                os.remove(self.bf_csv_file)
                print(f"🗑️ Deleted existing BF CSV file: {self.bf_csv_file}")
            
            if os.path.exists(self.od_csv_file):
                os.remove(self.od_csv_file)
                print(f"🗑️ Deleted existing OD CSV file: {self.od_csv_file}")
            
            # Create new CSV files with proper headers
            self.create_csv_files_with_headers()
            
            print("✅ CSV files recreated with correct schema")
            
        except Exception as e:
            print(f"❌ Error deleting and recreating CSV files: {e}")
    
    def create_csv_files_with_headers(self):
        """Create CSV files with the specified headers"""
        try:
            # Fixed schema: proper 6 columns for database migration compatibility
            headers = ['employee_id', 'date', 'start_time', 'roller_id', 'roller_type', 'defect_status', 'defects_detected']
            
            # Create BF CSV file
            with open(self.bf_csv_file, 'w', newline='', encoding='utf-8') as file:
                writer = csv.writer(file)
                writer.writerow(headers)
            print(f"✅ Created BF CSV file with headers: {self.bf_csv_file}")
            
            # Create OD CSV file
            with open(self.od_csv_file, 'w', newline='', encoding='utf-8') as file:
                writer = csv.writer(file)
                writer.writerow(headers)
            print(f"✅ Created OD CSV file with headers: {self.od_csv_file}")
            
        except Exception as e:
            print(f"❌ Error creating CSV files with headers: {e}")
    
    def log_bf_roller(self, roller_id: int, defects_detected: List[str], is_defective: bool = None):
        """
        Log a BigFace roller inspection to CSV
        
        Args:
            roller_id: Unique roller identifier
            defects_detected: List of detected defect names
            is_defective: True if defective, False if clean, None to auto-determine
        """
        try:
            if is_defective is None:
                is_defective = len(defects_detected) > 0
            
            defect_status = "DEFECTIVE" if is_defective else "CLEAN"
            
            # Convert defects list to JSON string for CSV storage
            defects_json = json.dumps(defects_detected)
            
            # Simplified row data with only 4 columns
            row_data = [
                self.current_roller_type or "Unknown",
                roller_id,
                defect_status,
                defects_json
            ]
            
            with open(self.bf_csv_file, 'a', newline='', encoding='utf-8') as file:
                writer = csv.writer(file)
                writer.writerow(row_data)
            
            print(f"📝 BF Roller logged to CSV: ID={roller_id}, Status={defect_status}, Defects={defects_detected}")
            
        except Exception as e:
            print(f"❌ Error logging BF roller to CSV: {e}")
    
    def log_od_roller(self, roller_id: int, defects_detected: List[str], is_defective: bool = None):
        """
        Log an OD roller inspection to CSV
        
        Args:
            roller_id: Unique roller identifier  
            defects_detected: List of detected defect names
            is_defective: True if defective, False if clean, None to auto-determine
        """
        try:
            if is_defective is None:
                is_defective = len(defects_detected) > 0
            
            defect_status = "DEFECTIVE" if is_defective else "CLEAN"
            
            # Convert defects list to JSON string for CSV storage
            defects_json = json.dumps(defects_detected)
            
            # Simplified row data with only 4 columns
            row_data = [
                self.current_roller_type or "Unknown",
                roller_id,
                defect_status,
                defects_json
            ]
            
            with open(self.od_csv_file, 'a', newline='', encoding='utf-8') as file:
                writer = csv.writer(file)
                writer.writerow(row_data)
            
            print(f"📝 OD Roller logged to CSV: ID={roller_id}, Status={defect_status}, Defects={defects_detected}")
            
        except Exception as e:
            print(f"❌ Error logging OD roller to CSV: {e}")
    
    def create_database_tables(self):
        """Create the roller tracking tables in the database"""
        try:
            if not db_manager.connection or not db_manager.connection.is_connected():
                if not db_manager.connect():
                    print("❌ Failed to connect to database")
                    return False
            
            cursor = db_manager.connection.cursor()
            
            # Read and execute the table creation SQL
            with open('create_roller_tracking_tables.sql', 'r') as file:
                sql_script = file.read()
            
            # Split and execute each statement
            statements = sql_script.split(';')
            for statement in statements:
                statement = statement.strip()
                if statement and not statement.startswith('--'):
                    cursor.execute(statement)
            
            db_manager.connection.commit()
            cursor.close()
            
            print("✅ Roller tracking tables created successfully")
            return True
            
        except Exception as e:
            print(f"❌ Error creating database tables: {e}")
            return False
    
    def convert_csv_to_database(self):
        """
        Convert all CSV records to database tables and clear CSV files
        This is called when the reset button is clicked
        """
        try:
            print("\n" + "🔄" * 60)
            print("🔄 CONVERTING CSV RECORDS TO DATABASE")
            print("🔄" * 60)
            
            # Ensure database connection and tables exist
            if not db_manager.connect():
                print("❌ Failed to connect to database")
                return False
                
            if not self.create_database_tables():
                print("❌ Failed to create database tables")
                return False
            
            # Check CSV file paths and existence
            print(f"📁 BF CSV Path: {self.bf_csv_file}")
            print(f"📁 OD CSV Path: {self.od_csv_file}")
            print(f"📁 BF CSV Exists: {os.path.exists(self.bf_csv_file)}")
            print(f"📁 OD CSV Exists: {os.path.exists(self.od_csv_file)}")
            
            # Convert BF CSV to database
            bf_count = self.convert_bf_csv_to_db()
            
            # Convert OD CSV to database
            od_count = self.convert_od_csv_to_db()
            
            # Only clear CSV files if conversion was successful (non-negative counts)
            if bf_count >= 0 and od_count >= 0:
                # NOTE: CSV files are NOT deleted - they remain for reference
                # self.clear_csv_files()  # COMMENTED OUT - keep CSV files
                print(f"\n✅ CSV TO DATABASE CONVERSION COMPLETED")
                print(f"   📊 BF Records Processed: {bf_count}")
                print(f"   📊 OD Records Processed: {od_count}")
                print(f"   � CSV files preserved for reference")
                return True
            else:
                print("❌ CSV to database conversion failed")
                return False
                
        except Exception as e:
            print(f"❌ Error in CSV to database conversion: {e}")
            return False
    
    def map_bf_defects_to_columns(self, defects_list: List[str]) -> Dict[str, Any]:
        """
        Map BF defects list to individual boolean columns (1 for true, 0 for false)
        
        Args:
            defects_list: List of detected defect names
            
        Returns:
            Dictionary with boolean flags for each defect type
        """
        mapping = {
            'has_rust': 0,  # Set to 1 if "rust" is present
            'has_dent': 0,  # Set to 1 if "dent" is present
            'has_damage': 0,  # Set to 1 if "damage" is present
            'has_high_head': 0,
            'has_down_head': 0,
            'other_defects': 0  # Set to 1 if any unmatched defects are found
        }
        
        unmatched_defects = []  # Track unmatched defects
        
        for defect in defects_list:
            defect_lower = defect.lower().strip()
            
            if 'rust' in defect_lower:
                mapping['has_rust'] = 1
            elif 'dent' in defect_lower:
                mapping['has_dent'] = 1
            elif 'damage' in defect_lower:
                mapping['has_damage'] = 1
            elif 'high' in defect_lower and 'head' in defect_lower:
                mapping['has_high_head'] = 1
            elif ('down' in defect_lower or 'low' in defect_lower) and 'head' in defect_lower:
                mapping['has_down_head'] = 1
            else:
                # Any defect not matching known categories
                unmatched_defects.append(defect)
        
        if unmatched_defects:  # If there are any unmatched defects, set other_defects to 1
            mapping['other_defects'] = ', '.join(unmatched_defects)
        
        return mapping
    
    def map_od_defects_to_columns(self, defects_list: List[str]) -> Dict[str, Any]:
        """
        Map OD defects list to individual boolean columns (1 for true, 0 for false)
        
        Args:
            defects_list: List of detected defect names
            
        Returns:
            Dictionary with boolean flags for each defect type
        """
        mapping = {
            'has_rust': 0,  # Set to 1 if "rust" is present
            'has_dent': 0,  # Set to 1 if "dent" is present
            'has_damage': 0,  # Set to 1 if "damage" is present
            'has_damage_on_end': 0,
            'has_spherical': 0,
            'other_defects': ''  # Set to 1 if any unmatched defects are found
        }
        
        unmatched_defects = []  # Track unmatched defects
        
        for defect in defects_list:
            defect_lower = defect.lower().strip()
            
            if 'rust' in defect_lower:
                mapping['has_rust'] = 1
            elif 'dent' in defect_lower:
                mapping['has_dent'] = 1
            elif 'damage' in defect_lower:
                if 'end' in defect_lower:
                    mapping['has_damage_on_end'] = 1
                else:
                    mapping['has_damage'] = 1
            elif 'spherical' in defect_lower:
                mapping['has_spherical'] = 1
            else:
                # Any defect not matching known categories
                unmatched_defects.append(defect)
        
        if unmatched_defects:  # If there are any unmatched defects, set other_defects to 1
            mapping['other_defects'] = ', '.join(unmatched_defects)
        
        return mapping
    
    def convert_bf_csv_to_db(self) -> int:
        """Convert BF CSV records to database table with updated columns"""
        try:
            if not os.path.exists(self.bf_csv_file):
                print("⚠️ BF CSV file not found - skipping")
                return 0
            
            df = pd.read_csv(self.bf_csv_file)
            
            if df.empty:
                print("📝 No BF records to convert")
                return 0
            
            if not db_manager.connect():  # Explicitly try to connect
                print("❌ Database connection failed")
                return -1
            
            cursor = db_manager.connection.cursor()
            converted_count = 0
            current_time = datetime.now()  # Use for report_time and report_date
            
            for index, row in df.iterrows():
                try:
                    defects_list = json.loads(row.get('defects_detected', '[]'))
                    defect_mapping = self.map_bf_defects_to_columns(defects_list)
                    print("defect_mapping", defect_mapping)
                    
                    # Insert into bf_roller_tracking table
                    insert_query = """
                    INSERT INTO bf_roller_tracking 
                    (employee_id, report_time, report_date, roller_type, roller_id, 
                     is_defective, has_rust, has_dent, has_damage, has_high_head, 
                     has_down_head, other_defects)
                    VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
                    """
                    values = (
                        self.current_employee_id or "Unknown",
                        current_time.strftime("%H:%M:%S"),  # report_time as time only
                        current_time.strftime("%Y-%m-%d"),  # report_date as date only
                        row.get('roller_type', 'Unknown'),
                        int(row.get('roller_id', 0)) if str(row.get('roller_id', 0)).isdigit() else 0,  # Convert to int safely
                        row.get('defect_status', 'CLEAN') == 'defective',  # Fixed case sensitivity
                        defect_mapping['has_rust'],
                        defect_mapping['has_dent'],
                        defect_mapping['has_damage'],
                        defect_mapping['has_high_head'],
                        defect_mapping['has_down_head'],
                        1 if defect_mapping['other_defects'] else 0  # Convert to boolean
                    )
                    cursor.execute(insert_query, values)
                    converted_count += 1
                    print(f"✅ Inserted BF row {index} successfully")
                except Exception as row_error:
                    print(f"⚠️ Error processing BF row {index}: {row_error} - Skipping row")
                    continue
            
            # Commit the database transaction
            db_manager.connection.commit()
            cursor.close()
            print(f"\n✅ BF CSV TO DB CONVERSION COMPLETED: {converted_count} rows processed and inserted into database")
            return converted_count
        except Exception as e:
            print(f"❌ Error in BF CSV to DB conversion: {e}")
            return -1

    def convert_od_csv_to_db(self) -> int:
        """Convert OD CSV records to database table with updated columns"""
        try:
            if not os.path.exists(self.od_csv_file):
                print("⚠️ OD CSV file not found - skipping")
                return 0
            
            df = pd.read_csv(self.od_csv_file)
            
            if df.empty:
                print("📝 No OD records to convert")
                return 0
            
            if not db_manager.connect():  # Explicitly try to connect
                print("❌ Database connection failed")
                return -1
            
            cursor = db_manager.connection.cursor()
            converted_count = 0
            current_time = datetime.now()  # Use for report_time and report_date
            
            for index, row in df.iterrows():
                try:
                    defects_list = json.loads(row.get('defects_detected', '[]'))
                    defect_mapping = self.map_od_defects_to_columns(defects_list)
                    # Insert into od_roller_tracking table
                    insert_query = """
                    INSERT INTO od_roller_tracking 
                    (employee_id, report_time, report_date, roller_type, roller_id, 
                     is_defective, has_rust, has_dent, has_damage, has_damage_on_end, 
                     has_spherical, other_defects)
                    VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
                    """
                    values = (
                        self.current_employee_id or "Unknown",
                        current_time.strftime("%H:%M:%S"),  # report_time as time only
                        current_time.strftime("%Y-%m-%d"),  # report_date as date only
                        row.get('roller_type', 'Unknown'),
                        int(row.get('roller_id', 0)) if str(row.get('roller_id', 0)).isdigit() else 0,  # Convert to int safely
                        row.get('defect_status', 'CLEAN') == 'defective',  # Fixed case sensitivity
                        defect_mapping['has_rust'],
                        defect_mapping['has_dent'],
                        defect_mapping['has_damage'],
                        defect_mapping['has_damage_on_end'],
                        defect_mapping['has_spherical'],
                        1 if defect_mapping['other_defects'] else 0  # Convert to boolean
                    )
                    cursor.execute(insert_query, values)
                    converted_count += 1
                    print(f"✅ Inserted OD row {index} successfully")
                except Exception as row_error:
                    print(f"⚠️ Error processing OD row {index}: {row_error} - Skipping row")
                    continue
            
            # Commit the database transaction
            db_manager.connection.commit()
            cursor.close()
            print(f"\n✅ OD CSV TO DB CONVERSION COMPLETED: {converted_count} rows processed and inserted into database")
            return converted_count
        except Exception as e:
            print(f"❌ Error in OD CSV to DB conversion: {e}")
            return -1
    
    def clear_csv_files(self):
        """Clear (delete) the CSV files after successful upload"""
        try:
            if os.path.exists(self.bf_csv_file):
                os.remove(self.bf_csv_file)
                print(f"🗑️ BF CSV file deleted: {self.bf_csv_file}")
            if os.path.exists(self.od_csv_file):
                os.remove(self.od_csv_file)
                print(f"🗑️ OD CSV file deleted: {self.od_csv_file}")
            print("✅ CSV files cleared successfully")
        except Exception as e:
            print(f"❌ Error clearing CSV files: {e}")
    
    def get_csv_stats(self) -> Dict[str, int]:
        """Get statistics on CSV records"""
        stats = {'bf_records': 0, 'od_records': 0}
        try:
            if os.path.exists(self.bf_csv_file):
                df_bf = pd.read_csv(self.bf_csv_file)
                stats['bf_records'] = len(df_bf)
            if os.path.exists(self.od_csv_file):
                df_od = pd.read_csv(self.od_csv_file)
                stats['od_records'] = len(df_od)
            return stats
        except Exception as e:
            print(f"❌ Error getting CSV stats: {e}")
            return stats
    
    def display_csv_status(self):
        """Display current CSV status for debugging"""
        stats = self.get_csv_stats()
        print("\n" + "📊" * 30)
        print("📊 CURRENT CSV STATUS")
        print(f"   BF Records: {stats['bf_records']}")
        print(f"   OD Records: {stats['od_records']}")
        print("📊" * 30)
    
    # # Example usage or testing (if needed)
    # if __name__ == "__main__":
    #     tracker = CSVRollerTracker()
        # tracker.start_session("test_session", "test_user", "test_type")
        # tracker.log_bf_roller(1, ["rust", "damage"])
        # tracker.log_od_roller(2, ["dent", "other"])
        # tracker.convert_csv_to_database()

# Add a module-level singleton instance for use throughout the app
csv_tracker = CSVRollerTracker()