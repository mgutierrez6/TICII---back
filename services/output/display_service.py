import cv2
from time import sleep
from threading import Thread

class DisplayService:
    def __init__(self, camera_service, vision_service=None):
        self.camera_service = camera_service
        self.vision_service = vision_service
        self.running = False
        self.thread = None

    def start(self):
        self.running = True
        self.thread = Thread(target=self._loop, daemon=True)
        self.thread.start()

    def _get_frame(self):
        if self.vision_service is not None:
            frame = self.vision_service.get_latest_frame()
            if frame is not None:
                return frame

        return self.camera_service.get_latest_frame()

    def _loop(self):
        while self.running:
            frame = self._get_frame()

            if frame is None:
                sleep(0.03)
                continue

            cv2.imshow("Driver Monitoring", frame)

            if cv2.waitKey(1) & 0xFF == ord('q'):
                self.running = False
                break

        cv2.destroyAllWindows()

    def stop(self):
        self.running = False
        if self.thread is not None:
            self.thread.join(timeout=1)