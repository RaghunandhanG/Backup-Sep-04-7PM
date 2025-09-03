#!/usr/bin/env python3
"""
Test the fixed backend migration functions
"""

import os
import sys

# Add the current directory to Python path to import backend
sys.path.insert(0, os.getcwd())

def test_fixed_backend():
    """
    Test the fixed backend functions
    """
    print("🔧 TESTING FIXED BACKEND MIGRATION")
    print("=" * 50)
    
    # Mock shared_data
    shared_data = {
        'employee_id': 'nbc'
    }
    
    try:
        # Import the fixed backend function
        from backend import update_roller_tracking_to_database
        
        # Call the function that the reset button uses
        result = update_roller_tracking_to_database(shared_data)
        
        if result:
            print("🎉 SUCCESS: Backend migration completed!")
        else:
            print("❌ FAILURE: Backend migration failed")
        
        return result
        
    except Exception as e:
        print(f"❌ Error: {e}")
        import traceback
        traceback.print_exc()
        return False

if __name__ == "__main__":
    test_fixed_backend()
