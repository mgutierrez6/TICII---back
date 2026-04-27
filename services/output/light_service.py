import RPi.GPIO as GPIO
import time
from threading import Thread

class LightService:
    def __init__(self, green=27, yellow=22, red=23):
        GPIO.setmode(GPIO.BCM)

        self.pins = {
            "green": green,
            "yellow": yellow,
            "red": red
        }

        for pin in self.pins.values():
            GPIO.setup(pin, GPIO.OUT)
            GPIO.output(pin, 0)

        self._strobe_flags = {
            "green": False,
            "yellow": False,
            "red": False
        }

        self._strobe_threads = {}

    # ------------------------
    # Métodos internos
    # ------------------------
    def _set(self, color, value):
        GPIO.output(self.pins[color], value)

    def _stop_strobe(self, color):
        self._strobe_flags[color] = False
        if color in self._strobe_threads:
            self._strobe_threads[color].join()
            del self._strobe_threads[color]

    def _strobe_loop(self, color, interval):
        while self._strobe_flags[color]:
            self._set(color, 1)
            time.sleep(interval)
            self._set(color, 0)
            time.sleep(interval)

    def _start_strobe(self, color, interval=0.3):
        self._stop_strobe(color)

        self._strobe_flags[color] = True
        t = Thread(target=self._strobe_loop, args=(color, interval), daemon=True)
        self._strobe_threads[color] = t
        t.start()

    # ------------------------
    # GREEN
    # ------------------------
    def green_on(self):
        self._stop_strobe("green")
        self._set("green", 1)

    def green_off(self):
        self._stop_strobe("green")
        self._set("green", 0)

    def green_strobe_on(self, interval=0.3):
        self._start_strobe("green", interval)

    # ------------------------
    # YELLOW
    # ------------------------
    def yellow_on(self):
        self._stop_strobe("yellow")
        self._set("yellow", 1)

    def yellow_off(self):
        self._stop_strobe("yellow")
        self._set("yellow", 0)

    def yellow_strobe_on(self, interval=0.3):
        self._start_strobe("yellow", interval)

    # ------------------------
    # RED
    # ------------------------
    def red_on(self):
        self._stop_strobe("red")
        self._set("red", 1)

    def red_off(self):
        self._stop_strobe("red")
        self._set("red", 0)

    def red_strobe_on(self, interval=0.3):
        self._start_strobe("red", interval)

    # ------------------------
    # GRAL
    # ------------------------
    def single_on(self, on_color, strobe=False, interval=0.3):
        if on_color not in self.pins:
            raise ValueError(f"Color inválido: {on_color}")

        for color in ["green", "yellow", "red"]:
            if color != on_color:
                getattr(self, f"{color}_off")()

        if strobe:
            getattr(self, f"{on_color}_strobe_on")(interval)
        else:
            getattr(self, f"{on_color}_on")()

    # ------------------------
    # Cleanup
    # ------------------------
    def cleanup(self):
        for color in ["green", "yellow", "red"]:
            self._stop_strobe(color)
            self._set(color, 0)
        GPIO.cleanup()
