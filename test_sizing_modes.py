#!/usr/bin/env python3
"""
Frame Sizing Mode Test Script
============================

This script helps you test different frame sizing modes to find the perfect one
for your model preview tab. You can try all 9 different modes and see which
works best for your roller inspection setup.

Author: WelVision System
Date: 2025-01-14
"""

import cv2
import numpy as np
from PIL import Image
import sys
import os

def create_roller_simulation_frame(width: int, height: int, frame_num: int = 0) -> np.ndarray:
    """Create a realistic roller inspection simulation frame."""
    # Dark industrial background
    frame = np.full((height, width, 3), [25, 25, 30], dtype=np.uint8)
    
    # Add roller
    roller_center_x = width // 2
    roller_center_y = height // 2
    roller_width = int(width * 0.4)  
    roller_height = int(height * 0.15)
    
    # Roller body (metallic appearance)
    cv2.ellipse(frame, (roller_center_x, roller_center_y), 
                (roller_width, roller_height), 0, 0, 360, (160, 160, 170), -1)
    
    # Add some surface texture/defects
    defect_size = min(width, height) // 60
    
    # Simulated defects
    cv2.circle(frame, (roller_center_x - roller_width//4, roller_center_y - 8), 
               defect_size, (50, 50, 255), -1)  # Red defect
    cv2.circle(frame, (roller_center_x + roller_width//3, roller_center_y + 12), 
               defect_size + 2, (50, 255, 50), -1)  # Green defect
    
    # Industrial environment
    # Conveyor belt edges
    cv2.rectangle(frame, (0, height-15), (width, height), (60, 60, 65), -1)
    cv2.rectangle(frame, (0, 0), (width, 15), (60, 60, 65), -1)
    
    # Side barriers
    cv2.rectangle(frame, (0, 0), (15, height), (70, 70, 80), -1)
    cv2.rectangle(frame, (width-15, 0), (width, height), (70, 70, 80), -1)
    
    # Frame info
    info_text = f"{width}x{height} | Frame: {frame_num}"
    font = cv2.FONT_HERSHEY_SIMPLEX
    font_scale = min(width, height) / 1200.0
    thickness = max(1, int(font_scale * 2))
    
    # Text background
    text_size = cv2.getTextSize(info_text, font, font_scale, thickness)[0]
    cv2.rectangle(frame, (10, height-35), (text_size[0]+20, height-10), (0, 0, 0), -1)
    cv2.putText(frame, info_text, (15, height-20), font, font_scale, (255, 255, 255), thickness)
    
    return frame

def test_sizing_mode(frame: np.ndarray, mode: str, canvas_width: int = 350, canvas_height: int = 500, 
                    custom_scale: float = 1.0) -> Image.Image:
    """Test a specific sizing mode on the frame."""
    frame_height, frame_width = frame.shape[:2]
    interpolation = cv2.INTER_AREA
    
    if mode == "direct_resize":
        # Direct resize to canvas
        resized_frame = cv2.resize(frame, (canvas_width, canvas_height), interpolation=interpolation)
        rgb_frame = cv2.cvtColor(resized_frame, cv2.COLOR_BGR2RGB)
        final_image = Image.fromarray(rgb_frame)
        
    elif mode == "aspect_ratio":
        # Aspect ratio preserving
        scale_x = canvas_width / frame_width
        scale_y = canvas_height / frame_height
        scale = min(scale_x, scale_y)
        
        new_width = int(frame_width * scale)
        new_height = int(frame_height * scale)
        new_width = max(1, min(new_width, canvas_width))
        new_height = max(1, min(new_height, canvas_height))
        
        resized_frame = cv2.resize(frame, (new_width, new_height), interpolation=interpolation)
        rgb_frame = cv2.cvtColor(resized_frame, cv2.COLOR_BGR2RGB)
        pil_image = Image.fromarray(rgb_frame)
        
        final_image = Image.new('RGB', (canvas_width, canvas_height), (0, 0, 0))
        x_offset = (canvas_width - new_width) // 2
        y_offset = (canvas_height - new_height) // 2
        final_image.paste(pil_image, (max(0, x_offset), max(0, y_offset)))
        
    elif mode == "fit_width":
        # Fit width
        scale = canvas_width / frame_width
        new_width = canvas_width
        new_height = int(frame_height * scale)
        
        resized_frame = cv2.resize(frame, (new_width, new_height), interpolation=interpolation)
        rgb_frame = cv2.cvtColor(resized_frame, cv2.COLOR_BGR2RGB)
        pil_image = Image.fromarray(rgb_frame)
        
        final_image = Image.new('RGB', (canvas_width, canvas_height), (0, 0, 0))
        y_offset = (canvas_height - new_height) // 2
        final_image.paste(pil_image, (0, max(0, y_offset)))
        
    elif mode == "fit_height":
        # Fit height
        scale = canvas_height / frame_height
        new_width = int(frame_width * scale)
        new_height = canvas_height
        
        resized_frame = cv2.resize(frame, (new_width, new_height), interpolation=interpolation)
        rgb_frame = cv2.cvtColor(resized_frame, cv2.COLOR_BGR2RGB)
        pil_image = Image.fromarray(rgb_frame)
        
        final_image = Image.new('RGB', (canvas_width, canvas_height), (0, 0, 0))
        x_offset = (canvas_width - new_width) // 2
        final_image.paste(pil_image, (max(0, x_offset), 0))
        
    elif mode == "center_crop":
        # Center crop
        scale_x = canvas_width / frame_width
        scale_y = canvas_height / frame_height
        scale = max(scale_x, scale_y)
        
        new_width = int(frame_width * scale)
        new_height = int(frame_height * scale)
        
        resized_frame = cv2.resize(frame, (new_width, new_height), interpolation=interpolation)
        rgb_frame = cv2.cvtColor(resized_frame, cv2.COLOR_BGR2RGB)
        pil_image = Image.fromarray(rgb_frame)
        
        crop_x = (new_width - canvas_width) // 2
        crop_y = (new_height - canvas_height) // 2
        crop_box = (max(0, crop_x), max(0, crop_y), 
                   min(new_width, crop_x + canvas_width), 
                   min(new_height, crop_y + canvas_height))
        final_image = pil_image.crop(crop_box)
        
        if final_image.size != (canvas_width, canvas_height):
            final_image = final_image.resize((canvas_width, canvas_height), Image.Resampling.LANCZOS)
            
    elif mode in ["zoom_150", "zoom_125", "zoom_75"]:
        # Zoom modes
        zoom_factors = {"zoom_150": 1.5, "zoom_125": 1.25, "zoom_75": 0.75}
        scale = zoom_factors[mode]
        
        new_width = int(frame_width * scale)
        new_height = int(frame_height * scale)
        
        interp = cv2.INTER_CUBIC if scale > 1.0 else interpolation
        resized_frame = cv2.resize(frame, (new_width, new_height), interpolation=interp)
        rgb_frame = cv2.cvtColor(resized_frame, cv2.COLOR_BGR2RGB)
        pil_image = Image.fromarray(rgb_frame)
        
        final_image = Image.new('RGB', (canvas_width, canvas_height), (0, 0, 0))
        x_offset = (canvas_width - new_width) // 2
        y_offset = (canvas_height - new_height) // 2
        final_image.paste(pil_image, (x_offset, y_offset))
        
    elif mode == "custom_scale":
        # Custom scale
        scale = custom_scale
        new_width = int(frame_width * scale)
        new_height = int(frame_height * scale)
        
        interp = cv2.INTER_CUBIC if scale > 1.0 else interpolation
        resized_frame = cv2.resize(frame, (new_width, new_height), interpolation=interp)
        rgb_frame = cv2.cvtColor(resized_frame, cv2.COLOR_BGR2RGB)
        pil_image = Image.fromarray(rgb_frame)
        
        final_image = Image.new('RGB', (canvas_width, canvas_height), (0, 0, 0))
        x_offset = (canvas_width - new_width) // 2
        y_offset = (canvas_height - new_height) // 2
        final_image.paste(pil_image, (x_offset, y_offset))
        
    else:
        # Fallback
        resized_frame = cv2.resize(frame, (canvas_width, canvas_height), interpolation=interpolation)
        rgb_frame = cv2.cvtColor(resized_frame, cv2.COLOR_BGR2RGB)
        final_image = Image.fromarray(rgb_frame)
    
    return final_image

def analyze_sizing_modes():
    """Analyze all sizing modes with different camera resolutions."""
    print("🎯 FRAME SIZING MODE ANALYSIS")
    print("=" * 70)
    print("This analysis helps you choose the perfect frame sizing mode")
    print("for your roller inspection camera display.\n")
    
    # Canvas dimensions (from model_preview_tab)
    canvas_width, canvas_height = 350, 500
    canvas_area = canvas_width * canvas_height
    
    # Test camera resolutions
    camera_resolutions = [
        (1280, 1024, "High-res Camera"),
        (1920, 1080, "HD Camera"),
        (640, 480, "Standard Webcam"),
        (800, 600, "SVGA Camera")
    ]
    
    # Available modes
    modes = {
        "direct_resize": "Direct Resize (100% canvas fill)",
        "aspect_ratio": "Aspect Ratio Preserving (with padding)",
        "fit_width": "Fit Width (fill width, maintain aspect)",
        "fit_height": "Fit Height (fill height, maintain aspect)", 
        "center_crop": "Center Crop (fill canvas, crop edges)",
        "zoom_150": "Zoom 150% (1.5x magnification)",
        "zoom_125": "Zoom 125% (1.25x magnification)",
        "zoom_75": "Zoom 75% (0.75x reduction)",
        "custom_scale": "Custom Scale (configurable factor)"
    }
    
    for cam_width, cam_height, cam_name in camera_resolutions:
        print(f"\n📹 {cam_name}: {cam_width}x{cam_height}")
        print("-" * 50)
        
        # Create test frame
        test_frame = create_roller_simulation_frame(cam_width, cam_height)
        
        for mode, description in modes.items():
            try:
                # Test the mode
                if mode == "custom_scale":
                    result_image = test_sizing_mode(test_frame, mode, canvas_width, canvas_height, 1.0)
                else:
                    result_image = test_sizing_mode(test_frame, mode, canvas_width, canvas_height)
                
                # Calculate utilization
                if mode == "aspect_ratio":
                    scale_x = canvas_width / cam_width
                    scale_y = canvas_height / cam_height
                    scale = min(scale_x, scale_y)
                    used_width = int(cam_width * scale)
                    used_height = int(cam_height * scale)
                    utilization = (used_width * used_height) / canvas_area * 100
                elif mode in ["fit_width", "fit_height"]:
                    if mode == "fit_width":
                        scale = canvas_width / cam_width
                        used_height = min(int(cam_height * scale), canvas_height)
                        utilization = (canvas_width * used_height) / canvas_area * 100
                    else:
                        scale = canvas_height / cam_height
                        used_width = min(int(cam_width * scale), canvas_width)
                        utilization = (used_width * canvas_height) / canvas_area * 100
                else:
                    utilization = 100.0  # Full canvas modes
                
                status = "✅ Good" if utilization > 80 else "⚠️ Partial" if utilization > 50 else "❌ Poor"
                print(f"  {mode:15} - {utilization:5.1f}% utilization {status}")
                
            except Exception as e:
                print(f"  {mode:15} - ❌ Error: {e}")
    
    print(f"\n💡 RECOMMENDATIONS:")
    print(f"1. 'direct_resize' - Best for maximum visibility (100% utilization)")
    print(f"2. 'center_crop' - Good balance, fills canvas but crops edges")
    print(f"3. 'fit_width' or 'fit_height' - Good for maintaining aspect ratio")
    print(f"4. 'aspect_ratio' - Most conservative, shows full frame but small")
    print(f"5. Zoom modes - For magnifying specific areas")
    
    return True

def main():
    """Main function to run the sizing mode analysis."""
    print("🔧 FRAME SIZING MODE SELECTION TOOL")
    print("=" * 60)
    print("Use this tool to find the perfect frame sizing mode for your")
    print("roller inspection camera display in the model preview tab.\n")
    
    try:
        success = analyze_sizing_modes()
        
        if success:
            print(f"\n🎉 Analysis Complete!")
            print(f"\nTo apply your chosen mode in the model preview tab:")
            print(f"1. Access the model preview tab instance")
            print(f"2. Call: model_preview_tab.set_frame_sizing_mode('your_chosen_mode')")
            print(f"3. Or use: model_preview_tab.quick_set_sizing_mode(mode_number)")
            print(f"\nExample:")
            print(f"  model_preview_tab.set_frame_sizing_mode('direct_resize')")
            print(f"  model_preview_tab.set_frame_sizing_mode('center_crop')")
            print(f"  model_preview_tab.quick_set_sizing_mode(1)  # Direct resize")
            
        return success
        
    except Exception as e:
        print(f"❌ Analysis failed with error: {e}")
        return False

if __name__ == "__main__":
    try:
        success = main()
        print(f"Success: {success}")
        sys.exit(0 if success else 1)
    except KeyboardInterrupt:
        print("\n🔄 Analysis interrupted by user")
        sys.exit(1)
    except Exception as e:
        print(f"❌ Unexpected error: {e}")
        sys.exit(1) 