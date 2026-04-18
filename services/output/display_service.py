import cv2
from time import sleep
from threading import Thread

class DisplayService:
    def __init__(self, camera_service, vision_service=None):
        self.camera_service = camera_service
        self.vision_service = vision_service

    def _get_frame(self):
        if self.vision_service is not None:
            frame = self.vision_service.get_latest_frame()
            if frame is not None:
                return frame

        return self.camera_service.get_latest_frame()
