import RPi.GPIO as GPIO
import time

GPIO.setmode(GPIO.BCM)

green = 27
yellow = 22
red = 23

GPIO.setup(green, GPIO.OUT)
GPIO.setup(yellow, GPIO.OUT)
GPIO.setup(red, GPIO.OUT)

print("Probando semáforo...")

while True:
    # Verde
    GPIO.output(green, 1)
    GPIO.output(yellow, 0)
    GPIO.output(red, 0)
    print("VERDE")
    time.sleep(2)

    # Amarillo
    GPIO.output(green, 0)
    GPIO.output(yellow, 1)
    GPIO.output(red, 0)
    print("AMARILLO")
    time.sleep(2)

    # Rojo
    GPIO.output(green, 0)
    GPIO.output(yellow, 0)
    GPIO.output(red, 1)
    print("ROJO")
    time.sleep(2)
    
    # Parar
    GPIO.output(green, 0)
    GPIO.output(yellow, 0)
    GPIO.output(red, 0)
    print("NADA")
    time.sleep(2)
