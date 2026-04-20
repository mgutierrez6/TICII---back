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

            if self._wifi_connected():
                time.sleep(self.scan_interval)
                continue

            if self._wifi_in_range(ssid):
                print(f"Red {ssid} detectada. Intentando conectar...")
                self._connect_wifi(ssid, password)

                if self._wait_until_connected():
                    print("Conectado!!")
                else:
                    print("Falló la conexión (contraseña o señal)")
            else:
                print(f"Red {ssid} no está en rango")

            time.sleep(self.scan_interval)

    def _wifi_in_range(self, ssid):
        result = subprocess.run(
            ["sudo", "iw", "dev", "wlan0", "scan"],
            capture_output=True,
            text=True
        )
        return f"SSID: {ssid}" in result.stdout

    def _connect_wifi(self, ssid: str, password: str):
        config = f"""country=UY
        ctrl_interface=DIR=/var/run/wpa_supplicant GROUP=netdev
        update_config=1

        network={{
            ssid="{ssid}"
            psk="{password}"
        }}
        """
        with open("/tmp/qr_wifi.conf", "w") as f:
            f.write(config)

        subprocess.run(
            ["sudo", "cp", "/tmp/qr_wifi.conf", "/etc/wpa_supplicant/wpa_supplicant.conf"],
            check=False
        )

        subprocess.run(
            ["sudo", "wpa_cli", "-i", "wlan0", "reconfigure"],
            check=False
        )

    def _wait_until_connected(self, timeout=15) -> bool:
        start = time.time()
        while time.time() - start < timeout:
            if self._wifi_connected():
                return True
            time.sleep(1)
        return False

    def _wifi_connected(self) -> bool:
        result = subprocess.run(
            ["iw", "dev", "wlan0", "link"],
            capture_output=True,
            text=True
        )
        return "Connected to" in result.stdout