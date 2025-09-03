"""
Test script to verify loading spinner functionality before integrating with main application.
"""

import tkinter as tk
import threading
import time
from loading_spinner import LoadingSpinner, LoadingButton, show_loading_overlay


def test_loading_components():
    """Test the loading components in a simple environment."""
    
    root = tk.Tk()
    root.title("Loading Components Test - WELVISION")
    root.geometry("800x600")
    root.configure(bg="#0a2158")
    
    # Test 1: Sign In Button Loading (Login Page simulation)
    login_frame = tk.LabelFrame(root, text="1. Login Page - Sign In Button Test", 
                               font=("Arial", 14, "bold"), fg="white", bg="#0a2158")
    login_frame.pack(fill="x", padx=20, pady=10)
    
    login_content = tk.Frame(login_frame, bg="#0a2158")
    login_content.pack(pady=10)
    
    # Simulate login fields
    tk.Label(login_content, text="Employee ID:", fg="white", bg="#0a2158").pack()
    employee_entry = tk.Entry(login_content, width=30)
    employee_entry.pack(pady=5)
    
    tk.Label(login_content, text="Password:", fg="white", bg="#0a2158").pack()
    password_entry = tk.Entry(login_content, width=30, show="*")
    password_entry.pack(pady=5)
    
    # Sign In button with loading
    button_container = tk.Frame(login_content, bg="#0a2158")
    button_container.pack(pady=10)
    
    sign_in_btn = tk.Button(button_container, text="Sign In", 
                           font=("Arial", 12, "bold"), bg="#007bff", fg="white",
                           width=20, height=2)
    sign_in_btn.pack()
    
    # Add loading functionality
    sign_in_loading = LoadingButton(sign_in_btn, spinner_color="#ffffff")
    
    def simulate_login():
        print("🔐 Simulating login process...")
        sign_in_loading.show_loading("Signing In...")
        
        # Simulate authentication delay
        def complete_login():
            time.sleep(2)  # Simulate processing time
            root.after(0, lambda: sign_in_loading.hide_loading())
            root.after(0, lambda: print("✅ Login simulation completed"))
        
        threading.Thread(target=complete_login, daemon=True).start()
    
    sign_in_loading.set_loading_command(simulate_login)
    
    # Add Enter key binding
    def on_enter_key(event):
        sign_in_btn.config(bg="#0056b3")  # Darker blue
        simulate_login()
        root.after(200, lambda: sign_in_btn.config(bg="#007bff"))  # Restore color
    
    root.bind("<Return>", on_enter_key)
    
    # Test 2: Start Button Loading (Inference Page simulation)
    inference_frame = tk.LabelFrame(root, text="2. Inference Page - Start Button Test", 
                                   font=("Arial", 14, "bold"), fg="white", bg="#0a2158")
    inference_frame.pack(fill="x", padx=20, pady=10)
    
    inference_content = tk.Frame(inference_frame, bg="#0a2158")
    inference_content.pack(pady=10)
    
    start_inference_btn = tk.Button(inference_content, text="Start", 
                                   font=("Arial", 14, "bold"), bg="#28a745", fg="white",
                                   width=10, height=1)
    start_inference_btn.pack(side=tk.LEFT, padx=10)
    
    # Add loading functionality
    start_inference_loading = LoadingButton(start_inference_btn, spinner_color="#ffffff")
    
    def simulate_start_inspection():
        print("🚀 Simulating inspection start...")
        start_inference_loading.show_loading("Starting...")
        
        def complete_start():
            time.sleep(3)  # Simulate longer process
            root.after(0, lambda: start_inference_loading.hide_loading())
            root.after(0, lambda: print("✅ Inspection start simulation completed"))
        
        threading.Thread(target=complete_start, daemon=True).start()
    
    start_inference_loading.set_loading_command(simulate_start_inspection)
    
    # Test 3: Start Preview Button Loading (Settings Page simulation)
    settings_frame = tk.LabelFrame(root, text="3. Settings Page - Start Preview Button Test", 
                                  font=("Arial", 14, "bold"), fg="white", bg="#0a2158")
    settings_frame.pack(fill="x", padx=20, pady=10)
    
    settings_content = tk.Frame(settings_frame, bg="#0a2158")
    settings_content.pack(pady=10)
    
    start_preview_btn = tk.Button(settings_content, text="▶ Start Preview", 
                                 font=("Arial", 12, "bold"), bg="#28a745", fg="white",
                                 padx=20, pady=8)
    start_preview_btn.pack(side=tk.LEFT, padx=10)
    
    # Add loading functionality
    start_preview_loading = LoadingButton(start_preview_btn, spinner_color="#ffffff")
    
    def simulate_start_preview():
        print("🎥 Simulating preview start...")
        start_preview_loading.show_loading("Starting...")
        
        def complete_preview():
            time.sleep(2.5)  # Simulate process
            root.after(0, lambda: start_preview_loading.hide_loading())
            root.after(0, lambda: print("✅ Preview start simulation completed"))
        
        threading.Thread(target=complete_preview, daemon=True).start()
    
    start_preview_loading.set_loading_command(simulate_start_preview)
    
    # Test 4: Start System Button Loading (System Check Page simulation)
    system_frame = tk.LabelFrame(root, text="4. System Check Page - Start System Button Test", 
                                font=("Arial", 14, "bold"), fg="white", bg="#0a2158")
    system_frame.pack(fill="x", padx=20, pady=10)
    
    system_content = tk.Frame(system_frame, bg="#0a2158")
    system_content.pack(pady=10)
    
    start_system_btn = tk.Button(system_content, text="START SYSTEM", 
                                font=("Arial", 12, "bold"), bg="#28a745", fg="white",
                                width=18, height=2)
    start_system_btn.pack(side=tk.LEFT, padx=10)
    
    # Add loading functionality
    start_system_loading = LoadingButton(start_system_btn, spinner_color="#ffffff")
    
    def simulate_start_system():
        print("⚙️ Simulating system start...")
        start_system_loading.show_loading("Starting...")
        
        def complete_system():
            time.sleep(4)  # Simulate longer system start
            root.after(0, lambda: start_system_loading.hide_loading())
            root.after(0, lambda: print("✅ System start simulation completed"))
        
        threading.Thread(target=complete_system, daemon=True).start()
    
    start_system_loading.set_loading_command(simulate_start_system)
    
    # Test 5: Loading Overlay Test
    overlay_frame = tk.LabelFrame(root, text="5. Loading Overlay Test", 
                                 font=("Arial", 14, "bold"), fg="white", bg="#0a2158")
    overlay_frame.pack(fill="x", padx=20, pady=10)
    
    overlay_content = tk.Frame(overlay_frame, bg="#0a2158")
    overlay_content.pack(pady=10)
    
    overlay_btn = tk.Button(overlay_content, text="Show Loading Overlay", 
                           font=("Arial", 12, "bold"), bg="#17a2b8", fg="white")
    overlay_btn.pack()
    
    def show_test_overlay():
        overlay = show_loading_overlay(root, "Processing data...")
        # Auto-hide after 3 seconds
        root.after(3000, overlay.hide)
    
    overlay_btn.config(command=show_test_overlay)
    
    # Instructions
    instructions = tk.Label(root, text="Press Enter to test Sign In button • Click buttons to test loading functionality", 
                           font=("Arial", 10), fg="white", bg="#0a2158")
    instructions.pack(pady=10)
    
    # Status display
    status_label = tk.Label(root, text="Ready - Test loading components", 
                           font=("Arial", 10), fg="lightgreen", bg="#0a2158")
    status_label.pack()
    
    print("🧪 Loading components test interface ready")
    print("Test each button to verify loading functionality:")
    print("1. Sign In - Shows loading for 2 seconds")
    print("2. Start - Shows loading for 3 seconds") 
    print("3. Start Preview - Shows loading for 2.5 seconds")
    print("4. Start System - Shows loading for 4 seconds")
    print("5. Loading Overlay - Shows overlay for 3 seconds")
    
    root.mainloop()


if __name__ == "__main__":
    test_loading_components()
