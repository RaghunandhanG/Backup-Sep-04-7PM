"""
GigE Camera Detection System
Detects GigE (Ethernet) cameras by trying different OpenCV backends and methods
"""

import cv2
import warnings
import os
import subprocess
import socket
from typing import Dict, List, Optional, Tuple

class GigECameraDetector:
    """
    Camera detection system specifically designed for GigE (Ethernet) cameras.
    """
    
    def __init__(self):
        self.target_cameras = {
            "BF": "DFK 33GP1300e [BF]",
            "OD": "DFK 33GP1300e [OD]"
        }
        self.gige_ips = {
            "OD": "172.17.0.59",  # From your GigECam config
            "BF": "169.169.2.59"   # From your GigECam config
        }
        self.suppress_opencv_warnings()
    
    def suppress_opencv_warnings(self):
        """Suppress OpenCV warnings and errors"""
        os.environ['OPENCV_LOG_LEVEL'] = 'FATAL'
        warnings.filterwarnings("ignore", category=UserWarning)
    
    def ping_camera_ip(self, ip_address: str, timeout: int = 2) -> bool:
        """
        Check if camera IP is reachable via ping.
        
        Args:
            ip_address: IP address to ping
            timeout: Timeout in seconds
            
        Returns:
            True if ping successful, False otherwise
        """
        try:
            # Use Windows ping command
            result = subprocess.run(
                ['ping', '-n', '1', '-w', str(timeout * 1000), ip_address],
                capture_output=True,
                text=True,
                timeout=timeout + 1
            )
            return result.returncode == 0
        except (subprocess.TimeoutExpired, subprocess.SubprocessError):
            return False
    
    def test_gige_camera_access(self, camera_name: str) -> Tuple[bool, Optional[Dict]]:
        """
        Test if we can access a GigE camera using various OpenCV methods.
        
        Args:
            camera_name: 'BF' or 'OD'
            
        Returns:
            Tuple of (success, camera_info)
        """
        ip_address = self.gige_ips.get(camera_name)
        if not ip_address:
            return False, None
        
        print(f"🔍 Testing {camera_name} camera at IP {ip_address}...")
        
        # First check if IP is reachable
        if not self.ping_camera_ip(ip_address):
            print(f"❌ {camera_name} camera IP {ip_address} not reachable")
            return False, {'error': f'IP {ip_address} not reachable'}
        
        print(f"✅ {camera_name} camera IP {ip_address} is reachable")
        
        # Try different OpenCV backends and connection methods
        connection_methods = [
            # Method 1: Try direct IP connection
            f"http://{ip_address}:8080/video",  # Common IP camera URL
            f"rtsp://{ip_address}:554/stream",   # RTSP stream
            
            # Method 2: Try GStreamer pipeline (if available)
            f"gst-launch-1.0 tcpclientsrc host={ip_address} port=3956 ! gdpdepay ! rtph264depay ! avdec_h264 ! videoconvert ! appsink",
            
            # Method 3: Try with specific backends
        ]
        
        # Try scanning extended range of indices (GigE cameras might use higher indices)
        # Use different index ranges for different cameras to avoid conflicts
        if camera_name == "BF":
            index_range = [0, 2, 4, 6, 8]  # Even indices for BF
        else:  # OD
            index_range = [1, 3, 5, 7, 9]  # Odd indices for OD
        
        for index in index_range:
            try:
                cap = cv2.VideoCapture(index, cv2.CAP_DSHOW)
                if cap.isOpened():
                    # Try to get camera properties
                    width = int(cap.get(cv2.CAP_PROP_FRAME_WIDTH))
                    height = int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT))
                    
                    # Try to capture a frame
                    ret, frame = cap.read()
                    
                    if ret and frame is not None:
                        cap.release()
                        print(f"✅ {camera_name} camera accessible at index {index}")
                        return True, {
                            'index': index,
                            'width': width,
                            'height': height,
                            'ip_address': ip_address,
                            'method': 'opencv_index'
                        }
                
                cap.release()
            except Exception as e:
                pass
        
        # If no specific assignment worked, try all indices
        for index in range(0, 10):
            try:
                cap = cv2.VideoCapture(index, cv2.CAP_DSHOW)
                if cap.isOpened():
                    # Try to get camera properties
                    width = int(cap.get(cv2.CAP_PROP_FRAME_WIDTH))
                    height = int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT))
                    
                    # Try to capture a frame
                    ret, frame = cap.read()
                    
                    if ret and frame is not None:
                        cap.release()
                        print(f"✅ {camera_name} camera accessible at index {index} (fallback detection)")
                        return True, {
                            'index': index,
                            'width': width,
                            'height': height,
                            'ip_address': ip_address,
                            'method': 'opencv_fallback'
                        }
                
                cap.release()
            except Exception as e:
                pass
        
        # Try with different backends
        backends = [
            cv2.CAP_DSHOW,
            cv2.CAP_MSMF,
            cv2.CAP_V4L2,
            cv2.CAP_GSTREAMER
        ]
        
        for backend in backends:
            for index in range(0, 5):
                try:
                    cap = cv2.VideoCapture(index, backend)
                    if cap.isOpened():
                        ret, frame = cap.read()
                        cap.release()
                        if ret and frame is not None:
                            print(f"✅ {camera_name} camera accessible with backend {backend} at index {index}")
                            return True, {
                                'index': index,
                                'backend': backend,
                                'ip_address': ip_address,
                                'method': 'opencv_backend'
                            }
                    cap.release()
                except Exception:
                    pass
        
        # Camera IP is reachable but OpenCV can't access it
        print(f"⚠️ {camera_name} camera IP reachable but not accessible via OpenCV")
        return False, {
            'error': 'IP reachable but not accessible via OpenCV',
            'ip_reachable': True,
            'ip_address': ip_address
        }
    
    def find_target_cameras(self) -> Dict[str, Dict]:
        """
        Find target GigE cameras.
        Returns camera information for BF and OD cameras.
        """
        print("\n🎯 GIGE CAMERA DETECTION")
        print("=" * 60)
        print(f"🔍 Searching for GigE cameras:")
        print(f"   BF Camera: {self.target_cameras['BF']} @ {self.gige_ips['BF']}")
        print(f"   OD Camera: {self.target_cameras['OD']} @ {self.gige_ips['OD']}")
        print("=" * 60)
        
        result = {
            'bf_camera': {
                'connected': False,
                'device_name': None,
                'error': None,
                'ip_address': self.gige_ips['BF']
            },
            'od_camera': {
                'connected': False,
                'device_name': None,
                'error': None,
                'ip_address': self.gige_ips['OD']
            }
        }
        
        # Test BF camera
        bf_success, bf_info = self.test_gige_camera_access('BF')
        if bf_success:
            result['bf_camera']['connected'] = True
            result['bf_camera']['device_name'] = self.target_cameras['BF']
            result['bf_camera'].update(bf_info)
            print(f"✅ BF Camera detected and accessible")
        else:
            result['bf_camera']['error'] = bf_info.get('error', 'Connection failed') if bf_info else 'Connection failed'
            print(f"❌ BF Camera not accessible")
        
        # Test OD camera
        od_success, od_info = self.test_gige_camera_access('OD')
        if od_success:
            result['od_camera']['connected'] = True
            result['od_camera']['device_name'] = self.target_cameras['OD']
            result['od_camera'].update(od_info)
            print(f"✅ OD Camera detected and accessible")
        else:
            result['od_camera']['error'] = od_info.get('error', 'Connection failed') if od_info else 'Connection failed'
            print(f"❌ OD Camera not accessible")
        
        # Summary
        print(f"\n🏁 GIGE DETECTION RESULTS")
        print("=" * 50)
        bf_status = "✅ CONNECTED" if result['bf_camera']['connected'] else "❌ DISCONNECTED"
        od_status = "✅ CONNECTED" if result['od_camera']['connected'] else "❌ DISCONNECTED"
        
        print(f"BF Camera ({self.gige_ips['BF']}): {bf_status}")
        if result['bf_camera']['error']:
            print(f"  └── {result['bf_camera']['error']}")
        
        print(f"OD Camera ({self.gige_ips['OD']}): {od_status}")
        if result['od_camera']['error']:
            print(f"  └── {result['od_camera']['error']}")
        
        total_connected = sum([result['bf_camera']['connected'], result['od_camera']['connected']])
        print(f"Total cameras connected: {total_connected}/2")
        print("=" * 50)
        
        return result
    
    def get_camera_status_for_legacy_system(self) -> Dict[str, any]:
        """
        Get camera status in the format expected by legacy system components.
        """
        detection_result = self.find_target_cameras()
        
        return {
            'bf_camera_connected': detection_result['bf_camera']['connected'],
            'bf_camera_error': detection_result['bf_camera']['error'],
            'od_camera_connected': detection_result['od_camera']['connected'],
            'od_camera_error': detection_result['od_camera']['error']
        }

# Global instance for use throughout the application
gige_camera_detector = GigECameraDetector()
