"""
Test the exact button disable logic implementation.
This script provides a more detailed test of the actual button states.
"""

import tkinter as tk
from tkinter import ttk
import time

class ButtonDisableTest:
    def __init__(self):
        self.root = tk.Tk()
        self.root.title("Button Disable Test")
        self.root.geometry("500x400")
        
        # Create test buttons
        self.start_button = tk.Button(self.root, text="Start", command=self.start_clicked, 
                                     bg="lightgreen", width=10, height=2)
        self.start_button.pack(pady=10)
        
        self.stop_button = tk.Button(self.root, text="Stop", command=self.stop_clicked, 
                                    bg="lightcoral", width=10, height=2)
        self.stop_button.pack(pady=10)
        
        self.reset_button = tk.Button(self.root, text="Reset", command=self.reset_clicked, 
                                     bg="lightblue", width=10, height=2)
        self.reset_button.pack(pady=10)
        
        # Status display
        self.status_text = tk.Text(self.root, height=15, width=60)
        self.status_text.pack(pady=10, padx=10, fill=tk.BOTH, expand=True)
        
        self.log("Button Disable Logic Test Started")
        self.log("Click Stop to test: Disable Start+Reset for 7 seconds")
        self.log("Click Reset to test: Disable Start only for 7 seconds")
        self.log("-" * 50)
        
    def log(self, message):
        timestamp = time.strftime("%H:%M:%S")
        self.status_text.insert(tk.END, f"[{timestamp}] {message}\n")
        self.status_text.see(tk.END)
        self.root.update()
        
    def disable_buttons_temporarily(self, button_names, duration):
        """Replicate the exact disable logic from inference_tab.py"""
        self.log(f"🔒 Disabling buttons: {button_names} for {duration} seconds")
        
        # Store original states and disable buttons
        original_states = {}
        for button_name in button_names:
            button = getattr(self, f"{button_name}_button")
            original_states[button_name] = button.cget('state')
            button.config(state='disabled')
            self.log(f"  - {button_name.capitalize()} button: DISABLED")
        
        # Re-enable after duration
        def re_enable():
            self.log(f"🔓 Re-enabling buttons after {duration} seconds:")
            for button_name in button_names:
                button = getattr(self, f"{button_name}_button")
                button.config(state='normal')
                self.log(f"  - {button_name.capitalize()} button: ENABLED")
        
        self.root.after(duration * 1000, re_enable)
        
    def start_clicked(self):
        self.log("▶️ START button clicked")
        
    def stop_clicked(self):
        self.log("⏹️ STOP button clicked")
        # Replicate exact logic from inference_tab.py
        self.log("Simulating stop_inspection_process()...")
        self.disable_buttons_temporarily(['start', 'reset'], 7)
        
    def reset_clicked(self):
        self.log("🔄 RESET button clicked")
        # Replicate exact logic from inference_tab.py
        self.disable_buttons_temporarily(['start'], 7)
        
    def run(self):
        self.root.mainloop()

if __name__ == "__main__":
    test = ButtonDisableTest()
    test.run()
