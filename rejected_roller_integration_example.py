"""
Example integration script showing how to use the rejected roller system
with your backend processing code.

This demonstrates how to integrate the rejected roller detection and 
display system with your existing YOLO inference processing.
"""

import cv2
import numpy as np
from ultralytics import YOLO

def example_backend_processing_with_rejection_checking(inference_tab):
    """
    Example of how to integrate rejected roller checking with your backend processing
    
    Args:
        inference_tab: Instance of InferenceTab class
    """
    
    # Example: Process a frame with YOLO model
    def process_frame_with_rejection_check(frame, model, model_type):
        """
        Process a single frame and check for rejected rollers
        
        Args:
            frame: OpenCV frame
            model: YOLO model instance
            model_type: 'od' or 'bf'
        """
        try:
            # Run YOLO inference
            results = model(frame)
            
            # Check if this is a rejected roller
            if results and len(results) > 0:
                # Use the inference tab's rejection checking
                was_rejected = inference_tab.check_and_handle_defective_roller(
                    frame, model_type, results[0]
                )
                
                if was_rejected:
                    print(f"🚫 {model_type.upper()} Roller REJECTED - image saved and displayed")
                else:
                    print(f"✅ {model_type.upper()} Roller ACCEPTED")
            
            return results
            
        except Exception as e:
            print(f"❌ Error processing frame with rejection check: {e}")
            return None
    
    # Example usage in your main processing loop
    def main_processing_loop():
        """Example main processing loop"""
        
        # Initialize your models
        od_model = YOLO('path/to/your/od_model.pt')
        bf_model = YOLO('path/to/your/bf_model.pt')
        
        # Initialize camera or video source
        cap = cv2.VideoCapture(0)  # Replace with your camera source
        
        while True:
            ret, frame = cap.read()
            if not ret:
                break
            
            # Process with OD model
            od_results = process_frame_with_rejection_check(frame, od_model, 'od')
            
            # Process with BF model
            bf_results = process_frame_with_rejection_check(frame, bf_model, 'bf')
            
            # Your additional processing logic here...
            
            # Break condition
            if cv2.waitKey(1) & 0xFF == ord('q'):
                break
        
        cap.release()
    
    return main_processing_loop


def example_integration_with_shared_memory(inference_tab, app_instance):
    """
    Example of how to integrate with shared memory processing
    
    Args:
        inference_tab: Instance of InferenceTab class
        app_instance: Main application instance
    """
    
    # Example: Monitor shared memory for new results
    def monitor_shared_memory_results():
        """Monitor shared memory for new inference results"""
        
        while getattr(app_instance, 'inspection_running', False):
            try:
                # Check for new OD results
                if hasattr(app_instance, 'shared_od_results'):
                    # Get latest OD frame and results
                    od_frame = get_latest_od_frame()  # Your implementation
                    od_results = get_latest_od_results()  # Your implementation
                    
                    if od_frame is not None and od_results is not None:
                        # Use the integration method
                        inference_tab.integrate_with_backend_processing(
                            'od', od_frame, od_results
                        )
                
                # Check for new BF results
                if hasattr(app_instance, 'shared_bf_results'):
                    # Get latest BF frame and results
                    bf_frame = get_latest_bf_frame()  # Your implementation
                    bf_results = get_latest_bf_results()  # Your implementation
                    
                    if bf_frame is not None and bf_results is not None:
                        # Use the integration method
                        inference_tab.integrate_with_backend_processing(
                            'bf', bf_frame, bf_results
                        )
                
                # Small delay to prevent excessive CPU usage
                time.sleep(0.1)
                
            except Exception as e:
                print(f"❌ Error monitoring shared memory: {e}")
                time.sleep(1)
    
    return monitor_shared_memory_results


def get_latest_od_frame():
    """Placeholder - implement your OD frame retrieval logic"""
    # Your implementation to get the latest OD frame
    pass

def get_latest_od_results():
    """Placeholder - implement your OD results retrieval logic"""
    # Your implementation to get the latest OD results
    pass

def get_latest_bf_frame():
    """Placeholder - implement your BF frame retrieval logic"""
    # Your implementation to get the latest BF frame
    pass

def get_latest_bf_results():
    """Placeholder - implement your BF results retrieval logic"""
    # Your implementation to get the latest BF results
    pass


# Example usage in your main application
def integrate_rejected_roller_system(app_instance):
    """
    Main integration function to add rejected roller functionality
    
    Args:
        app_instance: Your main application instance
    """
    
    # Get the inference tab instance
    inference_tab = app_instance.inference_tab
    
    # Example 1: Direct integration with backend processing
    backend_processor = example_backend_processing_with_rejection_checking(inference_tab)
    
    # Example 2: Shared memory monitoring
    memory_monitor = example_integration_with_shared_memory(inference_tab, app_instance)
    
    # Start monitoring in a separate thread if needed
    import threading
    if hasattr(app_instance, 'inspection_running') and app_instance.inspection_running:
        monitor_thread = threading.Thread(target=memory_monitor, daemon=True)
        monitor_thread.start()
    
    print("🔗 Rejected roller system integrated successfully")
    print("📁 Rejected images will be saved to: rejected_od/ and rejected_bf/")
    print("🖼️ Last rejected images will be displayed in the inference tab")


if __name__ == "__main__":
    print("This is an integration example script.")
    print("Import and use the functions in your main application.")
    print("Key integration points:")
    print("1. Call inference_tab.check_and_handle_defective_roller() after each inference")
    print("2. Use inference_tab.integrate_with_backend_processing() for shared memory")
    print("3. Call integrate_rejected_roller_system() in your main app initialization") 