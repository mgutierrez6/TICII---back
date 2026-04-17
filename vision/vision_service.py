import cv2
from threading import Thread, Lock
from time import sleep
from datetime import datetime, timezone

from vision.yawn_detector_simple import YawnDetector
from vision.eye_detection import EyeDetector
from vision.head_nod_detector import HeadNodDetector
from storage.services.event_service import insert_event


def now():
    return datetime.now(timezone.utc).isoformat()


class VisionService:
    def __init__(self, camera_service, gps_service=None):
        self.camera_service = camera_service
        self.gps_service = gps_service

        self.running = False
        self.thread = None
        self.lock = Lock()

        self.face_cascade = cv2.CascadeClassifier(
            cv2.data.haarcascades + "haarcascade_frontalface_default.xml"
        )

        self.yawn_detector = YawnDetector()
        self.eye_detector = EyeDetector(closed_frames_threshold=8)
        self.head_detector = HeadNodDetector()

        self.latest_annotated_frame = None

        self.prev_eyes_closed = False
        self.eyes_closed_long_active = False

        self.current_status = {
            "yawn": False,
            "eyes_closed": False,
            "closed_frames": 0,
            "nod": False,
            "nod_count": 0,
        }

    def start(self):
        self.running = True
        self.thread = Thread(target=self._loop, daemon=True)
        self.thread.start()

    def stop(self):
        self.running = False
        if self.thread is not None:
            self.thread.join(timeout=2)

    def get_latest_frame(self):
        with self.lock:
            if self.latest_annotated_frame is None:
                return None
            return self.latest_annotated_frame.copy()

    def get_status(self):
        with self.lock:
            return dict(self.current_status)

    def _get_gps(self):
        if self.gps_service is None:
            return None, None

        try:
            gps_data = self.gps_service.get_latest_location()
            if gps_data is None:
                return None, None
            return gps_data.get("lat"), gps_data.get("lon")
        except Exception:
            return None, None

    def _save_event(self, event_type, payload=None, severity=None):
        lat, lon = self._get_gps()
        insert_event(
            event_type=event_type,
            timestamp=now(),
            payload=payload,
            severity=severity,
            gps_lat=lat,
            gps_lon=lon,
        )

    def _loop(self):
        while self.running:
            frame = self.camera_service.get_latest_frame()

            if frame is None:
                sleep(0.03)
                continue

            annotated = frame.copy()
            gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)

            faces = self.face_cascade.detectMultiScale(
                gray,
                scaleFactor=1.3,
                minNeighbors=5
            )

            yawn = False
            eyes_closed = False
            closed_frames = 0
            nod = False
            nod_count = 0

            for (x, y, w, h) in faces:
                annotated, yawn = self.yawn_detector.detect(annotated, (x, y, w, h))
                annotated, eyes_closed, closed_frames = self.eye_detector.detect(
                    annotated, (x, y, w, h)
                )
                nod, nod_count = self.head_detector.detect((x, y, w, h))
                break

            if yawn:
                self._save_event(
                    event_type="yawn_detected",
                    severity="L",
                    payload={}
                )

            if eyes_closed and not self.prev_eyes_closed:
                self._save_event(
                    event_type="blink_detected",
                    severity="L",
                    payload={}
                )

            self.prev_eyes_closed = eyes_closed

            if closed_frames > 30 and not self.eyes_closed_long_active:
                self.eyes_closed_long_active = True
                self._save_event(
                    event_type="eyes_closed_long",
                    severity="M",
                    payload={"closed_frames": closed_frames}
                )
            elif closed_frames <= 30:
                self.eyes_closed_long_active = False

            if nod:
                self._save_event(
                    event_type="head_nod_detected",
                    severity="M",
                    payload={"nod_count": nod_count}
                )

            # overlays para debug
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

            if closed_frames > 30:
                cv2.putText(
                    annotated, "LONG EYES CLOSED", (30, 90),
                    cv2.FONT_HERSHEY_SIMPLEX, 0.9, (0, 0, 255), 2
                )

            cv2.putText(
                annotated, f"Head nods: {nod_count}", (30, 210),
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
                }

            sleep(0.03)