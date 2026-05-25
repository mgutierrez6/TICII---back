from RPLCD.i2c import CharLCD
from time import sleep

# Cambiá la dirección si tu i2cdetect muestra otra (0x27 o 0x3F normalmente)
lcd = CharLCD('PCF8574', 0x27)

lcd.write_string("Hola Raspberry!")
lcd.cursor_pos = (1, 0)
lcd.write_string("LCD 1602 I2C")

sleep(5)
lcd.clear()
