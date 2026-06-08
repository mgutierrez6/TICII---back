import serial
import time
import os
import threading
from datetime import datetime, timezone

SERIAL_PORT ="/dev/ttyAMA0"
BAUDRATE = 9600


class GPSService:
    def __init__(self):
        self.lat = None
        self.lon = None
        self.speed_kmh = None
        self.timestamp = None

        self.has_new_data = False

        self._running = False
        self._thread = None
        self._lock = threading.Lock()

    def start(self):
        if not os.path.exists(SERIAL_PORT):
            print("[GPS] Puerto serial no encontrado. GPS deshabilitado.")
            return

        self._running = True
        self._thread = threading.Thread(target=self._read_loop, daemon=True)
        self._thread.start()

        print("[GPS] Service iniciado")

    def stop(self):
        self._running = False

        if self._thread:
            self._thread.join(timeout=2)

        print("[GPS] Service detenido")

    def _read_loop(self):
        try:
            with serial.Serial(SERIAL_PORT, BAUDRATE, timeout=1) as ser:
                while self._running:
                    line = ser.readline().decode("ascii", errors="ignore").strip()

                    if line.startswith("$GPRMC"):
                        lat, lon, speed_kmh = self._parse_gprmc(line)

                        if lat is not None and lon is not None:
                            with self._lock:
                                self.lat = lat
                                self.lon = lon
                                self.speed_kmh = speed_kmh
                                self.timestamp = datetime.now(timezone.utc).isoformat()
                                self.has_new_data = True

                    time.sleep(0.05)

        except Exception as e:
            print(f"[GPS] Error leyendo GPS: {e}")

    def get_latest_data(self):
        with self._lock:
            # if not self.has_new_data:
                # return None

            # self.has_new_data = False

            return {
                "lat": self.lat,
                "lon": self.lon,
                "speed_kmh": self.speed_kmh,
                "timestamp": self.timestamp,
            }

    def _parse_gprmc(self, sentence):
        try:
            parts = sentence.split(",")

            if len(parts) < 8:
                return None, None, None

            status = parts[2]

            if status != "A":
                return None, None, None

            raw_lat = parts[3]
            lat_dir = parts[4]
            raw_lon = parts[5]
            lon_dir = parts[6]
            raw_speed_knots = parts[7]

            if raw_lat == "" or raw_lon == "":
                return None, None, None

            lat = self._convert_to_decimal(raw_lat, lat_dir, is_lat=True)
            lon = self._convert_to_decimal(raw_lon, lon_dir, is_lat=False)

            speed_kmh = None
            if raw_speed_knots != "":
                speed_kmh = float(raw_speed_knots) * 1.852

            return lat, lon, speed_kmh

        except Exception:
            return None, None, None

    def _convert_to_decimal(self, raw, direction, is_lat=True):
        if is_lat:
            degrees = int(raw[:2])
            minutes = float(raw[2:])
        else:
            degrees = int(raw[:3])
            minutes = float(raw[3:])

        decimal = degrees + minutes / 60

        if direction in ["S", "W"]:
            decimal *= -1

        return decimal
