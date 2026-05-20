import smbus2
import time
import lgpio

bus = smbus2.SMBus(1)
addr = 0x5A
luz = False
led = 8
chip = lgpio.gpiochip_open(0)
lgpio.gpio_claim_output(chip, led)

def write_reg(reg, data=[]):
	bus.write_i2c_block_data(addr, reg, data)

def read_reg(reg, length):
	return bus.read_i2c_block_data(addr, reg, length)

print("Inicializando CCS811...")

# Verificar hardware ID (debe ser 0x81)
hw_id = read_reg(0x20, 1)[0]
print("HW ID:", hex(hw_id))

if hw_id != 0x81:
	print("Sensor no reconocido")
	exit()

# Arrancar aplicación
write_reg(0xF4, [])
time.sleep(0.1)

# Setear modo de medición (1 lectura por segundo)
write_reg(0x01, [0x10])
time.sleep(1)

print("=== Leyendo CO2 ===\n")

while True:
	try:
		data = read_reg(0x02, 4)

		co2 = data[0] * 256 + data[1]
		tvoc = data[2] * 256 + data[3]
		if co2>1000 and not luz:
			lgpio.gpio_write(chip, led, 1)
			luz = True
		elif co2<=1000 and luz:
			luz = False
			lgpio.gpio_write(chip, led, 0)

		print(f"eCO2: {co2} ppm | TVOC: {tvoc} ppb")

	except Exception as e:
		print("Error:", e)

	time.sleep(2)
