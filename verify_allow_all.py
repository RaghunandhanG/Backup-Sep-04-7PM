import os

# Check if Allow All Images folders exist on desktop
desktop = f"C:\\Users\\{os.getlogin()}\\Desktop"
bf_folder = os.path.join(desktop, "all_frames", "all_bf_frames")
od_folder = os.path.join(desktop, "all_frames", "all_od_frames")

print("🔍 Checking Allow All Images folders on desktop:")
print(f"📁 BF Folder: {bf_folder}")
print(f"   Exists: {os.path.exists(bf_folder)}")
print(f"📁 OD Folder: {od_folder}")
print(f"   Exists: {os.path.exists(od_folder)}")

if os.path.exists(bf_folder) and os.path.exists(od_folder):
    print("✅ Allow All Images folders are correctly set up on desktop!")
else:
    print("❌ Some folders are missing")
