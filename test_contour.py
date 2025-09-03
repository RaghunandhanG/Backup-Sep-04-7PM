import cv2
import numpy as np

# Load the image
img = cv2.imread(r"C:\Users\NBC\Documents\WELVISION_FULL_JULY_12_10_32\test4.jfif")
img = cv2.resize(img, (1280, 960))

if img is None:
    print("❌ Image not found.")
    exit()

# Convert to grayscale
gray = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)

# Apply Gaussian Blur to reduce noise
blurred = cv2.GaussianBlur(gray, (5, 5), 1.5)

# Apply Canny edge detection
edges = cv2.Canny(blurred, 75, 200)

# Find contours from edges
contours, _ = cv2.findContours(edges, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)

# Store detected circles
circles = []

for contour in contours:
    if len(contour) >= 10:
        (x, y), radius = cv2.minEnclosingCircle(contour)
        if radius > 10:
            circles.append((int(x), int(y), int(radius)))

# Group concentric circles
concentric_groups = []
used = [False] * len(circles)

for i in range(len(circles)):
    if used[i]:
        continue
    group = [circles[i]]
    cx1, cy1, _ = circles[i]
    used[i] = True
    for j in range(i + 1, len(circles)):
        cx2, cy2, _ = circles[j]
        if not used[j] and abs(cx1 - cx2) < 10 and abs(cy1 - cy2) < 10:
            group.append(circles[j])
            used[j] = True
    if len(group) >= 2:
        # Sort group by radius
        group = sorted(group, key=lambda c: c[2], reverse=True)
        concentric_groups.append(group)

# Draw and compute distances
output = img.copy()

for group in concentric_groups:
    for (x, y, r) in group:
        cv2.circle(output, (x, y), r, (0, 255, 0), 2)
    # Draw center
    cx, cy, _ = group[0]
    cv2.circle(output, (cx, cy), 3, (0, 0, 255), -1)

    # Distance between two largest concentric circles
    if len(group) >= 2:
        outer_radius = group[0][2]
        inner_radius = group[1][2]
        thickness = abs(outer_radius - inner_radius)
        print(f"📏 Distance between circle edges: {thickness:.2f} pixels")

# Display the results
cv2.imshow("Canny Edges", edges)
cv2.imshow("Detected Concentric Circles", output)
cv2.waitKey(0)
cv2.destroyAllWindows()