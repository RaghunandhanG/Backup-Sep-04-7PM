#!/usr/bin/env python3
"""
Enhanced Camera Feeds Module

This module provides enhanced camera feed methods with intelligent frame compression
and monitor-optimized canvas sizing for the main inference tab live feeds.

Features:
- Monitor resolution-based canvas sizing
- Intelligent frame compression with aspect ratio preservation
- Multiple compression modes (smart_fit, fill_canvas, preserve_quality)
- High-quality interpolation for better image quality
- Full frame visibility without cropping

Author: WelVision System
Date: 2025-01-14
"""

import tkinter as tk
import cv2
import PIL.Image, PIL.ImageTk
import numpy as np
import time

class EnhancedCameraFeeds:
    """
    Enhanced camera feed handler with intelligent compression and monitor optimization.
    """
    
    def __init__(self, app_instance):
        """
        Initialize enhanced camera feeds.
        
        Args:
            app_instance: Reference to the main application instance
        """
        self.app = app_instance
        
        # Get optimal canvas dimensions based on monitor resolution
        self.canvas_width, self.canvas_height = self.get_optimal_canvas_dimensions()
        print(f"🖥️ Enhanced Camera Feeds: Monitor-optimized canvas {self.canvas_width}x{self.canvas_height}")
        
        # Frame compression settings
        self.compression_mode = "smart_fit"  # "smart_fit", "fill_canvas", "preserve_quality"
        self.compression_quality = "high"    # "high", "medium", "fast"
        
        # Frame processing counters
        self._od_frame_count = 0
        self._bf_frame_count = 0
    
    def get_optimal_canvas_dimensions(self):
        """
        Get optimal canvas dimensions based on monitor resolution.
        
        Returns:
            tuple: (width, height) for optimal canvas size
        """
        try:
            # Get screen resolution
            root = tk.Tk()
            screen_width = root.winfo_screenwidth()
            screen_height = root.winfo_screenheight()
            root.destroy()
            
            # Calculate optimal canvas size (approximately 1/4 of screen width, maintain aspect ratio)
            canvas_width = min(int(screen_width * 0.25), 640)
            canvas_height = int(canvas_width * 0.75)  # 4:3 aspect ratio
            
            # Ensure minimum size
            canvas_width = max(canvas_width, 400)
            canvas_height = max(canvas_height, 300)
            
            return canvas_width, canvas_height
            
        except Exception as e:
            print(f"❌ Error getting monitor resolution: {e}")
            return 460, 370  # Default fallback
    
    def process_frame_for_display(self, frame, canvas_type="od"):
        """
        Convert OpenCV frame to PIL Image for display in canvas with intelligent compression.
        
        Implements smart frame compression to ensure full frame visibility:
        - Maintains aspect ratio to prevent distortion
        - Scales frame to fit within canvas while showing all content
        - Uses high-quality interpolation for better image quality
        - Centers the frame within the canvas with black padding if needed
        
        Args:
            frame: OpenCV frame (BGR format)
            canvas_type: "od" or "bf" to determine target canvas
            
        Returns:
            PIL Image ready for tkinter display
        """
        try:
            # Get canvas dimensions
            canvas_width, canvas_height = self.canvas_width, self.canvas_height
            
            # Get original frame dimensions
            frame_height, frame_width = frame.shape[:2]
            
            # Log frame info occasionally for debugging
            if canvas_type == "od":
                self._od_frame_count += 1
                frame_count = self._od_frame_count
            else:
                self._bf_frame_count += 1
                frame_count = self._bf_frame_count
            
            if frame_count % 200 == 1:  # Log every 200 frames
                print(f"🔍 {canvas_type.upper()} Frame: Original {frame_width}x{frame_height} → Canvas {canvas_width}x{canvas_height}")
            
            # Apply compression mode-specific processing
            if self.compression_mode == "smart_fit":
                # Maintain aspect ratio, fit entire frame with padding
                width_scale = canvas_width / frame_width
                height_scale = canvas_height / frame_height
                scale_factor = min(width_scale, height_scale)
                
                new_width = int(frame_width * scale_factor)
                new_height = int(frame_height * scale_factor)
                
                # Create canvas-sized image with black background
                canvas_image = np.zeros((canvas_height, canvas_width, 3), dtype=np.uint8)
                
                # Center the resized frame
                x_offset = (canvas_width - new_width) // 2
                y_offset = (canvas_height - new_height) // 2
                
            elif self.compression_mode == "fill_canvas":
                # Fill entire canvas, may crop edges
                width_scale = canvas_width / frame_width
                height_scale = canvas_height / frame_height
                scale_factor = max(width_scale, height_scale)  # Use larger scale to fill
                
                new_width = int(frame_width * scale_factor)
                new_height = int(frame_height * scale_factor)
                
                # Create canvas-sized image
                canvas_image = np.zeros((canvas_height, canvas_width, 3), dtype=np.uint8)
                
                # Center and crop if necessary
                x_offset = (canvas_width - new_width) // 2
                y_offset = (canvas_height - new_height) // 2
                
            else:  # preserve_quality
                # Minimal compression, may not fit entirely
                max_scale = 0.95  # Limit scaling to preserve quality
                width_scale = min(canvas_width / frame_width, max_scale)
                height_scale = min(canvas_height / frame_height, max_scale)
                scale_factor = min(width_scale, height_scale)
                
                new_width = int(frame_width * scale_factor)
                new_height = int(frame_height * scale_factor)
                
                # Create canvas-sized image with black background
                canvas_image = np.zeros((canvas_height, canvas_width, 3), dtype=np.uint8)
                
                # Center the frame
                x_offset = (canvas_width - new_width) // 2
                y_offset = (canvas_height - new_height) // 2
            
            # Log compression info occasionally for debugging
            if frame_count % 200 == 1:
                print(f"📏 {canvas_type.upper()} {self.compression_mode}: {scale_factor:.3f}x → {new_width}x{new_height}")
            
            # Choose interpolation based on quality setting
            if self.compression_quality == "high":
                if scale_factor < 1.0:
                    interpolation = cv2.INTER_AREA  # Best for downscaling
                else:
                    interpolation = cv2.INTER_CUBIC  # Best for upscaling
            elif self.compression_quality == "medium":
                interpolation = cv2.INTER_LINEAR  # Balanced
            else:  # fast
                interpolation = cv2.INTER_NEAREST  # Fastest
            
            # Resize frame with selected interpolation
            resized_frame = cv2.resize(frame, (new_width, new_height), interpolation=interpolation)
            
            # Handle different placement modes
            if self.compression_mode == "fill_canvas" and (new_width > canvas_width or new_height > canvas_height):
                # Crop the resized frame to fit canvas
                crop_x = max(0, (new_width - canvas_width) // 2)
                crop_y = max(0, (new_height - canvas_height) // 2)
                
                end_x = min(new_width, crop_x + canvas_width)
                end_y = min(new_height, crop_y + canvas_height)
                
                cropped_frame = resized_frame[crop_y:end_y, crop_x:end_x]
                
                # Place cropped frame in canvas
                place_h, place_w = cropped_frame.shape[:2]
                canvas_image[0:place_h, 0:place_w] = cropped_frame
            else:
                # Place the resized frame in the center of the canvas
                end_y = min(canvas_height, y_offset + new_height)
                end_x = min(canvas_width, x_offset + new_width)
                
                # Handle negative offsets (frame larger than canvas)
                start_y = max(0, y_offset)
                start_x = max(0, x_offset)
                
                frame_start_y = max(0, -y_offset)
                frame_start_x = max(0, -x_offset)
                
                canvas_image[start_y:end_y, start_x:end_x] = resized_frame[
                    frame_start_y:frame_start_y + (end_y - start_y),
                    frame_start_x:frame_start_x + (end_x - start_x)
                ]
            
            # Convert to PIL Image
            img = PIL.Image.fromarray(cv2.cvtColor(canvas_image, cv2.COLOR_BGR2RGB))
            
            # Log compression info occasionally for debugging
            if frame_count % 500 == 0:  # Log every 500 frames
                compression_ratio = (frame_width * frame_height) / (new_width * new_height)
                print(f"📊 {canvas_type.upper()} Compression: {compression_ratio:.1f}x reduction, Full frame visible")
            
            return img
            
        except Exception as e:
            print(f"❌ Error processing frame for {canvas_type} display: {e}")
            # Return error image with canvas dimensions
            try:
                canvas_width, canvas_height = self.canvas_width, self.canvas_height
                error_image = PIL.Image.new('RGB', (canvas_width, canvas_height), (50, 0, 0))
                from PIL import ImageDraw, ImageFont
                draw = ImageDraw.Draw(error_image)
                try:
                    font = ImageFont.load_default()
                    draw.text((canvas_width//2, canvas_height//2), "Camera Error\nFrame Processing Failed", 
                             fill=(255, 255, 255), font=font, anchor="mm", align="center")
                except:
                    pass
                return error_image
            except:
                return PIL.Image.new('RGB', (self.canvas_width, self.canvas_height), (50, 0, 0))
    
    def set_compression_mode(self, mode: str) -> bool:
        """
        Set frame compression mode for optimal display.
        
        Args:
            mode: Compression mode
                - "smart_fit": Maintains aspect ratio, fits entire frame (default)
                - "fill_canvas": Fills entire canvas, may crop edges
                - "preserve_quality": Minimal compression, may not fit entirely
                
        Returns:
            bool: True if mode was set successfully
        """
        try:
            valid_modes = ["smart_fit", "fill_canvas", "preserve_quality"]
            if mode in valid_modes:
                old_mode = self.compression_mode
                self.compression_mode = mode
                print(f"🔧 Enhanced Camera Feeds: Compression mode changed: {old_mode} → {mode}")
                return True
            else:
                print(f"❌ Invalid compression mode: {mode}")
                print(f"📋 Available modes: {valid_modes}")
                return False
        except Exception as e:
            print(f"❌ Error setting compression mode: {e}")
            return False
    
    def set_compression_quality(self, quality: str) -> bool:
        """
        Set frame compression quality.
        
        Args:
            quality: Quality level
                - "high": Best quality, slower processing
                - "medium": Balanced quality and speed
                - "fast": Fastest processing, lower quality
                
        Returns:
            bool: True if quality was set successfully
        """
        try:
            valid_qualities = ["high", "medium", "fast"]
            if quality in valid_qualities:
                old_quality = self.compression_quality
                self.compression_quality = quality
                print(f"🔧 Enhanced Camera Feeds: Compression quality changed: {old_quality} → {quality}")
                return True
            else:
                print(f"❌ Invalid compression quality: {quality}")
                print(f"📋 Available qualities: {valid_qualities}")
                return False
        except Exception as e:
            print(f"❌ Error setting compression quality: {e}")
            return False
    
    def get_compression_info(self) -> dict:
        """
        Get current compression settings.
        
        Returns:
            dict: Current compression configuration
        """
        return {
            "mode": self.compression_mode,
            "quality": self.compression_quality,
            "canvas_size": f"{self.canvas_width}x{self.canvas_height}",
            "od_frames_processed": self._od_frame_count,
            "bf_frames_processed": self._bf_frame_count
        }
    
    def update_canvas_sizes(self):
        """
        Update the canvas sizes in the main application to use monitor-optimized dimensions.
        
        This method should be called after the canvas widgets are created to resize them
        to the optimal dimensions.
        """
        try:
            if hasattr(self.app, 'od_canvas') and self.app.od_canvas:
                self.app.od_canvas.config(width=self.canvas_width, height=self.canvas_height)
                print(f"✅ Updated OD canvas size to {self.canvas_width}x{self.canvas_height}")
            
            if hasattr(self.app, 'bf_canvas') and self.app.bf_canvas:
                self.app.bf_canvas.config(width=self.canvas_width, height=self.canvas_height)
                print(f"✅ Updated BF canvas size to {self.canvas_width}x{self.canvas_height}")
                
        except Exception as e:
            print(f"❌ Error updating canvas sizes: {e}")
    
    def update_od_camera_enhanced(self):
        """
        Enhanced OD camera feed update with intelligent frame processing and error handling.
        """
        print("🎥 Starting enhanced OD camera feed...")
        
        while hasattr(self.app, 'camera_running') and self.app.camera_running:
            try:
                # Check if we have annotated frames available (preferred)
                if (hasattr(self.app, 'shared_annotated_od') and 
                    hasattr(self.app, 'annotated_frame_lock_od')):
                    
                    # Get annotated frame from shared memory
                    with self.app.annotated_frame_lock_od:
                        from config import FRAME_SHAPE
                        np_frame = np.frombuffer(self.app.shared_annotated_od.get_obj(), dtype=np.uint8).reshape(FRAME_SHAPE)
                        frame = np_frame.copy()
                    
                    # Check if annotated frame has valid data
                    frame_sum = np.sum(frame)
                    if frame_sum > 0:
                        # Process frame for enhanced display
                        processed_frame = self.process_frame_for_display(frame, "od")
                        
                        # Convert to PhotoImage for tkinter
                        photo = PIL.ImageTk.PhotoImage(processed_frame)
                        
                        # Update canvas safely on main thread
                        if hasattr(self.app, 'od_canvas') and self.app.od_canvas:
                            self.app.after(0, lambda p=photo: self._update_canvas_enhanced(self.app.od_canvas, p, "od"))
                        
                        time.sleep(0.033)  # ~30 FPS
                        continue
                
                # Fallback to raw frames if annotated frames aren't available
                elif (hasattr(self.app, 'shared_frame_od') and 
                      hasattr(self.app, 'frame_lock_od')):
                    
                    # Get raw frame from shared memory
                    with self.app.frame_lock_od:
                        from config import FRAME_SHAPE
                        np_frame = np.frombuffer(self.app.shared_frame_od.get_obj(), dtype=np.uint8).reshape(FRAME_SHAPE)
                        frame = np_frame.copy()
                    
                    # Check if frame has valid data
                    frame_sum = np.sum(frame)
                    if frame_sum > 0:
                        # Process frame for enhanced display
                        processed_frame = self.process_frame_for_display(frame, "od")
                        
                        # Convert to PhotoImage for tkinter
                        photo = PIL.ImageTk.PhotoImage(processed_frame)
                        
                        # Update canvas safely on main thread
                        if hasattr(self.app, 'od_canvas') and self.app.od_canvas:
                            self.app.after(0, lambda p=photo: self._update_canvas_enhanced(self.app.od_canvas, p, "od"))
                        
                        time.sleep(0.033)  # ~30 FPS
                        continue
                
                # No valid frames available - show waiting message
                if hasattr(self.app, 'od_canvas') and self.app.od_canvas:
                    self.app.after(0, lambda: self._show_waiting_message(self.app.od_canvas, "OD"))
                    
                time.sleep(0.1)
                
            except Exception as e:
                print(f"❌ Enhanced OD camera error: {e}")
                time.sleep(0.1)
    
    def update_bf_camera_enhanced(self):
        """
        Enhanced BigFace camera feed update with intelligent frame processing and error handling.
        """
        print("🎥 Starting enhanced BigFace camera feed...")
        
        while hasattr(self.app, 'camera_running') and self.app.camera_running:
            try:
                # Check if we have annotated frames available (preferred)
                if (hasattr(self.app, 'shared_annotated_bigface') and 
                    hasattr(self.app, 'annotated_frame_lock_bigface')):
                    
                    # Get annotated frame from shared memory
                    with self.app.annotated_frame_lock_bigface:
                        from config import FRAME_SHAPE
                        np_frame = np.frombuffer(self.app.shared_annotated_bigface.get_obj(), dtype=np.uint8).reshape(FRAME_SHAPE)
                        frame = np_frame.copy()
                    
                    # Check if annotated frame has valid data
                    frame_sum = np.sum(frame)
                    if frame_sum > 0:
                        # Process frame for enhanced display
                        processed_frame = self.process_frame_for_display(frame, "bf")
                        
                        # Convert to PhotoImage for tkinter
                        photo = PIL.ImageTk.PhotoImage(processed_frame)
                        
                        # Update canvas safely on main thread
                        if hasattr(self.app, 'bf_canvas') and self.app.bf_canvas:
                            self.app.after(0, lambda p=photo: self._update_canvas_enhanced(self.app.bf_canvas, p, "bf"))
                        
                        time.sleep(0.033)  # ~30 FPS
                        continue
                
                # Fallback to raw frames if annotated frames aren't available
                elif (hasattr(self.app, 'shared_frame_bigface') and 
                      hasattr(self.app, 'frame_lock_bigface')):
                    
                    # Get raw frame from shared memory
                    with self.app.frame_lock_bigface:
                        from config import FRAME_SHAPE
                        np_frame = np.frombuffer(self.app.shared_frame_bigface.get_obj(), dtype=np.uint8).reshape(FRAME_SHAPE)
                        frame = np_frame.copy()
                    
                    # Check if frame has valid data
                    frame_sum = np.sum(frame)
                    if frame_sum > 0:
                        # Process frame for enhanced display
                        processed_frame = self.process_frame_for_display(frame, "bf")
                        
                        # Convert to PhotoImage for tkinter
                        photo = PIL.ImageTk.PhotoImage(processed_frame)
                        
                        # Update canvas safely on main thread
                        if hasattr(self.app, 'bf_canvas') and self.app.bf_canvas:
                            self.app.after(0, lambda p=photo: self._update_canvas_enhanced(self.app.bf_canvas, p, "bf"))
                        
                        time.sleep(0.033)  # ~30 FPS
                        continue
                
                # No valid frames available - show waiting message
                if hasattr(self.app, 'bf_canvas') and self.app.bf_canvas:
                    self.app.after(0, lambda: self._show_waiting_message(self.app.bf_canvas, "BigFace"))
                    
                time.sleep(0.1)
                
            except Exception as e:
                print(f"❌ Enhanced BigFace camera error: {e}")
                time.sleep(0.1)
    
    def _update_canvas_enhanced(self, canvas, photo, camera_type):
        """
        Enhanced canvas update method that handles different canvas types.
        
        Args:
            canvas: The tkinter canvas to update
            photo: The PhotoImage to display
            camera_type: "od" or "bf" for different canvas handling
        """
        try:
            if canvas and canvas.winfo_exists():
                # Clear canvas
                canvas.delete("all")
                
                # Get canvas dimensions
                canvas_width = canvas.winfo_width() if canvas.winfo_width() > 1 else self.canvas_width
                canvas_height = canvas.winfo_height() if canvas.winfo_height() > 1 else self.canvas_height
                
                # Center the image
                center_x = canvas_width // 2
                center_y = canvas_height // 2
                
                # Create image on canvas
                canvas.create_image(center_x, center_y, anchor=tk.CENTER, image=photo)
                canvas.image = photo  # Keep reference to prevent garbage collection
                
        except Exception as e:
            print(f"❌ Error updating {camera_type} canvas: {e}")
    
    def _show_waiting_message(self, canvas, camera_name):
        """
        Show a waiting message on the canvas when no frames are available.
        
        Args:
            canvas: The tkinter canvas to update
            camera_name: Name of the camera for the message
        """
        try:
            if canvas and canvas.winfo_exists():
                canvas.delete("all")
                
                # Get canvas dimensions
                canvas_width = canvas.winfo_width() if canvas.winfo_width() > 1 else self.canvas_width
                canvas_height = canvas.winfo_height() if canvas.winfo_height() > 1 else self.canvas_height
                
                center_x = canvas_width // 2
                center_y = canvas_height // 2
                
                # Create waiting message
                message = f"Waiting for {camera_name} Camera..."
                canvas.create_text(center_x, center_y, text=message, 
                                 fill="yellow", font=("Arial", 12, "bold"))
                                 
        except Exception as e:
            print(f"❌ Error showing waiting message for {camera_name}: {e}")


# Usage example for integration:
"""
# In your main application file, replace the camera update methods:

# 1. Import the enhanced camera feeds
from enhanced_camera_feeds import EnhancedCameraFeeds

# 2. Initialize in your app's __init__ method
self.enhanced_camera_feeds = EnhancedCameraFeeds(self)

# 3. Update canvas sizes after creating the UI
self.enhanced_camera_feeds.update_canvas_sizes()

# 4. Replace the camera update methods in start_camera_feeds():
def start_camera_feeds(self):
    self.camera_running = True
    
    # Use enhanced camera update methods
    self.od_thread = threading.Thread(target=self.enhanced_camera_feeds.update_od_camera_enhanced)
    self.od_thread.daemon = True
    self.od_thread.start()
    
    self.bf_thread = threading.Thread(target=self.enhanced_camera_feeds.update_bf_camera_enhanced)
    self.bf_thread.daemon = True
    self.bf_thread.start()

# 5. Optional: Configure compression settings
self.enhanced_camera_feeds.set_compression_mode("smart_fit")
self.enhanced_camera_feeds.set_compression_quality("high")
"""
