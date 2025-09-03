#!/usr/bin/env python3
"""
Test script to verify the last_logout column functionality
"""

from database import DatabaseManager
from password_manager import PasswordManager
from datetime import datetime

def test_last_logout_column():
    """Test the last_logout column functionality"""
    print("🧪 Testing last_logout column functionality...")
    
    # Test with DatabaseManager
    print("\n1. Testing DatabaseManager...")
    db_manager = DatabaseManager()
    
    if not db_manager.connect():
        print("❌ Failed to connect to database")
        return False
    
    # Check if column exists
    try:
        cursor = db_manager.connection.cursor()
        cursor.execute("SHOW COLUMNS FROM users LIKE 'last_logout'")
        result = cursor.fetchone()
        
        if result:
            print("✅ last_logout column exists in users table")
            print(f"   Column details: {result}")
        else:
            print("❌ last_logout column NOT found in users table")
            return False
            
        # Test updating last_logout
        print("\n2. Testing update_last_logout method...")
        
        # Get a test user
        cursor.execute("SELECT employee_id FROM users LIMIT 1")
        user_result = cursor.fetchone()
        
        if user_result:
            test_employee_id = user_result[0]
            print(f"   Using test user: {test_employee_id}")
            
            # Test the update method
            db_manager.update_last_logout(test_employee_id)
            
            # Verify the update worked
            cursor.execute("SELECT last_logout FROM users WHERE employee_id = %s", (test_employee_id,))
            logout_result = cursor.fetchone()
            
            if logout_result and logout_result[0]:
                print(f"✅ last_logout updated successfully: {logout_result[0]}")
            else:
                print("❌ Failed to update last_logout")
                return False
        else:
            print("⚠️  No test users found in database")
            
        cursor.close()
        
    except Exception as e:
        print(f"❌ Error testing DatabaseManager: {e}")
        return False
    
    # Test with PasswordManager
    print("\n3. Testing PasswordManager...")
    password_manager = PasswordManager()
    
    try:
        if user_result:
            # Test the update method
            password_manager.update_last_logout(test_employee_id)
            print(f"✅ PasswordManager update_last_logout worked for {test_employee_id}")
        else:
            print("⚠️  No test users found for PasswordManager test")
            
    except Exception as e:
        print(f"❌ Error testing PasswordManager: {e}")
        return False
    
    # Test database schema
    print("\n4. Testing database schema...")
    try:
        cursor = db_manager.connection.cursor()
        cursor.execute("DESCRIBE users")
        columns = cursor.fetchall()
        
        last_logout_found = False
        for column in columns:
            if column[0] == 'last_logout':
                last_logout_found = True
                print(f"✅ last_logout column schema: {column}")
                break
        
        if not last_logout_found:
            print("❌ last_logout column not found in table schema")
            return False
            
        cursor.close()
        
    except Exception as e:
        print(f"❌ Error checking database schema: {e}")
        return False
    
    db_manager.disconnect()
    
    print("\n🎉 All tests passed! last_logout column is working correctly.")
    return True

def show_user_table_structure():
    """Show the current structure of the users table"""
    print("\n📋 Current users table structure:")
    
    db_manager = DatabaseManager()
    if not db_manager.connect():
        print("❌ Failed to connect to database")
        return
    
    try:
        cursor = db_manager.connection.cursor()
        cursor.execute("DESCRIBE users")
        columns = cursor.fetchall()
        
        print("\nColumn Name | Data Type | Null | Key | Default | Extra")
        print("-" * 60)
        for column in columns:
            print(f"{column[0]:<12} | {column[1]:<10} | {column[2]:<4} | {column[3]:<3} | {column[4] or 'NULL':<7} | {column[5] or ''}")
        
        cursor.close()
        
    except Exception as e:
        print(f"❌ Error showing table structure: {e}")
    
    db_manager.disconnect()

def show_sample_user_data():
    """Show sample user data including last_login and last_logout"""
    print("\n👥 Sample user data:")
    
    db_manager = DatabaseManager()
    if not db_manager.connect():
        print("❌ Failed to connect to database")
        return
    
    try:
        cursor = db_manager.connection.cursor()
        cursor.execute("""
            SELECT employee_id, email, role, last_login, last_logout, created_at 
            FROM users 
            ORDER BY created_at DESC 
            LIMIT 5
        """)
        users = cursor.fetchall()
        
        if users:
            print("\nEmployee ID | Email | Role | Last Login | Last Logout | Created At")
            print("-" * 80)
            for user in users:
                print(f"{user[0]:<12} | {user[1]:<20} | {user[2]:<10} | {user[3] or 'Never':<19} | {user[4] or 'Never':<19} | {user[5]}")
        else:
            print("No users found in database")
            
        cursor.close()
        
    except Exception as e:
        print(f"❌ Error showing user data: {e}")
    
    db_manager.disconnect()

if __name__ == "__main__":
    print("=" * 60)
    print("WelVision Database - last_logout Column Test")
    print("=" * 60)
    
    # Show current table structure
    show_user_table_structure()
    
    # Run functionality tests
    success = test_last_logout_column()
    
    # Show sample data
    show_sample_user_data()
    
    print("\n" + "=" * 60)
    if success:
        print("✅ TEST RESULT: All tests passed - last_logout column is working correctly!")
    else:
        print("❌ TEST RESULT: Some tests failed - please check the error messages above")
    print("=" * 60) 