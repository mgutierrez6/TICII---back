import os
os.environ["QT_QPA_PLATFORM"] = "xcb"
import cv2
from services.input.camera_service import CameraService
from vision.mediapipe_detector import Mediapipe_Detector
from system_state import SystemState
import time
from config.config_loader import load_device_config
from services.input.button_service import ButtonService
from storage.db import init_db
from setup.qr_scanner import run_qr_setup
from connectivity.connectivity_checker import ConnectivityChecker
from vision.fatigue_score_engine import FatigueScoreEngine
from services.output.alarm_scheduler import AlarmScheduler
from storage.fatigue_logger import FatigueLogger
from threading import Thread
from storage.services.outbox_service import handle_event
from storage.sync_worker import SyncWorker
from services.input.co2_service import CO2Service
 
 
def main():
    init_db()
 
    sync_thread = SyncWorker()
    sync_thread.start()
   
    camera = CameraService(index=0, width=640, height=480)
    camera.start()
 
    connectivity = ConnectivityChecker()
    connectivity.start()
 
    detector = Mediapipe_Detector()
    system_state = SystemState()
    alarm_scheduler = AlarmScheduler()
    # fatigue_logger = FatigueLogger()
 
    estado = {
    "deteccion_activa": False,
    "score_engine": FatigueScoreEngine(),
    "dormido": False,
    }

    def on_short_press():
        if estado["deteccion_activa"]:
            estado["deteccion_activa"] = False
            estado["dormido"] = False 
            estado["score_engine"] = FatigueScoreEngine()
            alarm_scheduler.stop_alarms()
            print("Detección detenida")
        else:
            estado["deteccion_activa"] = True
            print("Detección iniciada")

    button_service = ButtonService(
        pin=17,
        on_long_press=system_state.request_configuration,
        on_short_press=on_short_press,
    )

    co2_service = CO2Service()
    co2_service.start()
 
    config = load_device_config()
    print("Config actual:", config)
    print("Presioná 'q' para salir")
 
    try:
        while True:
            frame = camera.get_latest_frame()
            if frame is None:
                time.sleep(0.01)
                continue
 
            if system_state.start_configuration():
                estado["deteccion_activa"] = False  # pausar durante config
                estado["dormido"] = False 
                estado["score_engine"] = FatigueScoreEngine()
                print("Iniciando modo configuración...")
                cv2.destroyWindow("Driver Monitoring (MP)")
                qr_ok = run_qr_setup(camera)
                print("Resultado QR setup:", qr_ok)
                cv2.destroyAllWindows()
                system_state.finish_configuration()
                print("Configuración finalizada")
                continue
                
            if not estado["deteccion_activa"]:
                # Mostrar pantalla de espera
                cv2.putText(frame, "Presiona boton para iniciar", (30, 240),
                            cv2.FONT_HERSHEY_SIMPLEX, 0.7, (255, 255, 255), 2)
                cv2.imshow("Driver Monitoring (MP)", frame)
                if cv2.waitKey(1) & 0xFF == ord('q'):
                    break
                continue
 
            frame, yawn, eyes_closed, closed_frames, nod, nod_count, mouth_open, phone_detected, looking_away = detector.detect(frame)
 
            # CO2 
            _, _, co2_level, co2_ready = co2_service.get_reading()

            # --- Score y eventos ---
            events = estado["score_engine"].update(yawn, eyes_closed, closed_frames, nod, co2_level, mouth_open)
            asleep = "ASLEEP_START" in events
           
            if "ASLEEP_START" in events:
                estado["dormido"] = True
            elif "ASLEEP_END" in events:
                estado["dormido"] = False
 
            # --- Alarmas ---
            alarm_scheduler.check(estado["score_engine"].level, estado["dormido"])
 
            # --- Logging ---
            for event in events:
                sev = "H" if "ASLEEP" in event else "M" if event in ("YAWN", "NOD") else "L"
                handle_event("E", event, severity=sev, payload={"closed_frames": closed_frames} if event == "ASLEEP" else None)
                # fatigue_logger.log_event(event, {"closed_frames": closed_frames} if event == "ASLEEP" else None)
 
            # fatigue_logger.log_score_if_due(score_engine.score, score_engine.level)
           
            # --- Debug visual ---
            if yawn:
                cv2.putText(frame, "YAWN", (30, 30),
                            cv2.FONT_HERSHEY_SIMPLEX, 1, (0, 0, 255), 2)
            if eyes_closed:
                cv2.putText(frame, "EYES CLOSED", (30, 70),
                            cv2.FONT_HERSHEY_SIMPLEX, 1, (0, 0, 255), 2)
            if asleep:
                cv2.putText(frame, "DORMIDO", (30, 110),
                            cv2.FONT_HERSHEY_SIMPLEX, 1, (0, 0, 255), 2)
 
            if looking_away:
                cv2.putText(frame, "DISTRACTED", (30, 350),
                            cv2.FONT_HERSHEY_SIMPLEX, 0.8, (0, 165, 255), 2) 
 
            if phone_detected:
                cv2.putText(frame, "TELEFONO", (30, 270),
                    cv2.FONT_HERSHEY_SIMPLEX, 0.8, (0, 165, 255), 2)
                # fatigue_logger.log_event("PHONE_DETECTED")
                alarm_scheduler.check_phone()
 
            cv2.putText(frame, f"Closed frames: {closed_frames}", (30, 150),
                        cv2.FONT_HERSHEY_SIMPLEX, 0.7, (255, 255, 255), 2)
            cv2.putText(frame, f"Nods: {nod_count}", (30, 190),
                        cv2.FONT_HERSHEY_SIMPLEX, 0.7, (255, 255, 255), 2)
            cv2.putText(frame, f"Score: {estado['score_engine'].score:.0f} [{estado['score_engine'].level}]",
                        (30, 230), cv2.FONT_HERSHEY_SIMPLEX, 0.7, (255, 255, 0), 2)
 
            co2_ppm, _, co2_level, co2_ready = co2_service.get_reading()
            co2_text = f"CO2: {co2_ppm}ppm [{co2_level}]" if co2_ready else "CO2: calentando..."
            color = (0,255,0) if co2_level == "NORMAL" else (0,165,255) if co2_level == "ATENCION" else (0,0,255)
            cv2.putText(frame, co2_text, (30, 310), cv2.FONT_HERSHEY_SIMPLEX, 0.6, color, 2)
            
            cv2.imshow("Driver Monitoring (MP)", frame)
 
            if cv2.waitKey(1) & 0xFF == ord('q'):
                break
 
    finally:
        co2_service.stop()
        connectivity.stop()
        sync_thread.stop()
        # fatigue_logger.close()
        detector.close()
        camera.stop()
        cv2.destroyAllWindows()
 
if __name__ == "__main__":
    main()
