"""
Test the updated loading system with proper button management
"""

import tkinter as tk
from loading_spinner import LoadingButton
import time
import threading

def create_test_gui():
    """Create a test GUI to verify the updated loading functionality."""
    
    root = tk.Tk()
    root.title("Updated Loading System Test")
    root.geometry("600x400")
    root.configure(bg="#f0f0f0")
    
    # Title
    title_label = tk.Label(root, text="Updated Loading System Test", 
                          font=("Arial", 16, "bold"), bg="#f0f0f0")
    title_label.pack(pady=20)
    
    # Instructions
    instructions = tk.Label(root, 
                           text="Click buttons to test:\n"
                           "• Loading spinner appears INSIDE button\n"
                           "• Button disabled after loading until 'stop' clicked\n"
                           "• Proper state management",
                           font=("Arial", 10), bg="#f0f0f0", justify="left")
    instructions.pack(pady=10)
    
    # Test frame
    test_frame = tk.Frame(root, bg="#f0f0f0")
    test_frame.pack(pady=20, expand=True, fill="both")
    
    # Test 1: Inspection Start Button
    inspection_frame = tk.Frame(test_frame, bg="#ffffff", relief="solid", bd=1)
    inspection_frame.pack(pady=10, padx=20, fill="x")
    
    tk.Label(inspection_frame, text="Inspection Test", font=("Arial", 12, "bold"), bg="#ffffff").pack(pady=5)
    
    start_btn = tk.Button(inspection_frame, text="Start Inspection", 
                         font=("Arial", 12, "bold"), fg="white", bg="#28a745",
                         width=15, height=2)
    start_btn.pack(side=tk.LEFT, padx=10, pady=10)
    
    stop_btn = tk.Button(inspection_frame, text="Stop Inspection", 
                        font=("Arial", 12, "bold"), fg="white", bg="#dc3545",
                        width=15, height=2, state="disabled")
    stop_btn.pack(side=tk.LEFT, padx=10, pady=10)
    
    # Create loading button wrapper
    start_loading = LoadingButton(start_btn, spinner_color="#ffffff")
    
    def simulate_inspection_start():
        print("🚀 Starting inspection simulation...")
        # Show loading
        start_loading.show_loading("Starting...")
        
        def background_work():
            # Simulate some work
            time.sleep(2)
            # Hide loading but keep disabled (process running)
            root.after(0, lambda: start_loading.hide_loading(keep_disabled=True))
            # Enable stop button
            root.after(0, lambda: stop_btn.config(state="normal"))
            print("✅ Inspection started - button disabled until stopped")
        
        thread = threading.Thread(target=background_work, daemon=True)
        thread.start()
    
    def simulate_inspection_stop():
        print("⏹️ Stopping inspection...")
        # Re-enable start button
        start_loading.enable_button()
        # Disable stop button
        stop_btn.config(state="disabled")
        print("✅ Inspection stopped - start button re-enabled")
    
    start_btn.config(command=simulate_inspection_start)
    stop_btn.config(command=simulate_inspection_stop)
    
    # Test 2: Preview Start Button
    preview_frame = tk.Frame(test_frame, bg="#ffffff", relief="solid", bd=1)
    preview_frame.pack(pady=10, padx=20, fill="x")
    
    tk.Label(preview_frame, text="Preview Test", font=("Arial", 12, "bold"), bg="#ffffff").pack(pady=5)
    
    preview_start_btn = tk.Button(preview_frame, text="Start Preview", 
                                 font=("Arial", 12, "bold"), fg="white", bg="#007bff",
                                 width=15, height=2)
    preview_start_btn.pack(side=tk.LEFT, padx=10, pady=10)
    
    preview_stop_btn = tk.Button(preview_frame, text="Stop Preview", 
                                font=("Arial", 12, "bold"), fg="white", bg="#dc3545",
                                width=15, height=2, state="disabled")
    preview_stop_btn.pack(side=tk.LEFT, padx=10, pady=10)
    
    # Create loading button wrapper
    preview_loading = LoadingButton(preview_start_btn, spinner_color="#ffffff")
    
    def simulate_preview_start():
        print("🎥 Starting preview simulation...")
        # Show loading
        preview_loading.show_loading("Starting...")
        
        def background_work():
            # Simulate some work
            time.sleep(1.5)
            # Hide loading but keep disabled (process running)
            root.after(0, lambda: preview_loading.hide_loading(keep_disabled=True))
            # Enable stop button
            root.after(0, lambda: preview_stop_btn.config(state="normal"))
            print("✅ Preview started - button disabled until stopped")
        
        thread = threading.Thread(target=background_work, daemon=True)
        thread.start()
    
    def simulate_preview_stop():
        print("⏹️ Stopping preview...")
        # Re-enable start button
        preview_loading.enable_button()
        # Disable stop button
        preview_stop_btn.config(state="disabled")
        print("✅ Preview stopped - start button re-enabled")
    
    preview_start_btn.config(command=simulate_preview_start)
    preview_stop_btn.config(command=simulate_preview_stop)
    
    # Test 3: System Start Button
    system_frame = tk.Frame(test_frame, bg="#ffffff", relief="solid", bd=1)
    system_frame.pack(pady=10, padx=20, fill="x")
    
    tk.Label(system_frame, text="System Test", font=("Arial", 12, "bold"), bg="#ffffff").pack(pady=5)
    
    system_start_btn = tk.Button(system_frame, text="Start System", 
                                font=("Arial", 12, "bold"), fg="white", bg="#17a2b8",
                                width=15, height=2)
    system_start_btn.pack(side=tk.LEFT, padx=10, pady=10)
    
    system_stop_btn = tk.Button(system_frame, text="Stop System", 
                               font=("Arial", 12, "bold"), fg="white", bg="#dc3545",
                               width=15, height=2, state="disabled")
    system_stop_btn.pack(side=tk.LEFT, padx=10, pady=10)
    
    # Create loading button wrapper
    system_loading = LoadingButton(system_start_btn, spinner_color="#ffffff")
    
    def simulate_system_start():
        print("🔧 Starting system simulation...")
        # Show loading
        system_loading.show_loading("Starting...")
        
        def background_work():
            # Simulate some work
            time.sleep(3)
            # Hide loading but keep disabled (process running)
            root.after(0, lambda: system_loading.hide_loading(keep_disabled=True))
            # Enable stop button
            root.after(0, lambda: system_stop_btn.config(state="normal"))
            print("✅ System started - button disabled until stopped")
        
        thread = threading.Thread(target=background_work, daemon=True)
        thread.start()
    
    def simulate_system_stop():
        print("⏹️ Stopping system...")
        # Re-enable start button
        system_loading.enable_button()
        # Disable stop button
        system_stop_btn.config(state="disabled")
        print("✅ System stopped - start button re-enabled")
    
    system_start_btn.config(command=simulate_system_start)
    system_stop_btn.config(command=simulate_system_stop)
    
    # Status display
    status_label = tk.Label(root, text="Status: Ready to test", 
                           font=("Arial", 10), bg="#f0f0f0", fg="#28a745")
    status_label.pack(pady=10)
    
    print("🧪 Updated Loading System Test Interface Ready")
    print("✨ New features:")
    print("  • Loading spinner appears INSIDE buttons")
    print("  • Buttons disabled after loading until stop clicked")
    print("  • Proper error handling for button destruction")
    print("  • Visual feedback with color changes")
    
    return root

if __name__ == "__main__":
    app = create_test_gui()
    app.mainloop()
