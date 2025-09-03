import cv2
import tkinter as tk
from tkinter import messagebox
import threading
import time
import os
import warnings

class CameraIntegration:
    def __init__(self, app_instance):
        self.app = app_instance
        self.available_cameras = []
        self.camera_configs = {}
        self.detect_cameras()
        
    def detect_cameras(self):
        """
        Detect and configure available cameras with robust error handling.
        
        This method uses improved detection strategies that:
        1. Suppress OpenCV backend warnings and errors
        2. Use multiple backend detection strategies
        3. Implement proper timeout and error handling
        4. Provide comprehensive camera configuration
        """
        print("🔍 Detecting cameras for WelVision integration...")
        self.available_cameras = []
        self.camera_configs = {}
        
        # Suppress OpenCV warnings at multiple levels
        os.environ['OPENCV_LOG_LEVEL'] = 'FATAL'
        os.environ['OPENCV_VIDEOIO_PRIORITY_MSMF'] = '0'
        os.environ['OPENCV_VIDEOIO_PRIORITY_DSHOW'] = '0'
        warnings.filterwarnings("ignore", category=UserWarning)
        
        # Advanced detection strategies
        detection_strategies = [
            # Strategy 1: Quick auto-detect
            {
                'backends': [(cv2.CAP_ANY, "AUTO")],
                'timeout': 1000,
                'camera_range': range(3),  # Test 0, 1, 2
                'description': "Quick Auto-detect"
            },
            # Strategy 2: Windows-specific backends
            {
                'backends': [(cv2.CAP_MSMF, "MSMF"), (cv2.CAP_DSHOW, "DSHOW")],
                'timeout': 2000,
                'camera_range': range(4),  # Test 0, 1, 2, 3
                'description': "Windows Native"
            }
        ]
        
        # Try each detection strategy
        for strategy in detection_strategies:
            if len(self.available_cameras) >= 2:  # Stop if we found enough cameras
                break
                
            print(f"   Trying {strategy['description']} strategy...")
            
            for i in strategy['camera_range']:
                if i in self.available_cameras:  # Skip already detected cameras
                    continue
                    
                camera_found = False
                
                for backend_id, backend_name in strategy['backends']:
                    if camera_found:
                        break
                    
                    try:
                        # Create VideoCapture with specific backend
                        cap = cv2.VideoCapture(i, backend_id)
                        cap.set(cv2.CAP_PROP_OPEN_TIMEOUT_MSEC, strategy['timeout'])
                        cap.set(cv2.CAP_PROP_READ_TIMEOUT_MSEC, strategy['timeout'])
                        
                        if cap.isOpened():
                            # Try to read a frame to verify camera functionality
                            ret, frame = cap.read()
                            if ret and frame is not None and frame.size > 0:
                                height, width = frame.shape[:2]
                                
                                # Validate frame dimensions
                                if width > 0 and height > 0:
                                    # Get camera properties
                                    fps = cap.get(cv2.CAP_PROP_FPS)
                                    if fps <= 0:  # Sometimes FPS returns 0
                                        fps = 30.0  # Default fallback
                                    
                                    # Store camera configuration
                                    self.available_cameras.append(i)
                                    self.camera_configs[i] = {
                                        'index': i,
                                        'width': width,
                                        'height': height,
                                        'fps': fps,
                                        'backend': backend_name,
                                        'working': True
                                    }
                                    
                                    print(f"✅ Camera {i}: {width}x{height} @ {fps:.1f}fps ({backend_name})")
                                    camera_found = True
                                else:
                                    print(f"⚠️ Camera {i}: Invalid frame dimensions")
                            else:
                                print(f"⚠️ Camera {i}: Frame read failed ({backend_name})")
                        
                        # Always release the camera
                        cap.release()
                        
                    except Exception as e:
                        # Silent error handling
                        try:
                            cap.release()
                        except:
                            pass
                        continue
                    
                    # Small delay between attempts
                    time.sleep(0.1)
        
        # Restore environment settings
        try:
            os.environ.pop('OPENCV_LOG_LEVEL', None)
            os.environ.pop('OPENCV_VIDEOIO_PRIORITY_MSMF', None)
            os.environ.pop('OPENCV_VIDEOIO_PRIORITY_DSHOW', None)
        except:
            pass
        warnings.resetwarnings()
        
        # Final validation and fallback
        if not self.available_cameras:
            print("⚠️ No cameras detected with advanced strategies")
            print("💡 Attempting basic fallback detection...")
            
            # Last resort: try camera 0 with minimal settings
            try:
                cap = cv2.VideoCapture(0)
                if cap.isOpened():
                    ret, frame = cap.read()
                    if ret and frame is not None:
                        height, width = frame.shape[:2]
                        self.available_cameras = [0]
                        self.camera_configs[0] = {
                            'index': 0,
                            'width': width,
                            'height': height,
                            'fps': 30.0,
                            'backend': 'FALLBACK',
                            'working': True
                        }
                        print("✅ Fallback: Camera 0 detected")
                    cap.release()
            except:
                pass
        
        print(f"📊 Total cameras detected: {len(self.available_cameras)}")
        if self.available_cameras:
            print(f"📋 Camera indices: {self.available_cameras}")
            for cam_idx in self.available_cameras:
                config = self.camera_configs[cam_idx]
                print(f"   Camera {cam_idx}: {config['width']}x{config['height']} @ {config['fps']:.1f}fps ({config['backend']})")
        
        return self.available_cameras
    
    def configure_cameras_for_welvision(self):
        """Configure cameras specifically for WelVision application"""
        if len(self.available_cameras) == 0:
            messagebox.showerror("No Cameras", "No cameras detected! Please connect cameras and restart.")
            return False
        
        elif len(self.available_cameras) == 1:
            # Single camera setup
            messagebox.showinfo("Single Camera Mode", 
                              f"One camera detected (Camera 0).\n"
                              f"Resolution: {self.camera_configs[0]['width']}x{self.camera_configs[0]['height']}\n\n"
                              f"This camera will be used for both OD and BigFace models.\n"
                              f"You can switch between models in the Settings tab.")
            
            # Configure for single camera mode
            self.setup_single_camera_mode()
            return True
        
        elif len(self.available_cameras) >= 2:
            # Dual camera setup
            cam0_config = self.camera_configs[0]
            cam1_config = self.camera_configs[1]
            
            messagebox.showinfo("Dual Camera Mode", 
                              f"Two cameras detected!\n\n"
                              f"Camera 0 (BigFace Model): {cam0_config['width']}x{cam0_config['height']}\n"
                              f"Camera 1 (OD Model): {cam1_config['width']}x{cam1_config['height']}\n\n"
                              f"Both cameras will run simultaneously for real-time inspection.")
            
            # Configure for dual camera mode
            self.setup_dual_camera_mode()
            return True
    
    def setup_single_camera_mode(self):
        """Setup application for single camera mode"""
        print("🔧 Configuring single camera mode...")
        
        # Set camera properties in the app
        if hasattr(self.app, 'camera_mode'):
            self.app.camera_mode = 'single'
        
        # Configure camera settings
        self.optimize_camera_settings(0)
        
        print("✅ Single camera mode configured")
    
    def setup_dual_camera_mode(self):
        """Setup application for dual camera mode"""
        print("🔧 Configuring dual camera mode...")
        
        # Set camera properties in the app
        if hasattr(self.app, 'camera_mode'):
            self.app.camera_mode = 'dual'
        
        # Configure both cameras
        self.optimize_camera_settings(0)  # OD Camera
        self.optimize_camera_settings(1)  # BigFace Camera
        
        print("✅ Dual camera mode configured")
    
    def optimize_camera_settings(self, camera_index):
        """
        Optimize camera settings for industrial inspection with robust error handling.
        
        Args:
            camera_index (int): Index of camera to optimize
            
        Returns:
            bool: True if optimization successful, False otherwise
        """
        print(f"🔧 Optimizing Camera {camera_index} settings...")
        
        # Apply error suppression
        import os
        import warnings
        os.environ['OPENCV_LOG_LEVEL'] = 'FATAL'
        warnings.filterwarnings("ignore", category=UserWarning)
        
        # Use the same backend strategy as detection
        backends = [(cv2.CAP_ANY, "AUTO"), (cv2.CAP_MSMF, "MSMF"), (cv2.CAP_DSHOW, "DSHOW")]
        
        for backend_id, backend_name in backends:
            try:
                cap = cv2.VideoCapture(camera_index, backend_id)
                cap.set(cv2.CAP_PROP_OPEN_TIMEOUT_MSEC, 2000)
                
                if cap.isOpened():
                    # Test if camera is working
                    ret, frame = cap.read()
                    if ret and frame is not None:
                        
                        # Set optimal resolution for inspection - using common 4:3 ratio
                        try:
                            cap.set(cv2.CAP_PROP_FRAME_WIDTH, 320)
                            cap.set(cv2.CAP_PROP_FRAME_HEIGHT, 240)
                        except:
                            print(f"   ⚠️ Resolution setting failed for Camera {camera_index}")
                        
                        # Set frame rate
                        try:
                            cap.set(cv2.CAP_PROP_FPS, 30)
                        except:
                            print(f"   ⚠️ FPS setting failed for Camera {camera_index}")
                        
                        # Set buffer size to reduce latency
                        try:
                            cap.set(cv2.CAP_PROP_BUFFERSIZE, 1)
                        except:
                            pass  # Buffer size is not critical
                        
                        # Try to set exposure properties (may not be supported)
                        try:
                            cap.set(cv2.CAP_PROP_AUTO_EXPOSURE, 0.25)  # Manual exposure
                            cap.set(cv2.CAP_PROP_EXPOSURE, -6)  # Adjust as needed
                        except:
                            pass  # Exposure settings are optional
                        
                        # Verify actual settings
                        actual_width = int(cap.get(cv2.CAP_PROP_FRAME_WIDTH))
                        actual_height = int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT))
                        actual_fps = cap.get(cv2.CAP_PROP_FPS)
                        
                        print(f"✅ Camera {camera_index} optimized: {actual_width}x{actual_height} @ {actual_fps:.1f}fps ({backend_name})")
                        
                        # Update camera config if it exists
                        if camera_index in self.camera_configs:
                            self.camera_configs[camera_index].update({
                                'optimized_width': actual_width,
                                'optimized_height': actual_height,
                                'optimized_fps': actual_fps,
                                'optimized': True
                            })
                        
                        cap.release()
                        
                        # Restore environment
                        try:
                            os.environ.pop('OPENCV_LOG_LEVEL', None)
                        except:
                            pass
                        warnings.resetwarnings()
                        
                        return True
                    else:
                        cap.release()
                else:
                    cap.release()
                    
            except Exception as e:
                try:
                    cap.release()
                except:
                    pass
                continue
        
        # Restore environment
        try:
            os.environ.pop('OPENCV_LOG_LEVEL', None)
        except:
            pass
        warnings.resetwarnings()
        
        print(f"❌ Failed to optimize Camera {camera_index} with all backends")
        return False
    
    def test_camera_feeds(self):
        """Test camera feeds with live preview"""
        if not self.available_cameras:
            messagebox.showerror("No Cameras", "No cameras available for testing!")
            return
        
        # Create test window
        test_window = tk.Toplevel(self.app)
        test_window.title("Camera Feed Test")
        test_window.geometry("800x600")
        test_window.configure(bg="#0a2158")
        
        # Test controls
        control_frame = tk.Frame(test_window, bg="#0a2158")
        control_frame.pack(fill=tk.X, padx=10, pady=10)
        
        tk.Label(control_frame, text="Camera Feed Test", 
                font=("Arial", 16, "bold"), fg="white", bg="#0a2158").pack()
        
        # Camera selection
        camera_var = tk.StringVar(value="0")
        camera_frame = tk.Frame(control_frame, bg="#0a2158")
        camera_frame.pack(pady=10)
        
        tk.Label(camera_frame, text="Select Camera:", 
                font=("Arial", 12), fg="white", bg="#0a2158").pack(side=tk.LEFT)
        
        for cam_idx in self.available_cameras:
            tk.Radiobutton(camera_frame, text=f"Camera {cam_idx}", 
                          variable=camera_var, value=str(cam_idx),
                          font=("Arial", 10), fg="white", bg="#0a2158",
                          selectcolor="#0a2158", activebackground="#0a2158").pack(side=tk.LEFT, padx=5)
        
        # Control buttons
        button_frame = tk.Frame(control_frame, bg="#0a2158")
        button_frame.pack(pady=10)
        
        start_btn = tk.Button(button_frame, text="Start Feed", 
                             font=("Arial", 12, "bold"), bg="#28a745", fg="white",
                             command=lambda: self.start_test_feed(camera_var.get(), test_canvas))
        start_btn.pack(side=tk.LEFT, padx=5)
        
        stop_btn = tk.Button(button_frame, text="Stop Feed", 
                            font=("Arial", 12, "bold"), bg="#dc3545", fg="white",
                            command=self.stop_test_feed)
        stop_btn.pack(side=tk.LEFT, padx=5)
        
        close_btn = tk.Button(button_frame, text="Close Test", 
                             font=("Arial", 12, "bold"), bg="#6c757d", fg="white",
                             command=test_window.destroy)
        close_btn.pack(side=tk.LEFT, padx=5)
        
        # Test canvas
        test_canvas = tk.Canvas(test_window, width=640, height=480, bg="black")
        test_canvas.pack(padx=10, pady=10)
        
        # Status label
        self.test_status_label = tk.Label(test_window, text="Ready to test camera feeds", 
                                         font=("Arial", 10), fg="lightgray", bg="#0a2158")
        self.test_status_label.pack(pady=5)
        
        # Initialize test variables
        self.test_running = False
        self.test_camera = None
        self.test_thread = None
    
    def start_test_feed(self, camera_index, canvas):
        """Start test camera feed"""
        if self.test_running:
            self.stop_test_feed()
        
        try:
            camera_idx = int(camera_index)
            self.test_camera = cv2.VideoCapture(camera_idx)
            
            if not self.test_camera.isOpened():
                messagebox.showerror("Camera Error", f"Failed to open Camera {camera_idx}")
                return
            
            # Set camera properties
            self.test_camera.set(cv2.CAP_PROP_FRAME_WIDTH, 640)
            self.test_camera.set(cv2.CAP_PROP_FRAME_HEIGHT, 480)
            self.test_camera.set(cv2.CAP_PROP_FPS, 30)
            
            self.test_running = True
            self.test_canvas = canvas
            
            # Start camera thread
            self.test_thread = threading.Thread(target=self.run_test_feed, daemon=True)
            self.test_thread.start()
            
            self.test_status_label.config(text=f"Camera {camera_idx} feed running...", fg="lightgreen")
            
        except Exception as e:
            messagebox.showerror("Test Error", f"Failed to start camera test: {e}")
    
    def stop_test_feed(self):
        """Stop test camera feed"""
        self.test_running = False
        
        if self.test_camera:
            self.test_camera.release()
            self.test_camera = None
        
        if hasattr(self, 'test_status_label'):
            self.test_status_label.config(text="Camera feed stopped", fg="orange")
    
    def run_test_feed(self):
        """Run the test camera feed loop"""
        frame_count = 0
        
        while self.test_running and self.test_camera and self.test_camera.isOpened():
            try:
                ret, frame = self.test_camera.read()
                if not ret:
                    print("❌ Failed to read frame from test camera")
                    break
                
                frame_count += 1
                
                # Add frame info overlay
                cv2.putText(frame, f"Frame: {frame_count}", (10, 30), 
                           cv2.FONT_HERSHEY_SIMPLEX, 1, (0, 255, 0), 2)
                cv2.putText(frame, f"Camera Test Mode", (10, 70), 
                           cv2.FONT_HERSHEY_SIMPLEX, 0.7, (255, 255, 255), 2)
                
                # Convert and display frame
                rgb_frame = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
                pil_image = tk.PhotoImage(data=cv2.imencode('.ppm', rgb_frame)[1].tobytes())
                
                # Update canvas on main thread
                if hasattr(self, 'test_canvas') and self.test_canvas.winfo_exists():
                    self.app.after(0, lambda img=pil_image: self.update_test_canvas(img))
                
                time.sleep(0.033)  # ~30 FPS
                
            except Exception as e:
                print(f"❌ Test feed error: {e}")
                break
        
        # Cleanup
        self.stop_test_feed()
    
    def update_test_canvas(self, image):
        """Update test canvas with new frame"""
        try:
            if hasattr(self, 'test_canvas') and self.test_canvas.winfo_exists():
                self.test_canvas.delete("all")
                self.test_canvas.create_image(320, 240, image=image)
                self.test_canvas.image = image  # Keep reference
        except Exception as e:
            print(f"❌ Error updating test canvas: {e}")
    
    def get_camera_info(self):
        """Get detailed camera information"""
        camera_info = {
            'total_cameras': len(self.available_cameras),
            'camera_indices': self.available_cameras,
            'camera_configs': self.camera_configs,
            'recommended_mode': 'dual' if len(self.available_cameras) >= 2 else 'single'
        }
        return camera_info

def integrate_cameras_with_welvision(app_instance):
    """Main function to integrate cameras with WelVision application"""
    print("🎥 Starting camera integration with WelVision...")
    
    # Create camera integration instance
    camera_integration = CameraIntegration(app_instance)
    
    # Configure cameras
    success = camera_integration.configure_cameras_for_welvision()
    
    if success:
        print("✅ Camera integration completed successfully!")
        
        # Show camera test option
        if messagebox.askyesno("Camera Test", 
                              "Camera integration completed!\n\n"
                              "Would you like to test the camera feeds now?"):
            camera_integration.test_camera_feeds()
        
        return camera_integration
    else:
        print("❌ Camera integration failed!")
        return None

if __name__ == "__main__":
    print("This script should be run from within the WelVision application.")
    print("Use: from camera_integration import integrate_cameras_with_welvision") 