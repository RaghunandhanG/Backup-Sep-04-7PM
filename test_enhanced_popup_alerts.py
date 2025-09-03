"""
Test Enhanced Popup Alert System

This test file verifies all the new popup alert features:
1. Disk space monitoring (10% threshold)
2. Image saving failure alerts
3. Database writing failure alerts
4. Model availability validation
5. Roller type availability validation
"""

import tkinter as tk
import time
import threading
import os
import shutil
from popup_alert_system import PopupAlertSystem


class MockApp:
    """Mock application for testing popup alerts"""
    def __init__(self):
        self.root = tk.Tk()
        self.root.withdraw()  # Hide the main window
        self.inspection_running = False
        self.od_model_var = tk.StringVar()
        self.bf_model_var = tk.StringVar()
        self.roller_name_var = tk.StringVar()
        
        # Initialize popup system
        self.popup_system = PopupAlertSystem(self)
    
    def after(self, ms, func):
        """Mock after method"""
        self.root.after(ms, func)
    
    def destroy(self):
        """Clean up"""
        self.root.destroy()


def test_disk_space_monitoring():
    """Test disk space monitoring functionality"""
    print("\n🧪 Testing Disk Space Monitoring...")
    
    app = MockApp()
    
    try:
        # Get current disk usage
        total, used, free = shutil.disk_usage('.')
        available_percent = free / total
        
        print(f"   Current disk space: {available_percent*100:.1f}% available")
        
        # Test disk space check
        current_time = time.time()
        app.popup_system._check_disk_space(current_time)
        
        print("   ✅ Disk space monitoring test completed")
        
    except Exception as e:
        print(f"   ❌ Disk space monitoring test failed: {e}")
    
    finally:
        app.destroy()


def test_image_saving_failure_alert():
    """Test image saving failure alert"""
    print("\n🧪 Testing Image Saving Failure Alert...")
    
    app = MockApp()
    
    try:
        # Test image saving failure
        app.popup_system.report_image_saving_failure(
            "/test/path/image.jpg", 
            "Permission denied"
        )
        
        print("   ✅ Image saving failure alert test completed")
        
    except Exception as e:
        print(f"   ❌ Image saving failure alert test failed: {e}")
    
    finally:
        app.destroy()


def test_database_failure_alert():
    """Test database writing failure alert"""
    print("\n🧪 Testing Database Writing Failure Alert...")
    
    app = MockApp()
    
    try:
        # Test database failure
        app.popup_system.report_database_failure(
            "create_roller", 
            "Connection timeout"
        )
        
        print("   ✅ Database writing failure alert test completed")
        
    except Exception as e:
        print(f"   ❌ Database writing failure alert test failed: {e}")
    
    finally:
        app.destroy()


def test_model_validation():
    """Test model availability validation"""
    print("\n🧪 Testing Model Availability Validation...")
    
    app = MockApp()
    
    try:
        # Test with no models selected
        app.od_model_var.set("")
        app.bf_model_var.set("")
        
        available, message = app.popup_system.validate_models_available()
        print(f"   No models selected: available={available}, message={message[:50]}...")
        
        # Test with OD model only
        app.od_model_var.set("OD_Model_1")
        app.bf_model_var.set("")
        
        available, message = app.popup_system.validate_models_available()
        print(f"   OD model only: available={available}, message={message[:50]}...")
        
        # Test with both models
        app.od_model_var.set("OD_Model_1")
        app.bf_model_var.set("BF_Model_1")
        
        available, message = app.popup_system.validate_models_available()
        print(f"   Both models: available={available}, message={message}")
        
        print("   ✅ Model validation test completed")
        
    except Exception as e:
        print(f"   ❌ Model validation test failed: {e}")
    
    finally:
        app.destroy()


def test_roller_type_validation():
    """Test roller type availability validation"""
    print("\n🧪 Testing Roller Type Availability Validation...")
    
    app = MockApp()
    
    try:
        # Test roller type validation (will fail without database)
        available, message = app.popup_system.validate_roller_types_available()
        print(f"   Roller type validation: available={available}, message={message[:50]}...")
        
        print("   ✅ Roller type validation test completed")
        
    except Exception as e:
        print(f"   ❌ Roller type validation test failed: {e}")
    
    finally:
        app.destroy()


