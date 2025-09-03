"""
Database Table Creation Script for Roller Tracking
Runs the create_roller_tracking_tables.sql script to set up BF and OD roller tracking tables
"""

from database import db_manager
import os

def create_roller_tracking_tables():
    """Execute the roller tracking table creation SQL script"""
    try:
        print("🔄 Starting roller tracking table creation...")
        
        # Connect to database
        if not db_manager.connect():
            print("❌ Database connection failed")
            return False
        
        print("✅ Database connection established")
        
        # Check if SQL file exists
        sql_file = "create_roller_tracking_tables.sql"
        if not os.path.exists(sql_file):
            print(f"❌ SQL file not found: {sql_file}")
            return False
        
        print(f"📁 Found SQL file: {sql_file}")
        
        # Read SQL file
        with open(sql_file, 'r', encoding='utf-8') as file:
            sql_content = file.read()
        
        print(f"📄 SQL file read successfully ({len(sql_content)} characters)")
        
        # Split into individual statements
        statements = []
        current_statement = ""
        
        for line in sql_content.split('\n'):
            line = line.strip()
            
            # Skip empty lines and comments
            if not line or line.startswith('--'):
                continue
            
            current_statement += line + " "
            
            # If line ends with semicolon, it's the end of a statement
            if line.endswith(';'):
                statements.append(current_statement.strip())
                current_statement = ""
        
        print(f"📝 Found {len(statements)} SQL statements to execute")
        
        # Execute each statement
        cursor = db_manager.connection.cursor()
        
        for i, statement in enumerate(statements, 1):
            try:
                if statement.strip():
                    print(f"🔄 Executing statement {i}/{len(statements)}...")
                    cursor.execute(statement)
                    print(f"✅ Statement {i} executed successfully")
                    
            except Exception as stmt_error:
                print(f"❌ Error executing statement {i}: {stmt_error}")
                print(f"   Statement: {statement[:100]}...")
                # Continue with other statements
                continue
        
        # Commit all changes
        db_manager.connection.commit()
        cursor.close()
        
        print("✅ All SQL statements executed and committed")
        
        # Verify tables were created
        verify_success = verify_table_creation()
        
        if verify_success:
            print("🎉 Roller tracking tables created successfully!")
            return True
        else:
            print("⚠️ Table creation completed but verification failed")
            return False
        
    except Exception as e:
        print(f"❌ Error creating roller tracking tables: {e}")
        return False

def verify_table_creation():
    """Verify that the roller tracking tables were created successfully"""
    try:
        print("\n🔍 Verifying table creation...")
        
        cursor = db_manager.connection.cursor()
        
        # Check if bf_roller_tracking table exists
        cursor.execute("SHOW TABLES LIKE 'bf_roller_tracking'")
        bf_table_exists = cursor.fetchone() is not None
        
        # Check if od_roller_tracking table exists
        cursor.execute("SHOW TABLES LIKE 'od_roller_tracking'")
        od_table_exists = cursor.fetchone() is not None
        
        print(f"📊 BF Roller Tracking table exists: {bf_table_exists}")
        print(f"📊 OD Roller Tracking table exists: {od_table_exists}")
        
        if bf_table_exists and od_table_exists:
            # Get table structures
            print("\n📋 Table structures:")
            
            # BF table structure
            cursor.execute("DESCRIBE bf_roller_tracking")
            bf_columns = cursor.fetchall()
            print(f"\n🔵 BF Roller Tracking table ({len(bf_columns)} columns):")
            for column in bf_columns:
                print(f"   {column[0]} | {column[1]} | {column[2]} | {column[3]}")
            
            # OD table structure
            cursor.execute("DESCRIBE od_roller_tracking")
            od_columns = cursor.fetchall()
            print(f"\n🟠 OD Roller Tracking table ({len(od_columns)} columns):")
            for column in od_columns:
                print(f"   {column[0]} | {column[1]} | {column[2]} | {column[3]}")
            
            cursor.close()
            print("\n✅ Table verification completed successfully")
            return True
        else:
            cursor.close()
            print("\n❌ One or both tables were not created")
            return False
        
    except Exception as e:
        print(f"❌ Error verifying table creation: {e}")
        return False

def show_existing_tables():
    """Show all existing tables in the database"""
    try:
        print("\n📊 Showing all tables in database...")
        
        cursor = db_manager.connection.cursor()
        cursor.execute("SHOW TABLES")
        tables = cursor.fetchall()
        
        print(f"Found {len(tables)} tables:")
        for i, table in enumerate(tables, 1):
            print(f"   {i}. {table[0]}")
        
        cursor.close()
        
    except Exception as e:
        print(f"❌ Error showing existing tables: {e}")

def main():
    """Main function to run table creation"""
    print("=" * 80)
    print("🚀 ROLLER TRACKING TABLES CREATION")
    print("=" * 80)
    
    try:
        # Show existing tables first
        show_existing_tables()
        
        # Create roller tracking tables
        success = create_roller_tracking_tables()
        
        if success:
            print("\n🎉 SUCCESS: Roller tracking tables are ready!")
            print("✅ You can now use the CSV roller tracker system")
            print("📝 Next steps:")
            print("   1. Start an inspection session")
            print("   2. Log rollers to CSV during inspection")
            print("   3. Click Reset button to convert CSV to database")
        else:
            print("\n❌ FAILURE: Table creation encountered errors")
            print("🔧 Please check the error messages above and:")
            print("   1. Verify database connection settings")
            print("   2. Ensure you have proper database permissions")
            print("   3. Check that the SQL file is present and readable")
        
        print("\n" + "=" * 80)
        
    except Exception as e:
        print(f"❌ Critical error in main function: {e}")

if __name__ == "__main__":
    main() 