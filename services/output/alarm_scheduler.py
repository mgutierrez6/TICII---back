import time
from services.output.alarm_service import AlarmService
from storage.services.outbox_service import handle_event
 
ALARM_INTERVALS = {
    "NORMAL":       None,
    "ATENCION":     240,
    "FATIGADO":     120,
    "MUY_FATIGADO": 60,
    "CRITICO":      10,
}
 
PHONE_ALARM_INTERVAL = 10
 
 
class AlarmScheduler:
    def __init__(self):
        self._last_alarm_time = 0.0
        self._last_phone_alarm_time = 0.0
 
        self.alarm_service = AlarmService()
 
        self._active_alert_id = None
        self._active_alert_type = None
 
    def _get_alarm_function(self, level):
        if level == "ATENCION":
            return self.alarm_service._alarma_leve
 
        if level == "FATIGADO":
            return self.alarm_service._alarma_media
 
        if level == "MUY_FATIGADO":
            return self.alarm_service._alarma_media
 
        if level == "CRITICO":
            return self.alarm_service._alarma_fuerte
 
        return None
 
    def _start_alert(self, alert_type, alarm_fn, payload=None):
        """
        Crea la alerta y arranca la alarma física.
        """
        if self._active_alert_id is not None:
            return
 
        alert_id = handle_event(
            "A",
            alert_type,
            payload=payload,
        )
 
        self._active_alert_id = alert_id
        self._active_alert_type = alert_type
 
        self.alarm_service.run_async(alarm_fn)
 
    def check_phone(self):
        now = time.time()
 
        if now - self._last_phone_alarm_time >= PHONE_ALARM_INTERVAL:
            self._start_alert(
                alert_type="PHONE_ALARM",
                alarm_fn=self.alarm_service._alarma_media,
                payload={
                    "timestamp": now,
                    "reason": "PHONE_DETECTED",
                },
            )
 
            self._last_phone_alarm_time = now
 
    def check(self, level: str, asleep: bool):
        now = time.time()
 
        if asleep:
            if now - self._last_alarm_time >= 4:
                self._start_alert(
                    alert_type="ASLEEP_ALARM",
                    alarm_fn=self.alarm_service._alarma_fuerte,
                    payload={
                        "timestamp": now,
                        "reason": "ASLEEP",
                    },
                )
 
                self._last_alarm_time = now
 
            return
 
        interval = ALARM_INTERVALS.get(level)
 
        if interval is None:
            return
 
        if now - self._last_alarm_time >= interval:
            alarm_fn = self._get_alarm_function(level)
 
            if alarm_fn:
                self._start_alert(
                    alert_type=f"{level}_ALARM",
                    alarm_fn=alarm_fn,
                    payload={
                        "timestamp": now,
                        "level": level,
                    },
                )
 
            self._last_alarm_time = now
 
    def stop_alarms(self):
        self.alarm_service.stop_alarms()
        self._active_alert_id = None
        self._active_alert_type = None