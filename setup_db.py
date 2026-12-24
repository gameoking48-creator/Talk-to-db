
import sqlite3

conn = sqlite3.connect("college.db")
cur = conn.cursor()

cur.execute("""
CREATE TABLE IF NOT EXISTS students (
    student_id INTEGER PRIMARY KEY,
    name TEXT NOT NULL,
    department TEXT NOT NULL,
    year INTEGER NOT NULL,
    cgpa REAL NOT NULL
)
""")

cur.execute("""
CREATE TABLE IF NOT EXISTS courses (
    course_id INTEGER PRIMARY KEY,
    course_name TEXT NOT NULL,
    department TEXT NOT NULL,
    credits INTEGER NOT NULL
)
""")

cur.execute("""
CREATE TABLE IF NOT EXISTS attendance (
    record_id INTEGER PRIMARY KEY AUTOINCREMENT,
    student_id INTEGER,
    course_id INTEGER,
    attendance_percent REAL NOT NULL,
    FOREIGN KEY (student_id) REFERENCES students(student_id),
    FOREIGN KEY (course_id) REFERENCES courses(course_id)
)
""")

students_data = [
    (1, "Aarav Sharma", "Computer Engineering", 2, 8.9),
    (2, "Diya Patel", "Computer Engineering", 2, 9.2),
    (3, "Rohan Deshmukh", "IT", 3, 7.8),
    (4, "Sneha Joshi", "Computer Engineering", 3, 8.5),
    (5, "Kabir Verma", "Mechanical", 2, 7.4),
    (6, "Ananya Nair", "IT", 2, 9.1),
    (7, "Vikram Kulkarni", "Computer Engineering", 2, 8.1),
    (8, "Meera Iyer", "Mechanical", 3, 8.7),
]

courses_data = [
    (101, "Data Structures", "Computer Engineering", 4),
    (102, "DBMS", "Computer Engineering", 4),
    (103, "Operating Systems", "IT", 3),
    (104, "Thermodynamics", "Mechanical", 4),
]

attendance_data = [
    (1, 101, 92.5), (1, 102, 88.0),
    (2, 101, 96.0), (2, 102, 95.5),
    (3, 103, 74.0),
    (4, 101, 85.0), (4, 102, 90.0),
    (5, 104, 68.5),
    (6, 103, 94.0),
    (7, 101, 79.0), (7, 102, 82.5),
    (8, 104, 91.0),
]

cur.executemany("INSERT OR IGNORE INTO students VALUES (?, ?, ?, ?, ?)", students_data)
cur.executemany("INSERT OR IGNORE INTO courses VALUES (?, ?, ?, ?)", courses_data)
cur.executemany("INSERT INTO attendance (student_id, course_id, attendance_percent) VALUES (?, ?, ?)", attendance_data)

conn.commit()
conn.close()
print("college.db created successfully.")