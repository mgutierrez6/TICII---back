import mediapipe as mp

import cv2

import numpy as np
 
mp_face_mesh = mp.solutions.face_mesh
 
 
class YawnDetector:

    def __init__(self):

        self.face_mesh = mp_face_mesh.FaceMesh(

            static_image_mode=False,

            max_num_faces=1,

            refine_landmarks=True,

            min_detection_confidence=0.5,

            min_tracking_confidence=0.5

        )
 
        # landmarks clave de la boca

        self.upper_lip = 13

        self.lower_lip = 14
 
        # threshold inicial (ajustable)

        self.yawn_threshold = 20
 
    def detect(self, frame):

        rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)

        results = self.face_mesh.process(rgb)
 
        yawn_detected = False
 
        if results.multi_face_landmarks:

            for face_landmarks in results.multi_face_landmarks:

                h, w, _ = frame.shape
 
                upper = face_landmarks.landmark[self.upper_lip]

                lower = face_landmarks.landmark[self.lower_lip]
 
                x1, y1 = int(upper.x * w), int(upper.y * h)

                x2, y2 = int(lower.x * w), int(lower.y * h)
 
                # distancia entre labios

                distance = np.linalg.norm(

                    np.array([x1, y1]) - np.array([x2, y2])

                )
 
                # dibujar puntos

                cv2.circle(frame, (x1, y1), 3, (0, 255, 0), -1)

                cv2.circle(frame, (x2, y2), 3, (0, 255, 0), -1)
 
                # detección de bostezo

                if distance > self.yawn_threshold:

                    yawn_detected = True

                    cv2.putText(

                        frame,

                        "YAWN DETECTED",

                        (50, 50),

                        cv2.FONT_HERSHEY_SIMPLEX,

                        1,

                        (0, 0, 255),

                        2

                    )
 
        return frame, yawn_detected
 