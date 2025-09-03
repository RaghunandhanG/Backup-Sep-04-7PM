#!/usr/bin/env python3
"""
Test script for rejected roller image system
This script creates test images and verifies the loading functionality
"""

import os
import cv2
import numpy as np
import time
from datetime import datetime

def create_test_rejected_images():
    """Create test rejected images for debugging"""
    try:
        print("🧪 Creating test rejected images...")
        
        # Create test folders
        rejected_od_folder = "rejected_od"
        rejected_bf_folder = "rejected_bf"
        
        os.makedirs(rejected_od_folder, exist_ok=True)
        os.makedirs(rejected_bf_folder, exist_ok=True)
        
        # Create test OD image (red background)
        test_od_image = np.zeros((240, 320, 3), dtype=np.uint8)
        test_od_image[:, :] = [0, 0, 255]  # Red background (BGR format)
        cv2.putText(test_od_image, "OD REJECTED", (50, 120), cv2.FONT_HERSHEY_SIMPLEX, 1, (255, 255, 255), 2)
        cv2.putText(test_od_image, datetime.now().strftime("%H:%M:%S"), (50, 160), cv2.FONT_HERSHEY_SIMPLEX, 0.7, (255, 255, 255), 2)
        
        od_path = os.path.join(rejected_od_folder, f"test_od_{int(time.time())}.jpg")
        cv2.imwrite(od_path, test_od_image)
        
        # Create test BF image (blue background)
        test_bf_image = np.zeros((240, 320, 3), dtype=np.uint8)
        test_bf_image[:, :] = [255, 0, 0]  # Blue background (BGR format)
        cv2.putText(test_bf_image, "BF REJECTED", (50, 120), cv2.FONT_HERSHEY_SIMPLEX, 1, (255, 255, 255), 2)
        cv2.putText(test_bf_image, datetime.now().strftime("%H:%M:%S"), (50, 160), cv2.FONT_HERSHEY_SIMPLEX, 0.7, (255, 255, 255), 2)
        
        bf_path = os.path.join(rejected_bf_folder, f"test_bf_{int(time.time())}.jpg")
        cv2.imwrite(bf_path, test_bf_image)
        
        print(f"✅ Created test images:")
        print(f"   OD: {od_path}")
        print(f"   BF: {bf_path}")
        
        return od_path, bf_path
        
    except Exception as e:
        print(f"❌ Error creating test images: {e}")
        return None, None

def test_image_loading():
    """Test image loading functionality"""
    try:
        print("\n🔍 Testing image loading...")
        
        # Test loading from folders
        rejected_od_folder = "rejected_od"
        rejected_bf_folder = "rejected_bf"
        
        # Check OD folder
        if os.path.exists(rejected_od_folder):
            files = [f for f in os.listdir(rejected_od_folder) if f.lower().endswith(('.jpg', '.jpeg', '.png'))]
            if files:
                files.sort(key=lambda x: os.path.getmtime(os.path.join(rejected_od_folder, x)), reverse=True)
                latest_od = os.path.join(rejected_od_folder, files[0])
                print(f"📁 Latest OD image: {latest_od}")
                
                # Test loading
                frame = cv2.imread(latest_od)
                if frame is not None:
                    print(f"✅ OD image loaded successfully: {frame.shape}")
                else:
                    print("❌ Failed to load OD image")
            else:
                print("📁 No OD images found")
        else:
            print("📁 OD folder does not exist")
        
        # Check BF folder
        if os.path.exists(rejected_bf_folder):
            files = [f for f in os.listdir(rejected_bf_folder) if f.lower().endswith(('.jpg', '.jpeg', '.png'))]
            if files:
                files.sort(key=lambda x: os.path.getmtime(os.path.join(rejected_bf_folder, x)), reverse=True)
                latest_bf = os.path.join(rejected_bf_folder, files[0])
                print(f"📁 Latest BF image: {latest_bf}")
                
                # Test loading
                frame = cv2.imread(latest_bf)
                if frame is not None:
                    print(f"✅ BF image loaded successfully: {frame.shape}")
                else:
                    print("❌ Failed to load BF image")
            else:
                print("📁 No BF images found")
        else:
            print("📁 BF folder does not exist")
            
    except Exception as e:
        print(f"❌ Error testing image loading: {e}")

def test_image_processing():
    """Test image processing for display"""
    try:
        print("\n🎨 Testing image processing...")
        
        # Create a test image
        test_image = np.zeros((480, 640, 3), dtype=np.uint8)
        test_image[:, :] = [100, 150, 200]  # Gray-blue background
        cv2.putText(test_image, "TEST IMAGE", (200, 240), cv2.FONT_HERSHEY_SIMPLEX, 2, (255, 255, 255), 3)
        
        print(f"Original image size: {test_image.shape}")
        
        # Test processing for different canvas sizes
        canvas_sizes = [(120, 90), (150, 100), (200, 150)]
        
        for target_width, target_height in canvas_sizes:
            # Get frame dimensions
            frame_height, frame_width = test_image.shape[:2]
            
            # Calculate scaling to maintain aspect ratio
            scale_x = target_width / frame_width
            scale_y = target_height / frame_height
            scale = min(scale_x, scale_y)
            
            # Calculate new dimensions
            new_width = int(frame_width * scale)
            new_height = int(frame_height * scale)
            
            # Ensure minimum size
            new_width = max(new_width, 30)
            new_height = max(new_height, 20)
            
            print(f"🎨 Target: {target_width}x{target_height}, Scaled: {new_width}x{new_height} (scale: {scale:.3f})")
            
            # Resize frame
            resized_frame = cv2.resize(test_image, (new_width, new_height), interpolation=cv2.INTER_AREA)
            
            # Create canvas with black background
            canvas_frame = np.zeros((target_height, target_width, 3), dtype=np.uint8)
            
            # Center the resized frame
            x_offset = (target_width - new_width) // 2
            y_offset = (target_height - new_height) // 2
            
            canvas_frame[y_offset:y_offset + new_height, x_offset:x_offset + new_width] = resized_frame
            
            # Save processed image for verification
            output_path = f"test_processed_{target_width}x{target_height}.jpg"
            cv2.imwrite(output_path, canvas_frame)
            print(f"   Saved processed image: {output_path}")
        
        print("✅ Image processing test completed")
        
    except Exception as e:
        print(f"❌ Error testing image processing: {e}")

def main():
    """Main test function"""
    print("🚀 Starting rejected image system tests...\n")
    
    # Create test images
    od_path, bf_path = create_test_rejected_images()
    
    # Wait a moment for file system
    time.sleep(0.5)
    
    # Test loading
    test_image_loading()
    
    # Test processing
    test_image_processing()
    
    print("\n✅ All tests completed!")
    print("\nTo test in the application:")
    print("1. Start the application")
    print("2. Go to the Inference tab")
    print("3. Check if the rejected images appear in the small canvases")

if __name__ == "__main__":
    main() 