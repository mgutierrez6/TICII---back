import struct

TOUCH_DEV = "/dev/input/event9"

EVENT_FORMAT = "llHHi"
EVENT_SIZE = struct.calcsize(EVENT_FORMAT)

EV_KEY = 0x01
EV_ABS = 0x03

BTN_TOUCH = 0x14A
ABS_X = 0x00
ABS_Y = 0x01

WIDTH = 480

x_raw = 0
y_raw = 0

def map_value(val, in_min, in_max, out_max):
    val = max(in_min, min(in_max, val))
    return int((val - in_min) / (in_max - in_min) * out_max)

print("Tocá izquierda, centro y derecha")

with open(TOUCH_DEV, "rb") as f:
    while True:
        data = f.read(EVENT_SIZE)

        _, _, etype, code, value = struct.unpack(
            EVENT_FORMAT, data
        )

        if etype == EV_ABS and code == ABS_X:
            x_raw = value

        elif etype == EV_ABS and code == ABS_Y:
            y_raw = value

        elif etype == EV_KEY and code == BTN_TOUCH:
            if value == 0:  # finger up

                sx = WIDTH - map_value(
                    x_raw,
                    200,
                    3900,
                    WIDTH
                )

                zona = "IZQUIERDA" if sx < 240 else "DERECHA"

                print(
                    f"RAW=({x_raw},{y_raw}) "
                    f"SX={sx} "
                    f"ZONA={zona}"
                )
