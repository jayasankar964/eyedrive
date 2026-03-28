import sqlite3

def convert_to_binary(filename):
    """Convert image file to binary data."""
    with open(filename, 'rb') as file:
        blob_data = file.read()
    return blob_data

def add_student(roll_no, name, photo_path, age, gender, department, tutor_id):
    try:
        # Connect to database (replace with your DB path)
        conn = sqlite3.connect(r"C:\Users\rjjay\OneDrive\Desktop\eyedrive\violations.db")
        cursor = conn.cursor()

        # Convert photo to binary
        photo_blob = convert_to_binary(photo_path)

        # Insert student record
        cursor.execute("""
            INSERT INTO students (roll_no, name, photo, age, gender, department, tutor_id)
            VALUES (?, ?, ?, ?, ?, ?, ?)
        """, (roll_no, name, photo_blob, age, gender, department, tutor_id))

        conn.commit()
        print("✅ Student added successfully (with photo as BLOB)")

    except sqlite3.Error as e:
        print("❌ Error while inserting student:", e)

    finally:
        conn.close()


# Example usage
if __name__ == "__main__":
    add_student(
        roll_no="10",
        name="anuraj",
        photo_path=r"C:\Users\rjjay\OneDrive\Pictures\Untitled\anurajvaazha.jpg",
        age=21,
        gender="Male",
        department="AD",
        tutor_id=1
    )
