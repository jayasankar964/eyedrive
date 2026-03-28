import os
import cv2
import numpy as np
import sqlite3
from datetime import datetime, timezone, timedelta
from ultralytics import YOLO
from tqdm import tqdm
import warnings
import smtplib
from email.mime.multipart import MIMEMultipart
from email.mime.text import MIMEText
from email.mime.image import MIMEImage
from insightface.app import FaceAnalysis

warnings.filterwarnings('ignore')

# Ensure database is created in the correct location
db_path = os.path.join(os.getcwd(), "violations.db")
conn = sqlite3.connect(db_path)
cursor = conn.cursor()

# Create violations table if it doesn't exist
cursor.execute('''CREATE TABLE IF NOT EXISTS violations (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    violation_type TEXT NOT NULL,
                    name TEXT NOT NULL DEFAULT 'Unknown',
                    time TEXT NOT NULL,
                    date TEXT NOT NULL,
                    image BLOB NOT NULL,
                    face BLOB,
                    student_name TEXT DEFAULT 'Unknown'
                )''')
conn.commit()
print(f"📂 Using database: {db_path}")

# Load YOLO Models
vehicle_model = YOLO(r"D:\Mini Project\Front\yolov8n.pt")  # COCO model for vehicles & persons
helmet_model = YOLO(r"D:\Mini Project\Front\best.pt")  # Custom-trained helmet model

# Initialize InsightFace
app = FaceAnalysis(name="buffalo_l")  # High-accuracy model
app.prepare(ctx_id=0, det_size=(640, 640))  # Prepare the model for face detection and recognition

# Function to calculate cosine similarity
def cosine_similarity(vec1, vec2):
    return np.dot(vec1, vec2) / (np.linalg.norm(vec1) * np.linalg.norm(vec2))

# Function to send email
def send_email(to_email, student_name, roll_no, violations, image_path):
    sender_email = "s6aidsminiproject@gmail.com"
    sender_password = "lfis audy vult qrhu"
    smtp_server = "smtp.gmail.com"
    smtp_port = 587
    
    msg = MIMEMultipart()
    msg["From"] = sender_email
    msg["To"] = to_email
    msg["Subject"] = f"Violation Alert: {student_name} ({roll_no})"
    
    body = f"""
    Dear Tutor,
    
    Multiple violations have been detected for your student:
    - Student Name: {student_name}
    - Roll No: {roll_no}
    
    Violations:
    """
    
    for violation in violations:
        body += f"- {violation[0]} (Date: {violation[1]})\n"
    
    body += "\nPlease take necessary action.\n\nRegards,\nViolation Detection System"
    
    msg.attach(MIMEText(body, "plain"))
    
    with open(image_path, "rb") as img_file:
        img = MIMEImage(img_file.read(), name=os.path.basename(image_path))
    msg.attach(img)
    
    try:
        server = smtplib.SMTP(smtp_server, smtp_port)
        server.starttls()
        server.login(sender_email, sender_password)
        server.sendmail(sender_email, to_email, msg.as_string())
        server.quit()
        print(f"📧 Email sent to {to_email}")
    except Exception as e:
        print(f"❌ Failed to send email: {e}")

# Video Source
video_path = r"D:\Mini Project\Front\input.mp4"
cap = cv2.VideoCapture(video_path)

if not cap.isOpened():
    print("❌ Error: Cannot open video file!")
    exit()

# Process video frames
total_frames = int(cap.get(cv2.CAP_PROP_FRAME_COUNT))

# Set up a window for visualization
cv2.namedWindow("Violation Detection", cv2.WINDOW_NORMAL)
cv2.resizeWindow("Violation Detection", 1280, 720)

def convert_image_to_blob(image):
    """Convert OpenCV image to BLOB format for storing in SQLite."""
    _, buffer = cv2.imencode(".jpg", image)
    return buffer.tobytes()

def crop_image(frame, x1, y1, x2, y2, padding=10):
    """Crop image with padding and ensure coordinates are within frame bounds."""
    height, width = frame.shape[:2]
    
    # Add padding but ensure within frame bounds
    x1 = max(0, x1 - padding)
    y1 = max(0, y1 - padding)
    x2 = min(width, x2 + padding)
    y2 = min(height, y2 + padding)
    
    return frame[y1:y2, x1:x2]

