import cv2
from time import time, sleep
import json
from config.config_loader import load_device_config, save_device_config
from datetime import datetime
from services.input.camera_service import CameraService

def now():
    return datetime.utcnow().isoformat()

detector = cv2.QRCodeDetector()

def run_qr_setup(camera_service):
    print("Buscando QR...")

    payload = qr_scanner(camera_service)

    if payload is None:
        print("No se encontró QR")
        return False

    print("QR detectado")

    return qr_interpreter(payload)

def qr_scanner(camera_service, timeout=15):
    start = time()

    while time() - start < timeout:
        frame = camera_service.get_latest_frame()

        if frame is None:
            sleep(0.1)
            continue
            
        cv2.imshow("QR Scanner", frame)
        cv2.waitKey(1)

        data, bbox, _ = detector.detectAndDecode(frame)

        if data:
            return data

    return None

def qr_interpreter(payload):
    try:
        data = json.loads(payload)
    except:
        print("QR inválido (no JSON)")
        return False

    required = ["vehicle_plate", "hotspot_ssid", "hotspot_password"]

    for field in required:
        if field not in data:
            print(f"Falta {field}")
            return False

    config = load_device_config()

    config["configured"] = True
    config["vehicle_plate"] = data["vehicle_plate"]
    config["installed_at"] = now()
    config["hotspot_ssid"] = data["hotspot_ssid"]
    config["hotspot_password"] = data["hotspot_password"]

    save_device_config(config)

    print("Config actualizada")
    return True
