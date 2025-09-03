from ultralytics import YOLO

# Load your YOLO model (replace with your model path)
model = YOLO(r"C:\\Users\\NBC\Desktop\\Aug 20 - Backup 11-11 AM\\14 Aug - 01 Aug Backup - Sensor Changed\\head train 12 - 4 39 PM.pt")

# Get class names
class_names = model.names

print("Classes in the model:")
for idx, name in class_names.items():
    print(f"{idx}: {name}")