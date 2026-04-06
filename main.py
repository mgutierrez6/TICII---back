import cv2
from vision.yawn_detector_simple import YawnDetector
from vision.eye_detection import EyeDetector


def initialize_camera(index=0, width=320, height=240):
    cap = cv2.VideoCapture(index)

    if not cap.isOpened():
        raise Exception("No se pudo abrir la cámara")

    cap.set(cv2.CAP_PROP_FRAME_WIDTH, width)
    cap.set(cv2.CAP_PROP_FRAME_HEIGHT, height)

    return cap


def main():
    cap = initialize_camera(index=0)

    yawn_detector = YawnDetector()
    eye_detector = EyeDetector(closed_frames_threshold=8)

    print("Presioná 'q' para salir")

    while True:
        ret, frame = cap.read()

        if not ret:
            print("Error leyendo frame")
            break

        frame, yawn = yawn_detector.detect(frame)
        frame, eyes_closed, closed_frames = eye_detector.detect(frame)

        if yawn:
            print("Bostezo detectado")
            cv2.putText(
                frame,
                f"YAWN",
                (30,30),
                cv2.FONT_HERSHEY_SIMPLEX,
                0.9,
                (0, 0, 255),
                2
            )

        if eyes_closed:
            cv2.putText(
                frame,
                f"EYES CLOSED",
                (30,30),
                cv2.FONT_HERSHEY_SIMPLEX,
                0.9,
                (0, 0, 255),
                2
            )

        if not yawn and closed_frames > 67:
            cv2.putText(
                frame,
                "DORMIDA",
                (30, 30),
                cv2.FONT_HERSHEY_SIMPLEX,
                0.9,
                (0, 0, 255),
                2
            )
            print("ALERTA DE SOMNOLENCIA")

        cv2.imshow("Driver Monitoring", frame)

        if cv2.waitKey(1) & 0xFF == ord('q'):
            break

    cap.release()
    cv2.destroyAllWindows()
    print("Cámara liberada correctamente")


if __name__ == "__main__":
    main()
