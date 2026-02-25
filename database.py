import sqlite3
from datetime import datetime
import csv
import os
import hashlib
import heapq
from collections import defaultdict

class SubjectGraph:
    def __init__(self):
        self.graph = defaultdict(dict) 

    def add_subject_link(self, from_subject, to_subject, weight=1):
        self.graph[from_subject][to_subject] = weight

    def get_prioritized_path(self, subject_attendance, k=3):
        return heapq.nsmallest(k, subject_attendance.items(), key=lambda item: item[1])


class Database:
    def __init__(self):
        self.conn = sqlite3.connect('student_attendance.db')
        self.create_tables()
        self.students_csv = 'students.csv'
        self.attendance_csv = 'attendance.csv'
        self.initialize_csvs()
        self.subjects = ["COA", "SE", "DMS", "DS", "PP"]

    def initialize_csvs(self):
        if not os.path.exists(self.students_csv):
            with open(self.students_csv, 'w', newline='') as f:
                writer = csv.writer(f)
                writer.writerow(['Student ID', 'Name', 'Class', 'Registration Date'])

        if not os.path.exists(self.attendance_csv):
            with open(self.attendance_csv, 'w', newline='') as f:
                writer = csv.writer(f)
                writer.writerow(['Student ID', 'Name', 'Subject', 'Date', 'Time'])

    def create_tables(self):
        cursor = self.conn.cursor()
        cursor.execute('''CREATE TABLE IF NOT EXISTS students (student_id TEXT PRIMARY KEY, name TEXT, class TEXT, face_encoding BLOB)''')
        cursor.execute('''CREATE TABLE IF NOT EXISTS attendance (id INTEGER PRIMARY KEY AUTOINCREMENT, student_id TEXT, subject TEXT, date TEXT, time TEXT, FOREIGN KEY (student_id) REFERENCES students (student_id))''')
        cursor.execute('''CREATE TABLE IF NOT EXISTS teachers (teacher_id TEXT PRIMARY KEY, name TEXT NOT NULL, password TEXT NOT NULL)''')
        self.conn.commit()

    def add_student(self, student_id, name, student_class, face_encoding):
        cursor = self.conn.cursor()
        try:
            cursor.execute('INSERT INTO students (student_id, name, class, face_encoding) VALUES (?, ?, ?, ?)',
                           (student_id, name, student_class, face_encoding))
            self.conn.commit()
            with open(self.students_csv, 'a', newline='') as f:
                writer = csv.writer(f)
                writer.writerow([student_id, name, student_class, datetime.now().strftime('%Y-%m-%d %H:%M:%S')])
            return True
        except sqlite3.IntegrityError:
            return False
        
    def get_all_students(self):
        cursor = self.conn.cursor()
        cursor.execute('SELECT * FROM students')
        return cursor.fetchall()


    def get_student(self, student_id):
        cursor = self.conn.cursor()
        cursor.execute('SELECT * FROM students WHERE student_id = ?', (student_id,))
        return cursor.fetchone()

    def mark_subject_attendance(self, student_id, subject):
        cursor = self.conn.cursor()
        date = datetime.now().strftime('%Y-%m-%d')
        time = datetime.now().strftime('%H:%M:%S')
        cursor.execute('SELECT * FROM attendance WHERE student_id = ? AND subject = ? AND date = ?',
                       (student_id, subject, date))
        if cursor.fetchone():
            return False
        cursor.execute('INSERT INTO attendance (student_id, subject, date, time) VALUES (?, ?, ?, ?)',
                       (student_id, subject, date, time))
        self.conn.commit()
        student = self.get_student(student_id)
        if student:
            name = student[1]
            student_class = student[2]
            with open(self.attendance_csv, 'a', newline='') as f:
                writer = csv.writer(f)
                writer.writerow([student_id, name, subject, date, time])
        return True

    def get_subject_attendance_for_student(self, student_id):
        cursor = self.conn.cursor()
        subject_count = {subj: 0 for subj in self.subjects}
        cursor.execute('SELECT subject, COUNT(*) FROM attendance WHERE student_id = ? GROUP BY subject', (student_id,))
        for subject, count in cursor.fetchall():
            subject_count[subject] = count
        return subject_count
    
    def get_attendance_report(self, date=None):
        cursor = self.conn.cursor()
        if date is None:
            date = datetime.now().strftime('%Y-%m-%d')

        cursor.execute('''
            SELECT s.student_id, s.name, a.subject, a.time
            FROM students s
            LEFT JOIN attendance a ON s.student_id = a.student_id AND a.date = ?
            ORDER BY s.student_id
        ''', (date,))
        return cursor.fetchall()


    def get_defaulters_with_suggestions(self, threshold=10):
        cursor = self.conn.cursor()
        cursor.execute('''
            SELECT s.student_id, s.name, COUNT(a.subject) AS total_attendance
            FROM students s
            LEFT JOIN attendance a ON s.student_id = a.student_id
            GROUP BY s.student_id
        ''')
        all_attendance = cursor.fetchall()
        defaulters = []
        graph = SubjectGraph()

        for student_id, name, total in all_attendance:
            if total < threshold:
                subj_attendance = self.get_subject_attendance_for_student(student_id)
                prioritized_subjects = graph.get_prioritized_path(subj_attendance, k=3)
                defaulters.append((name, total, prioritized_subjects))
        return defaulters

    def hash_password(self, password):
        return hashlib.sha256(password.encode()).hexdigest()

    def add_teacher(self, teacher_id, name, password):
        cursor = self.conn.cursor()
        try:
            cursor.execute('INSERT INTO teachers (teacher_id, name, password) VALUES (?, ?, ?)',
                           (teacher_id, name, self.hash_password(password)))
            self.conn.commit()
            return True
        except sqlite3.IntegrityError:
            return False

    def validate_teacher(self, teacher_id, password):
        cursor = self.conn.cursor()
        hashed = self.hash_password(password)
        cursor.execute('SELECT * FROM teachers WHERE teacher_id = ? AND password = ?', (teacher_id, hashed))
        return cursor.fetchone() is not None

    def __del__(self):
        self.conn.close()
