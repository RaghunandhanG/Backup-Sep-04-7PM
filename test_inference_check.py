from folder_structure_manager import folder_manager
import os

print('🔍 Checking inference folders...')

# Get inference folder paths
bf_head = folder_manager.get_folder_path('inference', 'bf', 'head_frames')
bf_rejected = folder_manager.get_folder_path('inference', 'bf', 'rejected_bf_frames')
od_rejected = folder_manager.get_folder_path('inference', 'od', 'rejected_od_frames')

print(f'📁 BF Head Frames: {bf_head}')
print(f'📁 BF Rejected Frames: {bf_rejected}')  
print(f'📁 OD Rejected Frames: {od_rejected}')

# Create all folders
print('🚀 Creating all folders...')
folder_manager.create_all_folders()

# Check if they exist
print('✅ Verification:')
print(f'   BF Head: {os.path.exists(bf_head)}')
print(f'   BF Rejected: {os.path.exists(bf_rejected)}')
print(f'   OD Rejected: {os.path.exists(od_rejected)}')
