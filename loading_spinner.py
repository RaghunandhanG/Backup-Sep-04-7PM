"""
Loading Spinner Component for WELVISION Application

This module provides an elegant loading spinner that can be used across the application
to indicate when processes are loading or executing without introducing artificial delays.
"""

import tkinter as tk
import math
import threading
import time


class LoadingSpinner:
    """
    A customizable loading spinner widget for Tkinter applications.
    
    Features:
    - Smooth rotation animation
    - Customizable size, colors, and speed
    - Non-blocking operation
    - Easy integration with existing buttons and widgets
    - Automatic cleanup when hidden
    """
    
    def __init__(self, parent, size=30, color="#007bff", bg_color=None, speed=100):
        """
        Initialize the loading spinner.
        
        Args:
            parent: Parent widget to place the spinner in
            size: Size of the spinner in pixels (default: 30)
            color: Color of the spinner dots (default: "#007bff")
            bg_color: Background color (default: parent's background)
            speed: Animation speed in milliseconds between frames (default: 100)
        """
        self.parent = parent
        self.size = size
        self.color = color
        self.bg_color = bg_color or parent.cget('bg')
        self.speed = speed
        self.canvas = None
        self.is_spinning = False
        self.angle = 0
        self.animation_job = None
        
        # Create canvas for drawing the spinner
        self.setup_canvas()
        
    def setup_canvas(self):
        """Create and configure the canvas for the spinner."""
        self.canvas = tk.Canvas(
            self.parent,
            width=self.size,
            height=self.size,
            bg=self.bg_color,
            highlightthickness=0,
            bd=0
        )
        # Initially hidden
        self.canvas.pack_forget()
        
    def show(self, x=None, y=None):
        """
        Show and start the loading spinner.
        
        Args:
            x: X position (if None, centers horizontally)
            y: Y position (if None, centers vertically)
        """
        if self.canvas:
            if x is not None and y is not None:
                self.canvas.place(x=x, y=y)
            else:
                self.canvas.pack(pady=5)
            
            self.is_spinning = True
            self.start_animation()
            
    def hide(self):
        """Hide and stop the loading spinner."""
        self.is_spinning = False
        if self.animation_job:
            self.parent.after_cancel(self.animation_job)
            self.animation_job = None
        if self.canvas:
            self.canvas.pack_forget()
            self.canvas.place_forget()
            
    def start_animation(self):
        """Start the spinner animation."""
        if not self.is_spinning:
            return
            
        # Clear canvas
        self.canvas.delete("all")
        
        # Draw spinner dots
        center_x = self.size // 2
        center_y = self.size // 2
        radius = (self.size - 10) // 2
        dot_count = 8
        
        for i in range(dot_count):
            # Calculate position for each dot
            dot_angle = (self.angle + i * (360 / dot_count)) * math.pi / 180
            x = center_x + radius * math.cos(dot_angle)
            y = center_y + radius * math.sin(dot_angle)
            
            # Calculate opacity based on position (trailing effect)
            opacity = 1.0 - (i / dot_count)
            
            # Create color with opacity effect
            color = self.get_color_with_opacity(self.color, opacity)
            
            # Draw dot
            dot_size = 3
            self.canvas.create_oval(
                x - dot_size, y - dot_size,
                x + dot_size, y + dot_size,
                fill=color, outline=color
            )
        
        # Update angle for next frame
        self.angle = (self.angle + 45) % 360
        
        # Schedule next frame
        if self.is_spinning:
            self.animation_job = self.parent.after(self.speed, self.start_animation)
    
    def get_color_with_opacity(self, color, opacity):
        """
        Create a color with the specified opacity effect.
        
        Args:
            color: Base color (hex format)
            opacity: Opacity level (0.0 to 1.0)
            
        Returns:
            Color string with opacity effect
        """
        try:
            # Convert hex color to RGB
            if color.startswith('#'):
                color = color[1:]
            
            r = int(color[0:2], 16)
            g = int(color[2:4], 16)
            b = int(color[4:6], 16)
            
            # Apply opacity by blending with background
            # For simplicity, blend with white for light backgrounds
            bg_r, bg_g, bg_b = 255, 255, 255  # Assume white background
            
            final_r = int(r * opacity + bg_r * (1 - opacity))
            final_g = int(g * opacity + bg_g * (1 - opacity))
            final_b = int(b * opacity + bg_b * (1 - opacity))
            
            return f"#{final_r:02x}{final_g:02x}{final_b:02x}"
        except:
            # Fallback to original color
            return color
    
    def destroy(self):
        """Clean up the spinner resources."""
        self.hide()
        if self.canvas:
            self.canvas.destroy()
            self.canvas = None


