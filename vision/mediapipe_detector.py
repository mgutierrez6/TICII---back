import cv2
import mediapipe as mp
import math
import numpy as np
import threading
import onnxruntime as ort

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

		# --- Thread YOLO para teléfono ---
		self._session = ort.InferenceSession(
			'yolov8n.onnx',
			providers=['CPUExecutionProvider']
		)
		self._input_name = self._session.get_inputs()[0].name
		self._phone_detected_cache = False
		self._phone_consecutive = 0
		self.PHONE_CONFIRM_FRAMES = 3
		self.PHONE_CONF_THRESHOLD = 0.28 

		self._latest_frame_for_yolo = None
		self._yolo_lock = threading.Lock()
		self._stop_event = threading.Event()

		self._yolo_thread = threading.Thread(
			target=self._yolo_loop,
			daemon=True
		)
		self._yolo_thread.start()

	def _distance(self, p1, p2):
		return math.hypot(p1.x - p2.x, p1.y - p2.y)

	def _preprocess(self, frame):
		img = cv2.resize(frame, (320, 320))
		img = cv2.cvtColor(img, cv2.COLOR_BGR2RGB)
		img = img.astype(np.float32) / 255.0
		img = np.transpose(img, (2, 0, 1))
		img = np.expand_dims(img, axis=0)
		return img

	def _yolo_loop(self):
		while not self._stop_event.is_set():
			with self._yolo_lock:
				frame = self._latest_frame_for_yolo

			if frame is None:
				threading.Event().wait(0.1)
				continue

			inp = self._preprocess(frame)
			outputs = self._session.run(None, {self._input_name: inp})

			preds = outputs[0][0]
			scores = preds[4:, :]
			phone_scores = scores[67, :]
			phone_in_frame = bool(np.any(phone_scores > self.PHONE_CONF_THRESHOLD))

			if phone_in_frame:
				self._phone_consecutive += 2   # sube más rápido que baja
			else:
				self._phone_consecutive = max(0, self._phone_consecutive - 1)

			self._phone_consecutive = min(self._phone_consecutive, self.PHONE_CONFIRM_FRAMES + 4)

			with self._yolo_lock:
				self._phone_detected_cache = self._phone_consecutive >= self.PHONE_CONFIRM_FRAMES
				
			self._stop_event.wait(0.3)

	def detect(self, frame):
		rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
		results = self.face_mesh.process(rgb)

		yawn = False
		eyes_closed = False
		nod = False
		# looking_away = False # se puede usar para detectar distracciones, pero a veces da falsos positivos por posicion real de la camara
		phone_detected = False

		if results.multi_face_landmarks:
			face = results.multi_face_landmarks[0].landmark

			# Actualiza frame para el thread de YOLO
			with self._yolo_lock:
				self._latest_frame_for_yolo = cv2.resize(frame, (320, 240))

			left_eye = [33, 160, 158, 133, 153, 144]
			right_eye = [362, 385, 387, 263, 373, 380]

			def EAR(eye):
				return (
					self._distance(face[eye[1]], face[eye[5]]) +
					self._distance(face[eye[2]], face[eye[4]])
				) / (2.0 * self._distance(face[eye[0]], face[eye[3]]))

			ear = (EAR(left_eye) + EAR(right_eye)) / 2.0
			EAR_THRESHOLD = 0.22
			FRAMES_THRESHOLD = 6

			if ear < EAR_THRESHOLD:
				self.closed_frames += 1
			else:
				self.closed_frames = max(0, self.closed_frames - 2)

			eyes_closed = self.closed_frames > FRAMES_THRESHOLD

			if self.yawn_active:
				eyes_closed = False
				self.closed_frames = 0

			top_lip = face[13]
			bottom_lip = face[14]
			mouth_ratio = abs(top_lip.y - bottom_lip.y)
			YAWN_THRESHOLD = 0.09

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
			
			# nose_x = face[1].x  # normalizado 0-1, 0.5 es centro
			# looking_away = abs(nose_x - 0.5) > 0.28

			# Lee cache YOLO
			with self._yolo_lock:
				phone_detected = self._phone_detected_cache

		return frame, yawn, eyes_closed, self.closed_frames, nod, self.nod_count, self.mouth_open, phone_detected #, looking_away

	def close(self):
		self._stop_event.set()
		self._yolo_thread.join(timeout=2)
		self.face_mesh.close()