def draw_boxes(frame, boxes, label, color):
    """Draw bounding boxes with labels on the frame."""
    for box in boxes:
        if len(box) == 4:  # Simple box coordinates
            x1, y1, x2, y2 = box
        else:  # Full prediction with confidence and class
            x1, y1, x2, y2 = box[:4]
        
        x1, y1, x2, y2 = int(x1), int(y1), int(x2), int(y2)
        
        # Draw rectangle
        cv2.rectangle(frame, (x1, y1), (x2, y2), color, 2)
        
        # Draw label background
        text_size = cv2.getTextSize(label, cv2.FONT_HERSHEY_SIMPLEX, 0.7, 2)[0]
        cv2.rectangle(frame, (x1, y1 - text_size[1] - 10), (x1 + text_size[0] + 10, y1), color, -1)
        
        # Draw label text
        cv2.putText(frame, label, (x1 + 5, y1 - 5), cv2.FONT_HERSHEY_SIMPLEX, 0.7, (255, 255, 255), 2)
    
    return frame

for frame_number in tqdm(range(0, total_frames, 75), desc="Processing frames", unit="frames"):  # Every 75th frame
    cap.set(cv2.CAP_PROP_POS_FRAMES, frame_number)
    ret, frame = cap.read()

    if not ret:
        print(f"❌ Error: Could not read frame {frame_number}")
        break
    
    # Create a copy for visualization
    visualization_frame = frame.copy()

    # Step 1: Detect motorcycles & persons
    vehicle_results = vehicle_model(frame, conf=0.35, imgsz=640)
    vehicle_preds = vehicle_results[0].boxes.data.cpu().numpy()

    motorcycles, persons = [], []

    for box in vehicle_preds:
        x1, y1, x2, y2, conf, cls = map(int, box[:6])
        class_id = int(cls)
        if class_id == 3:  # Motorcycle
            motorcycles.append((x1, y1, x2, y2))
            # Draw motorcycle boxes in red
            visualization_frame = draw_boxes(visualization_frame, [(x1, y1, x2, y2)], "Motorcycle", (0, 0, 255))
        elif class_id == 0:  # Person
            persons.append((x1, y1, x2, y2))
            # Draw person boxes in green
            visualization_frame = draw_boxes(visualization_frame, [(x1, y1, x2, y2)], "Person", (0, 255, 0))

    # Step 2: Associate riders with motorcycles
    motorcycle_riders = {m: [] for m in motorcycles}  # Dictionary to track riders per motorcycle

    for px1, py1, px2, py2 in persons:
        for mx1, my1, mx2, my2 in motorcycles:
            if px1 < mx2 and px2 > mx1 and py1 < my2 and py2 > my1:  # Overlap check
                motorcycle_riders[(mx1, my1, mx2, my2)].append((px1, py1, px2, py2))

    # Get current time and date
    now = datetime.now(timezone.utc).astimezone(timezone(timedelta(hours=5, minutes=30)))
    time_str = now.strftime("%H-%M-%S")
    date_str = now.strftime("%d-%m-%Y")

    # Step 3: Detect triple riding violations
    for motorcycle, riders in motorcycle_riders.items():
        if len(riders) > 2:  # More than two persons on a single bike → Triple riding
            print(f"🚨 Triple riding detected on Frame {frame_number}!")
            
            # Mark triple riding violation in yellow
            visualization_frame = draw_boxes(visualization_frame, [motorcycle], "VIOLATION: Triple Riding", (0, 255, 255))

            # Crop image of the motorcycle with riders
            mx1, my1, mx2, my2 = motorcycle
            violator_image = crop_image(frame, mx1, my1, mx2, my2)
            
            # Convert to blobs
            image_blob = convert_image_to_blob(frame)
            face_blob = convert_image_to_blob(violator_image)  # Store cropped image in the face column

            cursor.execute("INSERT INTO violations (violation_type, time, date, image, face, student_name) VALUES (?, ?, ?, ?, ?, ?)",
                           ("Triple Riding", time_str, date_str, image_blob, face_blob, "Unknown"))
            conn.commit()
            print(f"✅ Violation added to DB: Triple Riding - {time_str}")

    # Step 4: Run helmet detection on valid riders
    helmet_results = helmet_model(frame, conf=0.25, imgsz=640)
    helmet_preds = helmet_results[0].boxes.data.cpu().numpy()

    for box in helmet_preds:
        x1, y1, x2, y2, conf, cls = map(int, box[:6])
        class_name = helmet_model.names[int(cls)]

        if class_name == "without helmet":
            # Mark helmet violation in magenta
            visualization_frame = draw_boxes(visualization_frame, [(x1, y1, x2, y2)], "VIOLATION: No Helmet", (255, 0, 255))
            
            # Crop the image of the person without helmet
            violator_image = crop_image(frame, x1, y1, x2, y2)
            
            for motorcycle, riders in motorcycle_riders.items():
                for rx1, ry1, rx2, ry2 in riders:
                    if x1 < rx2 and x2 > rx1 and y1 < ry2 and y2 > ry1:  # Ensure it's a rider
                        print(f"🚨 Helmet violation detected on Frame {frame_number}!")

                        # Convert to blobs
                        image_blob = convert_image_to_blob(frame)
                        face_blob = convert_image_to_blob(violator_image)  # Store cropped image in the face column

                        cursor.execute("INSERT INTO violations (violation_type, time, date, image, face, student_name) VALUES (?, ?, ?, ?, ?, ?)",
                                       ("Without Helmet", time_str, date_str, image_blob, face_blob, "Unknown"))
                        conn.commit()
                        print(f"✅ Violation added to DB: Without Helmet - {time_str}")
    
    # Add timestamp to the frame
    cv2.putText(visualization_frame, f"Frame: {frame_number} | Date: {date_str} | Time: {time_str}", 
                (10, 30), cv2.FONT_HERSHEY_SIMPLEX, 0.7, (255, 255, 255), 2)
    
    # Show the frame with detections
    cv2.imshow("Violation Detection", visualization_frame)
    
    # Add a longer wait to make visualization viewable
    key = cv2.waitKey(1000)  # Wait for 1 second or until key press
    if key == 27:  # ESC key to exit
        break

