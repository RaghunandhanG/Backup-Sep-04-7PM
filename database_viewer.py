"""
MySQL Database Viewer for WelVision System
Simple tool to view database tables and their contents
"""

import mysql.connector
from mysql.connector import Error
from config import DB_CONFIG
import pandas as pd
from tabulate import tabulate

class DatabaseViewer:
    def __init__(self):
        self.connection = None
    
    def connect(self):
        """Connect to MySQL database"""
        try:
            self.connection = mysql.connector.connect(
                host=DB_CONFIG['HOST'],
                port=DB_CONFIG['PORT'],
                database=DB_CONFIG['DATABASE'],
                user=DB_CONFIG['USER'],
                password=DB_CONFIG['PASSWORD']
            )
            if self.connection.is_connected():
                print("✅ Connected to MySQL database successfully!")
                return True
        except Error as e:
            print(f"❌ Error connecting to MySQL: {e}")
            return False
    
    def show_all_tables(self):
        """Display all tables in the database"""
        if not self.connection or not self.connection.is_connected():
            print("❌ No database connection")
            return
        
        try:
            cursor = self.connection.cursor()
            cursor.execute("SHOW TABLES")
            tables = cursor.fetchall()
            
            print("\n" + "="*60)
            print("📋 DATABASE TABLES")
            print("="*60)
            
            if tables:
                for i, (table_name,) in enumerate(tables, 1):
                    print(f"{i:2d}. {table_name}")
            else:
                print("No tables found in database")
            
            cursor.close()
            return [table[0] for table in tables]
            
        except Error as e:
            print(f"❌ Error fetching tables: {e}")
            return []
    
    def show_table_structure(self, table_name):
        """Show the structure of a specific table"""
        if not self.connection or not self.connection.is_connected():
            print("❌ No database connection")
            return
        
        try:
            cursor = self.connection.cursor()
            cursor.execute(f"DESCRIBE {table_name}")
            columns = cursor.fetchall()
            
            print(f"\n📊 TABLE STRUCTURE: {table_name}")
            print("-" * 80)
            
            headers = ["Field", "Type", "Null", "Key", "Default", "Extra"]
            print(tabulate(columns, headers=headers, tablefmt="grid"))
            
            cursor.close()
            
        except Error as e:
            print(f"❌ Error fetching table structure: {e}")
    
    def show_table_data(self, table_name, limit=10):
        """Show data from a specific table"""
        if not self.connection or not self.connection.is_connected():
            print("❌ No database connection")
            return
        
        try:
            cursor = self.connection.cursor()
            
            # Get row count
            cursor.execute(f"SELECT COUNT(*) FROM {table_name}")
            total_rows = cursor.fetchone()[0]
            
            # Get sample data
            cursor.execute(f"SELECT * FROM {table_name} LIMIT {limit}")
            rows = cursor.fetchall()
            
            # Get column names
            cursor.execute(f"DESCRIBE {table_name}")
            columns = [col[0] for col in cursor.fetchall()]
            
            print(f"\n📊 TABLE DATA: {table_name}")
            print(f"Total rows: {total_rows} | Showing: {len(rows)}")
            print("-" * 100)
            
            if rows:
                print(tabulate(rows, headers=columns, tablefmt="grid", maxcolwidths=20))
            else:
                print("No data found in table")
            
            cursor.close()
            
        except Error as e:
            print(f"❌ Error fetching table data: {e}")
    
    def show_defect_summary(self):
        """Show summary of defect data"""
        if not self.connection or not self.connection.is_connected():
            print("❌ No database connection")
            return
        
        try:
            cursor = self.connection.cursor()
            
            print("\n" + "="*60)
            print("🔍 DEFECT DATA SUMMARY")
            print("="*60)
            
            # OD Defect Details
            cursor.execute("SELECT COUNT(*) FROM od_defect_details")
            od_count = cursor.fetchone()[0]
            print(f"📊 OD Defect Records: {od_count}")
            
            if od_count > 0:
                cursor.execute("""
                    SELECT status, COUNT(*) as count 
                    FROM od_defect_details 
                    GROUP BY status
                """)
                od_status = cursor.fetchall()
                for status, count in od_status:
                    print(f"   └─ {status}: {count}")
                
                # Show defect type counts
                cursor.execute("""
                    SELECT 
                        SUM(rust_count) as rust,
                        SUM(dent_count) as dent, 
                        SUM(damage_count) as damage,
                        SUM(flat_line_count) as flat_line
                    FROM od_defect_details
                """)
                defect_counts = cursor.fetchone()
                print(f"   🔧 Defect Breakdown:")
                print(f"      • Rust: {defect_counts[0] or 0}")
                print(f"      • Dent: {defect_counts[1] or 0}")
                print(f"      • Damage: {defect_counts[2] or 0}")
                print(f"      • Flat Line: {defect_counts[3] or 0}")
            
            # BigFace Defect Details
            cursor.execute("SELECT COUNT(*) FROM bf_defect_details")
            bf_count = cursor.fetchone()[0]
            print(f"\n📊 BigFace Defect Records: {bf_count}")
            
            cursor.close()
            
        except Error as e:
            print(f"❌ Error fetching defect summary: {e}")
    
    def interactive_viewer(self):
        """Interactive database viewer"""
        if not self.connect():
            return
        
        try:
            while True:
                print("\n" + "="*60)
                print("🔍 WelVision Database Viewer")
                print("="*60)
                print("1. Show all tables")
                print("2. View table structure")
                print("3. View table data")
                print("4. Show defect summary")
                print("5. Exit")
                print("-" * 60)
                
                choice = input("Enter your choice (1-5): ").strip()
                
                if choice == '1':
                    self.show_all_tables()
                
                elif choice == '2':
                    tables = self.show_all_tables()
                    if tables:
                        table_choice = input(f"\nEnter table name or number (1-{len(tables)}): ").strip()
                        try:
                            if table_choice.isdigit():
                                table_idx = int(table_choice) - 1
                                if 0 <= table_idx < len(tables):
                                    self.show_table_structure(tables[table_idx])
                                else:
                                    print("❌ Invalid table number")
                            else:
                                if table_choice in tables:
                                    self.show_table_structure(table_choice)
                                else:
                                    print("❌ Table not found")
                        except Exception as e:
                            print(f"❌ Error: {e}")
                
                elif choice == '3':
                    tables = self.show_all_tables()
                    if tables:
                        table_choice = input(f"\nEnter table name or number (1-{len(tables)}): ").strip()
                        limit = input("Number of rows to show (default 10): ").strip()
                        limit = int(limit) if limit.isdigit() else 10
                        
                        try:
                            if table_choice.isdigit():
                                table_idx = int(table_choice) - 1
                                if 0 <= table_idx < len(tables):
                                    self.show_table_data(tables[table_idx], limit)
                                else:
                                    print("❌ Invalid table number")
                            else:
                                if table_choice in tables:
                                    self.show_table_data(table_choice, limit)
                                else:
                                    print("❌ Table not found")
                        except Exception as e:
                            print(f"❌ Error: {e}")
                
                elif choice == '4':
                    self.show_defect_summary()
                
                elif choice == '5':
                    print("👋 Goodbye!")
                    break
                
                else:
                    print("❌ Invalid choice. Please enter 1-5.")
                
                input("\nPress Enter to continue...")
        
        finally:
            if self.connection and self.connection.is_connected():
                self.connection.close()
                print("📴 Database connection closed")

def main():
    """Main function"""
    print("🚀 Starting WelVision Database Viewer...")
    viewer = DatabaseViewer()
    viewer.interactive_viewer()

if __name__ == "__main__":
    main() 