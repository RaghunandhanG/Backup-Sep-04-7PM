#!/usr/bin/env python3
"""
Test the specific Black Head threshold issue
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

def test_black_head_issue():
    """Test the Black Head threshold specifically"""
    print("🔍 Testing Black Head Threshold Issue")
    print("=" * 50)
    
    # Initialize database
    db_manager = DatabaseManager()
    if not db_manager.connect():
        print("❌ Failed to connect to database")
        return False
    
    # Test with BF_Small_Roller model specifically
    model_name = "BF_Small_Roller"
    print(f"Testing model: {model_name}")
    
    loaded_thresholds = db_manager.get_current_thresholds('BIGFACE', model_name)
    
    if loaded_thresholds:
        print(f"✅ Loaded thresholds: {loaded_thresholds}")
        
        # Check if Black Head is properly loaded
        if 'Black Head' in loaded_thresholds:
            black_head_value = loaded_thresholds['Black Head']
            print(f"✅ Black Head threshold correctly loaded: {black_head_value}%")
            if black_head_value == 0:
                print("✅ Value matches database (0%)")
            else:
                print(f"❌ Value doesn't match database (expected 0%, got {black_head_value}%)")
        else:
            print("❌ Black Head not found in loaded thresholds")
            print(f"Available keys: {list(loaded_thresholds.keys())}")
    else:
        print("❌ Failed to load thresholds")
    
    return True

if __name__ == "__main__":
    test_black_head_issue()
