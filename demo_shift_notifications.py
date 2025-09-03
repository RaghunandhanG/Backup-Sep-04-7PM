"""
Live Demo of Shift Notifications

This script temporarily modifies one shift time to trigger a notification 
in the next minute for demonstration purposes.
"""

import tkinter as tk
import time
import threading
from datetime import datetime, timedelta
from popup_alert_system import PopupAlertSystem


class DemoApp(tk.Tk):
    """Demo application for shift notifications"""
    def __init__(self):
        super().__init__()
        self.title("Shift Notification Live Demo")
        self.geometry("500x400")
        self.configure(bg="#0a2158")
        
        # Create demo interface
        self.create_demo_interface()
        
        # Initialize popup system
        self.popup_system = PopupAlertSystem(self)
        
        # Schedule a demo notification
        self.schedule_demo_notification()
    
    def create_demo_interface(self):
        """Create demo interface"""
        # Title
        title = tk.Label(self, text="WelVision Shift Notification Demo", 
                        font=("Arial", 16, "bold"), fg="white", bg="#0a2158")
        title.pack(pady=20)
        
        # Current time display
        self.time_label = tk.Label(self, text="", font=("Arial", 14), 
                                  fg="white", bg="#0a2158")
        self.time_label.pack(pady=10)
        
        # Status label
        self.status_label = tk.Label(self, text="Initializing...", 
                                    font=("Arial", 12), fg="yellow", bg="#0a2158")
        self.status_label.pack(pady=10)
        
        # Shift schedule
        schedule_frame = tk.Frame(self, bg="#0a2158")
        schedule_frame.pack(pady=20, padx=20, fill="both", expand=True)
        
        schedule_title = tk.Label(schedule_frame, text="Shift Schedule:", 
                                 font=("Arial", 14, "bold"), fg="white", bg="#0a2158")
        schedule_title.pack(anchor="w")
        
        shifts = [
            "🔔 Shift A ends at 2:30 PM",
            "🔔 Shift B ends at 11:00 PM", 
            "🔔 Shift C ends at 6:00 AM"
        ]
        
        for shift in shifts:
            shift_label = tk.Label(schedule_frame, text=shift, 
                                  font=("Arial", 11), fg="white", bg="#0a2158")
            shift_label.pack(anchor="w", pady=2)
        
        # Demo info
        demo_info = tk.Label(schedule_frame, 
                            text="\nDemo: A notification will appear in ~30 seconds\nto demonstrate the shift notification system.",
                            font=("Arial", 10), fg="lightblue", bg="#0a2158", justify="left")
        demo_info.pack(anchor="w", pady=10)
        
        # Close button
        close_btn = tk.Button(self, text="Close Demo", font=("Arial", 12), 
                             bg="#dc3545", fg="white", command=self.destroy)
        close_btn.pack(pady=20)
        
        # Update time every second
        self.update_time()
    
    def update_time(self):
        """Update current time display"""
        current_time = datetime.now().strftime("%I:%M:%S %p")
        self.time_label.config(text=f"Current Time: {current_time}")
        self.after(1000, self.update_time)
    
    def schedule_demo_notification(self):
        """Schedule a demo notification in 30 seconds"""
        future_time = datetime.now() + timedelta(seconds=30)
        
        # Temporarily modify Shift A to trigger in 30 seconds
        original_hour = self.popup_system.condition_monitors['shift_a_end']['target_hour']
        original_minute = self.popup_system.condition_monitors['shift_a_end']['target_minute']
        
        self.popup_system.condition_monitors['shift_a_end']['target_hour'] = future_time.hour
        self.popup_system.condition_monitors['shift_a_end']['target_minute'] = future_time.minute
        
        self.status_label.config(text=f"Demo notification scheduled for {future_time.strftime('%I:%M:%S %p')}")
        
        # Reset after demo
        def reset_original_time():
            self.popup_system.condition_monitors['shift_a_end']['target_hour'] = original_hour
            self.popup_system.condition_monitors['shift_a_end']['target_minute'] = original_minute
            self.status_label.config(text="Demo completed - original schedule restored")
        
        self.after(35000, reset_original_time)  # Reset after 35 seconds
    
    def destroy(self):
        """Clean up"""
        if hasattr(self, 'popup_system'):
            self.popup_system.stop_monitoring()
        super().destroy()


def run_demo():
    """Run the live demo"""
    print("🎬 Starting Shift Notification Live Demo")
    print("=" * 50)
    print("A popup notification will appear in ~30 seconds")
    print("This demonstrates how the shift notifications work")
    print("=" * 50)
    
    app = DemoApp()
    
    try:
        app.mainloop()
    except KeyboardInterrupt:
        print("\n⚠️ Demo interrupted by user")
    finally:
        print("\n✅ Demo completed")


if __name__ == "__main__":
    try:
        run_demo()
    except Exception as e:
        print(f"❌ Demo failed: {e}")
        import traceback
        traceback.print_exc()
