import cv2
import os
from vision.mediapipe_detector import MediaPipeDetector


def initialize_camera(index=0, width=320, height=240):
    cap = cv2.VideoCapture(index)

    if not cap.isOpened():
        raise Exception("No se pudo abrir la cámara")

    cap.set(cv2.CAP_PROP_FRAME_WIDTH, width)
    cap.set(cv2.CAP_PROP_FRAME_HEIGHT, height)

    return cap


def main():
    cap = initialize_camera()

    mp_detector = MediaPipeDetector()

    print("Presioná 'q' para salir")

    # contadores
    yawn_count = 0
    closed_counter = 0

    # control de alarma
    alarm_on = False

    while True:
        ret, frame = cap.read()

        if not ret:
            print("Error leyendo frame")
            break

        # =========================
        # DETECCIÓN CON MEDIAPIPE
        # =========================
        frame, yawn, eyes_closed = mp_detector.detect(frame)

        # =========================
        # BOSTEZO
        # =========================
        if yawn:
            yawn_count += 1
            print("Bostezo detectado | Total:", yawn_count)

            cv2.putText(
                frame,
                "YAWN",
                (30, 30),
                cv2.FONT_HERSHEY_SIMPLEX,
                0.9,
                (0, 0, 255),
                2
            )

        # =========================
        # OJOS CERRADOS (contador)
        # =========================
        if eyes_closed:
            closed_counter += 1
        else:
            closed_counter = 0

        cv2.putText(
            frame,
            f"Closed frames: {closed_counter}",
            (30, 60),
            cv2.FONT_HERSHEY_SIMPLEX,
            0.6,
            (255, 255, 255),
            2
        )

        # =========================
        # DETECCIÓN DE SUEÑO
        # =========================
        sleep_detected = closed_counter > 20  # ajustar según FPS

        if sleep_detected:
            cv2.putText(
                frame,
                "DORMIDA",
                (30, 100),
                cv2.FONT_HERSHEY_SIMPLEX,
                0.9,
                (0, 0, 255),
                2
            )

        # =========================
        # ALARMA (sin spam)
        # =========================
        if sleep_detected and not alarm_on:
            os.system("aplay alarm.wav")
            print("🚨 ALARMA ACTIVADA")
            alarm_on = True

        if not sleep_detected:
            alarm_on = False

        # =========================
        # MOSTRAR FRAME
        # =========================
        cv2.imshow("Driver Monitoring - MediaPipe", frame)

        if cv2.waitKey(1) & 0xFF == ord('q'):
            break

    cap.release()
    cv2.destroyAllWindows()
    print("Cámara liberada correctamente")


if __name__ == "__main__":
    main()
