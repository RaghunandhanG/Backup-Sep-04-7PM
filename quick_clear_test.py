#!/usr/bin/env python3
"""
Quick test to verify clear history database operations
"""

from database import DatabaseManager

def quick_db_test():
    """Quick test of database clear operations"""
    print("🔍 Quick Database Clear Test")
    print("=" * 40)
    
    db_manager = DatabaseManager()
    
    try:
        # Check current records
        od_history = db_manager.get_threshold_history('OD', limit=3)
        bf_history = db_manager.get_threshold_history('BIGFACE', limit=3)
        
        print(f"📊 Current records:")
        print(f"   OD history: {len(od_history)} records")
        print(f"   BigFace history: {len(bf_history)} records")
        
        if len(od_history) > 0:
            print(f"   Sample OD record: {od_history[0].get('model_name', 'Unknown')} - {od_history[0].get('change_timestamp', 'Unknown')}")
        
        if len(bf_history) > 0:
            print(f"   Sample BF record: {bf_history[0].get('model_name', 'Unknown')} - {bf_history[0].get('change_timestamp', 'Unknown')}")
        
        # Test the fix - only test if we have records
        if len(bf_history) > 0:
            print(f"\n🧪 Testing BigFace history clear (fixed table name):")
            success, message, deleted = db_manager.clear_threshold_history('BIGFACE', confirm_deletion=True)
            print(f"   Result: Success={success}, Deleted={deleted}")
            
            # Verify deletion
            bf_after = db_manager.get_threshold_history('BIGFACE', limit=1)
            print(f"   Records after clear: {len(bf_after)}")
            
            if len(bf_after) == 0:
                print(f"   ✅ SUCCESS: Table correctly cleared!")
            else:
                print(f"   ❌ Issue: Records still present")
        else:
            print(f"\n✅ No BigFace records to test clearing")
        
    except Exception as e:
        print(f"❌ Error: {e}")
    
    finally:
        if hasattr(db_manager, 'connection') and db_manager.connection:
            db_manager.connection.close()

if __name__ == "__main__":
    quick_db_test()
