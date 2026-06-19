import smbus2
import time
import threading
from storage.services.outbox_service import handle_event
from services.output.blue_led import BlueLed

CO2_LEVELS = {
    "NORMAL":   (0,    1000),
    "MODERADO": (1000, 1500),
    "ALTO": (1500, 2500),
    "CRITICO":  (2500, float("inf")),
}

WARMUP_SECONDS = 120  # CCS811 necesita tiempo para estabilizarse

class CO2Service:
    def __init__(self, bus_id=1, addr=0x5A, poll_interval=5.0):
        self.addr = addr
        self.poll_interval = poll_interval
        self._bus = smbus2.SMBus(bus_id)
        self._stop = threading.Event()
        self._thread = None
        self._warmed_up = False
        self._start_time = None
        self._trip_id = None
        self._gps_service = None
        self._led = BlueLed()

        # Último estado para no spamear eventos repetidos
        self._last_level = "NORMAL"
        self.last_co2 = 0
        self.last_tvoc = 0

        self._lock = threading.Lock()

    def _init_sensor(self):
        hw_id = self._read_reg(0x20, 1)[0]
        if hw_id != 0x81:
            raise RuntimeError(f"CCS811 no encontrado (hw_id={hex(hw_id)})")
        self._write_reg(0xF4, [])   # start app
        time.sleep(0.1)
        self._write_reg(0x01, [0x10])  # modo 1: lectura cada 1s
        time.sleep(1)
        print("[CO2] Sensor inicializado, calentando...")

    def _write_reg(self, reg, data):
        self._bus.write_i2c_block_data(self.addr, reg, data)

    def _read_reg(self, reg, length):
        return self._bus.read_i2c_block_data(self.addr, reg, length)

    def _get_level(self, co2):
        for level, (lo, hi) in CO2_LEVELS.items():
            if lo <= co2 < hi:
                return level
        return "CRITICO"
    
    def get_trip_id(self):
        with self._lock:
            return self._trip_id

    def set_trip_id(self, trip_id):
        with self._lock:
            self._trip_id = trip_id

    def clean_trip_id(self):
        self.set_trip_id(None)

    def get_severity(self, level):
        if level == "NORMAL":
            return "L"
        elif level == "MODERADO":
            return "M"
        elif level == "ALTO":
            return "M"
        return "H"

    def _loop(self):
        self._init_sensor()
        self._start_time = time.time()

        while not self._stop.is_set():
            try:
                data = self._read_reg(0x02, 4)
                co2  = data[0] * 256 + data[1]
                tvoc = data[2] * 256 + data[3]

                with self._lock:
                    self.last_co2  = co2
                    self.last_tvoc = tvoc

                # Ignorar lecturas durante warm-up
                elapsed = time.time() - self._start_time
                if elapsed < WARMUP_SECONDS:
                    print(f"[CO2] Warm-up {elapsed:.0f}s | eCO2: {co2} ppm")
                    time.sleep(self.poll_interval)
                    continue

                if not self._warmed_up:
                    self._warmed_up = True
                    print("[CO2] Sensor listo")

                level = self._get_level(co2)
                print(f"[CO2] {co2} ppm | {tvoc} ppb | nivel: {level}")

                # Solo loguear evento si cambió el nivel
                if level != self._last_level:
                    #def handle_event(e_or_a, trip_id, type, severity=None, gps_lat=None, gps_lon=None, payload=None):
                    trip_id = self.get_trip_id()
                    gps_data = self._gps_service.get_latest_data() if self._gps_service else None
                    lat = gps_data["lat"] if gps_data else None
                    lon = gps_data["lon"] if gps_data else None
                    sev = self.get_severity(level)
                    print("TRIPID", trip_id)
                    handle_event("E", trip_id, type=f"CO2_{level}", severity=sev, gps_lat=lat, gps_lon=lon, payload={
                        "co2_ppm":  co2,
                        "tvoc_ppb": tvoc,
                        "prev_level": self._last_level,
                    })
                    self._last_level = level

                    self._led.hacer(level)               
                    
            except Exception as e:
                print(f"[CO2] Error: {e}")

            time.sleep(self.poll_interval)

    def start(self, gps_service = None):
        self._gps_service = gps_service
        self._thread = threading.Thread(target=self._loop, daemon=True)
        self._thread.start()

    def stop(self):
        self._stop.set()
        self._led.stop()

    def get_reading(self):
        with self._lock:
            return self.last_co2, self.last_tvoc, self._last_level, self._warmed_up
