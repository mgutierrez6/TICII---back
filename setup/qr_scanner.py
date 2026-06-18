import cv2
from time import time, sleep
import json

from sqlalchemy import null
from config.config_loader import load_device_config, save_device_config
from datetime import datetime
from services.input.camera_service import CameraService
from storage.db import get_connection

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
            
        cv2.imshow("QR Scanner", frame) # solo con display on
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

    type = "v"

    required_v = ["vehicle_plate"]
    required_u = ["username", "hotspot_ssid", "hotspot_password"]

    if "vehicle_plate" not in data:
        type = "u"
        for field in required_u:
            if field not in data:
                print(f"QR inválido (falta campo '{field}')")
                return False
                
        update_local_user(
            username=data["username"],
            hotspot_ssid=data["hotspot_ssid"],
            hotspot_password=data["hotspot_password"]
        )

    config = load_device_config()

    if type == "v":
        config["configured"] = True
        config["vehicle_plate"] = data["vehicle_plate"]
        config["installed_at"] = now()
        save_device_config(config)
        
    print("Config y usuario local actualizados")
    return True

def update_local_user(username, hotspot_ssid, hotspot_password):
    conn = get_connection()
    cur = conn.cursor()

    try:
        cur.execute(
            """
            SELECT username
            FROM users
            WHERE username = ?
            """,
            (username,)
        )

        existing_user = cur.fetchone()

        if existing_user:
            cur.execute(
                """
                UPDATE users
                SET hotspot_ssid = ?,
                    hotspot_password = ?
                WHERE username = ?
                """,
                (
                    hotspot_ssid,
                    hotspot_password,
                    username
                )
            )

            print(f"Usuario local actualizado: {username}")

        else:
            cur.execute(
                """
                INSERT INTO users (
                    username,
                    hotspot_ssid,
                    hotspot_password
                )
                VALUES (?, ?, ?)
                """,
                (
                    username,
                    hotspot_ssid,
                    hotspot_password
                )
            )

            print(f"Usuario local creado: {username}")

        conn.commit()

    except Exception as e:
        conn.rollback()
        print(f"Error actualizando usuario local: {e}")
        raise

    finally:
        cur.close()
        conn.close()
