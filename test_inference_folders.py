#!/usr/bin/env python3
"""
Test script to verify inference folder creation
"""

try:
    from folder_structure_manager import folder_manager
    import os
    
    print('🔍 Testing inference folder creation...')
    
    # Test inference folder paths
    bf_head_path = folder_manager.get_folder_path('inference', 'bf', 'head_frames')
    bf_rejected_path = folder_manager.get_folder_path('inference', 'bf', 'rejected_bf_frames')
    od_rejected_path = folder_manager.get_folder_path('inference', 'od', 'rejected_od_frames')
    
    print(f'✅ BF Head Frames: {bf_head_path}')
    print(f'✅ BF Rejected Frames: {bf_rejected_path}')
    print(f'✅ OD Rejected Frames: {od_rejected_path}')
    
    # Test folder creation
    folder_manager.create_all_folders()
    print('✅ All folders created successfully!')
    
    # Verify folders exist
    if os.path.exists(bf_head_path):
        print(f'✅ BF Head Frames folder exists')
    else:
        print(f'❌ BF Head Frames folder missing')
        
    if os.path.exists(bf_rejected_path):
        print(f'✅ BF Rejected Frames folder exists')
    else:
        print(f'❌ BF Rejected Frames folder missing')
        
    if os.path.exists(od_rejected_path):
        print(f'✅ OD Rejected Frames folder exists')
    else:
        print(f'❌ OD Rejected Frames folder missing')
        
    # Check desktop root path
    desktop_path = folder_manager.base_path
    print(f'📁 Desktop root path: {desktop_path}')
    
    # List all inference folders
    inference_base = os.path.join(desktop_path, 'inference')
    if os.path.exists(inference_base):
        print(f'📂 Inference folder structure:')
        for root, dirs, files in os.walk(inference_base):
            level = root.replace(inference_base, '').count(os.sep)
            indent = ' ' * 2 * level
            print(f'{indent}{os.path.basename(root)}/')
            subindent = ' ' * 2 * (level + 1)
            for file in files:
                print(f'{subindent}{file}')
    else:
        print(f'❌ Inference base folder not found at: {inference_base}')

except Exception as e:
    print(f'❌ Error: {e}')
    import traceback
    traceback.print_exc()
