import time
import subprocess
from threading import Thread

from config.config_loader import load_device_config


class ConnectivityChecker:
    def __init__(self, scan_interval=5):
        self.scan_interval = scan_interval
        self.running = False
        self.thread = None

    def start(self):
        if self.running:
            return

        self.running = True
        self.thread = Thread(target=self._loop, daemon=True)
        self.thread.start()

    def stop(self):
        self.running = False
        if self.thread and self.thread.is_alive():
            self.thread.join(timeout=1)

    def _loop(self):
        while self.running:
            config = load_device_config()

            ssid = config.get("hotspot_ssid")
            password = config.get("hotspot_password")

            if not ssid or not password:
                print("No hay WiFi configurado todavía")
                time.sleep(self.scan_interval)
                continue

            # ya estoy conectado a ESA red y con internet
            if self._connected_to_target(ssid) and self._has_internet():
                time.sleep(self.scan_interval)
                continue

            if self._wifi_in_range(ssid):
                print(f"Red {ssid} detectada. Intentando conectar...")
                self._connect_wifi(ssid, password)

                if self._wait_until_connected(ssid):
                    print("Conectado!!")
                else:
                    print("Falló la conexión (contraseña o señal)")
            else:
                print(f"Red {ssid} no está en rango")

            time.sleep(self.scan_interval)

    # ver redes disponibles (NetworkManager)
    def _wifi_in_range(self, ssid):
        result = subprocess.run(
            ["nmcli", "-t", "-f", "SSID", "dev", "wifi", "list"],
            capture_output=True,
            text=True
        )
        return ssid in result.stdout

    # check de internet real
    def _has_internet(self):
        result = subprocess.run(
            ["ping", "-c", "1", "-W", "2", "8.8.8.8"],
            capture_output=True
        )
        return result.returncode == 0

    # conexión con NetworkManager
    def _connect_wifi(self, ssid: str, password: str):
        # si ya existe la conexión guardada, la levanta
        subprocess.run(
            ["nmcli", "connection", "up", ssid],
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL
        )

        # intento directo (crea conexión si no existe)
        subprocess.run(
            ["nmcli", "dev", "wifi", "connect", ssid, "password", password],
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL
        )

    # esperar conexión real a ESA red
    def _wait_until_connected(self, ssid, timeout=15) -> bool:
        start = time.time()
        while time.time() - start < timeout:
            if self._connected_to_target(ssid) and self._has_internet():
                return True
            time.sleep(1)
        return False

    # estoy conectado específicamente a esa red
    def _connected_to_target(self, ssid: str) -> bool:
        result = subprocess.run(
            ["nmcli", "-t", "-f", "ACTIVE,SSID", "dev", "wifi"],
            capture_output=True,
            text=True
        )
        return f"yes:{ssid}" in result.stdout
