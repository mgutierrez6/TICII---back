import RPi.GPIO as GPIO
import time

LED_PIN = 24

GPIO.setmode(GPIO.BCM)
GPIO.setup(LED_PIN, GPIO.OUT)

try:
    while True:
        print("LED ON")
        GPIO.output(LED_PIN, GPIO.HIGH)
        time.sleep(1)

        print("LED OFF")
        GPIO.output(LED_PIN, GPIO.LOW)
        time.sleep(1)

except KeyboardInterrupt:
    print("Saliendo...")

finally:
    GPIO.cleanup()
