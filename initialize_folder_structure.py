#!/usr/bin/env python3
"""
WelVision Folder Structure Initialization Script
===============================================

This script initializes the complete folder structure for the WelVision 
roller inspection system according to the specification.

Run this script to create all necessary folders before starting the application.

Author: WelVision AI Assistant
Created: July 2025
"""

import os
import sys
import logging
from pathlib import Path

# Add the current directory to Python path
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

def main():
    """Main function to initialize the folder structure"""
    print("🚀 WelVision Folder Structure Initialization")
    print("=" * 50)
    
    try:
        # Import and initialize folder structure
        from folder_structure_manager import initialize_folder_structure, folder_manager
        
        # Initialize all folders
        created_folders = initialize_folder_structure()
        
        print("\n📁 Folder Structure Created Successfully!")
        print("=" * 50)
        
        # Show summary
        info = folder_manager.get_folder_info()
        print(f"Total folders: {info['total_folders']}")
        print(f"Successfully created: {len(created_folders)}")
        print(f"Already existing: {info['existing_folders'] - len(created_folders)}")
        
        # Show created folders
        if created_folders:
            print(f"\n✅ Newly Created Folders ({len(created_folders)}):")
            for folder in created_folders:
                print(f"   📂 {folder}")
        
        # Test folder access
        print(f"\n🧪 Testing Folder Access...")
        
        # Test frame saving paths
        try:
            from folder_structure_manager import get_frame_path, get_chart_path, get_settings_path, get_system_report_path
            
            # Test different path generations
            test_paths = [
                ("Overall Status Chart", get_chart_path('overall', 'status_chart')),
                ("BigFace Defect Chart", get_chart_path('bigface', 'defectwise_chart')),
                ("Settings Export", get_settings_path('BigFace')),
                ("System Report", get_system_report_path())
            ]
            
            print("   Path generation tests:")
            for test_name, test_path in test_paths:
                print(f"   ✅ {test_name}: {test_path}")
                
        except Exception as e:
            print(f"   ❌ Path generation test failed: {e}")
        
        # Export folder configuration for reference
        try:
            folder_manager.export_folder_structure("folder_structure_config.json")
            print(f"\n📄 Folder configuration exported to: folder_structure_config.json")
        except Exception as e:
            print(f"\n❌ Failed to export configuration: {e}")
        
        print(f"\n🎉 Initialization Complete!")
        print("The WelVision system is now ready with the proper folder structure.")
        print("\nNext steps:")
        print("1. Start the WelVision application")
        print("2. Begin roller inspection")
        print("3. All files will be automatically saved to the correct folders")
        
        return True
        
    except ImportError as e:
        print(f"❌ Error: Could not import folder_structure_manager: {e}")
        print("Make sure folder_structure_manager.py is in the same directory as this script.")
        return False
        
    except Exception as e:
        print(f"❌ Unexpected error during initialization: {e}")
        return False

def verify_folder_structure():
    """Verify that the folder structure is properly set up"""
    print("\n🔍 Verifying Folder Structure...")
    
    try:
        from folder_structure_manager import folder_manager
        
        info = folder_manager.get_folder_info()
        
        print(f"📊 Folder Structure Status:")
        print(f"   Total folders defined: {info['total_folders']}")
        print(f"   Existing folders: {info['existing_folders']}")
        print(f"   Missing folders: {info['missing_folders']}")
        
        if info['missing_folders'] > 0:
            print(f"\n⚠️ Missing folders detected!")
            for folder_path, details in info['folder_details'].items():
                if not details['exists']:
                    print(f"   ❌ Missing: {folder_path}")
            return False
        else:
            print(f"\n✅ All folders are properly created!")
            
            # Show folders with file counts
            print(f"\n📂 Folder Details:")
            for folder_path, details in info['folder_details'].items():
                file_count = details['file_count']
                print(f"   📁 {folder_path} ({file_count} files)")
            
            return True
            
    except Exception as e:
        print(f"❌ Error during verification: {e}")
        return False

def cleanup_old_structure():
    """Clean up old folder structure if needed"""
    print("\n🧹 Checking for old folder structure...")
    
    old_folders = [
        "plots",
        "captured_head_frames"
    ]
    
    found_old_folders = []
    for folder in old_folders:
        if os.path.exists(folder):
            found_old_folders.append(folder)
    
    if found_old_folders:
        print(f"📁 Found old folder structure:")
        for folder in found_old_folders:
            file_count = len([f for f in Path(folder).iterdir() if f.is_file()]) if os.path.isdir(folder) else 0
            print(f"   📂 {folder} ({file_count} files)")
        
        print(f"\n💡 Note: Old folders are still present. They will not interfere with the new structure.")
        print("   The new folder structure will be used going forward.")
        print("   You can manually delete old folders if desired.")
    else:
        print(f"✅ No old folder structure found.")

if __name__ == "__main__":
    # Run the initialization
    success = main()
    
    if success:
        # Verify the structure
        verify_folder_structure()
        
        # Check for old structure
        cleanup_old_structure()
        
        print(f"\n🎯 Folder structure initialization completed successfully!")
        
    else:
        print(f"\n❌ Folder structure initialization failed!")
        sys.exit(1)
