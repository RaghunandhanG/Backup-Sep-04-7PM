#!/usr/bin/env python3
"""
Database Schema Restructure Script
Executes the schema changes required for the WELVISION database update
"""

import mysql.connector
from mysql.connector import Error
from config import DB_CONFIG
import sys

class DatabaseSchemaRestructure:
    def __init__(self):
        self.connection = None
        self.cursor = None
    
    def connect(self):
        """Connect to MySQL database"""
        try:
            self.connection = mysql.connector.connect(
                host=DB_CONFIG['HOST'],
                database=DB_CONFIG['DATABASE'],
                user=DB_CONFIG['USER'],
                password=DB_CONFIG['PASSWORD'],
                port=DB_CONFIG['PORT']
            )
            
            if self.connection.is_connected():
                self.cursor = self.connection.cursor()
                db_info = self.connection.get_server_info()
                print(f"✅ Connected to MySQL Server version {db_info}")
                return True
            else:
                print("❌ Failed to connect to MySQL database")
                return False
                
        except Error as e:
            print(f"❌ Database connection error: {e}")
            return False
    
    def execute_sql(self, sql_statement, description=""):
        """Execute a single SQL statement"""
        try:
            if description:
                print(f"🔄 {description}")
            
            self.cursor.execute(sql_statement)
            self.connection.commit()
            
            if description:
                print(f"✅ {description} - completed")
            
            return True
            
        except Error as e:
            print(f"❌ Error executing SQL: {e}")
            print(f"   Statement: {sql_statement}")
            return False
    
    def run_restructure(self):
        """Execute all schema restructure operations"""
        print("🚀 Starting Database Schema Restructure")
        print("=" * 50)
        
        if not self.connect():
            return False
        
        # SECTION A: TABLE DELETIONS
        print("\n📋 SECTION A: TABLE DELETIONS")
        table_deletions = [
            ("DROP TABLE IF EXISTS bf_report", "Removing bf_report table"),
            ("DROP TABLE IF EXISTS od_report", "Removing od_report table"),
            ("DROP TABLE IF EXISTS overall_report", "Removing overall_report table"),
            ("DROP TABLE IF EXISTS roller_specifications", "Removing roller_specifications table")
        ]
        
        for sql, desc in table_deletions:
            if not self.execute_sql(sql, desc):
                print(f"⚠️ Warning: Failed to execute {desc}")
        
        # SECTION B: BF_DEFECT_DETAILS SCHEMA UPDATE
        print("\n📋 SECTION B: BF_DEFECT_DETAILS SCHEMA UPDATE")
        
        # Create table if not exists
        bf_defect_table = """
        CREATE TABLE IF NOT EXISTS bf_defect_details (
            id INT AUTO_INCREMENT PRIMARY KEY,
            session_id VARCHAR(100),
            frame_id VARCHAR(100),
            timestamp DATETIME DEFAULT CURRENT_TIMESTAMP,
            employee_id VARCHAR(20),
            roller_type VARCHAR(50),
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP
        )
        """
        self.execute_sql(bf_defect_table, "Creating bf_defect_details table")
        
        # Add new columns
        bf_new_columns = [
            ("ALTER TABLE bf_defect_details ADD COLUMN IF NOT EXISTS rust_count INT DEFAULT 0", "Adding rust_count column"),
            ("ALTER TABLE bf_defect_details ADD COLUMN IF NOT EXISTS dent_count INT DEFAULT 0", "Adding dent_count column"),
            ("ALTER TABLE bf_defect_details ADD COLUMN IF NOT EXISTS damage_count INT DEFAULT 0", "Adding damage_count column"),
            ("ALTER TABLE bf_defect_details ADD COLUMN IF NOT EXISTS high_head_count INT DEFAULT 0", "Adding high_head_count column"),
            ("ALTER TABLE bf_defect_details ADD COLUMN IF NOT EXISTS low_head_count INT DEFAULT 0", "Adding low_head_count column"),
            ("ALTER TABLE bf_defect_details ADD COLUMN IF NOT EXISTS roller_count INT DEFAULT 0", "Adding roller_count column"),
            ("ALTER TABLE bf_defect_details ADD COLUMN IF NOT EXISTS total_defect INT DEFAULT 0", "Adding total_defect column"),
            ("ALTER TABLE bf_defect_details ADD COLUMN IF NOT EXISTS defect_names_json TEXT", "Adding defect_names_json column")
        ]
        
        for sql, desc in bf_new_columns:
            # Use a more compatible ALTER TABLE syntax for MySQL
            try:
                # First check if column exists
                column_name = sql.split('ADD COLUMN IF NOT EXISTS ')[1].split(' ')[0]
                check_column = f"SHOW COLUMNS FROM bf_defect_details LIKE '{column_name}'"
                self.cursor.execute(check_column)
                if not self.cursor.fetchone():
                    # Column doesn't exist, add it
                    add_column_sql = sql.replace('ADD COLUMN IF NOT EXISTS ', 'ADD COLUMN ')
                    self.execute_sql(add_column_sql, desc)
                else:
                    print(f"✅ {desc} - already exists")
            except Error as e:
                print(f"⚠️ Warning: {desc} - {e}")
        
        # SECTION C: ROLLER_INFORMATIONS SCHEMA UPDATE
        print("\n📋 SECTION C: ROLLER_INFORMATIONS SCHEMA UPDATE")
        
        # Add new columns to roller_informations
        roller_new_columns = [
            ("ALTER TABLE roller_informations ADD COLUMN outer_diameter FLOAT DEFAULT 0", "Adding outer_diameter column"),
            ("ALTER TABLE roller_informations ADD COLUMN dimple_diameter FLOAT DEFAULT 0", "Adding dimple_diameter column"),
            ("ALTER TABLE roller_informations ADD COLUMN small_diameter FLOAT DEFAULT 0", "Adding small_diameter column")
        ]
        
        for sql, desc in roller_new_columns:
            try:
                # Check if column exists first
                column_name = sql.split('ADD COLUMN ')[1].split(' ')[0]
                check_column = f"SHOW COLUMNS FROM roller_informations LIKE '{column_name}'"
                self.cursor.execute(check_column)
                if not self.cursor.fetchone():
                    self.execute_sql(sql, desc)
                else:
                    print(f"✅ {desc} - already exists")
            except Error as e:
                print(f"⚠️ Warning: {desc} - {e}")
        
        # Remove old columns from roller_informations
        roller_remove_columns = [
            ("ALTER TABLE roller_informations DROP COLUMN thickness", "Removing thickness column"),
            ("ALTER TABLE roller_informations DROP COLUMN status", "Removing status column"),
            ("ALTER TABLE roller_informations DROP COLUMN min_head", "Removing min_head column"),
            ("ALTER TABLE roller_informations DROP COLUMN max_head", "Removing max_head column")
        ]
        
        for sql, desc in roller_remove_columns:
            try:
                # Check if column exists first
                column_name = sql.split('DROP COLUMN ')[1]
                check_column = f"SHOW COLUMNS FROM roller_informations LIKE '{column_name}'"
                self.cursor.execute(check_column)
                if self.cursor.fetchone():
                    self.execute_sql(sql, desc)
                else:
                    print(f"✅ {desc} - column doesn't exist")
            except Error as e:
                print(f"⚠️ Warning: {desc} - {e}")
        
        # SECTION D: CREATE OD_DEFECT_DETAILS TABLE
        print("\n📋 SECTION D: CREATE OD_DEFECT_DETAILS TABLE")
        
        od_defect_table = """
        CREATE TABLE IF NOT EXISTS od_defect_details (
            id INT AUTO_INCREMENT PRIMARY KEY,
            session_id VARCHAR(100),
            frame_id VARCHAR(100),
            timestamp DATETIME DEFAULT CURRENT_TIMESTAMP,
            employee_id VARCHAR(20),
            roller_type VARCHAR(50),
            rust_count INT DEFAULT 0,
            dent_count INT DEFAULT 0,
            damage_count INT DEFAULT 0,
            spherical_mark_count INT DEFAULT 0,
            flat_line_count INT DEFAULT 0,
            damage_on_end_count INT DEFAULT 0,
            roller_count INT DEFAULT 0,
            total_defect INT DEFAULT 0,
            defect_names_json TEXT,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP
        )
        """
        self.execute_sql(od_defect_table, "Creating od_defect_details table")
        
        # SECTION E: ADD INDEXES
        print("\n📋 SECTION E: ADD INDEXES")
        
        indexes = [
            ("CREATE INDEX IF NOT EXISTS idx_bf_defect_session ON bf_defect_details(session_id)", "Adding BF defect session index"),
            ("CREATE INDEX IF NOT EXISTS idx_bf_defect_timestamp ON bf_defect_details(timestamp)", "Adding BF defect timestamp index"),
            ("CREATE INDEX IF NOT EXISTS idx_bf_defect_employee ON bf_defect_details(employee_id)", "Adding BF defect employee index"),
            ("CREATE INDEX IF NOT EXISTS idx_od_defect_session ON od_defect_details(session_id)", "Adding OD defect session index"),
            ("CREATE INDEX IF NOT EXISTS idx_od_defect_timestamp ON od_defect_details(timestamp)", "Adding OD defect timestamp index"),
            ("CREATE INDEX IF NOT EXISTS idx_od_defect_employee ON od_defect_details(employee_id)", "Adding OD defect employee index")
        ]
        
        for sql, desc in indexes:
            try:
                # MySQL may not support IF NOT EXISTS for indexes, so we'll use a different approach
                index_name = sql.split('IF NOT EXISTS ')[1].split(' ON ')[0]
                table_name = sql.split(' ON ')[1].split('(')[0]
                
                # Check if index exists
                check_index = f"SHOW INDEX FROM {table_name} WHERE Key_name = '{index_name}'"
                self.cursor.execute(check_index)
                if not self.cursor.fetchone():
                    # Index doesn't exist, create it
                    create_index_sql = sql.replace('IF NOT EXISTS ', '')
                    self.execute_sql(create_index_sql, desc)
                else:
                    print(f"✅ {desc} - already exists")
            except Error as e:
                print(f"⚠️ Warning: {desc} - {e}")
        
        # SECTION F: DATA VALIDATION
        print("\n📋 SECTION F: DATA VALIDATION")
        
        # Update NULL values in bf_defect_details
        bf_update_nulls = """
        UPDATE bf_defect_details SET 
            rust_count = COALESCE(rust_count, 0),
            dent_count = COALESCE(dent_count, 0),
            damage_count = COALESCE(damage_count, 0),
            high_head_count = COALESCE(high_head_count, 0),
            low_head_count = COALESCE(low_head_count, 0),
            roller_count = COALESCE(roller_count, 0),
            total_defect = COALESCE(total_defect, 0)
        WHERE rust_count IS NULL OR dent_count IS NULL OR damage_count IS NULL 
           OR high_head_count IS NULL OR low_head_count IS NULL OR roller_count IS NULL 
           OR total_defect IS NULL
        """
        self.execute_sql(bf_update_nulls, "Updating NULL values in bf_defect_details")
        
        # Update NULL values in od_defect_details
        od_update_nulls = """
        UPDATE od_defect_details SET 
            rust_count = COALESCE(rust_count, 0),
            dent_count = COALESCE(dent_count, 0),
            damage_count = COALESCE(damage_count, 0),
            spherical_mark_count = COALESCE(spherical_mark_count, 0),
            flat_line_count = COALESCE(flat_line_count, 0),
            damage_on_end_count = COALESCE(damage_on_end_count, 0),
            roller_count = COALESCE(roller_count, 0),
            total_defect = COALESCE(total_defect, 0)
        WHERE rust_count IS NULL OR dent_count IS NULL OR damage_count IS NULL 
           OR spherical_mark_count IS NULL OR flat_line_count IS NULL 
           OR damage_on_end_count IS NULL OR roller_count IS NULL OR total_defect IS NULL
        """
        self.execute_sql(od_update_nulls, "Updating NULL values in od_defect_details")
        
        # Update NULL values in roller_informations
        roller_update_nulls = """
        UPDATE roller_informations SET 
            outer_diameter = COALESCE(outer_diameter, 0),
            dimple_diameter = COALESCE(dimple_diameter, 0),
            small_diameter = COALESCE(small_diameter, 0)
        WHERE outer_diameter IS NULL OR dimple_diameter IS NULL OR small_diameter IS NULL
        """
        self.execute_sql(roller_update_nulls, "Updating NULL values in roller_informations")
        
        # SECTION G: LOG_BIGFACE_STATUS SCHEMA STANDARDIZATION
        print("\n📋 SECTION G: LOG_BIGFACE_STATUS SCHEMA STANDARDIZATION")

        # Desired column definitions (excluding the auto-increment id)
        log_bf_columns = {
            'roller_id': 'INT NOT NULL',
            'defect_status': 'VARCHAR(50) NOT NULL',
            'plc_status': 'VARCHAR(50) NOT NULL',
            'inspection_timestamp': 'TIMESTAMP DEFAULT CURRENT_TIMESTAMP',
            'rust_count': 'INT DEFAULT 0',
            'dent_count': 'INT DEFAULT 0',
            'damage_count': 'INT DEFAULT 0',
            'high_head_count': 'INT DEFAULT 0',
            'low_head_count': 'INT DEFAULT 0',
            'roller_count': 'INT DEFAULT 0',
            'total_defect': 'INT DEFAULT 0',
            'defect_names_json': 'TEXT'
        }

        # 1) Create table if it does not exist with the full schema
        log_bf_table_sql = (
            "CREATE TABLE IF NOT EXISTS log_bigface_status ("
            " id INT AUTO_INCREMENT PRIMARY KEY,"
            + ", ".join([f" {col} {definition}" for col, definition in log_bf_columns.items()]) + ","
            " INDEX idx_lbf_roller_id (roller_id),"
            " INDEX idx_lbf_defect_status (defect_status),"
            " INDEX idx_lbf_inspection_timestamp (inspection_timestamp)"
            ")"
        )
        self.execute_sql(log_bf_table_sql, "Creating log_bigface_status table (if missing)")

        # 2) Ensure each required column exists (add if missing)
        try:
            self.cursor.execute("DESCRIBE log_bigface_status")
            current_cols = {row[0] for row in self.cursor.fetchall()}

            for col, definition in log_bf_columns.items():
                if col not in current_cols:
                    add_sql = f"ALTER TABLE log_bigface_status ADD COLUMN {col} {definition}"
                    self.execute_sql(add_sql, f"Adding {col} column to log_bigface_status")
        except Error as e:
            print(f"⚠️  Warning: Error checking/adding columns in log_bigface_status - {e}")

        # 3) Drop any extra columns not in the approved list (except id)
        try:
            self.cursor.execute("DESCRIBE log_bigface_status")
            current_cols = [row[0] for row in self.cursor.fetchall()]
            for col in current_cols:
                if col not in log_bf_columns and col != 'id':
                    drop_sql = f"ALTER TABLE log_bigface_status DROP COLUMN {col}"
                    self.execute_sql(drop_sql, f"Removing outdated column {col} from log_bigface_status")
        except Error as e:
            print(f"⚠️  Warning: Error dropping extra columns in log_bigface_status - {e}")

        # 4) Ensure indexes exist
        index_statements = [
            ("idx_lbf_roller_id", "CREATE INDEX idx_lbf_roller_id ON log_bigface_status(roller_id)", "Adding roller_id index to log_bigface_status"),
            ("idx_lbf_defect_status", "CREATE INDEX idx_lbf_defect_status ON log_bigface_status(defect_status)", "Adding defect_status index to log_bigface_status"),
            ("idx_lbf_inspection_timestamp", "CREATE INDEX idx_lbf_inspection_timestamp ON log_bigface_status(inspection_timestamp)", "Adding inspection_timestamp index to log_bigface_status")
        ]
        for idx_name, idx_sql, idx_desc in index_statements:
            try:
                self.cursor.execute(f"SHOW INDEX FROM log_bigface_status WHERE Key_name = '{idx_name}'")
                if not self.cursor.fetchone():
                    self.execute_sql(idx_sql, idx_desc)
                else:
                    print(f"✅ {idx_desc} - already exists")
            except Error as e:
                print(f"⚠️  Warning: {idx_desc} - {e}")
        
        # VERIFICATION
        print("\n📋 VERIFICATION")
        self.verify_schema()
        
        print("\n🎉 Database Schema Restructure Completed Successfully!")
        return True
    
    def verify_schema(self):
        """Verify the schema changes were applied correctly"""
        try:
            # Check tables exist
            self.cursor.execute("SHOW TABLES")
            tables = [table[0] for table in self.cursor.fetchall()]
            
            print(f"📊 Tables in database: {len(tables)}")
            
            # Check that deleted tables are gone
            deleted_tables = ['bf_report', 'od_report', 'overall_report', 'roller_specifications']
            for table in deleted_tables:
                if table in tables:
                    print(f"⚠️ Warning: {table} still exists")
                else:
                    print(f"✅ {table} successfully removed")
            
            # Check roller_informations structure
            self.cursor.execute("DESCRIBE roller_informations")
            roller_columns = [col[0] for col in self.cursor.fetchall()]
            
            print(f"📊 roller_informations columns: {roller_columns}")
            
            # Check new columns exist
            new_columns = ['outer_diameter', 'dimple_diameter', 'small_diameter']
            for col in new_columns:
                if col in roller_columns:
                    print(f"✅ {col} column added successfully")
                else:
                    print(f"❌ {col} column not found")
            
            # Check old columns are removed
            old_columns = ['thickness', 'status', 'min_head', 'max_head']
            for col in old_columns:
                if col not in roller_columns:
                    print(f"✅ {col} column removed successfully")
                else:
                    print(f"⚠️ {col} column still exists")
            
            # Check bf_defect_details
            self.cursor.execute("DESCRIBE bf_defect_details")
            bf_columns = [col[0] for col in self.cursor.fetchall()]
            
            print(f"📊 bf_defect_details columns: {bf_columns}")
            
            # Check record counts
            tables_to_check = ['roller_informations', 'bf_defect_details', 'od_defect_details', 
                             'bf_inspection_sessions', 'od_inspection_sessions', 'bf_predictions', 'od_predictions']
            
            for table in tables_to_check:
                if table in tables:
                    self.cursor.execute(f"SELECT COUNT(*) FROM {table}")
                    count = self.cursor.fetchone()[0]
                    print(f"📊 {table}: {count} records")
                else:
                    print(f"⚠️ {table} not found")
                    
        except Error as e:
            print(f"❌ Error in verification: {e}")
    
    def close(self):
        """Close database connection"""
        if self.cursor:
            self.cursor.close()
        if self.connection and self.connection.is_connected():
            self.connection.close()
            print("✅ Database connection closed")

def main():
    """Main execution function"""
    restructure = DatabaseSchemaRestructure()
    
    try:
        success = restructure.run_restructure()
        if success:
            print("\n🎉 Schema restructure completed successfully!")
            sys.exit(0)
        else:
            print("\n❌ Schema restructure failed!")
            sys.exit(1)
    except KeyboardInterrupt:
        print("\n⚠️ Operation interrupted by user")
        sys.exit(1)
    except Exception as e:
        print(f"\n❌ Unexpected error: {e}")
        sys.exit(1)
    finally:
        restructure.close()

if __name__ == "__main__":
    main() 