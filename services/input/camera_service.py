import cv2
from threading import Lock, Thread
from time import sleep

class CameraService:
    def __init__(self, index=0, width=320, height=240):
        self.index = index
        self.width = width
        self.height = height

        self.cap = None
        self.latest_frame = None
        self.lock = Lock()
        self.running = False
        self.thread = None

    def start(self):
        self.cap = cv2.VideoCapture(self.index)

        if not self.cap.isOpened():
            raise Exception("No se pudo abrir la cámara")

        self.cap.set(cv2.CAP_PROP_FRAME_WIDTH, self.width)
        self.cap.set(cv2.CAP_PROP_FRAME_HEIGHT, self.height)

        self.running = True
        self.thread = Thread(target=self._capture_loop, daemon=True)
        self.thread.start()

    def _capture_loop(self):
        while self.running:
            ret, frame = self.cap.read()

            if ret:
                with self.lock:
                    self.latest_frame = frame.copy()
            else:
                sleep(0.05)

    def get_latest_frame(self):
        with self.lock:
            if self.latest_frame is None:
                return None
            return self.latest_frame.copy()

    def stop(self):
        self.running = False

        if self.thread is not None:
            self.thread.join(timeout=1)

        if self.cap is not None:
            self.cap.release()
            self.cap = None