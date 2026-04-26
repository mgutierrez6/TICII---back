import time

class FatigueScoreEngine:

	ASLEEP_FRAMES_THRESHOLD = 20

	SCORE_INCREMENTS = {
		"yawn":        5,
		"nod":         3,
		"micro_sleep": 2,
		"asleep":      10,
	}

	DECAY_RATE     = 0.5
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

	def update(self, yawn: bool, eyes_closed: bool, closed_frames: int, nod: bool) -> list[str]:
		events = []
		any_signal = False

		currently_asleep = closed_frames >= self.ASLEEP_FRAMES_THRESHOLD
		if currently_asleep and not self._asleep:
			events.append("ASLEEP_START")
			self._add_score("asleep")
			any_signal = True
		elif not currently_asleep and self._asleep:
			events.append("ASLEEP_END")
		self._asleep = currently_asleep

		if yawn and not self._last_signals["yawn"]:
			events.append("YAWN")
			self._add_score("yawn")
			any_signal = True

		if nod and not self._last_signals["nod"]:
			events.append("NOD")
			self._add_score("nod")
			any_signal = True

		# fix: micro_sleep suma solo cada 10 frames, no cada frame
		if eyes_closed and not currently_asleep:
			self._micro_sleep_frames += 1
			if self._micro_sleep_frames % 10 == 0:
				self._add_score("micro_sleep")
			any_signal = True
		else:
			self._micro_sleep_frames = 0

		self._apply_decay(any_signal)

		self._last_signals["yawn"]        = yawn
		self._last_signals["nod"]         = nod
		self._last_signals["eyes_closed"] = eyes_closed

		return events

	def _add_score(self, signal_type: str):
		increment = self.SCORE_INCREMENTS.get(signal_type, 0)
		self.score = min(100.0, self.score + increment)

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
			return "FATIGADO"
		elif self.score < 90:
			return "MUY_FATIGADO"
		else:
			return "CRITICO"
