import sqlite3
import os

def convert_to_binary(filename):
    with open(filename, 'rb') as file:
        blob_data = file.read()
    return blob_data

def add_students():
    db_path = r"C:\Users\rjjay\OneDrive\Desktop\eyedrive\violations.db"
    students = [
        ("1", "Gokul Rajeev", r"D:\telegram\gokulphoto.jpeg", 21, "Male", "CSB", 1),
        ("2", "Jais Mathes", r"D:\telegram\jaisphoto.jpeg", 21, "Male", "CSB", 1),
        ("3", "Yedukrishnan K R", r"D:\telegram\yeduphoto.jpeg", 21, "Male", "CSB", 1),
        ("4", "Vaishnav Lalu", r"D:\telegram\vaishphoto.jpeg", 21, "Male", "CSB", 1),
        ("5", "Paramesh Krishna", r"D:\telegram\paraphoto.jpeg", 21, "Male", "CSB", 1),
    ]
    
    conn = sqlite3.connect(db_path)
    cursor = conn.cursor()
    
    for roll_no, name, photo_path, age, gender, department, tutor_id in students:
        try:
            photo_blob = convert_to_binary(photo_path)
            cursor.execute("""
                INSERT INTO students (roll_no, name, photo, age, gender, department, tutor_id)
                VALUES (?, ?, ?, ?, ?, ?, ?)
            """, (roll_no, name, photo_blob, age, gender, department, tutor_id))
            print(f"✅ Added {name} (Roll: {roll_no})")
        except Exception as e:
            print(f"❌ Failed to add {name}: {e}")
            
    conn.commit()
    conn.close()

if __name__ == "__main__":
    add_students()
