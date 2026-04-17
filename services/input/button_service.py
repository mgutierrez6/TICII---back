from gpiozero import Button
from time import monotonic
from threading import Thread

class ButtonService:
    def __init__(self, pin, on_long_press, hold_time=3):
        """
        pin: GPIO pin
        on_long_press: función a ejecutar (system_state.request_configuration)
        hold_time: segundos para considerar long press
        """
        self.button = Button(pin, pull_up=True)
        self.hold_time = hold_time

        self.on_long_press = on_long_press

        self.press_start_time = None

        self.button.when_pressed = self._on_pressed
        self.button.when_released = self._on_released

    def _on_pressed(self):
        self.press_start_time = monotonic()

    def _on_released(self):
        if self.press_start_time is None:
            return

        duration = monotonic() - self.press_start_time
        self.press_start_time = None

        if duration >= self.hold_time:
            print("Long press detectado → QR setup")

            # lo corremos en thread para no bloquear GPIO
            thread = Thread(
                target=self.on_long_press,
                args=(),
                daemon=True
            )
            thread.start()
        else:
            print("Short press detectado")