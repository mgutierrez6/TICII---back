import struct, time

EVENT_FORMAT = "llHHi"
EVENT_SIZE   = struct.calcsize(EVENT_FORMAT)

with open("/dev/input/event9", "rb") as f:
    print("Tocá las 4 esquinas de la pantalla...")
    for _ in range(200):
        data = f.read(EVENT_SIZE)
        _, _, etype, code, value = struct.unpack(EVENT_FORMAT, data)
        if etype == 0x03:  # EV_ABS
            label = "ABS_X" if code == 0 else "ABS_Y" if code == 1 else f"code{code}"
            print(f"{label} = {value}")
