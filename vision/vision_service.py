import cv2
from threading import Thread, Lock
from time import sleep
from datetime import datetime, timezone

from vision.mediapipe_detector import Mediapipe_Detector
from vision.fatigue_analyzer import FatigueAnalyzer
from storage.services.event_service import insert_event
from services.input.gps_service import get_coords


def now():
    return datetime.now(timezone.utc).isoformat()


class VisionService:
    def __init__(self, camera_service):
        self.camera_service = camera_service

        self.running = False
        self.thread = None
        self.lock = Lock()

        # NUEVO
        self.detector = Mediapipe_Detector()
        self.analyzer = FatigueAnalyzer()

        self.latest_annotated_frame = None

        self.current_status = {
            "yawn": False,
            "eyes_closed": False,
            "closed_frames": 0,
            "nod": False,
            "nod_count": 0,
            "mouth_open": False,
        }

    def start(self):
        if self.running:
            return

        self.running = True
        self.thread = Thread(target=self._loop, daemon=True)
        self.thread.start()

    def stop(self):
        self.running = False
        if self.thread is not None:
            self.thread.join(timeout=2)
            self.thread = None

    def get_latest_frame(self):
        with self.lock:
            if self.latest_annotated_frame is None:
                return None
            return self.latest_annotated_frame.copy()

    def get_status(self):
        with self.lock:
            return dict(self.current_status)

    def _save_event(self, event_type, payload=None, severity="L"):
        lat, lon = get_coords()
        insert_event(
            event_type=event_type,
            created_at=now(),
            payload=payload or {},
            severity=severity,
            gps_lat=lat,
            gps_lon=lon
        )

    def _map_and_save_events(self, events, closed_frames, nod_count):
        for event in events:
            print("EVENT:", event)

            if event == "DROWSY":
                self._save_event(
                    event_type="drowsiness_detected",
                    severity="M",
                    payload={"closed_frames": closed_frames}
                )

            elif event == "FATIGUE_YAWN":
                self._save_event(
                    event_type="fatigue_yawn_detected",
                    severity="L",
                    payload={}
                )

            elif event == "HEAD_NOD":
                self._save_event(
                    event_type="head_nod_detected",
                    severity="M",
                    payload={"nod_count": nod_count}
                )

    def _loop(self):
        while self.running:
            frame = self.camera_service.get_latest_frame()

            if frame is None:
                sleep(0.03)
                continue

            try:
                annotated, yawn, eyes_closed, closed_frames, nod, nod_count, mouth_open = self.detector.detect(frame)

                events = self.analyzer.update(
                    yawn=yawn,
                    eyes_closed=eyes_closed,
                    closed_frames=closed_frames,
                    nod=nod,
                    mouth_open=mouth_open
                )

                self._map_and_save_events(events, closed_frames, nod_count)

                # overlays debug extra
                if yawn:
                    cv2.putText(
                        annotated, "YAWN", (30, 30),
                        cv2.FONT_HERSHEY_SIMPLEX, 0.9, (0, 0, 255), 2
                    )

                if eyes_closed:
                    cv2.putText(
                        annotated, "EYES CLOSED", (30, 60),
                        cv2.FONT_HERSHEY_SIMPLEX, 0.9, (0, 0, 255), 2
                    )

                if "DROWSY" in events:
                    cv2.putText(
                        annotated, "DROWSY", (30, 90),
                        cv2.FONT_HERSHEY_SIMPLEX, 0.9, (0, 0, 255), 2
                    )

                if "FATIGUE_YAWN" in events:
                    cv2.putText(
                        annotated, "FATIGUE YAWN", (30, 120),
                        cv2.FONT_HERSHEY_SIMPLEX, 0.8, (0, 0, 255), 2
                    )

                if nod:
                    cv2.putText(
                        annotated, "HEAD NOD", (30, 150),
                        cv2.FONT_HERSHEY_SIMPLEX, 0.8, (0, 0, 255), 2
                    )

                cv2.putText(
                    annotated, f"Closed frames: {closed_frames}", (30, 190),
                    cv2.FONT_HERSHEY_SIMPLEX, 0.6, (255, 255, 255), 2
                )

                cv2.putText(
                    annotated, f"Head nods: {nod_count}", (30, 220),
                    cv2.FONT_HERSHEY_SIMPLEX, 0.6, (255, 255, 255), 2
                )

                with self.lock:
                    self.latest_annotated_frame = annotated
                    self.current_status = {
                        "yawn": yawn,
                        "eyes_closed": eyes_closed,
                        "closed_frames": closed_frames,
                        "nod": nod,
                        "nod_count": nod_count,
                        "mouth_open": mouth_open,
                    }

            except Exception as e:
                print(f"[VisionService] Error: {e}")

            sleep(0.03)