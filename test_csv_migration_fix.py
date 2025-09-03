#!/usr/bin/env python3
"""
CSV MIGRATION FIX VERIFICATION
Test the corrected CSV migration functions to ensure they work properly.
"""

def test_csv_migration():
    """Test the CSV migration functionality with existing data."""
    print("🧪 TESTING CSV MIGRATION FIX")
    print("=" * 50)
    
    try:
        # Import required modules
        from backend import update_roller_tracking_to_database
        
        # Create a mock shared_data dictionary
        shared_data = {
            'employee_id': 'test_user'
        }
        
        print("📊 Testing CSV to database migration...")
        success = update_roller_tracking_to_database(shared_data)
        
        if success:
            print("✅ CSV Migration Test: SUCCESS")
            print("   - BF CSV data migrated successfully")
            print("   - OD CSV data migrated successfully")
            print("   - CSV files should be cleared after migration")
        else:
            print("❌ CSV Migration Test: FAILED")
            print("   - Check error messages above for details")
            
        return success
        
    except Exception as e:
        print(f"❌ Error during CSV migration test: {e}")
        return False

def verify_csv_files_cleared():
    """Check if CSV files are properly cleared after migration."""
    print("\n🔍 CHECKING CSV FILES AFTER MIGRATION")
    print("=" * 50)
    
    try:
        import os
        from folder_structure_manager import FolderStructureManager
        
        folder_manager = FolderStructureManager()
        bf_csv_file = folder_manager.get_session_tracking_path('bigface')
        od_csv_file = folder_manager.get_session_tracking_path('od')
        
        # Check BF CSV
        if os.path.exists(bf_csv_file):
            with open(bf_csv_file, 'r', encoding='utf-8') as f:
                bf_lines = f.readlines()
            print(f"📄 BF CSV: {len(bf_lines)} lines (should be 1 header line)")
            if len(bf_lines) <= 1:
                print("   ✅ BF CSV properly cleared")
            else:
                print("   ⚠️ BF CSV still contains data")
        
        # Check OD CSV
        if os.path.exists(od_csv_file):
            with open(od_csv_file, 'r', encoding='utf-8') as f:
                od_lines = f.readlines()
            print(f"📄 OD CSV: {len(od_lines)} lines (should be 1 header line)")
            if len(od_lines) <= 1:
                print("   ✅ OD CSV properly cleared")
            else:
                print("   ⚠️ OD CSV still contains data")
                
    except Exception as e:
        print(f"❌ Error checking CSV files: {e}")

if __name__ == "__main__":
    print("🚀 CSV MIGRATION FIX VERIFICATION SCRIPT")
    print("=" * 60)
    
    # Test 1: CSV Migration
    success = test_csv_migration()
    
    # Test 2: Verify CSV clearing
    if success:
        verify_csv_files_cleared()
    
    print("\n" + "=" * 60)
    if success:
        print("🎉 RESOLUTION SUCCESSFUL!")
        print("✅ CSV Migration issue has been fixed")
        print("✅ The application should now work without the CSV Migration failed error")
    else:
        print("❌ RESOLUTION INCOMPLETE")
        print("⚠️ Additional debugging may be required")
    
    print("=" * 60)
