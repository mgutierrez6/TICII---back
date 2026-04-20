import serial

ser = serial.Serial("/dev/serial0", 9600, timeout=1)

print("Leyendo GPS...")

while True:
    line = ser.readline().decode("utf-8", errors="ignore")
    if line.startswith("$GPGGA") or line.startswith("$GPRMC"):
        print(line.strip())