import cv2


class EyeDetector:
    def __init__(self, closed_frames_threshold=8):
        self.face_cascade = cv2.CascadeClassifier(
            cv2.data.haarcascades + 'haarcascade_frontalface_default.xml'
        )
        self.eye_cascade = cv2.CascadeClassifier(
            cv2.data.haarcascades + 'haarcascade_eye.xml'
        )

        # cuántos frames seguidos con pocos ojos detectados
        self.closed_frames = 0

        # con cuántos frames seguidos consideramos somnolencia
        self.closed_frames_threshold = closed_frames_threshold

    def detect(self, frame):
        gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)

        faces = self.face_cascade.detectMultiScale(
            gray,
            scaleFactor=1.3,
            minNeighbors=5
        )

        eyes_closed = False

        for (x, y, w, h) in faces:
            # dibujar cara
            cv2.rectangle(frame, (x, y), (x + w, y + h), (255, 0, 0), 2)

            # usar solo la mitad superior de la cara para ojos
            upper_face = gray[y:y + int(h * 0.5), x:x + w]
            upper_face_color = frame[y:y + int(h * 0.5), x:x + w]

            eyes = self.eye_cascade.detectMultiScale(
                upper_face,
                scaleFactor=1.1,
                minNeighbors=6,
                minSize=(20, 20)
            )

            # dibujar ojos detectados
            for (ex, ey, ew, eh) in eyes:
                cv2.rectangle(
                    upper_face_color,
                    (ex, ey),
                    (ex + ew, ey + eh),
                    (0, 255, 0),
                    2
                )

            eye_count = len(eyes)

            # cv2.putText(
                # frame,
                # f"Eyes: {eye_count}",
                # (x, y + h + 20),
                # cv2.FONT_HERSHEY_SIMPLEX,
                # 0.6,
                # (255, 255, 255),
                # 2
            # )

            # lógica simple:
            # 0 o 1 ojo detectado durante varios frames => ojos cerrados/somnolencia
            if eye_count <= 1:
                self.closed_frames += 1
            else:
                self.closed_frames = 0

            cv2.putText(
                frame,
                f"Closed frames: {self.closed_frames}",
                (x, y + h + 45),
                cv2.FONT_HERSHEY_SIMPLEX,
                0.6,
                (255, 255, 255),
                2
            )
            
            # if self.closed_frames > 67:
                # print("DORMIDA")
                # cv2.putText(
                    # frame,
                    # f"DORMIDA",
                    # (x, y - 10),
                    # cv2.FONT_HERSHEY_SIMPLEX,
                    # 0.6,
                    # (0, 0, 255),
                    # 2
                # )
            # if self.closed_frames >= self.closed_frames_threshold:
                # eyes_closed = True
                # cv2.putText(
                    # frame,
                    # "EYES CLOSED",
                    # (x, y - 10),
                    # cv2.FONT_HERSHEY_SIMPLEX,
                    # 0.8,
                    # (0, 0, 255),
                    # 2
                # )
                
            # como trabajan con una sola cara
            break

        return frame, eyes_closed, self.closed_frames
