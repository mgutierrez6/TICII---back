import lgpio
import time
from threading import Thread, Event, Lock

AUDIO = 21

chip = lgpio.gpiochip_open(0)
lgpio.gpio_claim_output(chip, AUDIO)

class AlarmService:
    def __init__(self):
        self.thread = None
        self.stop_event = Event()
        self._lock = Lock()

    def _beep(self, duracion=0.2):
        if self.stop_event.is_set():
            return
        lgpio.gpio_write(chip, AUDIO, 1)
        time.sleep(duracion)
        lgpio.gpio_write(chip, AUDIO, 0)

    def _sleep_interruptible(self, seconds):
        self.stop_event.wait(seconds)

    def _alarma_leve(self):
        for _ in range(3):
            if self.stop_event.is_set():
                break
            self._beep(0.2)
            self._sleep_interruptible(1.0)
        lgpio.gpio_write(chip, AUDIO, 0)

    def _alarma_media(self):
        for _ in range(5):
            if self.stop_event.is_set():
                break
            self._beep(0.2)
            self._sleep_interruptible(0.3)
        lgpio.gpio_write(chip, AUDIO, 0)

    def _alarma_fuerte(self):
        if self.stop_event.is_set():
            lgpio.gpio_write(chip, AUDIO, 0)
            return
        lgpio.gpio_write(chip, AUDIO, 1)
        self._sleep_interruptible(3)
        lgpio.gpio_write(chip, AUDIO, 0)

    def run_async(self, func):
        with self._lock:
            if self.thread and self.thread.is_alive():
                return
            self.stop_event.clear()
            self.thread = Thread(target=func, daemon=True)
            self.thread.start()

    def stop_alarms(self):
        with self._lock:
            self.stop_event.set()
            lgpio.gpio_write(chip, AUDIO, 0)

    def cleanup(self):
        self.stop_alarms()
        lgpio.gpio_write(chip, AUDIO, 0)
        lgpio.gpio_free(chip, AUDIO)
        lgpio.gpiochip_close(chip)
