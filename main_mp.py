import cv2
from services.input.camera_service import CameraService
from vision.mediapipe_detector import Mediapipe_Detector
from vision.fatigue_analyzer import FatigueAnalyzer
from system_state import SystemState
import time
from config.config_loader import load_device_config
from connectivity.conectivity_checker import ConnectivityChecker
from services.input.button_service import ButtonService
from storage.db import init_db
from setup.qr_scanner import run_qr_setup
from vision.vision_service import VisionService
from services.output.display_service import DisplayService


def main():
    camera = CameraService(index=0, width=640, height=480)
    camera.start()

    detector = Mediapipe_Detector()
    
    analyzer = FatigueAnalyzer()
    
    system_state = SystemState()

    # button_service = ButtonService(
    #     pin=17,
    #     on_long_press=system_state.request_configuration,
    # )

    config = load_device_config()
    print("Config actual:", config)
    

    print("Presioná 'q' para salir")

    qr_ok = run_qr_setup(camera)
    print("Resultado QR setup:", qr_ok)

    system_state.finish_configuration()
    print("Configuración finalizada")

    try:
        while True:
            frame = camera.get_latest_frame()

            if frame is None:
                time.sleep(0.01)
                continue

            if not system_state.start_configuration():
                frame, yawn, eyes_closed, closed_frames, nod, nod_count, mouth_open = detector.detect(frame)
            else:
                print("Iniciando modo configuración...")

                cv2.destroyWindow("Driver Monitoring (MP)")

                qr_ok = run_qr_setup(camera)
                print("Resultado QR setup:", qr_ok)
                
                cv2.destroyAllWindows()

                system_state.finish_configuration()
                print("Configuración finalizada")
                
                continue

            # debug visual
            if yawn:
                cv2.putText(frame, "YAWN", (30, 30),
                            cv2.FONT_HERSHEY_SIMPLEX, 1, (0,0,255), 2)

            if eyes_closed:
                cv2.putText(frame, "EYES CLOSED", (30, 70),
                            cv2.FONT_HERSHEY_SIMPLEX, 1, (0,0,255), 2)

            cv2.putText(frame, f"Closed frames: {closed_frames}", (30, 110),
                        cv2.FONT_HERSHEY_SIMPLEX, 0.7, (255,255,255), 2)

            cv2.putText(frame, f"Nods: {nod_count}", (30, 150),
                        cv2.FONT_HERSHEY_SIMPLEX, 0.7, (255,255,255), 2)

            cv2.imshow("Driver Monitoring (MP)", frame)
            
            events = analyzer.update(yawn, eyes_closed, closed_frames, nod, mouth_open)

            for event in events:
                print("EVENT:", event)

                if event == "DROWSY":
                    cv2.putText(frame, "DORMIDA", (30, 200),
                                cv2.FONT_HERSHEY_SIMPLEX, 1, (0,0,255), 2)

                if event == "FATIGUE_YAWN":
                    cv2.putText(frame, "MUCHO BOSTEZO", (30, 240),
                                cv2.FONT_HERSHEY_SIMPLEX, 0.8, (0,0,255), 2)

            if cv2.waitKey(1) & 0xFF == ord('q'):
                break

    finally:
        camera.stop()
        cv2.destroyAllWindows()

if __name__ == "__main__":
    main()
