from PIL import Image, ImageDraw, ImageFont
import numpy as np
import time
import subprocess

FB_PATH = "/dev/fb1"
WIDTH, HEIGHT = 480, 320

# Colores del front real
BG        = (26, 23, 48)       # --dark
CARD_BG   = (35, 30, 60)       # similar a glass-bg oscuro
LILAC     = (124, 58, 237)     # --lilac-deep
LILAC_L   = (167, 139, 250)    # --lilac
SKY       = (56, 189, 248)     # --sky
WHITE     = (255, 255, 255)
GRAY      = (156, 163, 175)    # --gray-400
GREEN     = (16, 185, 129)     # --success
YELLOW    = (234, 179, 8)
RED       = (244, 63, 94)      # --danger

users = ["Sofi", "Cami", "Grupo 4"]
selected_user = 0

def to_rgb565(img):
    arr = np.array(img.convert("RGB"), dtype=np.uint16)
    r = (arr[:,:,0] >> 3)
    g = (arr[:,:,1] >> 2)
    b = (arr[:,:,2] >> 3)
    rgb565 = (r << 11) | (g << 5) | b
    rgb565 = ((rgb565 & 0xFF) << 8) | (rgb565 >> 8)  # byteswap
    return rgb565.tobytes()

def get_wifi_name():
    try:
        result = subprocess.check_output(
            "nmcli -t -f active,ssid dev wifi | grep '^yes' | cut -d: -f2",
            shell=True
        ).decode().strip()
        return result if result else "No WiFi"
    except:
        return "Unknown"

def load_fonts():
    base = "/usr/share/fonts/truetype/dejavu/"
    try:
        return {
            "big":    ImageFont.truetype(base + "DejaVuSans-Bold.ttf", 28),
            "med":    ImageFont.truetype(base + "DejaVuSans-Bold.ttf", 18),
            "small":  ImageFont.truetype(base + "DejaVuSans.ttf", 14),
            "xsmall": ImageFont.truetype(base + "DejaVuSans.ttf", 11),
        }
    except:
        f = ImageFont.load_default()
        return {"big": f, "med": f, "small": f, "xsmall": f}

def draw_rounded_rect(draw, xy, radius, fill):
    x1, y1, x2, y2 = xy
    draw.rectangle([x1+radius, y1, x2-radius, y2], fill=fill)
    draw.rectangle([x1, y1+radius, x2, y2-radius], fill=fill)
    draw.ellipse([x1, y1, x1+radius*2, y1+radius*2], fill=fill)
    draw.ellipse([x2-radius*2, y1, x2, y1+radius*2], fill=fill)
    draw.ellipse([x1, y2-radius*2, x1+radius*2, y2], fill=fill)
    draw.ellipse([x2-radius*2, y2-radius*2, x2, y2], fill=fill)

def draw_dashboard(alert_level="LOW", score=15, status="Monitoring..."):
    img = Image.new("RGB", (WIDTH, HEIGHT), BG)
    draw = ImageDraw.Draw(img)
    fonts = load_fonts()

    # ── Header con gradiente simulado ──
    for y in range(60):
        ratio = y / 60
        r = int(26 + (124-26)*ratio*0.4)
        g = int(23 + (58-23)*ratio*0.4)
        b = int(48 + (237-48)*ratio*0.3)
        draw.line([(0, y), (WIDTH, y)], fill=(r, g, b))

    draw.text((16, 10), "Driver Monitor", fill=WHITE, font=fonts["big"])
    draw.text((16, 40), "Grupo 4 · Fatigue Detection", fill=LILAC_L, font=fonts["xsmall"])

    # Línea separadora con color lilac
    draw.line([(0, 62), (WIDTH, 62)], fill=LILAC, width=2)

    # ── Card Usuario ──
    draw_rounded_rect(draw, (12, 74, 152, 130), 8, CARD_BG)
    draw.text((22, 80), "USUARIO", fill=LILAC_L, font=fonts["xsmall"])
    draw.text((22, 96), users[selected_user], fill=WHITE, font=fonts["med"])

    # ── Card WiFi ──
    draw_rounded_rect(draw, (160, 74, 468, 130), 8, CARD_BG)
    draw.text((170, 80), "WIFI", fill=LILAC_L, font=fonts["xsmall"])
    wifi = get_wifi_name()
    draw.text((170, 96), wifi[:14], fill=WHITE, font=fonts["med"])

    # ── Alert level card ──
    if alert_level == "LOW":
        alert_color = GREEN
        alert_bg    = (16, 60, 45)
    elif alert_level == "MEDIUM":
        alert_color = YELLOW
        alert_bg    = (60, 50, 10)
    else:
        alert_color = RED
        alert_bg    = (70, 20, 30)

    draw_rounded_rect(draw, (12, 142, 468, 240), 10, alert_bg)

    # Borde izquierdo de color
    draw.rectangle([12, 142, 17, 240], fill=alert_color)

    draw.text((28, 152), "NIVEL DE ALERTA", fill=GRAY, font=fonts["xsmall"])
    draw.text((28, 172), alert_level, fill=alert_color, font=fonts["big"])
    draw.text((28, 210), status, fill=WHITE, font=fonts["small"])

    # ── Score bar ──
    draw_rounded_rect(draw, (12, 252, 468, 310), 8, CARD_BG)
    draw.text((22, 260), "FATIGUE SCORE", fill=LILAC_L, font=fonts["xsmall"])
    draw.text((22, 276), str(score), fill=WHITE, font=fonts["big"])

    # Barra de progreso
    bar_w = int((score / 100) * 260)
    bar_color = GREEN if score < 40 else (YELLOW if score < 70 else RED)
    draw_rounded_rect(draw, (22, 300, 282, 308), 4, (50, 50, 70))
    if bar_w > 0:
        draw_rounded_rect(draw, (22, 300, 22+bar_w, 308), 4, bar_color)

    # ── Info extra ──
    draw_rounded_rect(draw, (12, 322, 468, 390), 8, CARD_BG)
    draw.text((22, 332), "SISTEMA", fill=LILAC_L, font=fonts["xsmall"])
    draw.text((22, 350), "CO2  · GPS · Semáforo", fill=WHITE, font=fonts["small"])
    draw.text((22, 372), "● Todos activos", fill=GREEN, font=fonts["small"])

    # ── Footer ──
    draw.line([(0, 400), (WIDTH, 400)], fill=(50, 45, 80), width=1)
    draw.text((16, 408), "Raspberry Pi 5  ·  Grupo 4", fill=GRAY, font=fonts["xsmall"])

    with open(FB_PATH, "wb") as fb:
        fb.write(to_rgb565(img))

# Demo loop
levels = [
    ("LOW",    15, "Monitoreando..."),
    ("MEDIUM", 48, "Bostezo detectado"),
    ("HIGH",   82, "Riesgo microsueño!")
]
i = 0
while True:
    alert, score, status = levels[i % len(levels)]
    draw_dashboard(alert, score, status)
    i += 1
    time.sleep(2)
