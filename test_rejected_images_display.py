#!/usr/bin/env python3
"""
Test script to verify rejected images display functionality
"""

import os
import cv2
import time
from datetime import datetime

def get_latest_file_in_directory(directory):
    """Get the most recent file from a directory"""
    try:
        if not os.path.exists(directory):
            print(f"❌ Directory does not exist: {directory}")
            return None
        
        files = [f for f in os.listdir(directory) if f.lower().endswith(('.jpg', '.jpeg', '.png'))]
        if not files:
            print(f"❌ No image files found in: {directory}")
            return None
        
        # Get file with latest modification time
        files.sort(key=lambda x: os.path.getmtime(os.path.join(directory, x)), reverse=True)
        latest_file = os.path.join(directory, files[0])
        
        # Get file stats
        stats = os.stat(latest_file)
        mod_time = datetime.fromtimestamp(stats.st_mtime)
        
        print(f"✅ Latest file in {directory}: {files[0]}")
        print(f"   Modified: {mod_time}")
        print(f"   Size: {stats.st_size} bytes")
        
        return latest_file
        
    except Exception as e:
        print(f"❌ Error getting latest file from {directory}: {e}")
        return None

def test_image_loading(filepath):
    """Test if an image can be loaded properly"""
    try:
        if not os.path.exists(filepath):
            print(f"❌ File does not exist: {filepath}")
            return False
        
        # Load image with OpenCV
        frame = cv2.imread(filepath)
        if frame is None:
            print(f"❌ Failed to load image: {filepath}")
            return False
        
        print(f"✅ Image loaded successfully: {frame.shape} (Height x Width x Channels)")
        return True
        
    except Exception as e:
        print(f"❌ Error loading image {filepath}: {e}")
        return False

def main():
    """Main test function"""
    print("🔍 Testing Rejected Images Display Functionality")
    print("=" * 50)
    
    # Define directories
    rejected_bf_dir = "rejected_bf"
    rejected_od_dir = "rejected_od"
    
    # Test BF directory
    print("\n📁 Testing BF Rejected Images:")
    latest_bf = get_latest_file_in_directory(rejected_bf_dir)
    if latest_bf:
        test_image_loading(latest_bf)
    
    # Test OD directory  
    print("\n📁 Testing OD Rejected Images:")
    latest_od = get_latest_file_in_directory(rejected_od_dir)
    if latest_od:
        test_image_loading(latest_od)
    
    print("\n" + "=" * 50)
    print("✅ Test completed!")
    
    # Return paths for potential use
    return latest_bf, latest_od

if __name__ == "__main__":
    latest_bf, latest_od = main()
    print(f"\nLatest BF Image: {latest_bf}")
    print(f"Latest OD Image: {latest_od}") 