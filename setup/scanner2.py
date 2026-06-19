import cv2
from time import time, sleep
import json

from config.config_loader import load_device_config, save_device_config
from datetime import datetime
from storage.db import get_connection

def now():
    return datetime.utcnow().isoformat()

detector = cv2.QRCodeDetector()


def run_qr_setup(camera_service, display=None):
    if display:
        display.show_qr_searching()

    payload = qr_scanner(camera_service, display=display)

    if payload is None:
        if display:
            display.show_qr_error("No se encontró QR a tiempo")
        else:
            print("No se encontró QR")
        sleep(2)
        return False

    if display:
        display.show_qr_detected()
    else:
        print("QR detectado, procesando...")

    ok = qr_interpreter(payload, display=display)
    sleep(2)
    return ok


def qr_scanner(camera_service, timeout=30, display=None):
    start = time()
    last_update = 0.0

    while time() - start < timeout:
        frame = camera_service.get_latest_frame()

        if frame is None:
            sleep(0.1)
            continue

        data, bbox, _ = detector.detectAndDecode(frame)

        now_t = time()
        if now_t - last_update >= 0.5:
            remaining = max(0, int(timeout - (now_t - start)))
            if display:
                display.show_qr_searching(remaining=remaining)
            last_update = now_t

        if data:
            return data

    return None


def qr_interpreter(payload, display=None):
    try:
        data = json.loads(payload)
    except Exception:
        if display:
            display.show_qr_error("Formato inválido")
        return False

    type_ = "v"
    required_u = ["username", "hotspot_ssid", "hotspot_password"]

    if "vehicle_plate" not in data:
        type_ = "u"
        for field in required_u:
            if field not in data:
                if display:
                    display.show_qr_error(f"Falta campo: {field}")
                return False

        try:
            update_local_user(
                username=data["username"],
                hotspot_ssid=data["hotspot_ssid"],
                hotspot_password=data["hotspot_password"]
            )
        except Exception:
            if display:
                display.show_qr_error("Error guardando usuario")
            return False

        if display:
            display.show_qr_success(f"Usuario {data['username']} registrado")

    config = load_device_config()

    if type_ == "v":
        config["configured"] = True
        config["vehicle_plate"] = data["vehicle_plate"]
        config["installed_at"] = now()
        save_device_config(config)
        if display:
            display.show_qr_success(f"Vehículo {data['vehicle_plate']} configurado")

    return True


def update_local_user(username, hotspot_ssid, hotspot_password):
    conn = get_connection()
    cur = conn.cursor()
    try:
        cur.execute("SELECT username FROM users WHERE username = ?", (username,))
        existing_user = cur.fetchone()

        if existing_user:
            cur.execute(
                "UPDATE users SET hotspot_ssid = ?, hotspot_password = ? WHERE username = ?",
                (hotspot_ssid, hotspot_password, username)
            )
        else:
            cur.execute(
                "INSERT INTO users (username, hotspot_ssid, hotspot_password) VALUES (?, ?, ?)",
                (username, hotspot_ssid, hotspot_password)
            )
        conn.commit()
    except Exception:
        conn.rollback()
        raise
    finally:
        cur.close()
        conn.close()