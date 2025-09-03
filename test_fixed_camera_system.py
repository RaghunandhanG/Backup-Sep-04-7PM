#!/usr/bin/env python3
"""
Test Script for Fixed Camera System
This script monitors the frame capture folders to verify that the camera fixes are working.
"""

import os
import time
import glob
from datetime import datetime

def test_camera_capture_system():
    """Test the fixed camera capture system."""
    
    print("=" * 60)
    print("🧪 CAMERA SYSTEM TEST - FIXED VERSION")
    print("=" * 60)
    
    # Define folders to monitor (head frames folders removed)
    folders_to_check = [
        "captured_bigface_frames",
        "captured_od_frames"
    ]
    
    # Create folders if they don't exist
    for folder in folders_to_check:
        os.makedirs(folder, exist_ok=True)
        print(f"📁 Created/verified folder: {folder}")
    
    print("\n🔧 TESTING CAMERA SYSTEM FIXES:")
    print("1. Enhanced camera capture functions with robust error handling")
    print("2. Enhanced camera feed methods for live display")
    print("3. Head classification debug mode (forces trigger every 10 seconds)")
    print("4. BigFace and OD debug modes DISABLED (normal sensor operation)")
    print("\n⏳ Monitoring for 60 seconds...")
    print("💡 Start the WelVision application and click 'Start Inspection'")
    print("💡 You should see:")
    print("   - Head classification frames every 10 seconds in captured_head_frames")
    print("   - Regular frames in captured_bigface_frames and captured_od_frames (when sensors trigger)")
    print("   - Live feeds should now work properly in the GUI")
    
    # Initial count
    initial_counts = {}
    for folder in folders_to_check:
        initial_counts[folder] = len(glob.glob(os.path.join(folder, "*.jpg")))
        print(f"📊 Initial count in {folder}: {initial_counts[folder]} images")
    
    print("\n" + "=" * 60)
    print("🕐 MONITORING STARTED - Check your application...")
    print("=" * 60)
    
    # Monitor for changes
    monitoring_duration = 60  # seconds
    check_interval = 5  # seconds
    start_time = time.time()
    
    while time.time() - start_time < monitoring_duration:
        time.sleep(check_interval)
        
        elapsed = int(time.time() - start_time)
        remaining = monitoring_duration - elapsed
        
        print(f"\n⏰ Time elapsed: {elapsed}s, remaining: {remaining}s")
        
        changes_detected = False
        for folder in folders_to_check:
            current_count = len(glob.glob(os.path.join(folder, "*.jpg")))
            initial_count = initial_counts[folder]
            
            if current_count > initial_count:
                new_images = current_count - initial_count
                print(f"✅ {folder}: +{new_images} new images (total: {current_count})")
                changes_detected = True
                
                # Show latest files
                latest_files = sorted(glob.glob(os.path.join(folder, "*.jpg")), 
                                    key=os.path.getmtime, reverse=True)[:3]
                for i, file_path in enumerate(latest_files):
                    file_time = datetime.fromtimestamp(os.path.getmtime(file_path)).strftime("%H:%M:%S")
                    file_size = os.path.getsize(file_path)
                    filename = os.path.basename(file_path)
                    print(f"   📸 {filename} ({file_size} bytes) at {file_time}")
            else:
                print(f"⏸️ {folder}: No new images ({current_count} total)")
        
        if not changes_detected:
            print("📝 No changes detected - make sure WelVision app is running with 'Start Inspection' clicked")
    
    print("\n" + "=" * 60)
    print("📋 FINAL RESULTS")
    print("=" * 60)
    
    # Final summary
    total_new_images = 0
    for folder in folders_to_check:
        final_count = len(glob.glob(os.path.join(folder, "*.jpg")))
        initial_count = initial_counts[folder]
        new_images = final_count - initial_count
        total_new_images += new_images
        
        status = "✅ WORKING" if new_images > 0 else "❌ NO ACTIVITY"
        print(f"{status} - {folder}: {new_images} new images")
        
        if folder == "captured_head_frames" and new_images > 0:
            print(f"   🎯 Head classification system is working!")
        elif folder == "captured_head_frames" and new_images == 0:
            print(f"   ⚠️ Head classification not triggering - check debug mode")
    
    print(f"\n📊 Total new images captured: {total_new_images}")
    
    # Provide recommendations
    print("\n💡 RECOMMENDATIONS:")
    if total_new_images == 0:
        print("❌ No images captured. Check:")
        print("   1. Camera connections (blue cables)")
        print("   2. WelVision app is running with 'Start Inspection' clicked")
        print("   3. Camera initialization messages in console")
    else:
        print("✅ Camera system appears to be working!")
        
        # Check specific folders
        head_count = len(glob.glob(os.path.join("captured_head_frames", "*.jpg"))) - initial_counts["captured_head_frames"]
        if head_count > 0:
            print("✅ Head classification is capturing frames (debug mode working)")
        else:
            print("⚠️ Head classification not working - may need sensor triggers")
            
        bf_count = len(glob.glob(os.path.join("captured_bigface_frames", "*.jpg"))) - initial_counts["captured_bigface_frames"]
        od_count = len(glob.glob(os.path.join("captured_od_frames", "*.jpg"))) - initial_counts["captured_od_frames"]
        
        if bf_count > 0 or od_count > 0:
            print("✅ Regular frame capture working (sensors triggering)")
        else:
            print("⚠️ Regular frame capture may need sensor triggers to activate")
    
    print("\n🔧 NEXT STEPS:")
    print("1. If head classification is working, you can disable debug mode in backend.py")
    print("2. If live feeds are working, the enhanced camera system is successful")
    print("3. Regular frame capture depends on proximity sensors - test with actual parts")
    
    print("\n" + "=" * 60)
    print("🧪 TEST COMPLETE")
    print("=" * 60)

if __name__ == "__main__":
    test_camera_capture_system() 