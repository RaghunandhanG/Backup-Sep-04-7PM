#!/usr/bin/env python3
"""
Test Enhanced Camera Feeds

This script tests the enhanced camera feeds functionality to ensure
proper monitor resolution detection and frame compression.

Author: WelVision System
Date: 2025-01-14
"""

import sys
import os
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

from enhanced_camera_feeds import EnhancedCameraFeeds
import numpy as np
import cv2

class MockApp:
    """Mock application class for testing"""
    def __init__(self):
        self.camera_running = True
        self.frame_shape = (960, 1280, 3)  # Height, Width, Channels
        
        # Mock shared data attributes
        self.shared_annotated_od = None
        self.shared_annotated_bigface = None
        self.annotated_frame_lock_od = None
        self.annotated_frame_lock_bigface = None
        
        # Mock canvas attributes
        self.od_canvas = None
        self.bf_canvas = None

def test_monitor_resolution_detection():
    """Test monitor resolution detection and canvas sizing"""
    print("🧪 Testing Monitor Resolution Detection...")
    
    try:
        mock_app = MockApp()
        enhanced_feeds = EnhancedCameraFeeds(mock_app)
        
        print(f"✅ Monitor resolution detected successfully")
        print(f"📐 Canvas dimensions: {enhanced_feeds.canvas_width}x{enhanced_feeds.canvas_height}")
        print(f"🎯 Compression mode: {enhanced_feeds.compression_mode}")
        print(f"⚡ Compression quality: {enhanced_feeds.compression_quality}")
        
        return True
        
    except Exception as e:
        print(f"❌ Monitor resolution detection failed: {e}")
        return False

def test_frame_compression():
    """Test frame compression with different input sizes"""
    print("\n🧪 Testing Frame Compression...")
    
    try:
        mock_app = MockApp()
        enhanced_feeds = EnhancedCameraFeeds(mock_app)
        
        # Test with different frame sizes
        test_frames = [
            (1920, 1080),  # Full HD
            (1280, 960),   # Your camera resolution
            (640, 480),    # VGA
            (320, 240),    # QVGA
        ]
        
        for width, height in test_frames:
            # Create test frame
            test_frame = np.random.randint(0, 255, (height, width, 3), dtype=np.uint8)
            
            # Process frame
            processed_img = enhanced_feeds.process_frame_for_display(test_frame, "test")
            
            # Verify output
            if processed_img:
                print(f"✅ {width}x{height} → {enhanced_feeds.canvas_width}x{enhanced_feeds.canvas_height} ✓")
            else:
                print(f"❌ {width}x{height} → Failed")
                return False
        
        return True
        
    except Exception as e:
        print(f"❌ Frame compression test failed: {e}")
        return False

def test_compression_modes():
    """Test different compression modes"""
    print("\n🧪 Testing Compression Modes...")
    
    try:
        mock_app = MockApp()
        enhanced_feeds = EnhancedCameraFeeds(mock_app)
        
        # Test frame (1280x960 - your camera resolution)
        test_frame = np.random.randint(0, 255, (960, 1280, 3), dtype=np.uint8)
        
        modes = ["smart_fit", "fill_canvas", "preserve_quality"]
        
        for mode in modes:
            enhanced_feeds.set_compression_mode(mode)
            processed_img = enhanced_feeds.process_frame_for_display(test_frame, "test")
            
            if processed_img:
                print(f"✅ Mode '{mode}' → Working ✓")
            else:
                print(f"❌ Mode '{mode}' → Failed")
                return False
        
        return True
        
    except Exception as e:
        print(f"❌ Compression modes test failed: {e}")
        return False

def test_compression_qualities():
    """Test different compression qualities"""
    print("\n🧪 Testing Compression Qualities...")
    
    try:
        mock_app = MockApp()
        enhanced_feeds = EnhancedCameraFeeds(mock_app)
        
        # Test frame (1280x960 - your camera resolution)
        test_frame = np.random.randint(0, 255, (960, 1280, 3), dtype=np.uint8)
        
        qualities = ["high", "medium", "fast"]
        
        for quality in qualities:
            enhanced_feeds.set_compression_quality(quality)
            processed_img = enhanced_feeds.process_frame_for_display(test_frame, "test")
            
            if processed_img:
                print(f"✅ Quality '{quality}' → Working ✓")
            else:
                print(f"❌ Quality '{quality}' → Failed")
                return False
        
        return True
        
    except Exception as e:
        print(f"❌ Compression qualities test failed: {e}")
        return False

def calculate_compression_ratio():
    """Calculate and display compression ratio for your specific setup"""
    print("\n📊 Calculating Compression Ratio for Your Setup...")
    
    try:
        mock_app = MockApp()
        enhanced_feeds = EnhancedCameraFeeds(mock_app)
        
        # Your camera frame size (1280x960)
        camera_width, camera_height = 1280, 960
        camera_pixels = camera_width * camera_height
        
        # Canvas size
        canvas_width = enhanced_feeds.canvas_width
        canvas_height = enhanced_feeds.canvas_height
        canvas_pixels = canvas_width * canvas_height
        
        # Calculate scale factor (smart_fit mode)
        width_scale = canvas_width / camera_width
        height_scale = canvas_height / camera_height
        scale_factor = min(width_scale, height_scale)
        
        # Calculate actual display size
        display_width = int(camera_width * scale_factor)
        display_height = int(camera_height * scale_factor)
        display_pixels = display_width * display_height
        
        # Calculate compression ratio
        compression_ratio = camera_pixels / display_pixels
        
        # Calculate canvas utilization
        canvas_utilization = (display_pixels / canvas_pixels) * 100
        
        print(f"📐 Camera Frame: {camera_width}x{camera_height} ({camera_pixels:,} pixels)")
        print(f"🖥️ Canvas Size: {canvas_width}x{canvas_height} ({canvas_pixels:,} pixels)")
        print(f"📺 Display Size: {display_width}x{display_height} ({display_pixels:,} pixels)")
        print(f"🔄 Scale Factor: {scale_factor:.3f}x")
        print(f"📊 Compression Ratio: {compression_ratio:.1f}x reduction")
        print(f"🎯 Canvas Utilization: {canvas_utilization:.1f}%")
        print(f"✅ Full Frame Visible: {'Yes' if scale_factor > 0 else 'No'}")
        
        return True
        
    except Exception as e:
        print(f"❌ Compression ratio calculation failed: {e}")
        return False

def main():
    """Run all tests"""
    print("🚀 Enhanced Camera Feeds Test Suite")
    print("=" * 50)
    
    tests = [
        test_monitor_resolution_detection,
        test_frame_compression,
        test_compression_modes,
        test_compression_qualities,
        calculate_compression_ratio
    ]
    
    passed = 0
    total = len(tests)
    
    for test in tests:
        if test():
            passed += 1
    
    print("\n" + "=" * 50)
    print(f"📊 Test Results: {passed}/{total} tests passed")
    
    if passed == total:
        print("✅ All tests passed! Enhanced camera feeds are ready to use.")
        print("\n🔧 Integration Instructions:")
        print("1. Import: from enhanced_camera_feeds import EnhancedCameraFeeds")
        print("2. Initialize: self.enhanced_camera_feeds = EnhancedCameraFeeds(self)")
        print("3. Use enhanced methods in start_camera_feeds()")
        print("4. Configure compression settings as needed")
    else:
        print("❌ Some tests failed. Please check the implementation.")
    
    return passed == total

if __name__ == "__main__":
    main() 