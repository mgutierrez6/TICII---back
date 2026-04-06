import cv2

class YawnDetector:
    def __init__(self):
        self.face_cascade = cv2.CascadeClassifier(
            cv2.data.haarcascades + 'haarcascade_frontalface_default.xml'
        )
        self.eye_cascade = cv2.CascadeClassifier(
        cv2.data.haarcascades + 'haarcascade_eye.xml'
        )
        self.base_variance = None

    def detect(self, frame):
        gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)

        faces = self.face_cascade.detectMultiScale(
            gray,
            scaleFactor=1.3,
            minNeighbors=5
        )

        yawn_detected = False

        for (x, y, w, h) in faces:
            cv2.rectangle(frame, (x, y), (x+w, y+h), (255, 0, 0), 2)

            mouth_y = y + int(h * 0.65)
            mouth_h = int(h * 0.25)

            mouth_region = gray[mouth_y:mouth_y+mouth_h, x:x+w]

            # suavizar imagen (clave)
            mouth_blur = cv2.GaussianBlur(mouth_region, (5, 5), 0)

            variance = mouth_blur.var()

            print("Varianza:", variance)
            
            if self.base_variance is None:
                self.base_variance = variance
            # else:
                # self.base_variance = 0.9*self.base_variance + 0.1*variance
            
            print(variance, self.base_variance)

            # if variance > self.base_variance * 1.25:
                # yawn_detected = True
                # cv2.putText(
                    # frame,
                    # "YAWN DETECTED",
                    # (x, y - 10),
                    # cv2.FONT_HERSHEY_SIMPLEX,
                    # 0.8,
                    # (0, 0, 255),
                    # 2
                # )

        return frame, yawn_detected
