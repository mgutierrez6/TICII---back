import cv2
from time import sleep
from config.config_loader import load_device_config
#from services.input.button_service import ButtonService
from services.input.camera_service import CameraService
from storage.db import init_db
from setup.qr_scanner import run_qr_setup
from vision.vision_service import VisionService
from services.output.display_service import DisplayService
from system_state import SystemState
# from vision.yawn_detector_simple import YawnDetector
# from vision.eye_detection import EyeDetector
# from vision.head_nod_detector import HeadNodDetector

def main():

    print("Inicializando DB...")
    init_db()
    print("DB lista")

    system_state = SystemState()

    # button_service = ButtonService(
    #         pin=17,
    #         on_long_press=system_state.request_configuration,
    #     )

    config = load_device_config()
    print("Config actual:", config)

    camera_service = CameraService(index=0, width=320, height=240)
    camera_service.start()

    # ACA LO Q CAMBIE
    vision_service = VisionService(camera_service)
    vision_service.start()

    debug = True
    if debug:
        display_service = DisplayService(camera_service, vision_service)
        display_service.start()     # lo usariamos solo en el debug para mostrar la camara
        print("Presioná 'q' para salir")

    try:
        while True:
            if debug and cv2.waitKey(1) & 0xFF == ord('q'):
                vision_service.stop()
                if debug:
                    display_service.stop()
                camera_service.stop()
                cv2.destroyAllWindows()
                break

            if system_state.start_configuration():
                print("Iniciando modo configuración...")

                vision_service.stop()
            
                qr_ok = run_qr_setup(camera_service)
                print("Resultado QR setup:", qr_ok)

                system_state.finish_configuration()
                print("Configuración finalizada")

                vision_service.start()

            sleep(1)
    except KeyboardInterrupt:
        vision_service.stop()
        if debug:
            display_service.stop()
        camera_service.stop()
        cv2.destroyAllWindows()
    
    # face_cascade = cv2.CascadeClassifier(
    # cv2.data.haarcascades + 'haarcascade_frontalface_default.xml'
    # )

    # yawn_detector = YawnDetector()
    # eye_detector = EyeDetector(closed_frames_threshold=8)
    # head_detector = HeadNodDetector()

    # print("Presioná 'q' para salir")

    # yawn_count = 0
    # blink_count = 0

    # prev_eyes_closed = False

    # frame_counter = 0
    # start_time = cv2.getTickCount()

    # while True:
    #     ret, frame = camera_service.read_frame()

    #     if not ret:
    #         print("Error leyendo frame")
    #         break

    #     gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)

    #     faces = face_cascade.detectMultiScale(
    #         gray,
    #         scaleFactor=1.3,
    #         minNeighbors=5
    #     )
        
    #     yawn = False
    #     eyes_closed = False
    #     closed_frames = 0
    #     nod = False
    #     nod_count = 0

    #     for (x, y, w, h) in faces:
    #         frame, yawn = yawn_detector.detect(frame, (x, y, w, h))
    #         frame, eyes_closed, closed_frames = eye_detector.detect(frame, (x, y, w, h))
    #         nod, nod_count = head_detector.detect((x, y, w, h))
    #         break

    #     frame_counter += 1

    #     current_time = cv2.getTickCount()
    #     elapsed_time = (current_time - start_time) / cv2.getTickFrequency()

    #     if yawn:
    #         yawn_count += 1
    #         print("Bostezo detectado | Total:", yawn_count)
    #         cv2.putText(
    #             frame,
    #             f"YAWN",
    #             (30,30),
    #             cv2.FONT_HERSHEY_SIMPLEX,
    #             0.9,
    #             (0, 0, 255),
    #             2
    #         )

    #     # detectar parpadeo (transición)
    #     if eyes_closed and not prev_eyes_closed:
    #         blink_count += 1

    #     prev_eyes_closed = eyes_closed

    #     if eyes_closed:
    #         cv2.putText(
    #             frame,
    #             f"EYES CLOSED",
    #             (30,60),
    #             cv2.FONT_HERSHEY_SIMPLEX,
    #             0.9,
    #             (0, 0, 255),
    #             2
    #         )

    #     sleep_detected = closed_frames > 67

    #     if sleep_detected:
    #         cv2.putText(
    #             frame, 
    #             "DORMIDA", 
    #             (30, 90),
    #             cv2.FONT_HERSHEY_SIMPLEX, 
    #             0.9, 
    #             (0, 0, 255), 
    #             2
    #         )

    #     if yawn and sleep_detected:
    #         print("ALERTA FUERTE: somnolencia")

    #     if nod:
    #         print("CABECEO DETECTADO")
        
    #     cv2.putText(
    #         frame, 
    #         f"Head nods: {nod_count}", 
    #         (30, 210),
    #         cv2.FONT_HERSHEY_SIMPLEX, 
    #         0.6, 
    #         (255,255,255), 
    #         2
    #     )

    #     # cada 10 segundos, evaluar eventos repetidos
    #     if elapsed_time > 10:
    #         print("Bostezos:", yawn_count)
    #         print("Parpadeos:", blink_count)

    #         # lógica de eventos repetidos
    #         if yawn_count >= 3:
    #             print("⚠️ FATIGA: muchos bostezos")

    #         if blink_count >= 15:
    #             print("⚠️ FATIGA: parpadeo excesivo")

    #         # reset
    #         yawn_count = 0
    #         blink_count = 0
    #         start_time = cv2.getTickCount()

    #     # alerta de fatiga si hay varios bostezos y ojos cerrados por mucho tiempo
    #     if yawn_count >= 3 and closed_frames > 30:
    #         cv2.putText(
    #             frame, 
    #             "ALERTA FATIGA", 
    #             (30, 180),
    #             cv2.FONT_HERSHEY_SIMPLEX,
    #             0.8, 
    #             (0,0,255), 
    #             2
    #         )

    #     cv2.imshow("Driver Monitoring", frame)

    #     if cv2.waitKey(1) & 0xFF == ord('q'):
    #         break

    # camera_service.release()
    # cv2.destroyAllWindows()
    # print("Cámara liberada correctamente")


if __name__ == "__main__":
    main()
