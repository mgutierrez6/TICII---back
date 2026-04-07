from time import sleep
import subprocess
import socket
from config.config_loader import load_device_config

connected = False

def is_connected():
    return connected

def set_connected(value):
    global connected
    connected = value

def connectivity_loop():
    while True:
        config = load_device_config()
        if config.configured:
            if has_internet():
                set_connected(True)
            else:
                if try_to_connect():
                    set_connected(True)
                set_connected(False)

            sleep(3)
        sleep(5)

def has_internet():
    try:
        socket.create_connection(("8.8.8.8", 53), timeout=2)
        return True
    except:
        return False
    
def try_to_connect():
    config = load_device_config()

    if not config.get("hotspot_ssid") or not config.get("hotspot_password"):
        print("No hay configuración de WiFi disponible")
        return False

    ssid = config.get("hotspot_ssid")
    password = config.get("hotspot_password")

    try:
        subprocess.run(
            ["nmcli", "device", "wifi", "connect", ssid, "password", password],
            check=True
        )
        print("Conectado a WiFi")
        return True

    except subprocess.CalledProcessError:
        print("No se pudo conectar a WiFi")
        return False