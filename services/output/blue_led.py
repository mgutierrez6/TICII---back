import lgpio
import time
import threading

LED = 16

BLINK_INTERVALS = {
    "CRITICO":  0.2,
    "ALTO":     0.7,
    "MODERADO": 1.0,
}

class BlueLed:
    def __init__(self):
        self._chip = lgpio.gpiochip_open(0)
        lgpio.gpio_claim_output(self._chip, LED)

        self._level = "NORMAL"
        self._lock = threading.Lock()
        self._stop = threading.Event()

        self._thread = threading.Thread(target=self._loop, daemon=True)
        self._thread.start()

    def hacer(self, sev):
        with self._lock:
            self._level = sev

    def _loop(self):
        while not self._stop.is_set():
            with self._lock:
                level = self._level

            interval = BLINK_INTERVALS.get(level)

            if interval is None:
                # NORMAL (o cualquier otro estado no listado): apagado
                lgpio.gpio_write(self._chip, LED, 0)
                time.sleep(0.2)
                continue

            lgpio.gpio_write(self._chip, LED, 1)
            time.sleep(interval)
            lgpio.gpio_write(self._chip, LED, 0)
            time.sleep(interval)

    def stop(self):
        self._stop.set()
        if self._thread.is_alive():
            self._thread.join(timeout=2)
        lgpio.gpio_write(self._chip, LED, 0)
        lgpio.gpiochip_close(self._chip)