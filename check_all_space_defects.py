#!/usr/bin/env python3
"""
Check for ALL space-included defect names in the database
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

def check_all_space_defects():
    """Check for all space-included defect names in database"""
    print("🔍 Checking for ALL Space-Included Defect Names")
    print("=" * 60)
    
    # Initialize database
    db_manager = DatabaseManager()
    if not db_manager.connect():
        print("❌ Failed to connect to database")
        return False
    
    cursor = db_manager.connection.cursor(dictionary=True)
    
    all_defects = set()
    space_defects = set()
    
    print("\n📋 Checking OD threshold history...")
    print("-" * 40)
    
    cursor.execute("""
        SELECT defect_threshold FROM od_threshold_history 
        ORDER BY change_timestamp DESC 
        LIMIT 20
    """)
    
    od_records = cursor.fetchall()
    
    for record in od_records:
        defect_str = record['defect_threshold']
        if defect_str:
            print(f"OD Defect string: {defect_str}")
            
            # Parse to find all defect names
            import re
            pattern = r'([^:]+):(\d+)%'
            matches = re.findall(pattern, defect_str)
            
            for defect_name, value in matches:
                defect_name = defect_name.strip()
                all_defects.add(defect_name)
                
                if ' ' in defect_name:
                    space_defects.add(defect_name)
                    print(f"  -> SPACE-INCLUDED DEFECT: \"{defect_name}\" = {value}%")
    
    print(f"\n📋 Checking BIGFACE threshold history...")
    print("-" * 40)
    
    cursor.execute("""
        SELECT defect_threshold FROM bf_threshold_history 
        ORDER BY change_timestamp DESC 
        LIMIT 20
    """)
    
    bf_records = cursor.fetchall()
    
    for record in bf_records:
        defect_str = record['defect_threshold']
        if defect_str:
            print(f"BF Defect string: {defect_str}")
            
            # Parse to find all defect names
            import re
            pattern = r'([^:]+):(\d+)%'
            matches = re.findall(pattern, defect_str)
            
            for defect_name, value in matches:
                defect_name = defect_name.strip()
                all_defects.add(defect_name)
                
                if ' ' in defect_name:
                    space_defects.add(defect_name)
                    print(f"  -> SPACE-INCLUDED DEFECT: \"{defect_name}\" = {value}%")
    
    print(f"\n🎯 SUMMARY")
    print("=" * 60)
    print(f"📊 Total unique defect names found: {len(all_defects)}")
    print(f"All defects: {sorted(all_defects)}")
    
    print(f"\n🚨 Space-included defect names found: {len(space_defects)}")
    if space_defects:
        for defect in sorted(space_defects):
            print(f"   • \"{defect}\"")
    else:
        print("   • None found")
    
    cursor.close()
    return True

if __name__ == "__main__":
    check_all_space_defects()
