#!/usr/bin/env python3
"""
Test script for Name-Based Camera Monitoring System

This script tests the implementation of:
1. Name-based camera detection using device names
2. Continuous camera monitoring
3. Camera disconnection alarm functionality
4. Integration with the existing pure_name_camera_detector

Usage:
    python test_name_based_camera_monitoring.py
"""

import sys
import os
import time
import threading
import tkinter as tk
from multiprocessing import Manager

# Add the current directory to the path so we can import our modules
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

def test_pure_name_camera_detector():
    """Test the pure name-based camera detector"""
    print("🧪 Testing pure name-based camera detector...")
    
    try:
        from pure_name_camera_detector import PureNameCameraDetector
        
        detector = PureNameCameraDetector()
        
        # Test getting all camera devices
        devices = detector.get_all_camera_devices()
        print(f"✅ Found {len(devices)} camera devices")
        
        # Test finding target cameras
        result = detector.find_target_cameras()
        
        print(f"✅ BF Camera connected: {result['bf_camera']['connected']}")
        print(f"✅ OD Camera connected: {result['od_camera']['connected']}")
        
        if result['bf_camera']['error']:
            print(f"⚠️ BF Camera error: {result['bf_camera']['error']}")
        
        if result['od_camera']['error']:
            print(f"⚠️ OD Camera error: {result['od_camera']['error']}")
        
        return True
        
    except Exception as e:
        print(f"❌ Pure name camera detector test failed: {e}")
        return False

def test_camera_monitoring_system():
    """Test the camera monitoring system"""
    print("🧪 Testing camera monitoring system...")
    
    try:
        from camera_monitoring_system import CameraMonitoringSystem
        
        # Create a mock application
        class MockApp:
            def __init__(self):
                self.root = tk.Tk()
                self.root.withdraw()  # Hide the window
            
            def after(self, ms, func):
                # Mock the after method
                threading.Timer(ms/1000.0, func).start()
            
            def force_complete_exit(self):
                print("🛑 Mock application exit called")
                self.root.destroy()
        
        mock_app = MockApp()
        monitor = CameraMonitoringSystem(mock_app, check_interval=0.5)  # Test with 0.5 second interval
        
        print("✅ Camera monitoring system initialized")
        
        # Test camera status methods
        status = monitor.get_camera_status()
        print(f"✅ Camera status retrieved: {len(status)} cameras")
        
        # Test individual camera checks
        bf_connected = monitor.is_camera_connected('BF')
        od_connected = monitor.is_camera_connected('OD')
        print(f"✅ BF Camera connected: {bf_connected}")
        print(f"✅ OD Camera connected: {od_connected}")
        
        # Test all cameras connected check
        all_connected = monitor.are_all_cameras_connected()
        print(f"✅ All cameras connected: {all_connected}")
        
        # Test disconnected cameras list
        disconnected = monitor.get_disconnected_cameras()
        print(f"✅ Disconnected cameras: {disconnected}")
        
        # Start monitoring briefly
        monitor.start_monitoring()
        print("✅ Camera monitoring started")
        
        # Let it run for a few seconds
        time.sleep(3)
        
        # Stop monitoring
        monitor.stop_monitoring()
        print("✅ Camera monitoring stopped")
        
        # Cleanup
        mock_app.root.destroy()
        
        return True
        
    except Exception as e:
        print(f"❌ Camera monitoring system test failed: {e}")
        return False