class LoadingButton:
    """
    A button wrapper that shows a loading spinner when processing.
    
    This class enhances regular Tkinter buttons with loading functionality
    without introducing artificial delays. Shows spinner INSIDE the button using text.
    """
    
    def __init__(self, button, spinner_color="#ffffff"):
        """
        Initialize the loading button wrapper.
        
        Args:
            button: The Tkinter button to enhance
            spinner_color: Color for the loading spinner (not used in text mode)
        """
        self.button = button
        self.original_text = button.cget('text')
        self.original_bg = button.cget('bg')
        self.original_fg = button.cget('fg')
        self.original_state = button.cget('state')
        self.original_command = button.cget('command')
        
        self.is_loading = False
        self.is_process_running = False  # Track if process is running
        self.spinner_chars = ['⠋', '⠙', '⠹', '⠸', '⠼', '⠴', '⠦', '⠧', '⠇', '⠏']
        self.spinner_index = 0
        self.spinner_job = None
        
    def show_loading(self, loading_text="Loading"):
        """
        Show loading state on the button with spinner INSIDE.
        
        Args:
            loading_text: Text to display while loading
        """
        if self.is_loading or not self._button_exists():
            return
            
        self.is_loading = True
        
        try:
            # Update button appearance
            self.button.config(
                state='disabled',
                bg='#6c757d'  # Darker color to indicate loading
            )
            
            # Start spinner animation
            self._animate_spinner(loading_text)
            
        except tk.TclError:
            # Button was destroyed, ignore
            pass
    
    def _animate_spinner(self, loading_text):
        """Animate the spinner inside the button text."""
        if not self.is_loading or not self._button_exists():
            return
            
        try:
            # Update button text with spinning character
            spinner_char = self.spinner_chars[self.spinner_index]
            self.button.config(text=f"{spinner_char} {loading_text}")
            
            # Move to next spinner character
            self.spinner_index = (self.spinner_index + 1) % len(self.spinner_chars)
            
            # Schedule next animation frame
            self.spinner_job = self.button.after(100, lambda: self._animate_spinner(loading_text))
            
        except tk.TclError:
            # Button was destroyed, ignore
            pass
        
    def hide_loading(self, keep_disabled=False):
        """
        Hide loading state and restore original button.
        
        Args:
            keep_disabled: If True, keeps button disabled (for process running state)
        """
        if not self.is_loading or not self._button_exists():
            return
            
        self.is_loading = False
        
        try:
            # Cancel spinner animation
            if self.spinner_job:
                self.button.after_cancel(self.spinner_job)
                self.spinner_job = None
            
            # Determine final state
            if keep_disabled:
                final_state = 'disabled'
                final_bg = '#6c757d'  # Grey color to indicate disabled after process
                final_fg = '#000000'  # Dark black color for "Running" text
                final_text = "Running"
                self.is_process_running = True
            else:
                final_state = self.original_state
                final_bg = self.original_bg
                final_fg = self.original_fg
                final_text = self.original_text
                self.is_process_running = False
                
            # Restore button appearance
            self.button.config(
                text=final_text,
                state=final_state,
                bg=final_bg,
                fg=final_fg
            )
            
        except tk.TclError:
            # Button was destroyed, ignore
            pass
    
    def enable_button(self):
        """Enable button after process is stopped."""
        if not self._button_exists():
            return
            
        try:
            self.is_process_running = False
            
            # Cancel any running spinner
            if self.spinner_job:
                self.button.after_cancel(self.spinner_job)
                self.spinner_job = None
            
            # Restore original appearance
            self.button.config(
                text=self.original_text,
                state=self.original_state,
                bg=self.original_bg,
                fg=self.original_fg
            )
            
        except tk.TclError:
            # Button was destroyed, ignore
            pass
    
    def _button_exists(self):
        """Check if button still exists."""
        try:
            self.button.winfo_exists()
            return True
        except tk.TclError:
            return False
        
    def set_loading_command(self, command):
        """
        Set a command that will be executed when the button is clicked.
        The loading state will be managed automatically.
        
        Args:
            command: Function to execute when button is clicked
        """
        def wrapped_command():
            # Don't show loading immediately - let the actual process determine if it needs loading
            command()
            
        self.button.config(command=wrapped_command)
        
    def destroy(self):
        """Clean up resources."""
        if self.spinner:
            self.spinner.destroy()


