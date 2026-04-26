import RPi.GPIO as GPIO
import time
from threading import Thread

AUDIO = 24

GPIO.setmode(GPIO.BCM)
GPIO.setup(AUDIO, GPIO.OUT)

def beep(duracion=0.2):
    GPIO.output(AUDIO, 1)
    time.sleep(duracion)
    GPIO.output(AUDIO, 0)

def alarma_leve():
    for _ in range(3):
        beep(0.2)
        time.sleep(1.0)

def alarma_media():
    for _ in range(5):
        beep(0.2)
        time.sleep(0.3)

def alarma_fuerte():
    GPIO.output(AUDIO, 1)
    time.sleep(3)
    GPIO.output(AUDIO, 0)

def run_async(func):
    Thread(target=func, daemon=True).start()
