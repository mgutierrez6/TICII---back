import RPi.GPIO as GPIO
import time

GPIO.setmode(GPIO.BCM)

audio = 24

GPIO.setup(audio, GPIO.OUT)

print("Probando audio...")

while True:
    print("SONANDO...")
    GPIO.output(audio, 1)  # activa reproducción
    time.sleep(3)          # tiempo que suena
    
    print("PAUSA")
    GPIO.output(audio, 0)  # corta sonido
    time.sleep(2)