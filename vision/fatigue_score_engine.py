import time

class FatigueScoreEngine:

	ASLEEP_FRAMES_THRESHOLD = 45 # 1.5 segs aprox

	SCORE_INCREMENTS = {
		"yawn":        5,
		"nod":         3,
		"micro_sleep": 2,
		"asleep":      10
		# "co2_atencion":  2,   # sube lento, es ambiental
		# "co2_fatigado":  5,
		# "co2_critico":   12,
	}

	DECAY_RATE     = 1.0
	DECAY_INTERVAL = 1.0

	def __init__(self):
		self.score = 0.0
		self._asleep = False
		self._micro_sleep_frames = 0
		self._last_decay_time = time.time()
		self._last_signals = {
			"yawn":        False,
			"nod":         False,
			"eyes_closed": False,
		}
		self._yawn_cooldown = 0
		self.YAWN_COOLDOWN_FRAMES = 30 
		
	def _co2_factor(self, co2_level):
		return {
			"NORMAL": 1.0,
			"MODERADO": 1.1,
			"ALTO": 1.25,
			"CRITICO": 1.5
		}.get(co2_level, 1.0)

	def update(self, yawn: bool, eyes_closed: bool, closed_frames: int, nod: bool,  co2_level="NORMAL", mouth_open=False) -> list[str]:
		events = []
		any_signal = False
		
		if mouth_open:
			eyes_closed = False

		currently_asleep = closed_frames >= self.ASLEEP_FRAMES_THRESHOLD
		if currently_asleep and not self._asleep:
			events.append("ASLEEP_START")
			self._add_score("asleep", co2_level)
			any_signal = True
		elif not currently_asleep and self._asleep:
			events.append("ASLEEP_END")
		self._asleep = currently_asleep

		if self._yawn_cooldown > 0:
			self._yawn_cooldown -= 1
		
		if yawn and not self._last_signals["yawn"] and self._yawn_cooldown == 0:
			events.append("YAWN")
			self._add_score("yawn", co2_level)
			self._yawn_cooldown = self.YAWN_COOLDOWN_FRAMES
			any_signal = True

		if nod and not self._last_signals["nod"]:
			events.append("NOD")
			self._add_score("nod", co2_level)
			any_signal = True

		# fix: micro_sleep suma solo cada 10 frames, no cada frame
		if eyes_closed and not currently_asleep:
			self._micro_sleep_frames += 1
			if self._micro_sleep_frames % 10 == 0:
				self._add_score("micro_sleep", co2_level)
			any_signal = True
		else:
			self._micro_sleep_frames = 0

		self._apply_decay(any_signal)

		self._last_signals["yawn"]        = yawn
		self._last_signals["nod"]         = nod
		self._last_signals["eyes_closed"] = eyes_closed

		# # CO2 suma continuamente si está elevado (cada llamada = cada frame)
		# # pero solo cada N segundos para no saturar
		# co2_key = f"co2_{co2_level.lower()}"
		# if co2_key in self.SCORE_INCREMENTS:
			# # Usar el mismo mecanismo de micro_sleep: cada 30 frames
			# self._co2_frames = getattr(self, '_co2_frames', 0) + 1
			# if self._co2_frames % 30 == 0:
				# self._add_score(co2_key)
				# any_signal = True
		
		return events

	def _add_score(self, signal_type: str, co2_level="NORMAL"):
		increment = self.SCORE_INCREMENTS.get(signal_type, 0)
		factor = self._co2_factor(co2_level)
		
		self.score = min(100.0, self.score + increment * factor)

	def _apply_decay(self, any_signal: bool):
		now = time.time()
		elapsed = now - self._last_decay_time
		if elapsed >= self.DECAY_INTERVAL and not any_signal:
			self.score = max(0.0, self.score - self.DECAY_RATE)
			self._last_decay_time = now

	@property
	def level(self) -> str:
		if self.score < 30:
			return "NORMAL"
		elif self.score < 55:
			return "ATENCION"
		elif self.score < 75:
			return "RIESGO"
		elif self.score < 90:
			return "SEVERO"
		else:
			return "CRITICO"
