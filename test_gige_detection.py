"""
Test script for GigE Camera Detection
Tests the new GigE camera detector to verify it can find your Ethernet cameras.
"""

import sys
import os

# Add the current directory to the path so we can import our modules
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

def test_gige_detection():
    """Test the GigE camera detection system"""
    print("🧪 Testing GigE Camera Detection System")
    print("=" * 60)
    
    try:
        from gige_camera_detector import GigECameraDetector
        
        # Create GigE detector
        detector = GigECameraDetector()
        print("✅ GigE camera detector created")
        
        # Test camera detection
        print("\n🔍 Running camera detection...")
        result = detector.find_target_cameras()
        
        # Display results
        print(f"\n📊 Detection Results:")
        print(f"   BF Camera: {'✅ Connected' if result['bf_camera']['connected'] else '❌ Disconnected'}")
        if result['bf_camera']['error']:
            print(f"      Error: {result['bf_camera']['error']}")
        if result['bf_camera']['connected'] and 'index' in result['bf_camera']:
            print(f"      OpenCV Index: {result['bf_camera']['index']}")
        
        print(f"   OD Camera: {'✅ Connected' if result['od_camera']['connected'] else '❌ Disconnected'}")
        if result['od_camera']['error']:
            print(f"      Error: {result['od_camera']['error']}")
        if result['od_camera']['connected'] and 'index' in result['od_camera']:
            print(f"      OpenCV Index: {result['od_camera']['index']}")
        
        # Test legacy format
        print(f"\n🔄 Testing legacy system compatibility...")
        legacy_result = detector.get_camera_status_for_legacy_system()
        print(f"   Legacy format result: {legacy_result}")
        
        total_connected = sum([result['bf_camera']['connected'], result['od_camera']['connected']])
        
        if total_connected == 2:
            print(f"\n🎉 SUCCESS: Both cameras detected and accessible!")
            return True
        elif total_connected == 1:
            print(f"\n⚠️ PARTIAL: Only 1 camera detected")
            return False
        else:
            print(f"\n❌ FAILURE: No cameras detected")
            return False
            
    except ImportError as e:
        print(f"❌ Import error: {e}")
        return False
    except Exception as e:
        print(f"❌ Test failed: {e}")
        import traceback
        traceback.print_exc()
        return False

def test_ip_connectivity():
    """Test IP connectivity to camera addresses"""
    print("\n🌐 Testing IP Connectivity")
    print("=" * 40)
    
    camera_ips = {
        "OD Camera": "172.17.0.59",
        "BF Camera": "169.169.2.59"
    }
    
    import subprocess
    
    for camera_name, ip in camera_ips.items():
        print(f"🔍 Pinging {camera_name} at {ip}...")
        try:
            result = subprocess.run(
                ['ping', '-n', '1', '-w', '2000', ip],
                capture_output=True,
                text=True,
                timeout=3
            )
            
            if result.returncode == 0:
                print(f"✅ {camera_name} IP is reachable")
            else:
                print(f"❌ {camera_name} IP is not reachable")
                print(f"   Ping output: {result.stdout.strip()}")
        except Exception as e:
            print(f"❌ Error pinging {camera_name}: {e}")

def test_opencv_extended_indices():
    """Test OpenCV camera detection with extended index range"""
    print("\n📹 Testing OpenCV Extended Index Range")
    print("=" * 45)
    
    try:
        import cv2
        
        found_cameras = []
        
        for index in range(0, 10):
            try:
                cap = cv2.VideoCapture(index)
                if cap.isOpened():
                    # Try to read a frame
                    ret, frame = cap.read()
                    if ret and frame is not None:
                        width = int(cap.get(cv2.CAP_PROP_FRAME_WIDTH))
                        height = int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT))
                        print(f"✅ Camera found at index {index}: {width}x{height}")
                        found_cameras.append({
                            'index': index,
                            'width': width,
                            'height': height
                        })
                    else:
                        print(f"⚠️ Camera at index {index} opened but can't read frames")
                cap.release()
            except Exception as e:
                pass  # Skip errors for non-existent cameras
        
        if found_cameras:
            print(f"\n📊 Found {len(found_cameras)} accessible cameras via OpenCV")
            for cam in found_cameras:
                print(f"   Index {cam['index']}: {cam['width']}x{cam['height']}")
        else:
            print(f"\n❌ No cameras accessible via OpenCV standard method")
            
    except Exception as e:
        print(f"❌ OpenCV test failed: {e}")

if __name__ == "__main__":
    print("🚀 GigE Camera Detection Test Suite")
    print("=" * 60)
    
    try:
        # Test 1: IP connectivity
        test_ip_connectivity()
        
        # Test 2: OpenCV extended range
        test_opencv_extended_indices()
        
        # Test 3: GigE detection
        success = test_gige_detection()
        
        if success:
            print(f"\n🎉 All tests completed - GigE cameras detected successfully!")
            print(f"✅ Your application should now detect the cameras properly")
        else:
            print(f"\n⚠️ Tests completed with issues")
            print(f"📋 Check the error messages above for troubleshooting")
            
    except KeyboardInterrupt:
        print(f"\n🛑 Test interrupted by user")
    except Exception as e:
        print(f"\n💥 Test suite failed: {e}")
        import traceback
        traceback.print_exc()
