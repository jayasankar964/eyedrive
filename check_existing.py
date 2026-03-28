import sqlite3

def check_students():
    db_path = r"C:\Users\rjjay\OneDrive\Desktop\eyedrive\violations.db"
    conn = sqlite3.connect(db_path)
    cursor = conn.cursor()
    cursor.execute("SELECT roll_no, name FROM students WHERE roll_no IN ('1', '2', '3', '4', '5')")
    existing = cursor.fetchall()
    if existing:
        print("Following students already exist in the database:")
        for row in existing:
            print(f"Roll: {row[0]}, Name: {row[1]}")
    else:
        print("None of the students (1-5) currently exist in the database.")
    conn.close()

if __name__ == "__main__":
    check_students()
