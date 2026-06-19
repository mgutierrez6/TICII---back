import os
os.environ["QT_QPA_PLATFORM"] = "xcb"
import cv2
from services.input.camera_service import CameraService
from services.input.co2_service import CO2Service
from services.input.gps_service import GPSService
from services.input.button_service import ButtonService
from services.output.alarm_scheduler import AlarmScheduler
from services.display.display_service import DisplayService

from vision.mediapipe_detector import Mediapipe_Detector
from vision.fatigue_score_engine import FatigueScoreEngine

#from storage.fatigue_logger import FatigueLogger
from storage.services.outbox_service import handle_event, handle_new_trip, handle_trip
from storage.sync_worker import SyncWorker
from storage.db import init_db

from system_state import SystemState
from config.config_loader import load_device_config
from setup.qr_scanner import run_qr_setup
from connectivity.connectivity_checker import ConnectivityChecker

import time
 
 
def main():
    init_db()
 
    sync_thread = SyncWorker()
    sync_thread.start()
   
    camera = CameraService(index=0, width=640, height=480)
    camera.start()

    gps = GPSService()
    gps.start()

    display = DisplayService() # Esto seria lo d la pantalla
 
    connectivity = ConnectivityChecker()
    connectivity.start()
 
    detector = Mediapipe_Detector()
    system_state = SystemState()
    alarm_scheduler = AlarmScheduler()
    # fatigue_logger = FatigueLogger()
    
    co2_service = CO2Service()
    co2_service.start(gps)
 
    estado = {
    "deteccion_activa": False,
    "score_engine": FatigueScoreEngine(),
    "dormido": False,
    }
    
    frame_cerr=0

    trip = {
        "trip_id": None,
        "start_time": None,
        "end_time": None,
        "start_lat": None,
        "start_lon": None,
        "end_lat": None,
        "end_lon": None,
        "speed_sum": 0,
        "speed_samples": 0,
        "max_speed": 0,
    }

    def clean_trip_data():
        trip["trip_id"] = None
        trip["start_time"] = None
        trip["end_time"] = None
        trip["start_lat"] = None
        trip["start_lon"] = None
        trip["end_lat"] = None
        trip["end_lon"] = None
        trip["speed_sum"] = 0
        trip["speed_samples"] = 0
        trip["max_speed"] = 0

    def on_short_press():
        try:
            if estado["deteccion_activa"]:
                estado["deteccion_activa"] = False
                estado["dormido"] = False 
                estado["score_engine"] = FatigueScoreEngine()
                alarm_scheduler.stop_alarms()

                # trip
                trip["end_time"] = time.time()
                handle_trip({
                    "start_time": trip["start_time"],
                    "end_time": trip["end_time"],
                    "end_lat": trip["end_lat"],
                    "end_lon": trip["end_lon"],
                    "speed_sum": trip["speed_sum"],
                    "speed_samples": trip["speed_samples"],
                    "max_speed": trip["max_speed"],
                    "username": display.get_username(),
                    "trip_id": trip["trip_id"]
                })
                clean_trip_data()
                co2_service.clean_trip_id()
                display.stop()
                print("Detección detenida")
            else:
                # trip
                trip["start_time"] = time.time()
                display.start()
                
                gps_data = gps.get_latest_data()
                if gps_data:
                    trip["start_lat"] = gps_data["lat"]
                    trip["start_lon"] = gps_data["lon"]
                trip["trip_id"] = handle_new_trip({
                    "start_time": trip["start_time"],
                    "start_lat": trip["start_lat"],
                    "start_lon": trip["start_lon"]
                })
                co2_service.set_trip_id(trip["trip_id"])
                estado["deteccion_activa"] = True
                print("Detección iniciada")
        except Exception as e:
            import traceback
            print(f"[on_short_press] ERROR: {e}")
            traceback.print_exc()

    button_service = ButtonService(
        pin=18,
        on_long_press=system_state.request_configuration,
        on_short_press=on_short_press,
    )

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
             
            # CO2 
            co2_ppm, _, co2_level, co2_ready = co2_service.get_reading()
 
            frame, yawn, eyes_closed, closed_frames, nod, nod_count, mouth_open, phone_detected = detector.detect(frame) # sacamos looking_away por ahora

            # GPS
            lat= None
            lon = None
            
            gps_data = gps.get_latest_data()
            if gps_data:
                lat = gps_data["lat"]
                lon = gps_data["lon"]
                
                trip["end_lat"] = lat
                trip["end_lon"] = lon
                
                if trip["start_time"]:
                    speed = gps_data["speed_kmh"] or 0
                    
                    trip["speed_sum"] += speed
                    trip["speed_samples"] += 1
                    
                    if speed > trip["max_speed"]:
                        trip["max_speed"] = speed

            # Score y eventos
            events = estado["score_engine"].update(yawn, eyes_closed, closed_frames, nod, co2_level, mouth_open)
            asleep = "ASLEEP_START" in events
           
            if "ASLEEP_START" in events:
                estado["dormido"] = True
                frame_cerr = closed_frames          # arranca el pico en el momento del START
            elif "ASLEEP_END" in events:
                estado["dormido"] = False

            if estado["dormido"]:
                frame_cerr = max(frame_cerr, closed_frames)   # solo crece, nunca baja
 
            # Alarmas
            alarm_scheduler.check(estado["score_engine"].level, estado["dormido"],trip["trip_id"], lat, lon)
 
            # Display
            display.update(
            alert_level=estado["score_engine"].level,
            score=int(estado["score_engine"].score),
            status="Dormido!" if estado["dormido"] else estado["score_engine"].level
            )
 
            # Logging
            for event in events:
                sev = "H" if "ASLEEP" in event else "M" if event in ("YAWN", "NOD") else "L"                
                
                paylo = {
                    # "event": event, ya lo guarda en event al meter en el handle
                    "co2_ppm": co2_ppm,
                    "co2_level": co2_level,
                    "co2_ready": co2_ready,
                    "fatigue_score": round(estado["score_engine"].score, 1),
                    "fatigue_level": estado["score_engine"].level
                }

                if event == "ASLEEP_END":
                    paylo["closed_frames"] = frame_cerr
                
                handle_event("E", trip["trip_id"], event, severity=sev, gps_lat=lat, gps_lon=lon, payload=paylo)
                # fatigue_logger.log_event(event, {"closed_frames": closed_frames} if event == "ASLEEP" else None)
 
            # fatigue_logger.log_score_if_due(score_engine.score, score_engine.level)
           
            # Debug visual
            if yawn:
                cv2.putText(frame, "YAWN", (30, 30),
                            cv2.FONT_HERSHEY_SIMPLEX, 1, (0, 0, 255), 2)
            if eyes_closed:
                cv2.putText(frame, "EYES CLOSED", (30, 70),
                            cv2.FONT_HERSHEY_SIMPLEX, 1, (0, 0, 255), 2)
            if asleep:
                cv2.putText(frame, "DORMIDO", (30, 110),
                            cv2.FONT_HERSHEY_SIMPLEX, 1, (0, 0, 255), 2)
 
            # if looking_away:
            #     cv2.putText(frame, "DISTRACTED", (30, 350),
            #                 cv2.FONT_HERSHEY_SIMPLEX, 0.8, (0, 165, 255), 2) 
 
            if phone_detected:
                cv2.putText(frame, "TELEFONO", (30, 270),
                    cv2.FONT_HERSHEY_SIMPLEX, 0.8, (0, 165, 255), 2)
                # fatigue_logger.log_event("PHONE_DETECTED")
                alarm_scheduler.check_phone(lat, lon, trip["trip_id"])
 
            cv2.putText(frame, f"Closed frames: {closed_frames}", (30, 150),
                        cv2.FONT_HERSHEY_SIMPLEX, 0.7, (255, 255, 255), 2)
            cv2.putText(frame, f"Nods: {nod_count}", (30, 190),
                        cv2.FONT_HERSHEY_SIMPLEX, 0.7, (255, 255, 255), 2)
            cv2.putText(frame, f"Score: {estado['score_engine'].score:.0f} [{estado['score_engine'].level}]",
                        (30, 230), cv2.FONT_HERSHEY_SIMPLEX, 0.7, (255, 255, 0), 2)
 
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
