#!/usr/bin/env python3
"""
Test script to verify "Allow All Images" folders are created on desktop
"""

import sys
import os

# Add the project directory to path
sys.path.append('.')

try:
    # Import the function from backend
    from backend import setup_allow_all_images_folders
    
    print('🔍 Testing "Allow All Images" folder creation...')
    
    # Test folder creation
    bf_folder, od_folder = setup_allow_all_images_folders()
    
    if bf_folder and od_folder:
        print(f'✅ BF All Frames Folder: {bf_folder}')
        print(f'✅ OD All Frames Folder: {od_folder}')
        
        # Verify folders exist
        if os.path.exists(bf_folder):
            print(f'✅ BF folder exists on desktop')
        else:
            print(f'❌ BF folder missing')
            
        if os.path.exists(od_folder):
            print(f'✅ OD folder exists on desktop')
        else:
            print(f'❌ OD folder missing')
            
        # Check if they're on desktop
        desktop_path = f"C:\\Users\\{os.getlogin()}\\Desktop"
        if desktop_path in bf_folder and desktop_path in od_folder:
            print(f'✅ Both folders are correctly located on desktop!')
        else:
            print(f'❌ Folders are not on desktop')
            
    else:
        print(f'❌ Failed to create Allow All Images folders')
        
except Exception as e:
    print(f'❌ Error: {e}')
    import traceback
    traceback.print_exc()
