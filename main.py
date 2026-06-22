import os
os.environ["QT_QPA_PLATFORM"] = "xcb"
from services.input.camera_service import CameraService
from services.input.co2_service import CO2Service
from services.input.gps_service import GPSService
from services.input.button_service import ButtonService
from services.output.alarm_scheduler import AlarmScheduler
from services.display.display_service import DisplayService

from vision.mediapipe_detector import Mediapipe_Detector
from vision.fatigue_score_engine import FatigueScoreEngine

from storage.services.outbox_service import handle_event, handle_new_trip, handle_trip
from storage.sync_worker import SyncWorker
from storage.db import init_db

from system_state import SystemState
from config.config_loader import load_device_config
from setup.scanner2 import run_qr_setup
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
                
                display.pause_dashboard() 
                run_qr_setup(camera, display=display)
                display.resume_dashboard()
                
                system_state.finish_configuration()
                time.sleep(0.5)
                continue

            if not estado["deteccion_activa"]:
                display.update(
                    alert_level="OFF",
                    score=0,
                    status="Presione boton"
                )
                time.sleep(0.1)
                continue
             
            # CO2 
            co2_ppm, _, co2_level, co2_ready = co2_service.get_reading()
 
            frame, yawn, eyes_closed, closed_frames, nod, nod_count, mouth_open, phone_detected = detector.detect(frame) # sacamos looking_away por ahora
            
            # CELU
            if phone_detected:
                alarm_scheduler.check_phone(lat, lon, trip["trip_id"]) 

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
 
    finally:
        co2_service.stop()
        connectivity.stop()
        sync_thread.stop()
        detector.close()
        camera.stop()
 
if __name__ == "__main__":
    main()
