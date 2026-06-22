import time
import subprocess
from threading import Thread
import unicodedata
from services.output.light_service import LightService 

from config.config_loader import load_device_config
from storage.services.user_service import get_all_networks


class ConnectivityChecker:
    def __init__(self, scan_interval=5):
        self.scan_interval = scan_interval
        self.running = False
        self.thread = None
        self.light_service = LightService()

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

    def normalize_text(self, text):
        return unicodedata.normalize("NFKC",str(text or "")).replace("’", "'").replace("‘", "'")
    
    def _loop(self):
        while self.running:
            if self._has_internet():
                self.light_service.single_on("green")
                time.sleep(self.scan_interval)
                continue

            config = get_all_networks()
            for ssid, password in config:
                ssid = self.normalize_text(ssid)
                password = self.normalize_text(password)

                if not ssid or not password:
                    self.light_service.single_on("red")
                    print("No hay WiFi configurado todavía")
                    continue
                    
                #self.light_service.single_on("yellow")
                if self._wifi_in_range(ssid):
                    print(f"Red {ssid} detectada. Intentando conectar...")
                    self._connect_wifi(ssid, password)
                    #self.light_service.single_on("yellow",True)
                    if self._wait_until_connected(ssid):
                        self.light_service.single_on("green")
                        print("Conectado!")
                        break
                    else:
                        print("Falló la conexión (contraseña o señal)")
                else:
                    
                    print(f"Red {ssid} no está en rango")

            time.sleep(self.scan_interval)

    # ver redes disponibles (NetworkManager)
    def _wifi_in_range(self, ssid):
        ssid = self.normalize_text(ssid)
        result = subprocess.run(
            ["nmcli", "-t", "-f", "SSID", "dev", "wifi", "list"],
            capture_output=True,
            text=True
        )

        networks = [self.normalize_text(line).strip('"').strip("'") for line in result.stdout.splitlines()]

        # print("Buscando:", repr(ssid))
        # print("Redes:", [repr(n) for n in networks])

        for net in networks:
            if ssid == net:
                # print("MATCH EXACTO")
                return True
            if ssid in net or net in ssid:
                # print("MATCH APROX:", net)
                return True

        return False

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
        ssid = self.normalize_text(ssid)
        result = subprocess.run(
            ["nmcli", "-t", "-f", "ACTIVE,SSID", "dev", "wifi"],
            capture_output=True,
            text=True
        )
        for line in result.stdout.splitlines():
            parts = line.split(":", 1)
            if len(parts) != 2:
                continue

            active, current_ssid = parts
            if active == "yes" and self.normalize_text(current_ssid) == ssid:
                return True

        return False

def is_connected():
    result = subprocess.run(
        ["ping", "-c", "1", "-W", "2", "8.8.8.8"],
        capture_output=True
    )
    return result.returncode == 0
