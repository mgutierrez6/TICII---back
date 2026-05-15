import lgpio
import time
from threading import Thread

AUDIO = 24
chip = lgpio.gpiochip_open(0)
lgpio.gpio_claim_output(chip, AUDIO)

def beep(duracion=0.2):
	lgpio.gpio_write(chip, AUDIO, 1)
	time.sleep(duracion)
	lgpio.gpio_write(chip, AUDIO, 0)

def alarma_leve():
	for _ in range(3):
		beep(0.2)
		time.sleep(1.0)

def alarma_media():
	for _ in range(5):
		beep(0.2)
		time.sleep(0.3)

def alarma_fuerte():
	lgpio.gpio_write(chip, AUDIO, 1)
	time.sleep(3)
	lgpio.gpio_write(chip, AUDIO, 0)

def run_async(func):
	Thread(target=func, daemon=True).start()