class SimpleLoadingOverlay:
    """
    A simple loading overlay that can be placed over any widget.
    
    This provides a semi-transparent overlay with a spinning loader
    that can be used to indicate processing without blocking the UI.
    """
    
    def __init__(self, parent, message="Loading..."):
        """
        Initialize the loading overlay.
        
        Args:
            parent: Parent widget to overlay
            message: Message to display with the spinner
        """
        self.parent = parent
        self.message = message
        self.overlay_frame = None
        self.spinner = None
        self.is_visible = False
        
    def show(self):
        """Show the loading overlay."""
        if self.is_visible:
            return
            
        # Create overlay frame
        self.overlay_frame = tk.Frame(
            self.parent,
            bg='black',
            relief='flat',
            bd=0
        )
        
        # Configure transparency effect (as much as Tkinter allows)
        self.overlay_frame.configure(bg='#000000')
        
        # Create content frame
        content_frame = tk.Frame(
            self.overlay_frame,
            bg='#333333',
            relief='raised',
            bd=2,
            padx=20,
            pady=20
        )
        content_frame.place(relx=0.5, rely=0.5, anchor='center')
        
        # Create spinner
        self.spinner = LoadingSpinner(
            content_frame,
            size=40,
            color="#007bff",
            bg_color="#333333",
            speed=60
        )
        self.spinner.show()
        
        # Add message label
        message_label = tk.Label(
            content_frame,
            text=self.message,
            font=("Arial", 12, "bold"),
            fg="white",
            bg="#333333"
        )
        message_label.pack(pady=(10, 0))
        
        # Show overlay
        self.overlay_frame.place(x=0, y=0, relwidth=1, relheight=1)
        self.is_visible = True
        
    def hide(self):
        """Hide the loading overlay."""
        if not self.is_visible:
            return
            
        self.is_visible = False
        
        if self.spinner:
            self.spinner.hide()
            self.spinner = None
            
        if self.overlay_frame:
            self.overlay_frame.destroy()
            self.overlay_frame = None
            
    def update_message(self, new_message):
        """Update the loading message."""
        self.message = new_message
        # If currently visible, recreate with new message
        if self.is_visible:
            self.hide()
            self.show()


# Utility functions for easy integration

def add_loading_to_button(button, spinner_color="#ffffff"):
    """
    Add loading functionality to an existing button.
    
    Args:
        button: Tkinter button widget
        spinner_color: Color for the loading spinner
        
    Returns:
        LoadingButton instance for controlling the loading state
    """
    return LoadingButton(button, spinner_color)


def show_loading_overlay(parent, message="Loading..."):
    """
    Show a loading overlay on the specified parent widget.
    
    Args:
        parent: Parent widget to overlay
        message: Loading message to display
        
    Returns:
        SimpleLoadingOverlay instance for controlling the overlay
    """
    overlay = SimpleLoadingOverlay(parent, message)
    overlay.show()
    return overlay


# Example usage and testing
if __name__ == "__main__":
    def test_spinner():
        """Test the loading spinner components."""
        root = tk.Tk()
        root.title("Loading Spinner Test")
        root.geometry("600x400")
        root.configure(bg="#0a2158")
        
        # Test basic spinner
        spinner_frame = tk.Frame(root, bg="#0a2158")
        spinner_frame.pack(pady=20)
        
        tk.Label(spinner_frame, text="Basic Spinner Test:", 
                font=("Arial", 12, "bold"), fg="white", bg="#0a2158").pack()
        
        spinner = LoadingSpinner(spinner_frame, size=40, color="#007bff")
        
        def toggle_spinner():
            if spinner.is_spinning:
                spinner.hide()
            else:
                spinner.show()
                
        toggle_btn = tk.Button(spinner_frame, text="Toggle Spinner", command=toggle_spinner)
        toggle_btn.pack(pady=10)
        
        # Test loading button
        button_frame = tk.Frame(root, bg="#0a2158")
        button_frame.pack(pady=20)
        
        tk.Label(button_frame, text="Loading Button Test:", 
                font=("Arial", 12, "bold"), fg="white", bg="#0a2158").pack()
        
        test_btn = tk.Button(button_frame, text="Process Data", 
                            font=("Arial", 12, "bold"), bg="#28a745", fg="white")
        test_btn.pack(pady=10)
        
        loading_btn = LoadingButton(test_btn)
        
        def simulate_process():
            loading_btn.show_loading("Processing...")
            # Simulate work without blocking UI
            root.after(3000, loading_btn.hide_loading)
            
        loading_btn.set_loading_command(simulate_process)
        
        # Test overlay
        overlay_frame = tk.Frame(root, bg="#0a2158")
        overlay_frame.pack(pady=20, fill='x')
        
        tk.Label(overlay_frame, text="Loading Overlay Test:", 
                font=("Arial", 12, "bold"), fg="white", bg="#0a2158").pack()
        
        overlay = None
        
        def toggle_overlay():
            nonlocal overlay
            if overlay and overlay.is_visible:
                overlay.hide()
                overlay = None
            else:
                overlay = show_loading_overlay(root, "Processing data...")
                # Auto-hide after 3 seconds
                root.after(3000, lambda: overlay.hide() if overlay else None)
                
        overlay_btn = tk.Button(overlay_frame, text="Show Overlay", command=toggle_overlay)
        overlay_btn.pack(pady=10)
        
        root.mainloop()
    
    test_spinner()
