import serial
import pynmea2

port = "/dev/serial0"  # cambiá si usás otro
baud = 9600

ser = serial.Serial(port, baudrate=baud, timeout=1)

print("Leyendo datos del GPS...\n")

while True:
    try:
        line = ser.readline().decode('ascii', errors='replace').strip()

        if line.startswith("$GPGGA") or line.startswith("$GNGGA"):
            msg = pynmea2.parse(line)

            print("----- GPS DATA -----")
            print(f"Fix: {'Sí' if int(msg.gps_qual) > 0 else 'No'}")
            print(f"Satélites: {msg.num_sats}")
            print(f"Latitud: {msg.latitude} {msg.lat_dir}")
            print(f"Longitud: {msg.longitude} {msg.lon_dir}")
            print(f"Altitud: {msg.altitude} m")
            print("--------------------\n")

    except Exception as e:
        print("Error:", e)
