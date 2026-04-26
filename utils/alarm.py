import RPi.GPIO as GPIO
import time

AUDIO = 24

GPIO.setmode(GPIO.BCM)
GPIO.setup(AUDIO, GPIO.OUT)

def beep(duracion=0.2):
    GPIO.output(AUDIO, 1)
    time.sleep(duracion)
    GPIO.output(AUDIO, 0)

def alarma_leve():
    # pi ... pi ... pi
    for _ in range(3):
        beep(0.2)
        time.sleep(1.0)

def alarma_media():
    # pi pi pi más seguido
    for _ in range(5):
        beep(0.2)
        time.sleep(0.3)

def alarma_fuerte():
    # piiiiii continuo
    GPIO.output(AUDIO, 1)
    time.sleep(3)
    GPIO.output(AUDIO, 0)

try:
    print("Leve")
    alarma_leve()
    time.sleep(2)

    print("Media")
    alarma_media()
    time.sleep(2)

    print("Fuerte")
    alarma_fuerte()

finally:
    GPIO.output(AUDIO, 0)
    GPIO.cleanup()
