import time
from services.output import alarm_service

ALARM_INTERVALS = {
	"NORMAL":       None,
	"ATENCION":     240,
	"FATIGADO":     120,
	"MUY_FATIGADO": 60,
	"CRITICO":      10,
}

ALARM_FUNCTIONS = {
	"ATENCION":     alarm_service.alarma_leve,
	"FATIGADO":     alarm_service.alarma_media,
	"MUY_FATIGADO": alarm_service.alarma_media,
	"CRITICO":      alarm_service.alarma_fuerte,
}

class AlarmScheduler:
	def __init__(self):
		self._last_alarm_time = 0.0

	def check(self, level: str, asleep: bool):
		now = time.time()

		if asleep:
			if now - self._last_alarm_time >= 5:
				alarm_service.run_async(alarm_service.alarma_fuerte)
				self._last_alarm_time = now
			return

		interval = ALARM_INTERVALS.get(level)
		if interval is None:
			return

		if now - self._last_alarm_time >= interval:
			alarm_fn = ALARM_FUNCTIONS.get(level)
			if alarm_fn:
				alarm_service.run_async(alarm_fn)
			self._last_alarm_time = now
