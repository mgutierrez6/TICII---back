import lgpio
import time

LED = 16

chip = lgpio.gpiochip_open(0)

lgpio.gpio_claim_output(chip, LED)

while True:
	lgpio.gpio_write(chip, LED, 1)
	print("PRENDIDO")
	time.sleep(0.2)

	lgpio.gpio_write(chip, LED, 0)
	print("APAGADO")
	time.sleep(0.2)
