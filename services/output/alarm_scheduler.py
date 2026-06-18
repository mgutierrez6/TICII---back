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
        self._last_alarm_time = time.time() 
        self._last_phone_alarm_time = time.time() 
        self.alarm_service = AlarmService()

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

    def _fire_alarm(self, alert_type, alarm_fn, gps_lat=None, gps_lon=None, payload=None, trip_id=None):
        """Dispara la alarma física y loguea el evento. Sin bloqueo por alerta activa."""
        print(gps_lat,gps_lon)
        handle_event("A", trip_id, alert_type, gps_lat=gps_lat, gps_lon=gps_lon, payload=payload)
        self.alarm_service.run_async(alarm_fn)

    def check_phone(self, gps_lat=None, gps_lon=None, trip_id=None):
        now = time.time()
        if now - self._last_phone_alarm_time >= PHONE_ALARM_INTERVAL:
            self._fire_alarm(
                alert_type="PHONE_ALARM",
                alarm_fn=self.alarm_service._alarma_media,
                gps_lat=gps_lat, 
                gps_lon=gps_lon,
                payload={"timestamp": now, "reason": "PHONE_DETECTED"},
                trip_id=trip_id
            )
            self._last_phone_alarm_time = now

    def check(self, level: str, asleep: bool, trip_id: str, gps_lat=None, gps_lon=None):
        now = time.time()

        if asleep:
            if now - self._last_alarm_time >= 4:
                self._fire_alarm(
                    alert_type="ASLEEP_ALARM",
                    alarm_fn=self.alarm_service._alarma_fuerte,
                    gps_lat=gps_lat, 
                    gps_lon=gps_lon,
                    payload={"timestamp": now, "reason": "ASLEEP"},
                    trip_id=trip_id
                )
                self._last_alarm_time = now
            return

        interval = ALARM_INTERVALS.get(level)
        if interval is None:
            return

        if now - self._last_alarm_time >= interval:
            alarm_fn = self._get_alarm_function(level)
            if alarm_fn:
                self._fire_alarm(
                    alert_type=f"{level}_ALARM",
                    alarm_fn=alarm_fn,
                    gps_lat=gps_lat, 
                    gps_lon=gps_lon,
                    payload={"timestamp": now, "level": level},
                    trip_id=trip_id
                )
            self._last_alarm_time = now

    def stop_alarms(self):
        self.alarm_service.stop_alarms()