cap.release()
cv2.destroyAllWindows()

# Fetch all student records
cursor.execute("SELECT roll_no, name, photo FROM students")
students = cursor.fetchall()

# Load student images and encode faces
student_encodings = {}
for roll_no, name, photo_blob in students:
    if photo_blob:
        nparr = np.frombuffer(photo_blob, np.uint8)
        student_image = cv2.imdecode(nparr, cv2.IMREAD_COLOR)
        faces = app.get(student_image)
        if faces:
            student_encodings[roll_no] = (name, faces[0].embedding)

# Fetch all violation records
cursor.execute("SELECT id, face, image, violation_type, time FROM violations WHERE face IS NOT NULL")
violations = cursor.fetchall()

# Dictionary to store violations per student
student_violations = {}

for violation_id, face_blob, frame_blob, violation_type, time in violations:
    if face_blob and frame_blob:
        # Convert BLOBs to images
        face_image = cv2.imdecode(np.frombuffer(face_blob, np.uint8), cv2.IMREAD_COLOR)
        frame_image = cv2.imdecode(np.frombuffer(frame_blob, np.uint8), cv2.IMREAD_COLOR)
        
        faces = app.get(face_image)
        if faces:
            violation_encoding = faces[0].embedding
            
            for roll_no, (student_name, student_encoding) in student_encodings.items():
                similarity = cosine_similarity(student_encoding, violation_encoding)
                if similarity > 0.55:
                    # Update the violations table with matched student name
                    cursor.execute("UPDATE violations SET student_name = ? WHERE id = ?", (student_name, violation_id))
                    conn.commit()
                    
                    if roll_no not in student_violations:
                        student_violations[roll_no] = {"name": student_name, "violations": [], "frame": frame_image}
                    student_violations[roll_no]["violations"].append((violation_type, time))
                    break  # Stop checking once a match is found

# Send emails with grouped violations
for roll_no, data in student_violations.items():
    cursor.execute("SELECT tutors.email FROM tutors JOIN students ON students.tutor_id = tutors.tutor_id WHERE students.roll_no = ?", (roll_no,))
    tutor_result = cursor.fetchone()
    if tutor_result:
        tutor_email = tutor_result[0]
        image_path = f"violation_{roll_no}.jpg"
        cv2.imwrite(image_path, data["frame"])
        send_email(tutor_email, data["name"], roll_no, data["violations"], image_path)
        os.remove(image_path)

# Close the database connection
conn.close()
print("✅ Video processing completed.")