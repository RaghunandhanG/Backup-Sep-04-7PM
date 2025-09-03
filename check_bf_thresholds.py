#!/usr/bin/env python3
"""
Check database records for Black Head threshold issue
"""

import sys
import os

# Add the current directory to the path
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

try:
    from database import DatabaseManager
    print("✅ Successfully imported DatabaseManager")
except ImportError as e:
    print(f"❌ Import error: {e}")
    sys.exit(1)

def check_bf_thresholds():
    """Check BIGFACE threshold records in database"""
    print("🔍 Checking BIGFACE Threshold Records in Database")
    print("=" * 60)
    
    # Initialize database
    db_manager = DatabaseManager()
    if not db_manager.connect():
        print("❌ Failed to connect to database")
        return False
    
    cursor = db_manager.connection.cursor(dictionary=True)
    
    print("\n📋 Latest 5 BIGFACE threshold records:")
    print("-" * 60)
    
    cursor.execute("""
        SELECT * FROM bf_threshold_history 
        ORDER BY change_timestamp DESC 
        LIMIT 5
    """)
    
    records = cursor.fetchall()
    
    for i, record in enumerate(records, 1):
        print(f"\n{i}. Record ID: {record['id']}")
        print(f"   Model Name: {record['model_name']}")
        print(f"   Employee: {record['employee_id']}")
        print(f"   Defect Thresholds: {record['defect_threshold']}")
        print(f"   Model Threshold: {record['model_threshold']}")
        print(f"   Timestamp: {record['change_timestamp']}")
        
        # Parse the defect threshold string
        defect_str = record['defect_threshold']
        if defect_str:
            print(f"   Parsed Defects:")
            for part in defect_str.split():
                if ':' in part:
                    key, value = part.split(':', 1)
                    print(f"     {key}: {value}")
    
    print(f"\n📊 Testing get_current_thresholds() method:")
    print("-" * 60)
    
    # Test with a specific model
    if records:
        test_model = records[0]['model_name']
        print(f"Testing with model: {test_model}")
        
        loaded_thresholds = db_manager.get_current_thresholds('BIGFACE', test_model)
        if loaded_thresholds:
            print(f"✅ Loaded thresholds: {loaded_thresholds}")
        else:
            print("❌ Failed to load thresholds")
    
    cursor.close()
    return True

if __name__ == "__main__":
    check_bf_thresholds()
