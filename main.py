import tkinter as tk
from tkinter import ttk, messagebox
import cv2
import pickle
from PIL import Image, ImageTk
from database import Database
from face_detection import FaceDetector
import datetime

class AttendanceSystem:
    def __init__(self, root):
        self.root = root
        self.root.title("Student Attendance System")
        self.root.geometry("400x400")
        self.root.configure(bg="sky blue")

        self.db = Database()
        self.face_detector = FaceDetector()
        self.face_detector.load_known_faces(self.db)

        ttk.Label(root, text="Student Attendance System", font=('Helvetica', 16, 'bold')).pack(pady=20)

        style = ttk.Style()
        style.configure("TButton", background="beige")

        ttk.Button(root, text="Student Registration", width=25, command=self.open_registration_window).pack(pady=10)
        ttk.Button(root, text="Mark Attendance", width=25, command=self.open_attendance_window).pack(pady=10)

        ttk.Label(root, text="Teacher Options", font=('Helvetica', 14, 'bold')).pack(pady=10)
        ttk.Button(root, text="Teacher Login", width=25, command=self.open_teacher_login).pack(pady=5)
        ttk.Button(root, text="Teacher Register", width=25, command=self.open_teacher_register).pack(pady=5)

    def open_registration_window(self):
        reg_win = tk.Toplevel(self.root)
        reg_win.title("Register Student")
        reg_win.geometry("600x400")

        camera_label = ttk.Label(reg_win)
        camera_label.pack()

        cap = cv2.VideoCapture(0)

        def show_frame():
            ret, frame = cap.read()
            if ret:
                frame = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
                img = Image.fromarray(frame)
                imgtk = ImageTk.PhotoImage(image=img)
                camera_label.imgtk = imgtk
                camera_label.configure(image=imgtk)
            camera_label.after(10, show_frame)

        show_frame()

        ttk.Label(reg_win, text="Student ID:").pack()
        id_entry = ttk.Entry(reg_win)
        id_entry.pack()

        ttk.Label(reg_win, text="Name:").pack()
        name_entry = ttk.Entry(reg_win)
        name_entry.pack()

        ttk.Label(reg_win, text="Class:").pack()
        class_entry = ttk.Entry(reg_win)
        class_entry.pack()

        face_encoding = None

        def capture_face():
            nonlocal face_encoding
            ret, frame = cap.read()
            if ret:
                encoding = self.face_detector.get_face_encoding(frame)
                if encoding is not None:
                    face_encoding = pickle.dumps(encoding)
                    messagebox.showinfo("Success", "Face captured successfully!")
                else:
                    messagebox.showerror("Error", "No face detected")

        ttk.Button(reg_win, text="Capture Face", command=capture_face).pack(pady=5)

        def register_student():
            student_id = id_entry.get()
            name = name_entry.get()
            student_class = class_entry.get()
            if not all([student_id, name, student_class]):
                messagebox.showerror("Error", "All fields required")
                return
            if face_encoding is None:
                messagebox.showerror("Error", "Please capture face")
                return
            if self.db.add_student(student_id, name, student_class, face_encoding):
                messagebox.showinfo("Success", "Student Registered")
                self.face_detector.load_known_faces(self.db)
                reg_win.destroy()
            else:
                messagebox.showerror("Error", "Student ID already exists")

        ttk.Button(reg_win, text="Register", command=register_student).pack(pady=10)

        def on_close():
            cap.release()
            reg_win.destroy()

        reg_win.protocol("WM_DELETE_WINDOW", on_close)

    def open_attendance_window(self):
        att_win = tk.Toplevel(self.root)
        att_win.title("Mark Attendance")
        att_win.geometry("400x300")

        ttk.Label(att_win, text="Select Subject", font=('Helvetica', 14)).pack(pady=10)

        subjects = ["COA", "SE", "DMS", "DS", "PP"]

        for subject in subjects:
            ttk.Button(att_win, text=subject, width=20,
                       command=lambda sub=subject: self.start_attendance(sub)).pack(pady=5)

    def start_attendance(self, subject):
        mark_win = tk.Toplevel(self.root)
        mark_win.title(f"Marking Attendance: {subject}")
        mark_win.geometry("600x400")

        camera_label = ttk.Label(mark_win)
        camera_label.pack()

        cap = cv2.VideoCapture(0)

        def show_frame():
            ret, frame = cap.read()
            if ret:
                frame, face_names = self.face_detector.process_frame(frame)
                frame = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
                img = Image.fromarray(frame)
                imgtk = ImageTk.PhotoImage(image=img)
                camera_label.imgtk = imgtk
                camera_label.configure(image=imgtk)

                for name in face_names:
                    if name != "Unknown":
                        if self.db.mark_subject_attendance(name, subject):
                            messagebox.showinfo("Attendance", f"Attendance marked for {name} in {subject}")

            camera_label.after(10, show_frame)

        show_frame()

        def on_close():
            cap.release()
            mark_win.destroy()

        mark_win.protocol("WM_DELETE_WINDOW", on_close)

    def open_teacher_register(self):
        reg_win = tk.Toplevel(self.root)
        reg_win.title("Teacher Registration")

        ttk.Label(reg_win, text="Teacher ID:").grid(row=0, column=0, pady=5)
        teacher_id = ttk.Entry(reg_win)
        teacher_id.grid(row=0, column=1)

        ttk.Label(reg_win, text="Name:").grid(row=1, column=0, pady=5)
        name = ttk.Entry(reg_win)
        name.grid(row=1, column=1)

        ttk.Label(reg_win, text="Password:").grid(row=2, column=0, pady=5)
        password = ttk.Entry(reg_win, show="*")
        password.grid(row=2, column=1)

        def register():
            if self.db.add_teacher(teacher_id.get(), name.get(), password.get()):
                messagebox.showinfo("Success", "Teacher registered successfully")
                reg_win.destroy()
            else:
                messagebox.showerror("Error", "Teacher ID already exists")

        ttk.Button(reg_win, text="Register", command=register).grid(row=3, column=0, columnspan=2, pady=10)

    def open_teacher_login(self):
        login_win = tk.Toplevel(self.root)
        login_win.title("Teacher Login")

        ttk.Label(login_win, text="Teacher ID:").grid(row=0, column=0, pady=5)
        teacher_id = ttk.Entry(login_win)
        teacher_id.grid(row=0, column=1)

        ttk.Label(login_win, text="Password:").grid(row=1, column=0, pady=5)
        password = ttk.Entry(login_win, show="*")
        password.grid(row=1, column=1)

        def login():
            if self.db.validate_teacher(teacher_id.get(), password.get()):
                messagebox.showinfo("Success", "Login successful")
                login_win.destroy()
                self.open_teacher_dashboard()
            else:
                messagebox.showerror("Error", "Invalid credentials")

        ttk.Button(login_win, text="Login", command=login).grid(row=2, column=0, columnspan=2, pady=10)

    def open_teacher_dashboard(self):
        dash = tk.Toplevel(self.root)
        dash.title("Teacher Dashboard")

        ttk.Label(dash, text="Teacher Dashboard", font=('Helvetica', 16, 'bold')).grid(row=0, column=0, columnspan=2, pady=10)
        ttk.Button(dash, text="View Student Attendance", command=self.view_attendance_window).grid(row=1, column=0, pady=5)
        ttk.Button(dash, text="View Defaulters", command=self.view_defaulters_window).grid(row=2, column=0, pady=5)
        ttk.Button(dash, text="Sign Out", command=dash.destroy).grid(row=3, column=0, pady=10)

    def view_attendance_window(self):
        window = tk.Toplevel(self.root)
        window.title("Student Attendance")

        tree = ttk.Treeview(window, columns=("ID", "Name", "Subject", "Time"), show="headings")
        tree.heading("ID", text="Student ID")
        tree.heading("Name", text="Name")
        tree.heading("Subject", text="Subject")
        tree.heading("Time", text="Time")
        tree.pack(fill="both", expand=True)

        data = self.db.get_attendance_report()
        for row in data:
            tree.insert("", "end", values=row)

    def view_defaulters_window(self):
        window = tk.Toplevel(self.root)
        window.title("Defaulters")

        tree = ttk.Treeview(window, columns=("Name", "Attendance Count", "Suggestions"), show="headings")
        tree.heading("Name", text="Student Name")
        tree.heading("Attendance Count", text="Attendance Count")
        tree.heading("Suggestions", text="Recovery Priority")
        tree.pack(fill="both", expand=True)

        defaulters = self.db.get_defaulters_with_suggestions()
        for name, count, suggestions in defaulters:
            suggestion_str = ", ".join([f"{sub}:{cnt}" for sub, cnt in suggestions])
            tree.insert("", "end", values=(name, count, suggestion_str))

if __name__ == "__main__":
    root = tk.Tk()
    app = AttendanceSystem(root)
    root.mainloop()
