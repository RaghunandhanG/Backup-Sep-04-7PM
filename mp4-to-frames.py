import cv2
import os

def video_to_frames(video_path, output_folder):
    # Create the output folder if it doesn't exist
    os.makedirs(output_folder, exist_ok=True)

    # Read the video
    cap = cv2.VideoCapture(video_path)
    frame_count = 0

    while True:
        ret, frame = cap.read()
        if not ret:
            break  # End of video

        # Save frame as JPG file
        frame_filename = os.path.join(output_folder, f"frame_{frame_count:04d}.jpg")
        cv2.imwrite(frame_filename, frame)
        frame_count += 1

    cap.release()
    print(f"Extracted {frame_count} frames to {output_folder}")

# Example usage:
video_path = r"C:\Users\NBC\Desktop\18-AUG-BACKUP\18-AUG-SPERICAL-MARK\Big-Roller-Spherical-Mark.mp4"      # Your MP4 file path
output_folder = r"C:\Users\NBC\Desktop\18-AUG-BACKUP\18-AUG-SPERICAL-MARK\output\frames"  # Where to save frames
video_to_frames(video_path, output_folder)
