# services/input/co2_service.py
import smbus2
import time
import threading
from storage.services.outbox_service import handle_event

CO2_LEVELS = {
    "NORMAL":   (0,    1000),
    "ATENCION": (1000, 1500),
    "FATIGADO": (1500, 2500),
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
                    handle_event("E", f"CO2_{level}", payload={
                        "co2_ppm":  co2,
                        "tvoc_ppb": tvoc,
                        "prev_level": self._last_level,
                    })
                    self._last_level = level

            except Exception as e:
                print(f"[CO2] Error: {e}")

            time.sleep(self.poll_interval)

    def start(self):
        self._thread = threading.Thread(target=self._loop, daemon=True)
        self._thread.start()

    def stop(self):
        self._stop.set()

    def get_reading(self):
        with self._lock:
            return self.last_co2, self.last_tvoc, self._last_level, self._warmed_up