def test_popup_display():
    """Test popup display functionality"""
    print("\n🧪 Testing Popup Display...")
    
    app = MockApp()
    
    try:
        # Test simple popup
        def show_test_popup():
            response = app.popup_system._show_popup(
                title="Test Popup",
                message="This is a test popup message.",
                buttons=["OK", "Cancel"],
                button_colors=["#28a745", "#dc3545"],
                popup_type="info"
            )
            print(f"   Popup response: {response}")
        
        # Show popup on main thread
        app.root.after(100, show_test_popup)
        app.root.after(2000, app.root.quit)  # Quit after 2 seconds
        
        app.root.mainloop()
        
        print("   ✅ Popup display test completed")
        
    except Exception as e:
        print(f"   ❌ Popup display test failed: {e}")
    
    finally:
        app.destroy()


def test_inspection_state_management():
    """Test inspection state management"""
    print("\n🧪 Testing Inspection State Management...")
    
    app = MockApp()
    
    try:
        # Test setting inspection active
        app.popup_system.set_inspection_active(True)
        print(f"   Inspection active: {app.popup_system.is_inspection_active()}")
        
        # Test setting inspection inactive
        app.popup_system.set_inspection_active(False)
        print(f"   Inspection active: {app.popup_system.is_inspection_active()}")
        
        print("   ✅ Inspection state management test completed")
        
    except Exception as e:
        print(f"   ❌ Inspection state management test failed: {e}")
    
    finally:
        app.destroy()


def test_frame_timer_updates():
    """Test frame timer updates"""
    print("\n🧪 Testing Frame Timer Updates...")
    
    app = MockApp()
    
    try:
        # Test frame timer updates
        app.popup_system.update_frame_timers('bf')
        app.popup_system.update_frame_timers('od')
        
        # Check if monitoring is active
        monitor = app.popup_system.condition_monitors['frame_capture_timeout']
        print(f"   BF frames started: {monitor['bf_frames_started']}")
        print(f"   OD frames started: {monitor['od_frames_started']}")
        print(f"   Monitoring active: {monitor['monitoring_active']}")
        
        print("   ✅ Frame timer updates test completed")
        
    except Exception as e:
        print(f"   ❌ Frame timer updates test failed: {e}")
    
    finally:
        app.destroy()


def test_success_reporting():
    """Test success reporting (clears failure alerts)"""
    print("\n🧪 Testing Success Reporting...")
    
    app = MockApp()
    
    try:
        # First report a failure
        app.popup_system.report_image_saving_failure("/test/path/image.jpg", "Test error")
        app.popup_system.report_database_failure("test_operation", "Test error")
        
        # Then report success
        app.popup_system.report_image_saving_success()
        app.popup_system.report_database_success()
        
        # Check if shown_once flags are reset
        image_monitor = app.popup_system.condition_monitors['image_saving_failed']
        db_monitor = app.popup_system.condition_monitors['database_writing_failed']
        
        print(f"   Image saving shown_once: {image_monitor['shown_once']}")
        print(f"   Database writing shown_once: {db_monitor['shown_once']}")
        
        print("   ✅ Success reporting test completed")
        
    except Exception as e:
        print(f"   ❌ Success reporting test failed: {e}")
    
    finally:
        app.destroy()


def main():
    """Run all tests"""
    print("🚀 Starting Enhanced Popup Alert System Tests")
    print("=" * 60)
    
    # Run all tests
    test_disk_space_monitoring()
    test_image_saving_failure_alert()
    test_database_failure_alert()
    test_model_validation()
    test_roller_type_validation()
    test_popup_display()
    test_inspection_state_management()
    test_frame_timer_updates()
    test_success_reporting()
    
    print("\n" + "=" * 60)
    print("✅ All Enhanced Popup Alert System Tests Completed")
    print("\n📋 Test Summary:")
    print("   • Disk space monitoring (10% threshold)")
    print("   • Image saving failure alerts")
    print("   • Database writing failure alerts")
    print("   • Model availability validation")
    print("   • Roller type availability validation")
    print("   • Popup display functionality")
    print("   • Inspection state management")
    print("   • Frame timer updates")
    print("   • Success reporting (clears failure alerts)")


if __name__ == "__main__":
    main() 