import mediapipe as mp
import numpy as np

class PhoneDetector:
    """
    Detecta uso de teléfono basándose en posición de mano cerca de la cara.
    Usa Mediapipe Hands + FaceMesh landmarks.
    """

    # Cuántos frames consecutivos con mano cerca de la cara para confirmar
    CONFIRM_FRAMES = 15  # ~0.5s a 30fps

    # Distancia normalizada mano-cara para considerar "cerca"
    PROXIMITY_THRESHOLD = 0.15

    def __init__(self):
        self._hands = mp.solutions.hands.Hands(
            static_image_mode=False,
            max_num_hands=1,
            min_detection_confidence=0.6,
            min_tracking_confidence=0.5,
        )
        self._face = mp.solutions.face_mesh.FaceMesh(
            static_image_mode=False,
            max_num_faces=1,
            min_detection_confidence=0.6,
        )
        self._consecutive_frames = 0

    def detect(self, frame_rgb) -> bool:
        """
        Recibe frame en RGB.
        Devuelve True si detecta uso de teléfono confirmado.
        """
        hand_near_face = self._check_hand_near_face(frame_rgb)

        if hand_near_face:
            self._consecutive_frames += 1
        else:
            self._consecutive_frames = max(0, self._consecutive_frames - 1)

        return self._consecutive_frames >= self.CONFIRM_FRAMES

    def _check_hand_near_face(self, frame_rgb) -> bool:
        hand_results = self._hands.process(frame_rgb)
        face_results = self._face.process(frame_rgb)

        if not hand_results.multi_hand_landmarks:
            return False
        if not face_results.multi_face_landmarks:
            return False

        # Punto representativo de la mano: base del índice (landmark 5)
        hand_lm = hand_results.multi_hand_landmarks[0].landmark[5]
        hand_pos = np.array([hand_lm.x, hand_lm.y])

        # Puntos de la cara: mejilla izquierda (234) y derecha (454)
        face_lms = face_results.multi_face_landmarks[0].landmark
        cheek_left  = np.array([face_lms[234].x, face_lms[234].y])
        cheek_right = np.array([face_lms[454].x, face_lms[454].y])

        dist_left  = np.linalg.norm(hand_pos - cheek_left)
        dist_right = np.linalg.norm(hand_pos - cheek_right)

        return min(dist_left, dist_right) < self.PROXIMITY_THRESHOLD

    def close(self):
        self._hands.close()
        self._face.close()
