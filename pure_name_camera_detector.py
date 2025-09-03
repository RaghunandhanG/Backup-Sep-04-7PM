"""
Pure Name-Based Camera Detection System
No index-based scanning - uses only device names to prevent crashes
"""

import warnings
import os
from typing import Dict, List, Optional, Tuple

class PureNameCameraDetector:
    """
    Camera detection system that uses only device names.
    No index-based scanning to prevent crashes.
    """
    
    def __init__(self):
        self.target_cameras = {
            "BF": "DFK 33GP1300e [BF]",
            "OD": "DFK 33GP1300e [OD]"
        }
        self.detected_cameras = {}
        self.suppress_opencv_warnings()
    
    def suppress_opencv_warnings(self):
        """Suppress OpenCV warnings and errors"""
        os.environ['OPENCV_LOG_LEVEL'] = 'FATAL'
        os.environ['OPENCV_VIDEOIO_PRIORITY_MSMF'] = '0'
        os.environ['OPENCV_VIDEOIO_PRIORITY_DSHOW'] = '0'
        warnings.filterwarnings("ignore", category=UserWarning)
    
    def get_all_camera_devices(self) -> List[str]:
        """
        Get list of all available camera device names.
        Uses pygrabber to enumerate devices by name only.
        """
        try:
            from pygrabber.dshow_graph import FilterGraph
            import pythoncom
            pythoncom.CoInitialize()
            graph = FilterGraph()
            devices = graph.get_input_devices()
            
            # print(f"📹 Found {len(devices)} camera devices:")
            # for i, device in enumerate(devices):
            #     print(f"   {i}: {device}")
            
            return devices
        except ImportError:
            print("⚠️ pygrabber not available - cannot enumerate camera devices")
            return []
        except Exception as e:
            print(f"❌ Error getting camera devices: {e}")
            return []
    
    def find_target_cameras(self) -> Dict[str, Dict]:
        """
        Find target cameras by device name without using indices.
        Returns camera information for BF and OD cameras.
        """
        # print("\n🎯 PURE NAME-BASED CAMERA DETECTION")
        # print("=" * 60)
        # print(f"🔍 Searching for:")
        # print(f"   BF Camera: {self.target_cameras['BF']}")
        # print(f"   OD Camera: {self.target_cameras['OD']}")
        # print("=" * 60)
        
        result = {
            'bf_camera': {
                'connected': False,
                'device_name': None,
                'error': None
            },
            'od_camera': {
                'connected': False,
                'device_name': None,
                'error': None
            }
        }
        
        try:
            # Get all available camera devices
            available_devices = self.get_all_camera_devices()
            
            if not available_devices:
                print("❌ No camera devices found")
                result['bf_camera']['error'] = "No camera devices detected"
                result['od_camera']['error'] = "No camera devices detected"
                return result
            
            # Search for target cameras by name
            for device_name in available_devices:
                if device_name == self.target_cameras['BF']:
                    # print(f"✅ Found BF Camera: {device_name}")
                    result['bf_camera']['connected'] = True
                    result['bf_camera']['device_name'] = device_name
                    result['bf_camera']['error'] = None
                
                elif device_name == self.target_cameras['OD']:
                    # print(f"✅ Found OD Camera: {device_name}")
                    result['od_camera']['connected'] = True
                    result['od_camera']['device_name'] = device_name
                    result['od_camera']['error'] = None
            
            # Set error messages for cameras not found
            if not result['bf_camera']['connected']:
                result['bf_camera']['error'] = f"BF Camera not found (Expected: {self.target_cameras['BF']})"
                print(f"❌ BF Camera not found")
            
            if not result['od_camera']['connected']:
                result['od_camera']['error'] = f"OD Camera not found (Expected: {self.target_cameras['OD']})"
                print(f"❌ OD Camera not found")
            
        except Exception as e:
            print(f"💥 Error during camera detection: {e}")
            result['bf_camera']['error'] = f"Detection error: {str(e)}"
            result['od_camera']['error'] = f"Detection error: {str(e)}"
        
        # Final results
        # print(f"\n🏁 DETECTION RESULTS")
        # print("=" * 50)
        # bf_status = "✅ CONNECTED" if result['bf_camera']['connected'] else "❌ DISCONNECTED"
        # od_status = "✅ CONNECTED" if result['od_camera']['connected'] else "❌ DISCONNECTED"
        
        # print(f"BF Camera: {bf_status}")
        # if result['bf_camera']['error']:
        #     print(f"  └── {result['bf_camera']['error']}")
        
        # print(f"OD Camera: {od_status}")
        # if result['od_camera']['error']:
        #     print(f"  └── {result['od_camera']['error']}")
        
        # total_connected = sum([result['bf_camera']['connected'], result['od_camera']['connected']])
        # print(f"Total cameras connected: {total_connected}/2")
        # print("=" * 50)
        
        return result
    
    def get_camera_status_for_legacy_system(self) -> Dict[str, any]:
        """
        Get camera status in the format expected by legacy system components.
        This maintains compatibility with existing code.
        """
        detection_result = self.find_target_cameras()
        
        return {
            'bf_camera_connected': detection_result['bf_camera']['connected'],
            'bf_camera_error': detection_result['bf_camera']['error'],
            'od_camera_connected': detection_result['od_camera']['connected'],
            'od_camera_error': detection_result['od_camera']['error']
        }
    
    def detect_cameras_safe(self) -> Tuple[bool, Dict[str, any]]:
        """
        Safe camera detection that never crashes the application.
        Returns (success, camera_info)
        """
        try:
            camera_status = self.get_camera_status_for_legacy_system()
            return True, camera_status
        except Exception as e:
            print(f"🛡️ Safe detection caught error: {e}")
            # Return safe defaults
            return False, {
                'bf_camera_connected': False,
                'bf_camera_error': f"Safe detection error: {str(e)}",
                'od_camera_connected': False,
                'od_camera_error': f"Safe detection error: {str(e)}"
            }

# Global instance for use throughout the application
pure_camera_detector = PureNameCameraDetector() 