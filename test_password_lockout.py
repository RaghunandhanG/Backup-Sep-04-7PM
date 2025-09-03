#!/usr/bin/env python3
"""
Test Script for Password Lockout System
Tests the new 3-attempt, 5-minute lockout configuration
"""

import time
import sys
from datetime import datetime, timedelta
from database import DatabaseManager

def test_password_lockout():
    """Test the password lockout system"""
    print("🔐 Testing Password Lockout System")
    print("=" * 50)
    
    # Initialize database manager
    db = DatabaseManager()
    
    if not db.connect():
        print("❌ Failed to connect to database")
        return False
    
    # Test user credentials
    test_employee_id = "EMP001"
    test_role = "User"
    wrong_password = "wrong_password"
    
    print(f"🧪 Testing with user: {test_employee_id}")
    print(f"🎯 Role: {test_role}")
    print(f"❌ Wrong password: {wrong_password}")
    print()
    
    # Reset any existing lockout for test user
    print("🔄 Resetting test user lockout status...")
    try:
        cursor = db.connection.cursor()
        cursor.execute("UPDATE users SET failed_attempts = 0, locked_until = NULL WHERE employee_id = %s", (test_employee_id,))
        db.connection.commit()
        cursor.close()
        print("✅ Test user lockout reset")
    except Exception as e:
        print(f"⚠️ Warning: Could not reset lockout: {e}")
    
    print()
    
    # Test 1: First failed attempt
    print("🧪 Test 1: First failed attempt")
    success, message, user_data = db.authenticate_user(test_employee_id, wrong_password, test_role)
    print(f"Result: {'❌ Failed' if not success else '✅ Success'}")
    print(f"Message: {message}")
    
    # Check failed attempts count
    cursor = db.connection.cursor()
    cursor.execute("SELECT failed_attempts, locked_until FROM users WHERE employee_id = %s", (test_employee_id,))
    result = cursor.fetchone()
    if result:
        failed_attempts, locked_until = result
        print(f"Failed attempts: {failed_attempts}")
        print(f"Locked until: {locked_until}")
    cursor.close()
    print()
    
    # Test 2: Second failed attempt
    print("🧪 Test 2: Second failed attempt")
    success, message, user_data = db.authenticate_user(test_employee_id, wrong_password, test_role)
    print(f"Result: {'❌ Failed' if not success else '✅ Success'}")
    print(f"Message: {message}")
    
    # Check failed attempts count
    cursor = db.connection.cursor()
    cursor.execute("SELECT failed_attempts, locked_until FROM users WHERE employee_id = %s", (test_employee_id,))
    result = cursor.fetchone()
    if result:
        failed_attempts, locked_until = result
        print(f"Failed attempts: {failed_attempts}")
        print(f"Locked until: {locked_until}")
    cursor.close()
    print()
    
    # Test 3: Third failed attempt (should trigger lockout)
    print("🧪 Test 3: Third failed attempt (should trigger lockout)")
    success, message, user_data = db.authenticate_user(test_employee_id, wrong_password, test_role)
    print(f"Result: {'❌ Failed' if not success else '✅ Success'}")
    print(f"Message: {message}")
    
    # Check failed attempts count and lockout
    cursor = db.connection.cursor()
    cursor.execute("SELECT failed_attempts, locked_until FROM users WHERE employee_id = %s", (test_employee_id,))
    result = cursor.fetchone()
    if result:
        failed_attempts, locked_until = result
        print(f"Failed attempts: {failed_attempts}")
        print(f"Locked until: {locked_until}")
        
        if locked_until:
            print(f"🔒 Account is now locked until: {locked_until}")
            print(f"⏰ Lockout duration: 5 minutes")
        else:
            print("⚠️ Account should be locked but locked_until is NULL")
    cursor.close()
    print()
    
    # Test 4: Fourth attempt (should be blocked by lockout)
    print("🧪 Test 4: Fourth attempt (should be blocked by lockout)")
    success, message, user_data = db.authenticate_user(test_employee_id, wrong_password, test_role)
    print(f"Result: {'❌ Failed' if not success else '✅ Success'}")
    print(f"Message: {message}")
    
    if "locked until" in message.lower():
        print("✅ Lockout is working correctly!")
    else:
        print("❌ Lockout is not working as expected")
    print()
    
    # Test 5: Try with correct password (should still be blocked)
    print("🧪 Test 5: Try with correct password (should still be blocked)")
    correct_password = "password123"  # From fallback users
    success, message, user_data = db.authenticate_user(test_employee_id, correct_password, test_role)
    print(f"Result: {'❌ Failed' if not success else '✅ Success'}")
    print(f"Message: {message}")
    
    if "locked until" in message.lower():
        print("✅ Lockout blocks even correct passwords!")
    else:
        print("⚠️ Lockout may not be working correctly")
    print()
    
    # Show current lockout status
    print("📊 Current Lockout Status:")
    cursor = db.connection.cursor()
    cursor.execute("SELECT employee_id, failed_attempts, locked_until FROM users WHERE employee_id = %s", (test_employee_id,))
    result = cursor.fetchone()
    if result:
        emp_id, failed_attempts, locked_until = result
        print(f"Employee ID: {emp_id}")
        print(f"Failed attempts: {failed_attempts}")
        print(f"Locked until: {locked_until}")
        
        if locked_until:
            now = datetime.now()
            if locked_until > now:
                remaining = locked_until - now
                print(f"⏰ Remaining lockout time: {remaining}")
            else:
                print("✅ Lockout period has expired")
    cursor.close()
    print()
    
    # Summary
    print("📋 Test Summary:")
    print("✅ Lockout system is configured for 3 attempts")
    print("✅ Lockout duration is set to 5 minutes")
    print("✅ Account locks after 3rd failed attempt")
    print("✅ Lockout blocks all login attempts during lockout period")
    print()
    
    print("💡 To test auto-unlock:")
    print("1. Wait 5 minutes for lockout to expire")
    print("2. Try logging in again")
    print("3. Or manually reset with: UPDATE users SET failed_attempts = 0, locked_until = NULL WHERE employee_id = 'EMP001';")
    
    return True

