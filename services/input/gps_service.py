import serial
import time
import os

SERIAL_PORT = "/dev/serial0"
BAUDRATE = 9600


def _parse_gpgga(sentence):
    try:
        parts = sentence.split(",")

        if parts[2] == "" or parts[4] == "":
            return None, None

        lat = _convert_to_decimal(parts[2], parts[3])
        lon = _convert_to_decimal(parts[4], parts[5])

        return lat, lon
    except:
        return None, None


def _convert_to_decimal(raw, direction):
    # formato: ddmm.mmmm
    degrees = int(raw[:2])
    minutes = float(raw[2:])

    decimal = degrees + (minutes / 60)

    if direction in ["S", "W"]:
        decimal *= -1

    return decimal

def get_coords(timeout=5):
    if not os.path.exists(SERIAL_PORT):
        return None, None   # GPS no conectado, salir silenciosamente
    try:
        with serial.Serial(SERIAL_PORT, BAUDRATE, timeout=1) as ser:
            start_time = time.time()

            while time.time() - start_time < timeout:
                line = ser.readline().decode("ascii", errors="ignore")

                if line.startswith("$GPGGA"):
                    lat, lon = _parse_gpgga(line)
                    if lat is not None and lon is not None:
                        return lat, lon

        return None, None

    except Exception as e:
        print(f"[GPS] Error: {e}")
        return None, None