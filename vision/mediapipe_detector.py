import cv2
import mediapipe as mp
import numpy as np

class MediaPipeDetector:
    def __init__(self):
        self.mp_face_mesh = mp.solutions.face_mesh
        self.face_mesh = self.mp_face_mesh.FaceMesh(
            max_num_faces=1,
            refine_landmarks=False
        )

    def _distance(self, p1, p2):
        return np.linalg.norm(np.array(p1) - np.array(p2))

    def detect(self, frame):
        rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
        results = self.face_mesh.process(rgb)

        yawn = False
        eyes_closed = False

        if results.multi_face_landmarks:
            face = results.multi_face_landmarks[0]

            h, w, _ = frame.shape

            # helper para convertir puntos
            def get_point(i):
                lm = face.landmark[i]
                return (int(lm.x * w), int(lm.y * h))

            # =========================
            # MOUTH (MAR)
            # =========================
            top_lip = get_point(13)
            bottom_lip = get_point(14)
            left_mouth = get_point(78)
            right_mouth = get_point(308)

            vertical = self._distance(top_lip, bottom_lip)
            horizontal = self._distance(left_mouth, right_mouth)

            mar = vertical / horizontal

            # =========================
            # EYES (EAR simplificado)
            # =========================
            left_eye_top = get_point(159)
            left_eye_bottom = get_point(145)
            left_eye_left = get_point(33)
            left_eye_right = get_point(133)

            eye_v = self._distance(left_eye_top, left_eye_bottom)
            eye_h = self._distance(left_eye_left, left_eye_right)

            ear = eye_v / eye_h

            # =========================
            # UMBRALES (ajustables)
            # =========================
            if mar > 0.6:
                yawn = True

            if ear < 0.2:
                eyes_closed = True

            # debug en pantalla
            cv2.putText(frame, f"MAR: {mar:.2f}", (30, 30),
                        cv2.FONT_HERSHEY_SIMPLEX, 0.7, (0,255,0), 2)

            cv2.putText(frame, f"EAR: {ear:.2f}", (30, 60),
                        cv2.FONT_HERSHEY_SIMPLEX, 0.7, (255,0,0), 2)

        return frame, yawn, eyes_closed
