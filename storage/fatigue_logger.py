import time
import os
from datetime import datetime

LOG_PATH = "fatigue_log.txt"

class FatigueLogger:

	SCORE_LOG_INTERVAL = 60

	def __init__(self):
		self._last_score_log = time.time()
		self._asleep_start = None
		# Marca de inicio de sesión
		self._write(f"=== SESION INICIADA {datetime.now().strftime('%Y-%m-%d %H:%M:%S')} ===")

	def log_event(self, event_type: str, extra: dict = None):
		ts = datetime.now().strftime("%H:%M:%S")

		if event_type == "ASLEEP_START":
			self._asleep_start = time.time()
			self._write(f"[{ts}] EVENTO: ASLEEP inicio")

		elif event_type == "ASLEEP_END":
			if self._asleep_start:
				duration = time.time() - self._asleep_start
				self._write(f"[{ts}] EVENTO: ASLEEP fin | duración: {duration:.1f}s")
				self._asleep_start = None

		else:
			extra_str = f" | {extra}" if extra else ""
			self._write(f"[{ts}] EVENTO: {event_type}{extra_str}")

	def log_score_if_due(self, score: float, level: str):
		now = time.time()
		if now - self._last_score_log >= self.SCORE_LOG_INTERVAL:
			ts = datetime.now().strftime("%H:%M:%S")
			self._write(f"[{ts}] SCORE: {score:.1f} | NIVEL: {level}")
			self._last_score_log = now

	def log_alarm(self, level: str):
		ts = datetime.now().strftime("%H:%M:%S")
		self._write(f"[{ts}] ALARMA disparada | NIVEL: {level}")

	def close(self):
		self._write(f"=== SESION FINALIZADA {datetime.now().strftime('%Y-%m-%d %H:%M:%S')} ===\n")

	def _write(self, line: str):
		with open(LOG_PATH, "a", encoding="utf-8") as f:
			f.write(line + "\n")
