from threading import Thread
from queue import Empty
from time import time, sleep
from datetime import datetime, timezone
from storage.services.event_service import insert_event
from storage.event_queue import event_queue
 
def now():
    return datetime.now(timezone.utc).isoformat()
 
class EventOrchestrator:
    def __init__(self, light_service=None, speaker_service=None):
 
        self.light_service = light_service
        self.speaker_service = speaker_service
 
        self.running = False
        self.thread = None
 
        self.recent_events = [] # cola d eventos en los ultimos 20 sec q se va limpiando
 
        self.fatigue_warning_active = False
        self.sleep_event_active = False
        self.strong_alert_active = False
 
    def start(self):
        self.running = True
        self.thread = Thread(target=self._loop, daemon=True)
        self.thread.start()
 
    def stop(self):
        self.running = False
        if self.thread is not None:
            self.thread.join(timeout=2)
 
    def _save_derived_event(self, event_type, payload=None, severity=None, gps_lat=None, gps_lon=None, publish_to_queue=True):
        insert_event(
            event_type=event_type,
            timestamp=now(),
            payload=payload,
            severity=severity,
            gps_lat=gps_lat,
            gps_lon=gps_lon,
            publish_to_queue=publish_to_queue
        )
 
    def _trigger_outputs(self, level):
        pass
 
    def _cleanup_old_events(self):
        current = time()
        self.recent_events = [
            e for e in self.recent_events
            if current - e["received_at"] <= 20
        ]
 
    def _count_recent(self, event_type):
        return sum(1 for e in self.recent_events if e["event_type"] == event_type)
 
    def _has_recent(self, event_type, seconds=10):
        current = time()
        return any(
            e["event_type"] == event_type and (current - e["received_at"] <= seconds)
            for e in self.recent_events
        )
 
    def _evaluate_rules(self):
        yawn_count = self._count_recent("yawn_detected")
        blink_count = self._count_recent("blink_detected")
 
        has_eyes_closed_long = self._has_recent("eyes_closed_long", seconds=5)
        has_head_nod = self._has_recent("head_nod_detected", seconds=5)
 
        fatigue_warning = (yawn_count >= 3) or (blink_count >= 15)
        sleep_event = has_eyes_closed_long
        strong_alert = has_eyes_closed_long and has_head_nod
 
        if fatigue_warning and not self.fatigue_warning_active:
            self.fatigue_warning_active = True
            self._save_derived_event(
                event_type="fatigue_warning",
                severity="high",
                payload={
                    "yawn_count_20s": yawn_count,
                    "blink_count_20s": blink_count,
                }
            )
            self._trigger_outputs(level=1)
 
        elif not fatigue_warning:
            self.fatigue_warning_active = False
 
        if sleep_event and not self.sleep_event_active:
            self.sleep_event_active = True
            self._save_derived_event(
                event_type="sleep_event",
                severity="high",
                payload={}
            )
            self._trigger_outputs(level=2)
 
        elif not sleep_event:
            self.sleep_event_active = False
 
        if strong_alert and not self.strong_alert_active:
            self.strong_alert_active = True
            self._save_derived_event(
                event_type="strong_alert",
                severity="critical",
                payload={}
            )
            self._trigger_outputs(level=3)
 
        elif not strong_alert:
            self.strong_alert_active = False
 
    def _loop(self):
        while self.running:
            try:
                event = event_queue.get(timeout=0.5)
            except Empty:
                self._cleanup_old_events()
                self._evaluate_rules()
                continue
 
            # Ignorar eventos derivados para no entrar en loop
            if event["event_type"] in {"fatigue_warning", "sleep_event", "strong_alert"}:
                continue
 
            event["received_at"] = time()
            self.recent_events.append(event)
 
            self._cleanup_old_events()
            self._evaluate_rules()
 
            sleep(0.01)