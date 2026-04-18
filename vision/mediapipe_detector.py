import cv2
import mediapipe as mp
import math

class Mediapipe_Detector:
    def __init__(self):
        self.mp_face = mp.solutions.face_mesh
        self.face_mesh = self.mp_face.FaceMesh(
            max_num_faces=1,
            refine_landmarks=True
        )

        self.closed_frames = 0
        self.nod_count = 0
        self.prev_nose_y = None
        self.nod_state = "UP"
        self.mouth_open = False
        self.yawn_active = False
        self.yawn_frames = 0
      

    def _distance(self, p1, p2):
        return math.hypot(p1.x - p2.x, p1.y - p2.y)

    def detect(self, frame):
        
        rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
        results = self.face_mesh.process(rgb)

        yawn = False
        eyes_closed = False
        nod = False

        if results.multi_face_landmarks:
            face = results.multi_face_landmarks[0].landmark

            # EAR (ojos)
            left_eye = [33, 160, 158, 133, 153, 144]
            right_eye = [362, 385, 387, 263, 373, 380]

            def EAR(eye):
                return (
                    self._distance(face[eye[1]], face[eye[5]]) +
                    self._distance(face[eye[2]], face[eye[4]])
                ) / (2.0 * self._distance(face[eye[0]], face[eye[3]]))

            ear = (EAR(left_eye) + EAR(right_eye)) / 2.0
                
            EAR_THRESHOLD = 0.22
            FRAMES_THRESHOLD = 6  # más rápido

            if ear < EAR_THRESHOLD:
                self.closed_frames += 1
            else:
                self.closed_frames = max(0, self.closed_frames - 2)

            eyes_closed = self.closed_frames > FRAMES_THRESHOLD
            if self.yawn_active:
                eyes_closed = False
                self.closed_frames = 0

            # MAR (bostezo)
            top_lip = face[13]
            bottom_lip = face[14]
            mouth_ratio = abs(top_lip.y - bottom_lip.y)

            YAWN_THRESHOLD = 0.06

            if mouth_ratio > YAWN_THRESHOLD:
                self.yawn_frames += 1
                self.yawn_active = True

                if not self.mouth_open:
                    yawn = True  # solo una vez
                    self.mouth_open = True
            else:
                self.mouth_open = False

                # el bostezo termina
                if self.yawn_active:
                    self.yawn_active = False
                    self.yawn_frames = 0

            # cabeceo (nariz)
            nose = face[1]

            if self.prev_nose_y is not None:
                delta = nose.y - self.prev_nose_y

                if delta > 0.03:
                    self.nod_state = "DOWN"

                elif delta < -0.02 and self.nod_state == "DOWN":
                    nod = True
                    self.nod_count += 1
                    self.nod_state = "UP"

            self.prev_nose_y = nose.y

        return frame, yawn, eyes_closed, self.closed_frames, nod, self.nod_count, self.mouth_open
