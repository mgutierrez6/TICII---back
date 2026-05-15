import time
from services.output import alarm_service

ALARM_INTERVALS = {
	"NORMAL":       None,
	"ATENCION":     240, # 4 mins
	"FATIGADO":     120, # 2 mins
	"MUY_FATIGADO": 60, # 1 min
	"CRITICO":      10,
}

ALARM_FUNCTIONS = {
	"ATENCION":     alarm_service.alarma_leve,
	"FATIGADO":     alarm_service.alarma_media,
	"MUY_FATIGADO": alarm_service.alarma_media,
	"CRITICO":      alarm_service.alarma_fuerte,
}

PHONE_ALARM_INTERVAL = 10  # suena cada 30 seg mientras detecta teléfono

class AlarmScheduler:
	def __init__(self):
		self._last_alarm_time = 0.0
		self._last_phone_alarm_time = 0.0  # contador separado para teléfono

	def check_phone(self):
		now = time.time()
		if now - self._last_phone_alarm_time >= PHONE_ALARM_INTERVAL:
			alarm_service.run_async(alarm_service.alarma_media)
			self._last_phone_alarm_time = now
	
	def check(self, level: str, asleep: bool):
		now = time.time()

		if asleep:
			if now - self._last_alarm_time >= 4:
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
