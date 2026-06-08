import serial
import pynmea2

ser = serial.Serial("/dev/ttyAMA0", 9600, timeout=1)

print("=== TEST GPS ===\n")

while True:
    line = ser.readline().decode('ascii', errors='replace').strip()

    if line.startswith("$GPGGA") or line.startswith("$GNGGA"):
        try:
            msg = pynmea2.parse(line)

            fix = int(msg.gps_qual)
            sats = int(msg.num_sats)

            print("----- GPS -----")
            print(f"Estado: {'FIX' if fix > 0 else 'Sin señal'}")
            print(f"Satélites: {sats}")

            if fix > 0:
                print(f"Lat: {msg.latitude} {msg.lat_dir}")
                print(f"Lon: {msg.longitude} {msg.lon_dir}")
                print(f"Altitud: {msg.altitude} m")

            print("----------------\n")

        except Exception as e:
            print("Error parseando:", e)
