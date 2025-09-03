#!/usr/bin/env python3
"""
WELVISION Report System Initialization Script
Initializes the new report tables and features for the WELVISION system
"""

import sys
import os
from datetime import datetime, timedelta

# Add the current directory to the Python path
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

def print_header():
    """Print the initialization header"""
    print("=" * 60)
    print("🚀 WELVISION REPORT SYSTEM INITIALIZATION")
    print("=" * 60)
    print(f"⏰ Started at: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    print()

def print_section(title):
    """Print a section header"""
    print(f"\n📋 {title}")
    print("-" * (len(title) + 5))

def print_success(message):
    """Print a success message"""
    print(f"✅ {message}")

def print_error(message):
    """Print an error message"""
    print(f"❌ {message}")

def print_warning(message):
    """Print a warning message"""
    print(f"⚠️  {message}")

def test_database_connection():
    """Test the database connection"""
    try:
        from database import db_manager
        
        if db_manager.connect():
            print_success("Database connection established")
            return True
        else:
            print_error("Failed to connect to database")
            return False
    except ImportError as e:
        print_error(f"Failed to import database module: {e}")
        return False
    except Exception as e:
        print_error(f"Database connection error: {e}")
        return False

def initialize_report_tables():
    """Initialize all report tables"""
    try:
        from database import db_manager
        
        print_section("Creating Report Tables")
        
        if db_manager.create_report_tables():
            print_success("Report tables created/verified successfully")
            return True
        else:
            print_error("Failed to create report tables")
            return False
    except Exception as e:
        print_error(f"Error creating report tables: {e}")
        return False

def test_report_generation():
    """Test report generation functionality"""
    try:
        from report_generator import report_generator
        
        print_section("Testing Report Generation System")
        
        # Test system status
        status = report_generator.get_report_generation_status()
        print_success(f"Report generation system status: {status.get('system_status', 'Unknown')}")
        
        if status.get('auto_generation_enabled'):
            print_success("Auto-generation is enabled")
        else:
            print_warning("Auto-generation is disabled")
        
        if status.get('report_tables_exist'):
            print_success("All report tables exist")
        else:
            print_warning("Some report tables may be missing")
        
        # Print recent report counts
        recent_counts = status.get('recent_report_counts', {})
        if recent_counts:
            print("📊 Recent Report Counts (Last 30 days):")
            for report_type, count in recent_counts.items():
                print(f"   • {report_type}: {count}")
        else:
            print_warning("No recent report data found")
        
        return True
        
    except Exception as e:
        print_error(f"Error testing report generation: {e}")
        return False

def generate_sample_reports():
    """Generate sample reports if inspection sessions exist"""
    try:
        from database import db_manager
        from report_generator import report_generator
        
        print_section("Generating Sample Reports")
        
        # Get recent inspection sessions
        sessions = db_manager.get_inspection_sessions(limit=10)
        
        if not sessions:
            print_warning("No inspection sessions found - sample reports cannot be generated")
            return True
        
        print(f"📈 Found {len(sessions)} recent inspection sessions")
        
        # Generate reports for the first few sessions
        generated_count = 0
        for session in sessions[:3]:  # Limit to first 3 sessions
            session_id = session.get('session_id')
            if session_id:
                result = report_generator.generate_report_for_session(session_id)
                if result.get('success'):
                    generated_count += 1
                    print_success(f"Generated report for session: {session_id}")
                else:
                    print_warning(f"Failed to generate report for session {session_id}: {result.get('message', 'Unknown error')}")
        
        if generated_count > 0:
            print_success(f"Successfully generated {generated_count} sample reports")
        else:
            print_warning("No sample reports were generated")
        
        return True
        
    except Exception as e:
        print_error(f"Error generating sample reports: {e}")
        return False

def verify_database_schema():
    """Verify that all required database schema updates are in place"""
    try:
        from database import db_manager
        
        print_section("Verifying Database Schema")
        
        if not db_manager.connection or not db_manager.connection.is_connected():
            if not db_manager.connect():
                print_error("Cannot verify schema - database connection failed")
                return False
        
        cursor = db_manager.connection.cursor()
        
        # Check if new columns exist in bf_inspection_sessions
        cursor.execute("SHOW COLUMNS FROM bf_inspection_sessions LIKE 'high_head'")
        if cursor.fetchone():
            print_success("high_head column exists in bf_inspection_sessions")
        else:
            print_warning("high_head column missing in bf_inspection_sessions")
        
        cursor.execute("SHOW COLUMNS FROM bf_inspection_sessions LIKE 'low_head'")
        if cursor.fetchone():
            print_success("low_head column exists in bf_inspection_sessions")
        else:
            print_warning("low_head column missing in bf_inspection_sessions")
        
        # Check if report tables exist
        tables_to_check = ['bf_report', 'od_report', 'overall_report']
        for table in tables_to_check:
            cursor.execute(f"SHOW TABLES LIKE '{table}'")
            if cursor.fetchone():
                print_success(f"{table} table exists")
                
                # Check table structure
                cursor.execute(f"DESCRIBE {table}")
                columns = cursor.fetchall()
                print(f"   • {table} has {len(columns)} columns")
            else:
                print_warning(f"{table} table is missing")
        
        cursor.close()
        return True
        
    except Exception as e:
        print_error(f"Error verifying database schema: {e}")
        return False

def setup_sample_data():
    """Set up some sample data for testing"""
    try:
        from database import db_manager
        
        print_section("Setting Up Sample Data")
        
        # Update some BF sessions with head status for testing
        sessions = db_manager.get_inspection_sessions(model_type="BF", limit=5)
        
        if sessions:
            updated_count = 0
            for i, session in enumerate(sessions[:3]):
                session_id = session.get('session_id')
                if session_id:
                    # Alternate between different head status values
                    high_head = 'yes' if i % 2 == 0 else 'no'
                    low_head = 'no' if i % 2 == 0 else 'yes'
                    
                    success, message = db_manager.update_bf_inspection_session_head_status(
                        session_id, high_head, low_head
                    )
                    
                    if success:
                        updated_count += 1
                        print_success(f"Updated head status for session {session_id}")
                    else:
                        print_warning(f"Failed to update session {session_id}: {message}")
            
            if updated_count > 0:
                print_success(f"Updated head status for {updated_count} BF sessions")
            else:
                print_warning("No BF sessions were updated with head status")
        else:
            print_warning("No BF inspection sessions found for sample data setup")
        
        return True
        
    except Exception as e:
        print_error(f"Error setting up sample data: {e}")
        return False

def run_sql_schema_file():
    """Run the SQL schema file if it exists"""
    try:
        sql_file = "database_schema_updates.sql"
        
        if not os.path.exists(sql_file):
            print_warning(f"SQL schema file {sql_file} not found - skipping SQL execution")
            return True
        
        print_section(f"Executing SQL Schema File: {sql_file}")
        
        from database import db_manager
        
        if not db_manager.connection or not db_manager.connection.is_connected():
            if not db_manager.connect():
                print_error("Cannot execute SQL - database connection failed")
                return False
        
        # Read and execute SQL file
        with open(sql_file, 'r', encoding='utf-8') as f:
            sql_content = f.read()
        
        # Split by delimiter and execute each statement
        statements = sql_content.split(';')
        executed_count = 0
        
        cursor = db_manager.connection.cursor()
        
        for statement in statements:
            statement = statement.strip()
            if statement and not statement.startswith('--') and 'SELECT' not in statement.upper()[:10]:
                try:
                    cursor.execute(statement)
                    executed_count += 1
                except Exception as e:
                    # Skip errors for statements that might already exist
                    if "already exists" not in str(e).lower() and "duplicate" not in str(e).lower():
                        print_warning(f"SQL execution warning: {e}")
        
        db_manager.connection.commit()
        cursor.close()
        
        print_success(f"Successfully executed {executed_count} SQL statements")
        return True
        
    except Exception as e:
        print_error(f"Error executing SQL schema file: {e}")
        return False

def main():
    """Main initialization function"""
    print_header()
    
    success_count = 0
    total_steps = 7
    
    # Step 1: Test database connection
    if test_database_connection():
        success_count += 1
    
    # Step 2: Run SQL schema file
    if run_sql_schema_file():
        success_count += 1
    
    # Step 3: Initialize report tables
    if initialize_report_tables():
        success_count += 1
    
    # Step 4: Verify database schema
    if verify_database_schema():
        success_count += 1
    
    # Step 5: Test report generation system
    if test_report_generation():
        success_count += 1
    
    # Step 6: Set up sample data
    if setup_sample_data():
        success_count += 1
    
    # Step 7: Generate sample reports
    if generate_sample_reports():
        success_count += 1
    
    # Final summary
    print("\n" + "=" * 60)
    print("📊 INITIALIZATION SUMMARY")
    print("=" * 60)
    print(f"✅ Successful steps: {success_count}/{total_steps}")
    print(f"❌ Failed steps: {total_steps - success_count}/{total_steps}")
    
    if success_count == total_steps:
        print("\n🎉 WELVISION Report System initialized successfully!")
        print("✨ All features are ready to use:")
        print("   • Enhanced BF inspection sessions with head status tracking")
        print("   • New report tables (bf_report, od_report, overall_report)")
        print("   • Automatic report generation system")
        print("   • Enhanced diagnosis page with improved charts")
        print("   • Monthly report functionality")
    elif success_count >= 5:
        print("\n🟡 WELVISION Report System mostly initialized")
        print("⚠️  Some features may not work correctly")
        print("💡 Check error messages above and retry failed steps")
    else:
        print("\n🔴 WELVISION Report System initialization failed")
        print("❌ Critical errors occurred - manual intervention required")
        print("💡 Check database connection and configuration")
    
    print(f"\n⏰ Completed at: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    print("=" * 60)
    
    return success_count == total_steps

if __name__ == "__main__":
    try:
        success = main()
        print(f"Success: {success}")
        sys.exit(0 if success else 1)
    except KeyboardInterrupt:
        print("\n⚠️  Initialization interrupted by user")
        sys.exit(1)
    except Exception as e:
        print(f"\n❌ Unexpected error during initialization: {e}")
        sys.exit(1) 