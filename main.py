import cv2
from time import sleep
from config.config_loader import load_device_config
from services.input.button_service import ButtonService
from services.input.camera_service import CameraService
from storage.db import init_db
from setup.qr_scanner import run_qr_setup
from vision.vision_service import VisionService
from services.output.display_service import DisplayService
from system_state import SystemState

import os
os.environ["GLOG_minloglevel"] = "2" # desactiva logs de mediapipe (INFO y WARNING)

def main():
    print("Inicializando DB...")
    init_db()
    print("DB lista")

    system_state = SystemState()

    button_service = ButtonService(
        pin=17,
        on_long_press=system_state.request_configuration,
    )

    config = load_device_config()
    print("Config actual:", config)

    camera_service = CameraService(index=0, width=640, height=480)
    camera_service.start()

    vision_service = VisionService(camera_service)
    vision_service.start()

    debug = True
    if debug:
        display_service = DisplayService(camera_service, vision_service)
        display_service.start()
        print("Presioná 'q' para salir")

    try:
        while True:
            if debug:
                frame = display_service._get_frame()
                if frame is not None:
                    cv2.imshow("Driver Monitoring", frame)
                if cv2.waitKey(1) & 0xFF == ord('q'):
                    break
            else:
                sleep(0.1)
                if cv2.waitKey(1) & 0xFF == ord('q'):
                    break

            if system_state.start_configuration():
                print("Iniciando modo configuración...")

                vision_service.stop()
                qr_ok = run_qr_setup(camera_service)
                print("Resultado QR setup:", qr_ok)

                system_state.finish_configuration()
                print("Configuración finalizada")

                vision_service = VisionService(camera_service)
                vision_service.start()

            sleep(0.2)

    except KeyboardInterrupt:
        pass

    finally:
        vision_service.stop()
        if debug:
            display_service.stop()
        camera_service.stop()
        cv2.destroyAllWindows()

if __name__ == "__main__":
    main()