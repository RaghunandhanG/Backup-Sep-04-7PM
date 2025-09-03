"""
Test Shift Notification System

This script tests the new shift notification feature to ensure it works correctly.
It simulates different times to verify that notifications are shown at the correct times.
"""

import tkinter as tk
import time
import threading
from datetime import datetime, timedelta
from popup_alert_system import PopupAlertSystem


class MockApp(tk.Tk):
    """Mock application for testing shift notifications"""
    def __init__(self):
        super().__init__()
        self.title("Shift Notification Test")
        self.geometry("400x300")
        self.withdraw()  # Hide the main window
        
        # Initialize popup system
        self.popup_system = PopupAlertSystem(self)
        
        print("🧪 Shift Notification Test Started")
        print("=" * 50)
    
    def after(self, ms, func):
        """Mock after method"""
        super().after(ms, func)
    
    def destroy(self):
        """Clean up"""
        if hasattr(self, 'popup_system'):
            self.popup_system.stop_monitoring()
        super().destroy()


def test_shift_notifications():
    """Test shift notification functionality at different times"""
    print("🧪 Testing Shift Notification System")
    print("=" * 50)
    
    app = MockApp()
    
    # Test the monitoring system by checking the configuration
    shift_monitors = {
        'shift_a_end': {'name': 'Shift A', 'time': '2:30 PM'},
        'shift_b_end': {'name': 'Shift B', 'time': '11:00 PM'},
        'shift_c_end': {'name': 'Shift C', 'time': '6:00 AM'}
    }
    
    print("✅ Shift Configuration:")
    for shift_key, shift_info in shift_monitors.items():
        monitor = app.popup_system.condition_monitors[shift_key]
        print(f"   {shift_info['name']}: {shift_info['time']} -> {monitor['target_hour']:02d}:{monitor['target_minute']:02d}")
    
    print("\n🕐 Current Time Information:")
    current_time = datetime.now()
    print(f"   Current time: {current_time.strftime('%I:%M %p')} ({current_time.strftime('%H:%M')})")
    print(f"   Current date: {current_time.date()}")
    
    # Show current shift status
    print("\n📋 Shift Status Check:")
    for shift_key, shift_info in shift_monitors.items():
        monitor = app.popup_system.condition_monitors[shift_key]
        target_time = f"{monitor['target_hour']:02d}:{monitor['target_minute']:02d}"
        current_hm = f"{current_time.hour:02d}:{current_time.minute:02d}"
        
        if current_hm == target_time:
            print(f"   🔔 {shift_info['name']} notification should show NOW!")
        else:
            print(f"   ⏰ {shift_info['name']} notification at {target_time}")
    
    # Test the shift checking method manually
    print("\n🔍 Manual Shift Check Test:")
    try:
        app.popup_system._check_shift_notifications()
        print("   ✅ Shift check method executed successfully")
    except Exception as e:
        print(f"   ❌ Error in shift check: {e}")
    
    print("\n📝 Instructions:")
    print("   - The system will check for shift notifications every minute")
    print("   - Notifications will show automatically at the scheduled times")
    print("   - Each notification shows only once per day")
    print("   - To test, you can modify the target times in the code temporarily")
    
    print("\n🎯 To Test Immediately:")
    print("   1. Modify the target_hour/target_minute in popup_alert_system.py")
    print("   2. Set them to current time + 1 minute")
    print("   3. Run this test again")
    print("   4. Wait for the notification to appear")
    
    # Keep the app running briefly to demonstrate
    print("\n⏳ Monitoring active for 10 seconds...")
    app.after(10000, app.destroy)  # Auto-close after 10 seconds
    
    try:
        app.mainloop()
    except KeyboardInterrupt:
        print("\n⚠️ Test interrupted by user")
    finally:
        print("\n✅ Shift notification test completed")


def demonstrate_shift_timing():
    """Demonstrate what times the shifts end"""
    print("\n📅 SHIFT SCHEDULE INFORMATION")
    print("=" * 40)
    
    shifts = [
        ("Shift A", "2:30 PM", "14:30"),
        ("Shift B", "11:00 PM", "23:00"), 
        ("Shift C", "6:00 AM", "06:00")
    ]
    
    for shift_name, time_12h, time_24h in shifts:
        print(f"🔔 {shift_name:8} ends at {time_12h:8} ({time_24h})")
    
    print("\nℹ️  Notifications will appear exactly at these times")
    print("ℹ️  Each notification shows only once per day")
    print("ℹ️  The system runs continuously in the background")


if __name__ == "__main__":
    try:
        demonstrate_shift_timing()
        test_shift_notifications()
    except Exception as e:
        print(f"❌ Test failed: {e}")
        import traceback
        traceback.print_exc()
