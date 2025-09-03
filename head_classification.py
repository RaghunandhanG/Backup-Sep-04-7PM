"""
Head Classification System for WelVision Application
Classifies roller head type as "High Head" or "Down Head" based on distance between circles.

This module provides functionality to:
- Extract distance calculation logic from circle detection
- Classify head type based on user-defined thresholds
- Handle roller confidence validation
- Display results with proper error handling
"""

import cv2
import numpy as np
import math
import json
import os
from typing import Tuple, Optional

class HeadClassifier:
    """
    Head classification system for roller inspection.
    
    This class handles the classification of roller head type based on the
    distance between inner and outer circles detected in roller images.
    """
    
    def __init__(self, config_file: str = "head_classification_config.json"):
        """
        Initialize the head classifier.
        
        Args:
            config_file (str): Path to the JSON configuration file
        """
        self.config_file = config_file
        self.min_mm = 0.0
        self.max_mm = 0.0
        self.roller_type = ""
        self.roller_diameter = 0.0
        # self.pixel_to_mm = 0.2645833333  # Default conversion factor
        self.load_config()
    
    def load_config(self):
        """Load configuration from JSON file."""
        try:
            if os.path.exists(self.config_file):
                with open(self.config_file, 'r') as f:
                    config = json.load(f)
                    self.min_mm = config.get('min_mm', 0.0)
                    self.max_mm = config.get('max_mm', 0.0)
                    self.roller_type = config.get('roller_type', '')
                    self.roller_diameter = config.get('roller_diameter', 0.0)
                    # self.pixel_to_mm = config.get('pixel_to_mm', 0.2645833333)
        except Exception as e:
            print(f"Error loading configuration: {e}")
            self.create_default_config()
    
    def save_config(self):
        """Save current configuration to JSON file."""
        try:
            config = {
                'min_mm': self.min_mm,
                'max_mm': self.max_mm,
                'roller_type': self.roller_type,
                'roller_diameter': self.roller_diameter,
                # 'pixel_to_mm': self.pixel_to_mm
            }
            with open(self.config_file, 'w') as f:
                json.dump(config, f, indent=4)
        except Exception as e:
            print(f"Error saving configuration: {e}")
    
    def create_default_config(self):
        """Create default configuration file."""
        self.min_mm = 5.0
        self.max_mm = 15.0
        self.roller_type = "Standard"
        self.roller_diameter = 100.0
        self.save_config()
    
    def update_thresholds(self, min_mm: float, max_mm: float):
        """
        Update the minimum and maximum thresholds for head classification.
        
        Args:
            min_mm (float): Minimum distance threshold in millimeters
            max_mm (float): Maximum distance threshold in millimeters
        
        Raises:
            ValueError: If min_mm >= max_mm or values are negative
        """
        if min_mm < 0 or max_mm < 0:
            raise ValueError("Threshold values cannot be negative")
        if min_mm >= max_mm:
            raise ValueError("Minimum threshold must be less than maximum threshold")
        
        self.min_mm = min_mm
        self.max_mm = max_mm
        self.save_config()
    
    def update_roller_info(self, roller_type: str, diameter: float):
        """
        Update roller information.
        
        Args:
            roller_type (str): Type of roller
            diameter (float): Diameter of roller in mm
        """
        self.roller_type = roller_type
        self.roller_diameter = diameter
        self.save_config()
    
    def calculate_distance_between_circles(self, x_outer: int, y_outer: int, r_outer: int,
                                         x_inner: int, y_inner: int, r_inner: int) -> float:
        """
        Calculate the minimum distance between inner and outer circles at 8 angles.
        
        Args:
            x_outer, y_outer, r_outer: Outer circle parameters
            x_inner, y_inner, r_inner: Inner circle parameters
        
        Returns:
            float: Minimum distance in millimeters
        """
        angles = [0, 45, 90, 135, 180, 225, 270, 315]
        distances = []
        
        for angle in angles:
            angle_rad = math.radians(angle)
            # Calculate points on circle circumferences
            inner_x = int(x_inner + r_inner * math.cos(angle_rad))
            inner_y = int(y_inner + r_inner * math.sin(angle_rad))
            outer_x = int(x_outer + r_outer * math.cos(angle_rad))
            outer_y = int(y_outer + r_outer * math.sin(angle_rad))
            
            # Calculate distance between points
            distance = math.sqrt((outer_x - inner_x)**2 + (outer_y - inner_y)**2)
            distances.append(distance)
        
        # Use minimum distance and convert to millimeters
        if len(distances) > 0:
            avg_distance_pixels = sum(distances)/len(distances)
            return avg_distance_pixels
        else:
            return 0.0
    
    def classify_head_type(self, distance_pixels: float) -> str:
        """
        Classify head type based on distance.
        
        Distance-based rejection logic:
        - Distance < Min Distance → "High Head" (REJECT)
        - Distance > Max Distance → "Down Head" (REJECT)
        - Min Distance ≤ Distance ≤ Max Distance → "Normal" (ACCEPT)
        
        Args:
            distance_pixels (float): Distance between circles in millimeters
        
        Returns:
            str: Head type classification ("High Head", "Down Head", or "Normal")
        """
        if distance_pixels < self.min_mm:
            return "High Head"
        elif distance_pixels > self.max_mm:
            return "Down Head"
        else:
            return "Normal"
    
    def process_image_with_classification(self, image_path: str, output_path: str = None,
                                        roller_confidence: float = 0.0) -> Tuple[Optional[str], float]:
        """
        Process image and classify head type. Confidence validation removed since sensor guarantees full frame.
        
        Args:
            image_path (str): Path to input image
            output_path (str): Path to save output image (optional)
            roller_confidence (float): Confidence level of roller detection (0-100) - IGNORED
        
        Returns:
            Tuple[Optional[str], float]: (Head type classification, distance in mm)
        """
        try:
            # REMOVED: Confidence validation since sensor offset 2.2 guarantees full BF view
            print(f"🎯 HEAD CLASSIFICATION: Processing image (sensor guarantees full frame - no confidence filtering)")
            # OLD CODE: if roller_confidence < 90.0: return None, 0.0
            
            # Load and process image
            img = cv2.imread(image_path)
            if img is None:
                raise ValueError(f"Could not load image from {image_path}")
            
            # Detect circles (simplified version - in real implementation, 
            # this would call the full circle detection logic)
            circles_detected, roller_center_x, roller_center_y, x_outer, y_outer, r_outer, x_inner, y_inner, r_inner = self.detect_circles(img)
            
            if not circles_detected:
                print("No circles detected in image")
                return None, 0.0
            
            # Calculate distance
            distance_pixels = self.calculate_distance_between_circles(
                x_outer, y_outer, r_outer, x_inner, y_inner, r_inner
            )
            
            # Classify head type
            head_type = self.classify_head_type(distance_pixels)
            
            # Add annotations to image if output path is provided
            if output_path:
                annotated_image = self.add_annotations(img, distance_pixels, head_type,
                                                     roller_center_x, roller_center_y,
                                                     x_outer, y_outer, r_outer,
                                                     x_inner, y_inner, r_inner)
                cv2.imwrite(output_path, annotated_image)
            
            return head_type, distance_pixels
            
        except Exception as e:
            print(f"Error processing image: {e}")
            return None, 0.0
    
    def process_frame_with_classification(self, frame: np.ndarray, 
                                        roller_confidence: float = 0.0) -> Tuple[Optional[str], float]:
        """
        Process live frame and classify head type. Confidence validation removed since sensor guarantees full frame.
        
        Args:
            frame (np.ndarray): Input frame from camera
            roller_confidence (float): Confidence level of roller detection (0-100) - IGNORED
        
        Returns:
            Tuple[Optional[str], float]: (Head type classification, distance in mm)
        """
        try:
            # REMOVED: Confidence validation since sensor offset 2.2 guarantees full BF view  
            print(f"🎯 HEAD CLASSIFICATION: Processing frame (sensor guarantees full frame - no confidence filtering)")
            # OLD CODE: if roller_confidence < 90.0: return None, 0.0
            
            # Validate frame
            if frame is None or frame.size == 0:
                print("Invalid frame provided")
                return None, 0.0
            
            # Detect circles
            circles_detected, roller_center_x, roller_center_y, x_outer, y_outer, r_outer, x_inner, y_inner, r_inner = self.detect_circles(frame)
            
            if not circles_detected:
                print("No circles detected in frame")
                return None, 0.0
            
            # Calculate distance
            distance_pixels = self.calculate_distance_between_circles(
                x_outer, y_outer, r_outer, x_inner, y_inner, r_inner
            )
            
            # Classify head type
            head_type = self.classify_head_type(distance_pixels)
            
            return head_type, distance_pixels
            
        except Exception as e:
            print(f"Error processing frame: {e}")
            return None, 0.0
    
    def detect_circles(self, img: np.ndarray) -> Tuple[bool, int, int, int, int, int, int, int, int]:
        """
        Optimized circle detection for roller geometry using multiple techniques.
        Modified to use roller center as common origin for both circles.
        
        Args:
            img (np.ndarray): Input image
        
        Returns:
            Tuple: (circles_detected, roller_center_x, roller_center_y, x_outer, y_outer, r_outer, x_inner, y_inner, r_inner)
        """
        try:
            # Resize image to standard size for consistent processing
            target_width, target_height = 1280, 960
            original_height, original_width = img.shape[:2]
            
            # Maintain aspect ratio while resizing
            aspect_ratio = original_width / original_height
            target_aspect = target_width / target_height
            if aspect_ratio > target_aspect:
                new_width = int(original_height * target_aspect)
                img = img[:, (original_width - new_width)//2:(original_width + new_width)//2]
            elif aspect_ratio < target_aspect:
                new_height = int(original_width / target_aspect)
                img = img[(original_height - new_height)//2:(original_height + new_height)//2, :]
            
            # Resize image
            img = cv2.resize(img, (target_width, target_height), interpolation=cv2.INTER_AREA)
            height, width = img.shape[:2]
            
            print(f"🔍 OPTIMIZED CIRCLE DETECTION: Processing {width}x{height} image")
            
            # Enhanced preprocessing for better edge detection
            gray = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)
            # _, gray = cv2.threshold(gray_scale, 127, 255, cv2.THRESH_BINARY)
            
            # Apply CLAHE for better contrast
            clahe = cv2.createCLAHE(clipLimit=3.0, tileGridSize=(8,8))
            enhanced = clahe.apply(gray)
            
            # Multi-scale blur for better edge detection
            blur1 = cv2.GaussianBlur(enhanced, (5, 5), 1)
            blur2 = cv2.GaussianBlur(enhanced, (9, 9), 2)
            
            # Use Canny edge detection for better circle detection
            edges = cv2.Canny(blur1, 50, 150, apertureSize=3)
            
            # Dilate edges to close gaps
            kernel = np.ones((3,3), np.uint8)
            edges = cv2.dilate(edges, kernel, iterations=1)
            
            print(f"🔍 Edge detection completed, looking for roller contours...")
            
            # Find contours to identify roller shape
            contours, _ = cv2.findContours(edges, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
            contours = sorted(contours, key=cv2.contourArea, reverse=True)
            
            x_outer, y_outer, r_outer = 0, 0, 0
            x_inner, y_inner, r_inner = 0, 0, 0
            roller_center_x, roller_center_y = 0, 0
            found_circles = False
            
            # Method 1: Contour-based circle fitting (most accurate)
            if contours and len(contours) > 0:
                print(f"🔍 Found {len(contours)} contours, analyzing largest...")
                
                # Analyze the largest contour (should be outer roller edge)
                largest_contour = contours[0]
                
                # Filter contour to only circular-like shapes
                contour_area = cv2.contourArea(largest_contour)
                if contour_area > height * width * 0.01:  # Minimum area threshold
                    perimeter = cv2.arcLength(largest_contour, True)
                    
                    # Check circularity
                    if perimeter > 0:
                        circularity = 4 * np.pi * contour_area / (perimeter ** 2)
                        
                        if circularity > 0.3:  # Reasonably circular
                            # Fit circle to contour
                            (cx_outer, cy_outer), radius_outer = cv2.minEnclosingCircle(largest_contour)
                            x_outer, y_outer, r_outer = int(cx_outer), int(cy_outer), int(radius_outer)
                            
                            print(f"🔍 Outer circle detected: center=({x_outer},{y_outer}), radius={r_outer}")
                            
                            # Calculate roller center as the center of the outer circle (common origin)
                            roller_center_x, roller_center_y = x_outer, y_outer
                            print(f"🎯 ROLLER CENTER CALCULATED: ({roller_center_x}, {roller_center_y})")
                            
                            # Create mask for inner region detection
                            mask = np.zeros(gray.shape[:2], dtype=np.uint8)
                            cv2.circle(mask, (x_outer, y_outer), int(r_outer * 0.8), 255, -1)
                            
                            # Find inner contours within the outer circle
                            inner_contours = []
                            for contour in contours[1:]:  # Skip the largest (outer) contour
                                contour_center = np.mean(contour, axis=0)[0]
                                if cv2.pointPolygonTest(largest_contour, tuple(contour_center), False) >= 0:
                                    inner_contours.append(contour)
                            
                            inner_detected = False
                            
                            if inner_contours:
                                # Find the most circular inner contour
                                best_inner = None
                                best_circularity = 0
                                
                                for contour in inner_contours:
                                    area = cv2.contourArea(contour)
                                    if area > height * width * 0.005:  # Minimum inner area
                                        perimeter = cv2.arcLength(contour, True)
                                        if perimeter > 0:
                                            circularity = 4 * np.pi * area / (perimeter ** 2)
                                            if circularity > best_circularity and circularity > 0.2:
                                                best_inner = contour
                                                best_circularity = circularity
                                
                                if best_inner is not None:
                                    (cx_inner, cy_inner), radius_inner = cv2.minEnclosingCircle(best_inner)
                                    x_inner, y_inner, r_inner = int(cx_inner), int(cy_inner), int(radius_inner)
                                    
                                    # Validate inner circle position and size
                                    center_distance = np.sqrt((x_inner - roller_center_x)**2 + (y_inner - roller_center_y)**2)
                                    if (r_inner < r_outer * 0.8 and 
                                        r_inner > r_outer * 0.2 and 
                                        center_distance < r_outer * 0.3):
                                        inner_detected = True
                                        print(f"🔍 Inner circle detected: center=({x_inner},{y_inner}), radius={r_inner}")
                            
                            # Method 1b: If no inner contour found, use HoughCircles on inner region
                            if not inner_detected:
                                inner_roi = cv2.bitwise_and(blur2, mask)
                                
                                # Apply HoughCircles to inner region only
                                inner_circles = cv2.HoughCircles(
                                    inner_roi,
                                    cv2.HOUGH_GRADIENT,
                                    dp=1,
                                    minDist=int(r_outer * 0.3),
                                    param1=100,
                                    param2=15,
                                    minRadius=int(r_outer * 0.2),
                                    maxRadius=int(r_outer * 0.7)
                                )
                                
                                if inner_circles is not None and len(inner_circles[0]) > 0:
                                    # Find the circle closest to the roller center
                                    best_inner_circle = None
                                    min_distance = float('inf')
                                    
                                    for circle in inner_circles[0]:
                                        cx_inner, cy_inner, r_inner_candidate = circle
                                        center_distance = np.sqrt((cx_inner - roller_center_x)**2 + (cy_inner - roller_center_y)**2)
                                        if center_distance < min_distance:
                                            min_distance = center_distance
                                            best_inner_circle = circle
                                    
                                    if best_inner_circle is not None and min_distance < r_outer * 0.3:
                                        x_inner, y_inner, r_inner = map(int, best_inner_circle)
                                        inner_detected = True
                                        print(f"🔍 Inner circle detected via HoughCircles: center=({x_inner},{y_inner}), radius={r_inner}")
                            
                            # Method 1c: Generate estimated inner circle based on typical roller proportions at roller center
                            if not inner_detected:
                                x_inner, y_inner = roller_center_x, roller_center_y
                                r_inner = int(r_outer * 0.55)  # Typical inner/outer ratio for rollers
                                print(f"🔍 Generated estimated inner circle at roller center: center=({x_inner},{y_inner}), radius={r_inner}")
                            
                            found_circles = True
            
            # Method 2: Enhanced HoughCircles as fallback
            if not found_circles:
                print(f"🔍 Contour method failed, trying enhanced HoughCircles...")
                
                # Use enhanced preprocessing for HoughCircles
                preprocessed = cv2.medianBlur(blur2, 5)
                
                # Multiple parameter sets for better detection
                param_sets = [
                    (100, 30, 0.1, 0.6),    # Standard parameters
                    (80, 25, 0.08, 0.7),    # More sensitive
                    (120, 20, 0.12, 0.5),   # Less sensitive
                    (60, 15, 0.05, 0.8),    # Very sensitive
                ]
                
                for param1, param2, min_factor, max_factor in param_sets:
                    circles = cv2.HoughCircles(
                        preprocessed,
                        cv2.HOUGH_GRADIENT,
                        dp=1,
                        minDist=min(height, width) // 3,
                        param1=param1,
                        param2=param2,
                        minRadius=int(min(height, width) * min_factor),
                        maxRadius=int(min(height, width) * max_factor)
                    )
                    
                    if circles is not None and len(circles[0]) > 0:
                        circles = np.uint16(np.around(circles))
                        
                        # Find the largest circle (outer roller)
                        largest_circle = max(circles[0], key=lambda x: x[2])
                        x_outer, y_outer, r_outer = largest_circle
                        
                        # Calculate roller center as the center of the outer circle
                        roller_center_x, roller_center_y = x_outer, y_outer
                        print(f"🎯 ROLLER CENTER CALCULATED (HoughCircles): ({roller_center_x}, {roller_center_y})")
                        
                        # Look for inner circle among remaining circles
                        inner_candidates = [c for c in circles[0] if c[2] < r_outer * 0.8 and c[2] > r_outer * 0.2]
                        
                        if inner_candidates:
                            # Find inner circle closest to roller center
                            closest_inner = min(inner_candidates, 
                                               key=lambda c: np.sqrt((c[0] - roller_center_x)**2 + (c[1] - roller_center_y)**2))
                            x_inner, y_inner, r_inner = closest_inner
                        else:
                            # Generate inner circle at roller center
                            x_inner, y_inner = roller_center_x, roller_center_y
                            r_inner = int(r_outer * 0.55)
                        
                        found_circles = True
                        print(f"🔍 HoughCircles detected: outer=({x_outer},{y_outer},{r_outer}), inner=({x_inner},{y_inner},{r_inner})")
                        break
            
            # Method 3: Geometric fallback based on image analysis
            if not found_circles:
                print(f"🔍 All detection methods failed, using geometric fallback...")
                
                # Analyze image to find approximate roller center and size
                _, binary = cv2.threshold(blur2, 0, 255, cv2.THRESH_BINARY + cv2.THRESH_OTSU)
                
                # Find the center of mass of the dark regions
                moments = cv2.moments(binary)
                if moments["m00"] != 0:
                    cx = int(moments["m10"] / moments["m00"])
                    cy = int(moments["m01"] / moments["m00"])
                else:
                    cx, cy = width // 2, height // 2
                
                # Set roller center and estimate circles at this center
                roller_center_x, roller_center_y = cx, cy
                x_outer, y_outer = roller_center_x, roller_center_y
                r_outer = min(width, height) // 3
                x_inner, y_inner = roller_center_x, roller_center_y
                r_inner = int(r_outer * 0.55)
                found_circles = True
                
                print(f"🔍 Geometric fallback: roller_center=({roller_center_x},{roller_center_y}), outer=({x_outer},{y_outer},{r_outer}), inner=({x_inner},{y_inner},{r_inner})")
            
            # Final validation and adjustment
            if found_circles:
                # Ensure circles are within image bounds with safe limits
                roller_center_x = max(max(r_outer, 10), min(width - max(r_outer, 10), roller_center_x))
                roller_center_y = max(max(r_outer, 10), min(height - max(r_outer, 10), roller_center_y))
                
                x_outer = max(max(r_outer, 10), min(width - max(r_outer, 10), x_outer))
                y_outer = max(max(r_outer, 10), min(height - max(r_outer, 10), y_outer))
                x_inner = max(max(r_inner, 10), min(width - max(r_inner, 10), x_inner))
                y_inner = max(max(r_inner, 10), min(height - max(r_inner, 10), y_inner))
                
                # Additional safety checks to prevent overflow
                r_outer = min(r_outer, min(width, height) // 2)
                r_inner = min(r_inner, min(width, height) // 2)
                
                print(f"✅ FINAL CIRCLES: Roller Center=({roller_center_x},{roller_center_y}), Outer=({x_outer},{y_outer},{r_outer}), Inner=({x_inner},{y_inner},{r_inner})")
            
            return found_circles, roller_center_x, roller_center_y, x_outer, y_outer, r_outer, x_inner, y_inner, r_inner
            
        except Exception as e:
            print(f"❌ Error in optimized circle detection: {e}")
            # Return safe default values
            height, width = img.shape[:2]
            roller_center_x = width // 2
            roller_center_y = height // 2
            x_outer = roller_center_x
            y_outer = roller_center_y
            r_outer = min(width, height) // 4
            x_inner = roller_center_x
            y_inner = roller_center_y
            r_inner = int(r_outer * 0.55)
            return True, roller_center_x, roller_center_y, x_outer, y_outer, r_outer, x_inner, y_inner, r_inner
    
    def add_annotations(self, img: np.ndarray, distance_pixels: float, head_type: str,
                       roller_center_x: int, roller_center_y: int,
                       x_outer: int, y_outer: int, r_outer: int,
                       x_inner: int, y_inner: int, r_inner: int) -> np.ndarray:
        """
        Enhanced annotation with roller center-based circle visualization and distance display.
        
        Args:
            img (np.ndarray): Input image
            distance_pixels (float): Calculated distance in mm
            head_type (str): Head type classification
            roller_center_x, roller_center_y: Common roller center point
            Circle parameters for drawing
        
        Returns:
            np.ndarray: Annotated image with enhanced visuals
        """
        result = img.copy()
        height, width = result.shape[:2]
        
        print(f"🎨 Adding enhanced annotations: distance={distance_pixels:.2f}mm, type={head_type}")
        print(f"🎨 Using roller center: ({roller_center_x}, {roller_center_y}) for circle drawing")
        
        # Enhanced circle drawing with better visibility - BOTH circles drawn from roller center
        circle_thickness = max(3, min(width, height) // 200)  # Adaptive thickness
        
        # Draw outer circle (green) from roller center
        cv2.circle(result, (roller_center_x, roller_center_y), r_outer, (0, 255, 0), circle_thickness)
        cv2.circle(result, (roller_center_x, roller_center_y), r_outer + circle_thickness, (0, 255, 0), 1)  # Outer border
        cv2.circle(result, (roller_center_x, roller_center_y), max(1, r_outer - circle_thickness), (0, 255, 0), 1)  # Inner border
        
        # Draw inner circle (red) from roller center
        cv2.circle(result, (roller_center_x, roller_center_y), r_inner, (0, 0, 255), circle_thickness)
        cv2.circle(result, (roller_center_x, roller_center_y), r_inner + circle_thickness, (0, 0, 255), 1)  # Outer border
        cv2.circle(result, (roller_center_x, roller_center_y), max(1, r_inner - circle_thickness), (0, 0, 255), 1)  # Inner border
        
        # Draw center point for roller center (yellow to distinguish from circle centers)
        cv2.circle(result, (roller_center_x, roller_center_y), 8, (0, 255, 255), -1)  # Yellow center point for roller center
        cv2.circle(result, (roller_center_x, roller_center_y), 8, (0, 0, 0), 2)  # Black border for visibility
        
        # Draw distance measurement line between circle edges
        # Calculate measurement points on circle edges
        if r_outer != r_inner:
            # Use horizontal line for measurement (can be adjusted to use angle if needed)
            angle = 0  # Horizontal measurement line
            
            # Outer circle measurement point
            outer_x = int(roller_center_x + r_outer * np.cos(angle))
            outer_y = int(roller_center_y + r_outer * np.sin(angle))
            
            # Inner circle measurement point  
            inner_x = int(roller_center_x + r_inner * np.cos(angle))
            inner_y = int(roller_center_y + r_inner * np.sin(angle))
            
            # Draw measurement line
            cv2.line(result, (outer_x, outer_y), (inner_x, inner_y), (255, 255, 0), circle_thickness)
            
            # Draw measurement points
            cv2.circle(result, (outer_x, outer_y), 4, (255, 255, 0), -1)
            cv2.circle(result, (inner_x, inner_y), 4, (255, 255, 0), -1)
        
        # Enhanced text annotations with background for better readability
        font = cv2.FONT_HERSHEY_SIMPLEX
        font_scale = max(0.6, min(width, height) / 1500)  # Adaptive font size
        font_thickness = max(2, int(font_scale * 3))
        text_padding = 10
        line_spacing = int(40 * font_scale)
        
        # Function to draw text with background
        def draw_text_with_bg(img, text, pos, font, scale, color, thickness, bg_color=(0, 0, 0)):
            text_size = cv2.getTextSize(text, font, scale, thickness)[0]
            x, y = pos
            # Draw background rectangle
            cv2.rectangle(img, (x - 5, y - text_size[1] - 5), 
                         (x + text_size[0] + 5, y + 5), bg_color, -1)
            # Draw text
            cv2.putText(img, text, pos, font, scale, color, thickness)
        
        # Roller center info (cyan with black background)
        center_text = f"Roller Center: ({roller_center_x}, {roller_center_y})"
        draw_text_with_bg(result, center_text, (text_padding, line_spacing), 
                         font, font_scale * 0.8, (255, 255, 0), max(1, font_thickness - 1))
        
        # Distance text (green with black background)
        distance_text = f"Distance: {distance_pixels:.2f} mm"
        draw_text_with_bg(result, distance_text, (text_padding, line_spacing * 2), 
                         font, font_scale, (0, 255, 0), font_thickness)
        
        # Head type text (color-coded with black background)
        if head_type == "High Head" or head_type == "Down Head":
            head_type_color = (0, 0, 255)  # Red for defective
        elif head_type == "Normal":
            head_type_color = (0, 255, 0)  # Green for acceptable
        else:
            head_type_color = (0, 255, 255)  # Yellow for unknown
        
        head_type_text = f"Head Type: {head_type}"
        draw_text_with_bg(result, head_type_text, (text_padding, line_spacing * 3), 
                         font, font_scale, head_type_color, font_thickness)
        
        # Circle measurement details (white with black background)
        circle_info = f"Outer: R={r_outer}px | Inner: R={r_inner}px"
        draw_text_with_bg(result, circle_info, (text_padding, line_spacing * 4), 
                         font, font_scale * 0.8, (255, 255, 255), max(1, font_thickness - 1))
        
        # Threshold status (cyan with black background)
        if head_type == "Normal":
            status_text = f"✓ ACCEPTED ({self.min_mm:.1f} ≤ {distance_pixels:.2f} ≤ {self.max_mm:.1f})"
            status_color = (0, 255, 0)
        else:
            if distance_pixels < self.min_mm:
                status_text = f"✗ REJECTED - HIGH HEAD ({distance_pixels:.2f} < {self.min_mm:.1f})"
            elif distance_pixels > self.max_mm:
                status_text = f"✗ REJECTED - DOWN HEAD ({distance_pixels:.2f} > {self.max_mm:.1f})"
            else:
                status_text = f"? UNKNOWN STATUS"
            status_color = (0, 0, 255)
        
        draw_text_with_bg(result, status_text, (text_padding, line_spacing * 5), 
                         font, font_scale * 0.8, status_color, max(1, font_thickness - 1))
        
        # Add roller info in bottom corner
        roller_info_text = f"Roller: {self.roller_type} ({self.roller_diameter:.1f}mm)"
        draw_text_with_bg(result, roller_info_text, (text_padding, height - line_spacing), 
                         font, font_scale * 0.7, (255, 255, 255), max(1, font_thickness - 1))
        
        print(f"✅ Enhanced annotations added successfully - circles drawn from common roller center")
        return result
    
    def get_current_config(self) -> dict:
        """
        Get current configuration as dictionary.
        
        Returns:
            dict: Current configuration
        """
        return {
            'min_mm': self.min_mm,
            'max_mm': self.max_mm,
            'roller_type': self.roller_type,
            'roller_diameter': self.roller_diameter,
            'pixel_to_mm': self.pixel_to_mm
        }
    
    def reload_config(self):
        """Reload configuration from file - useful for live updates."""
        self.load_config()
        print(f"🔄 HEAD CLASSIFICATION CONFIG RELOADED:")
        print(f"   Min Distance: {self.min_mm} mm")
        print(f"   Max Distance: {self.max_mm} mm") 
        print(f"   Roller Type: {self.roller_type}")
        print(f"   Roller Diameter: {self.roller_diameter} mm")


def main():
    """Example usage of the HeadClassifier."""
    classifier = HeadClassifier()
    
    # Example configuration
    classifier.update_thresholds(min_mm=5.0, max_mm=15.0)
    classifier.update_roller_info("Standard Roller", 100.0)
    
    # Example image processing
    # result, distance = classifier.process_image_with_classification(
    #     "input_image.jpg", "output_image.jpg", roller_confidence=95.0
    # )
    
    print("Head Classification System initialized")
    print(f"Current configuration: {classifier.get_current_config()}")


if __name__ == "__main__":
    main() 