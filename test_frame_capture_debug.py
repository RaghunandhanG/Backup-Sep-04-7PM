#!/usr/bin/env python3
"""
Test script to verify frame capture is working in debug mode.
This script will check if frames are being saved to the capture folders.
"""

import os
import time
import glob
from datetime import datetime

def check_frame_capture():
    """Check if frames are being captured in both BigFace and OD folders"""
    
    # Folders to check
    folders_to_check = [
        "captured_bigface_frames",
        "captured_od_frames",
        "captured_head_frames"
    ]
    
    print("🔍 FRAME CAPTURE DEBUG TEST")
    print("=" * 50)
    
    for folder in folders_to_check:
        print(f"\n📁 Checking folder: {folder}")
        
        if not os.path.exists(folder):
            print(f"❌ Folder does not exist: {folder}")
            continue
        
        # Get all image files
        image_files = []
        for ext in ['*.jpg', '*.jpeg', '*.png']:
            image_files.extend(glob.glob(os.path.join(folder, ext)))
        
        if not image_files:
            print(f"❌ No image files found in {folder}")
            continue
        
        # Sort by modification time (newest first)
        image_files.sort(key=os.path.getmtime, reverse=True)
        
        print(f"✅ Found {len(image_files)} image files")
        
        # Show the 5 most recent files
        print(f"📋 Most recent files (max 5):")
        for i, file_path in enumerate(image_files[:5]):
            file_size = os.path.getsize(file_path)
            mod_time = datetime.fromtimestamp(os.path.getmtime(file_path))
            filename = os.path.basename(file_path)
            
            print(f"   {i+1}. {filename}")
            print(f"      Size: {file_size:,} bytes")
            print(f"      Modified: {mod_time.strftime('%Y-%m-%d %H:%M:%S')}")
            print()
    
    return True

def monitor_frame_capture(duration=30):
    """Monitor frame capture for a specified duration"""
    
    print(f"\n🔄 MONITORING FRAME CAPTURE FOR {duration} SECONDS")
    print("=" * 50)
    
    folders_to_monitor = [
        "captured_bigface_frames",
        "captured_od_frames"
    ]
    
    # Get initial counts
    initial_counts = {}
    for folder in folders_to_monitor:
        if os.path.exists(folder):
            initial_counts[folder] = len(glob.glob(os.path.join(folder, "*.jpg")))
        else:
            initial_counts[folder] = 0
    
    print("📊 Initial frame counts:")
    for folder, count in initial_counts.items():
        print(f"   {folder}: {count} frames")
    
    # Monitor for the specified duration
    start_time = time.time()
    while time.time() - start_time < duration:
        time.sleep(5)  # Check every 5 seconds
        
        current_counts = {}
        for folder in folders_to_monitor:
            if os.path.exists(folder):
                current_counts[folder] = len(glob.glob(os.path.join(folder, "*.jpg")))
            else:
                current_counts[folder] = 0
        
        # Show progress
        elapsed = int(time.time() - start_time)
        print(f"\n⏱️  After {elapsed} seconds:")
        for folder in folders_to_monitor:
            initial = initial_counts[folder]
            current = current_counts[folder]
            new_frames = current - initial
            
            if new_frames > 0:
                print(f"   ✅ {folder}: {new_frames} new frames (+{new_frames})")
            else:
                print(f"   ❌ {folder}: No new frames")
    
    # Final summary
    print(f"\n📊 FINAL SUMMARY AFTER {duration} SECONDS:")
    print("=" * 50)
    total_new_frames = 0
    
    for folder in folders_to_monitor:
        initial = initial_counts[folder]
        final = len(glob.glob(os.path.join(folder, "*.jpg"))) if os.path.exists(folder) else 0
        new_frames = final - initial
        total_new_frames += new_frames
        
        status = "✅ WORKING" if new_frames > 0 else "❌ NOT WORKING"
        print(f"   {folder}: {new_frames} new frames - {status}")
    
    if total_new_frames > 0:
        print(f"\n🎉 SUCCESS: {total_new_frames} total new frames captured!")
        print("   Frame capture is working correctly.")
    else:
        print(f"\n⚠️  WARNING: No new frames were captured.")
        print("   This indicates an issue with:")
        print("   1. Camera connectivity")
        print("   2. Backend processes not running")
        print("   3. Debug mode not enabled")
        print("   4. YOLO model issues")

def main():
    """Main function"""
    print("🚀 FRAME CAPTURE VERIFICATION TOOL")
    print("=" * 50)
    print("This tool will help you verify that frames are being captured.")
    print("Make sure your application is running with debug mode enabled.")
    print()
    
    # Check current state
    check_frame_capture()
    
    # Ask user if they want to monitor
    try:
        response = input("\n🔄 Do you want to monitor frame capture for 30 seconds? (y/N): ")
        if response.lower() in ['y', 'yes']:
            monitor_frame_capture(30)
        else:
            print("✅ Test completed. Check the results above.")
    except KeyboardInterrupt:
        print("\n\n⏹️  Test interrupted by user.")
    
    print("\n🏁 Test completed!")

if __name__ == "__main__":
    main() 