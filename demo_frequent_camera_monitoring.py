#!/usr/bin/env python3
"""
Demonstration of Frequent Camera Monitoring

This script demonstrates the improved camera monitoring frequency
that checks camera connectivity every 0.5 seconds instead of 5 seconds.

Usage:
    python demo_frequent_camera_monitoring.py
"""

import sys
import os
import time
import threading

# Add the current directory to the path so we can import our modules
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

def demo_frequent_monitoring():
    """Demonstrate the frequent camera monitoring"""
    print("🚀 Camera Monitoring Frequency Demonstration")
    print("=" * 60)
    print("📋 This demo shows camera monitoring every 0.5 seconds")
    print("📋 Previous version: 5 seconds (too slow)")
    print("📋 New version: 0.5 seconds (much more responsive)")
    print("=" * 60)
    
    try:
        from camera_monitoring_system import CameraMonitoringSystem
        
        # Create monitoring system with 0.5 second interval
        monitor = CameraMonitoringSystem(check_interval=0.5)
        
        print(f"✅ Camera monitor initialized with {monitor.get_check_interval()} second interval")
        
        # Start monitoring
        monitor.start_monitoring()
        print("✅ Camera monitoring started")
        
        # Monitor for 10 seconds to show frequent checking
        print("\n📊 Monitoring camera status for 10 seconds...")
        print("   (You should see frequent status updates)")
        print("-" * 60)
        
        start_time = time.time()
        last_status_time = 0
        
        while time.time() - start_time < 10:
            current_time = time.time()
            
            # Show status every 2 seconds to avoid spam
            if current_time - last_status_time >= 2:
                status = monitor.get_camera_status()
                bf_connected = status['BF']['connected']
                od_connected = status['OD']['connected']
                
                elapsed = current_time - start_time
                print(f"⏱️  {elapsed:.1f}s: BF={bf_connected}, OD={od_connected}")
                last_status_time = current_time
            
            time.sleep(0.1)
        
        # Stop monitoring
        monitor.stop_monitoring()
        print("-" * 60)
        print("✅ Camera monitoring stopped")
        
        # Show final status
        final_status = monitor.get_camera_status()
        print(f"\n🏁 Final Status:")
        print(f"   BF Camera: {'✅ Connected' if final_status['BF']['connected'] else '❌ Disconnected'}")
        print(f"   OD Camera: {'✅ Connected' if final_status['OD']['connected'] else '❌ Disconnected'}")
        
        print(f"\n📈 Monitoring Frequency: Every {monitor.get_check_interval()} seconds")
        print("🎯 This provides much faster response to camera disconnections!")
        
        return True
        
    except Exception as e:
        print(f"❌ Demo failed: {e}")
        return False

def compare_monitoring_frequencies():
    """Compare different monitoring frequencies"""
    print("\n📊 Monitoring Frequency Comparison")
    print("=" * 50)
    
    frequencies = [
        (5.0, "Original (5 seconds)"),
        (1.0, "Medium (1 second)"),
        (0.5, "High (0.5 seconds)"),
        (0.2, "Very High (0.2 seconds)")
    ]
    
    print("Frequency | Response Time | Detection Speed")
    print("-" * 50)
    
    for interval, description in frequencies:
        # Calculate response time (worst case)
        response_time = interval * 3  # 3 consecutive failures
        detection_speed = "Slow" if interval >= 2 else "Medium" if interval >= 0.5 else "Fast"
        
        print(f"{interval:8.1f}s | {response_time:11.1f}s | {detection_speed}")
    
    print("\n💡 Recommendation: 0.5 seconds provides optimal balance")
    print("   - Fast enough for quick detection")
    print("   - Not too frequent to impact performance")

if __name__ == "__main__":
    try:
        # Run the demonstration
        success = demo_frequent_monitoring()
        
        if success:
            # Show frequency comparison
            compare_monitoring_frequencies()
            
            print("\n🎉 Demonstration completed successfully!")
            print("✅ Camera monitoring is now much more frequent and responsive")
        else:
            print("\n❌ Demonstration failed")
            sys.exit(1)
            
    except KeyboardInterrupt:
        print("\n⏹️ Demonstration interrupted by user")
        sys.exit(1)
    except Exception as e:
        print(f"\n💥 Unexpected error: {e}")
        sys.exit(1) 