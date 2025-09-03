#!/usr/bin/env python3
"""
Simple test for just the get_thresholds function
"""

import sys
import os
import mysql.connector
import json

# Add the current directory to the path
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

def test_simple_threshold_function():
    """Simple test of get_thresholds function"""
    print("🧪 Simple Threshold Function Test")
    print("=" * 50)
    
    try:
        # Test database connection first
        print("Testing database connection...")
        conn = mysql.connector.connect(
            host='localhost',
            user='root',
            password='welvision@123',
            database='welvision_db'
        )
        cursor = conn.cursor()
        cursor.execute("SELECT 1")
        result = cursor.fetchone()
        cursor.close()
        conn.close()
        print("✅ Database connection successful")
        
        # Now test the function
        from backend import get_thresholds
        print("✅ Function import successful")
        
        # Test BIGFACE
        print("\n🔍 Testing BIGFACE thresholds...")
        bf_result = get_thresholds("BIGFACE")
        print(f"Result: {bf_result}")
        
        return True
        
    except Exception as e:
        print(f"❌ Error: {e}")
        import traceback
        traceback.print_exc()
        return False

if __name__ == "__main__":
    test_simple_threshold_function()
