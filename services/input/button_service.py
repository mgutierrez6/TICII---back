from gpiozero import Button
from time import monotonic
from threading import Thread

class ButtonService:
    def __init__(self, pin, on_long_press, on_short_press=None, hold_time=3):
        self.button = Button(pin, pull_up=True, bounce_time=0.05)  # ← bounce_time en gpiozero
        self.hold_time = hold_time
        self.on_long_press = on_long_press
        self.on_short_press = on_short_press
        self.press_start_time = None
        self._last_release_time = 0
        self.debounce_seconds = 0.5  # más generoso

        self.button.when_pressed  = self._on_pressed
        self.button.when_released = self._on_released

    def _on_pressed(self):
        # Solo registrar el inicio si no hay un press activo ya
        if self.press_start_time is None:
            self.press_start_time = monotonic()

    def _on_released(self):
        if self.press_start_time is None:
            return

        now = monotonic()

        # Ignorar releases muy seguidos al anterior (rebote al soltar)
        if now - self._last_release_time < self.debounce_seconds:
            self.press_start_time = None
            return

        duration = now - self.press_start_time
        self.press_start_time = None
        self._last_release_time = now

        if duration >= self.hold_time:
            print("Long press detectado → QR setup")
            Thread(target=self.on_long_press, daemon=True).start()
        else:
            print("Short press detectado")
            if self.on_short_press:
                Thread(target=self.on_short_press, daemon=True).start()
