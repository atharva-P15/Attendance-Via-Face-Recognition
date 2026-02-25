import cv2
import numpy as np
import face_recognition
import pickle
from PIL import Image, ImageTk

class FaceDetector:
    def __init__(self):
        self.known_faces = {} 
        self.face_locations = []
        self.face_encodings = []
        self.face_ids = []
        self.process_this_frame = True

    def load_known_faces(self, db):
        self.known_faces = {}
        students = db.get_all_students()
        for student in students:
            if student[3]: 
                self.known_faces[student[0]] = pickle.loads(student[3])

    def get_face_encoding(self, image):
        rgb_image = cv2.cvtColor(image, cv2.COLOR_BGR2RGB)
        face_locations = face_recognition.face_locations(rgb_image)

        if not face_locations:
            return None

        face_encodings = face_recognition.face_encodings(rgb_image, face_locations)
        return face_encodings[0] if face_encodings else None

    def process_frame(self, frame):
        small_frame = cv2.resize(frame, (0, 0), fx=0.25, fy=0.25)
        rgb_small_frame = cv2.cvtColor(small_frame, cv2.COLOR_BGR2RGB)

        if self.process_this_frame:
            self.face_locations = face_recognition.face_locations(rgb_small_frame)
            self.face_encodings = face_recognition.face_encodings(rgb_small_frame, self.face_locations)

            self.face_ids = []
            for face_encoding in self.face_encodings:
                student_id = "Unknown"
                for sid, known_encoding in self.known_faces.items():
                    if face_recognition.compare_faces([known_encoding], face_encoding)[0]:
                        student_id = sid
                        break
                self.face_ids.append(student_id)

        self.process_this_frame = not self.process_this_frame

        for (top, right, bottom, left), name in zip(self.face_locations, self.face_ids):
            top *= 4
            right *= 4
            bottom *= 4
            left *= 4
            cv2.rectangle(frame, (left, top), (right, bottom), (0, 0, 255), 2)
            cv2.rectangle(frame, (left, bottom - 35), (right, bottom), (0, 0, 255), cv2.FILLED)
            font = cv2.FONT_HERSHEY_DUPLEX
            cv2.putText(frame, name, (left + 6, bottom - 6), font, 1.0, (255, 255, 255), 1)

        return frame, self.face_ids

    def capture_image(self, camera):
        ret, frame = camera.read()
        return frame if ret else None