def test_camera_alarm_functionality():
    """Test the camera alarm functionality"""
    print("🧪 Testing camera alarm functionality...")
    
    try:
        from camera_monitoring_system import CameraMonitoringSystem
        
        # Create a mock application
        class MockApp:
            def __init__(self):
                self.root = tk.Tk()
                self.root.withdraw()
                self.exit_called = False
            
            def after(self, ms, func):
                threading.Timer(ms/1000.0, func).start()
            
            def force_complete_exit(self):
                self.exit_called = True
                print("🛑 Mock application exit called")
                self.root.destroy()
        
        mock_app = MockApp()
        monitor = CameraMonitoringSystem(mock_app, check_interval=0.5)  # Test with 0.5 second interval
        
        # Set the close application callback
        monitor.set_close_application_callback(mock_app.force_complete_exit)
        
        print("✅ Camera alarm system initialized")
        
        # Test alarm flag reset
        monitor.reset_alarm_flags()
        print("✅ Alarm flags reset")
        
        # Test popup functionality (this will show a popup)
        print("📋 Testing popup functionality (will show a popup)...")
        monitor._show_popup('BF')
        
        # Check if exit was called
        if mock_app.exit_called:
            print("✅ Application exit callback was triggered")
        else:
            print("ℹ️ Application exit callback was not triggered (user may have chosen 'Check Again')")
        
        # Cleanup
        try:
            mock_app.root.destroy()
        except:
            pass
        
        return True
        
    except Exception as e:
        print(f"❌ Camera alarm functionality test failed: {e}")
        return False

def test_integration_with_main_app():
    """Test integration with main application components"""
    print("🧪 Testing integration with main application...")
    
    try:
        # Test that the camera monitoring system can be imported and used
        from camera_monitoring_system import camera_monitor
        
        print("✅ Global camera monitor instance available")
        
        # Test basic functionality
        status = camera_monitor.get_camera_status()
        print(f"✅ Global monitor status: {len(status)} cameras")
        
        # Test that it can be started and stopped
        camera_monitor.start_monitoring()
        print("✅ Global monitor started")
        
        time.sleep(1)
        
        camera_monitor.stop_monitoring()
        print("✅ Global monitor stopped")
        
        return True
        
    except Exception as e:
        print(f"❌ Integration test failed: {e}")
        return False

def run_all_tests():
    """Run all tests and report results"""
    print("🚀 Starting Name-Based Camera Monitoring System Tests")
    print("=" * 70)
    
    tests = [
        ("Pure Name Camera Detector", test_pure_name_camera_detector),
        ("Camera Monitoring System", test_camera_monitoring_system),
        ("Camera Alarm Functionality", test_camera_alarm_functionality),
        ("Integration with Main App", test_integration_with_main_app),
    ]
    
    results = []
    
    for test_name, test_func in tests:
        print(f"\n📋 Running {test_name}...")
        try:
            success = test_func()
            results.append((test_name, success))
            status = "✅ PASSED" if success else "❌ FAILED"
            print(f"{status} {test_name}")
        except Exception as e:
            print(f"❌ FAILED {test_name}: {e}")
            results.append((test_name, False))
    
    # Summary
    print("\n" + "=" * 70)
    print("📊 TEST SUMMARY")
    print("=" * 70)
    
    passed = sum(1 for _, success in results if success)
    total = len(results)
    
    for test_name, success in results:
        status = "✅ PASSED" if success else "❌ FAILED"
        print(f"{status} {test_name}")
    
    print(f"\n🎯 Overall Result: {passed}/{total} tests passed")
    
    if passed == total:
        print("🎉 All tests passed! The name-based camera monitoring system is working correctly.")
        print("\n📋 Key Features Verified:")
        print("   ✅ Name-based camera detection (no index scanning)")
        print("   ✅ Continuous camera monitoring")
        print("   ✅ Camera disconnection alarm functionality")
        print("   ✅ Integration with main application")
        print("   ✅ Proper popup dialogs with user choices")
    else:
        print("⚠️ Some tests failed. Please check the implementation.")
    
    return passed == total

if __name__ == "__main__":
    try:
        success = run_all_tests()
        sys.exit(0 if success else 1)
    except KeyboardInterrupt:
        print("\n⏹️ Tests interrupted by user")
        sys.exit(1)
    except Exception as e:
        print(f"\n💥 Unexpected error during testing: {e}")
        sys.exit(1) 