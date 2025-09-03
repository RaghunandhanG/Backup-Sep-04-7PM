#!/usr/bin/env python3
"""
Test script to verify User Management CRUD operations are working
"""

import sys
import os

# Add the current directory to Python path
sys.path.insert(0, os.path.dirname(__file__))

def test_crud_operations():
    """Test all CRUD operations"""
    print("🧪 Testing User Management CRUD Operations")
    print("=" * 50)
    
    try:
        from password_manager import password_manager
        
        # Test 1: Create User
        print("\n1. Testing CREATE operation...")
        test_employee_id = "TEST001"
        test_email = "test@example.com"
        test_password = "abc"  # Short password to test no validation
        test_role = "Operator"  # Using correct role
        
        # Clean up first
        password_manager.delete_user(test_employee_id)
        
        success, message = password_manager.create_user(
            employee_id=test_employee_id,
            email=test_email,
            password=test_password,
            role=test_role
        )
        
        if success:
            print(f"✅ CREATE: {message}")
        else:
            print(f"❌ CREATE failed: {message}")
            return False
        
        # Test 2: Read Users
        print("\n2. Testing READ operation...")
        users = password_manager.get_all_users()
        if users:
            print(f"✅ READ: Found {len(users)} users")
            for user in users:
                emp_id, email, role, created_at, is_active = user
                print(f"   - {emp_id} ({role}) - {email}")
        else:
            print("❌ READ: No users found")
            return False
        
        # Test 3: Update User
        print("\n3. Testing UPDATE operation...")
        new_email = "updated@example.com"
        new_role = "Admin"
        
        success, message = password_manager.update_user(
            employee_id=test_employee_id,
            email=new_email,
            role=new_role,
            is_active=True
        )
        
        if success:
            print(f"✅ UPDATE: {message}")
        else:
            print(f"❌ UPDATE failed: {message}")
            return False
        
        # Test 4: Authentication (verify password works)
        print("\n4. Testing AUTHENTICATION...")
        success, message = password_manager.authenticate_user(
            employee_id=test_employee_id,
            password=test_password,
            role=new_role
        )
        
        if success:
            print(f"✅ AUTHENTICATION: {message}")
        else:
            print(f"❌ AUTHENTICATION failed: {message}")
            return False
        
        # Test 5: Delete User
        print("\n5. Testing DELETE operation...")
        success, message = password_manager.delete_user(test_employee_id)
        
        if success:
            print(f"✅ DELETE: {message}")
        else:
            print(f"❌ DELETE failed: {message}")
            return False
        
        print("\n🎉 All CRUD operations completed successfully!")
        print("\n📋 Summary of fixes:")
        print("   - Removed 6-character minimum password requirement")
        print("   - Fixed role values to match database schema (Operator, Admin, Super Admin)")
        print("   - All CRUD operations are now working correctly")
        
        return True
        
    except Exception as e:
        print(f"💥 Error during testing: {e}")
        return False

if __name__ == "__main__":
    test_crud_operations()
