import cv2
import mediapipe as mp
import math
import numpy as np
import threading

class Mediapipe_Detector:
	def __init__(self):
		self.mp_face = mp.solutions.face_mesh
		self.face_mesh = self.mp_face.FaceMesh(
			max_num_faces=1,
			refine_landmarks=True
		)
		self.mp_hands = mp.solutions.hands
		self.hands = self.mp_hands.Hands(
			static_image_mode=False,
			max_num_hands=1,
			min_detection_confidence=0.6,
			min_tracking_confidence=0.5,
		)

		self.closed_frames = 0
		self.nod_count = 0
		self.prev_nose_y = None
		self.nod_state = "UP"
		self.mouth_open = False
		self.yawn_active = False
		self.yawn_frames = 0

		# --- Thread de manos ---
		self._phone_detected_cache = False
		self._phone_consecutive = 0
		self.PHONE_CONFIRM_FRAMES = 8
		self.PHONE_PROXIMITY_THRESHOLD = 0.15

		self._latest_frame_for_hands = None
		self._latest_face_for_hands = None
		self._hands_lock = threading.Lock()
		self._stop_event = threading.Event()

		self._hands_thread = threading.Thread(
			target=self._hands_loop,
			daemon=True
		)
		self._hands_thread.start()

	def _distance(self, p1, p2):
		return math.hypot(p1.x - p2.x, p1.y - p2.y)

	def _check_phone(self, face, hand_landmarks) -> bool:
		# Usamos varios landmarks de la mano para cubrir toda la palma
		hand_indices = [0, 5, 9, 13, 17]  # muñeca + bases de los dedos
		hand_points = np.array([
			[hand_landmarks.landmark[i].x, hand_landmarks.landmark[i].y]
			for i in hand_indices
		])
		hand_center = hand_points.mean(axis=0)

		# Centro de la cara: nariz (1), frente (10), mentón (152)
		nose     = np.array([face[1].x,   face[1].y])
		forehead = np.array([face[10].x,  face[10].y])
		chin     = np.array([face[152].x, face[152].y])

		# Ancho de la cara como referencia para normalizar
		left_face  = np.array([face[234].x, face[234].y])
		right_face = np.array([face[454].x, face[454].y])
		face_width = np.linalg.norm(left_face - right_face)

		# Distancia del centro de la mano a puntos clave de la cara
		dist_nose     = np.linalg.norm(hand_center - nose)
		dist_forehead = np.linalg.norm(hand_center - forehead)
		dist_chin     = np.linalg.norm(hand_center - chin)

		min_dist = min(dist_nose, dist_forehead, dist_chin)

		# Normalizado por el ancho de la cara para que no dependa de distancia a cámara
		normalized = min_dist / face_width if face_width > 0 else 1.0

		return normalized < 0.9

	def _hands_loop(self):
		"""
		Corre en thread separado.
		Lee el frame más reciente y actualiza _phone_detected_cache.
		"""
		while not self._stop_event.is_set():
			with self._hands_lock:
				frame_rgb = self._latest_frame_for_hands
				face = self._latest_face_for_hands

			if frame_rgb is None or face is None:
				threading.Event().wait(0.05)
				continue

			hand_results = self.hands.process(frame_rgb)

			# # DEBUG — sacalo cuando funcione
			# if hand_results.multi_hand_landmarks:
				# hand_lm = hand_results.multi_hand_landmarks[0].landmark[5]
				# hand_pos = np.array([hand_lm.x, hand_lm.y])
				# cheek_left  = np.array([face[234].x, face[234].y])
				# cheek_right = np.array([face[454].x, face[454].y])
				# dist_left  = np.linalg.norm(hand_pos - cheek_left)
				# dist_right = np.linalg.norm(hand_pos - cheek_right)
				# print(f"dist_left: {dist_left:.3f} | dist_right: {dist_right:.3f} | consec: {self._phone_consecutive}")
			# else:
				# print("no hands")
			# # FIN DEBUG

			if hand_results.multi_hand_landmarks:
				hand_near = self._check_phone(face, hand_results.multi_hand_landmarks[0])
				if hand_near:
					self._phone_consecutive = min(self._phone_consecutive + 1, self.PHONE_CONFIRM_FRAMES + 5)
				else:
					self._phone_consecutive = max(0, self._phone_consecutive - 1)
			else:
				self._phone_consecutive = max(0, self._phone_consecutive - 1)

			with self._hands_lock:
				self._phone_detected_cache = self._phone_consecutive >= self.PHONE_CONFIRM_FRAMES

			threading.Event().wait(0.2)

	def detect(self, frame):
		rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
		results = self.face_mesh.process(rgb)

		yawn = False
		eyes_closed = False
		nod = False
		phone_detected = False

		if results.multi_face_landmarks:
			face = results.multi_face_landmarks[0].landmark

			# Actualiza frame y face para el thread de manos
			with self._hands_lock:
				self._latest_frame_for_hands = rgb.copy()
				self._latest_face_for_hands = face

			left_eye  = [33, 160, 158, 133, 153, 144]
			right_eye = [362, 385, 387, 263, 373, 380]

			def EAR(eye):
				return (
					self._distance(face[eye[1]], face[eye[5]]) +
					self._distance(face[eye[2]], face[eye[4]])
				) / (2.0 * self._distance(face[eye[0]], face[eye[3]]))

			ear = (EAR(left_eye) + EAR(right_eye)) / 2.0
			EAR_THRESHOLD    = 0.22
			FRAMES_THRESHOLD = 6

			if ear < EAR_THRESHOLD:
				self.closed_frames += 1
			else:
				self.closed_frames = max(0, self.closed_frames - 2)

			eyes_closed = self.closed_frames > FRAMES_THRESHOLD

			if self.yawn_active:
				eyes_closed = False
				self.closed_frames = 0

			top_lip     = face[13]
			bottom_lip  = face[14]
			mouth_ratio = abs(top_lip.y - bottom_lip.y)
			YAWN_THRESHOLD = 0.06

			if mouth_ratio > YAWN_THRESHOLD:
				self.yawn_frames += 1
				self.yawn_active = True
				if not self.mouth_open:
					yawn = True
					self.mouth_open = True
			else:
				self.mouth_open = False
				if self.yawn_active:
					self.yawn_active = False
					self.yawn_frames = 0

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

			# Lee el cache del thread de manos (no bloquea)
			with self._hands_lock:
				phone_detected = self._phone_detected_cache

		return frame, yawn, eyes_closed, self.closed_frames, nod, self.nod_count, self.mouth_open, phone_detected

	def close(self):
		self._stop_event.set()
		self._hands_thread.join(timeout=2)
		self.hands.close()
		self.face_mesh.close()