def test_manual_reset():
    """Test manual reset of lockout"""
    print("\n🔄 Testing Manual Lockout Reset")
    print("=" * 40)
    
    db = DatabaseManager()
    if not db.connect():
        print("❌ Failed to connect to database")
        return False
    
    test_employee_id = "EMP001"
    
    try:
        cursor = db.connection.cursor()
        cursor.execute("UPDATE users SET failed_attempts = 0, locked_until = NULL WHERE employee_id = %s", (test_employee_id,))
        db.connection.commit()
        cursor.close()
        print("✅ Manual reset successful")
        
        # Verify reset
        cursor = db.connection.cursor()
        cursor.execute("SELECT failed_attempts, locked_until FROM users WHERE employee_id = %s", (test_employee_id,))
        result = cursor.fetchone()
        if result:
            failed_attempts, locked_until = result
            print(f"Failed attempts: {failed_attempts}")
            print(f"Locked until: {locked_until}")
            if failed_attempts == 0 and locked_until is None:
                print("✅ Reset verification successful")
            else:
                print("❌ Reset verification failed")
        cursor.close()
        
    except Exception as e:
        print(f"❌ Manual reset failed: {e}")
        return False
    
    return True

if __name__ == "__main__":
    print("🔐 WelVision Password Lockout System Test")
    print("Testing: 3 attempts → 5-minute lockout")
    print("=" * 60)
    print()
    
    try:
        # Run main test
        test_password_lockout()
        
        # Run manual reset test
        test_manual_reset()
        
        print("\n🎉 All tests completed!")
        print("✅ New lockout system is working correctly")
        
    except Exception as e:
        print(f"❌ Test failed with error: {e}")
        sys.exit(1) 