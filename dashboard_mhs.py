from PIL import Image, ImageDraw, ImageFont
import numpy as np
import time
import subprocess

FB_PATH = "/dev/fb1"
WIDTH, HEIGHT = 480, 320

# Colores del front real
BG       = (26, 23, 48)
CARD_BG  = (35, 30, 60)
HEADER   = (30, 25, 55)
LILAC    = (124, 58, 237)
LILAC_L  = (167, 139, 250)
WHITE    = (255, 255, 255)
GRAY     = (156, 163, 175)
GREEN    = (16, 185, 129)
GREEN_BG = (12, 50, 38)
YELLOW   = (234, 179, 8)
YELLOW_BG= (50, 42, 8)
RED      = (244, 63, 94)
RED_BG   = (60, 15, 25)

users = ["Sofi", "Cami", "Grupo 4"]
selected_user = 0

def to_rgb565(img):
    arr = np.array(img.convert("RGB"), dtype=np.uint16)
    r = (arr[:,:,0] >> 3)
    g = (arr[:,:,1] >> 2)
    b = (arr[:,:,2] >> 3)
    rgb565 = (r << 11) | (g << 5) | b
    return rgb565.tobytes()  # sin byteswap

def get_wifi_name():
    try:
        result = subprocess.check_output(
            "nmcli -t -f active,ssid dev wifi | grep '^yes' | cut -d: -f2",
            shell=True
        ).decode().strip()
        return result[:16] if result else "Sin WiFi"
    except:
        return "Unknown"

def load_fonts():
    base = "/usr/share/fonts/truetype/dejavu/"
    try:
        return {
            "title":  ImageFont.truetype(base + "DejaVuSans-Bold.ttf", 22),
            "big":    ImageFont.truetype(base + "DejaVuSans-Bold.ttf", 32),
            "med":    ImageFont.truetype(base + "DejaVuSans-Bold.ttf", 16),
            "small":  ImageFont.truetype(base + "DejaVuSans.ttf", 13),
            "label":  ImageFont.truetype(base + "DejaVuSans.ttf", 10),
        }
    except:
        f = ImageFont.load_default()
        return {"title": f, "big": f, "med": f, "small": f, "label": f}

def rr(draw, xy, radius, fill, border=None, border_width=1):
    """Rounded rectangle, con borde opcional"""
    x1, y1, x2, y2 = xy
    draw.rectangle([x1+radius, y1, x2-radius, y2], fill=fill)
    draw.rectangle([x1, y1+radius, x2, y2-radius], fill=fill)
    for cx, cy in [(x1,y1),(x2-2*radius,y1),(x1,y2-2*radius),(x2-2*radius,y2-2*radius)]:
        draw.ellipse([cx, cy, cx+2*radius, cy+2*radius], fill=fill)
    if border:
        draw.rounded_rectangle([x1, y1, x2, y2], radius=radius,
                                outline=border, width=border_width)

def draw_dashboard(alert_level="LOW", score=15, status="Monitoring..."):
    img = Image.new("RGB", (WIDTH, HEIGHT), BG)
    draw = ImageDraw.Draw(img)
    fonts = load_fonts()

    # ── Header ──────────────────────────────────────────────
    rr(draw, (0, 0, WIDTH, 52), 0, HEADER)
    # Barra lilac arriba
    draw.rectangle([0, 0, WIDTH, 3], fill=LILAC)
    draw.text((14, 10), "Driver Monitor", fill=WHITE, font=fonts["title"])
    draw.text((14, 34), "Grupo 4  ·  Fatigue Detection", fill=LILAC_L, font=fonts["label"])
    # Badge estado
    rr(draw, (370, 12, 468, 32), 8, (40, 35, 75), border=LILAC, border_width=1)
    dot_color = GREEN if alert_level == "LOW" else (YELLOW if alert_level == "MEDIUM" else RED)
    draw.ellipse([378, 19, 386, 27], fill=dot_color)
    draw.text((390, 18), "LIVE", fill=LILAC_L, font=fonts["label"])

    # ── Fila 1: Usuario + WiFi ───────────────────────────────
    # Card usuario
    rr(draw, (10, 62, 228, 110), 8, CARD_BG, border=(60, 55, 90), border_width=1)
    draw.text((20, 68), "USUARIO", fill=LILAC_L, font=fonts["label"])
    draw.text((20, 82), users[selected_user], fill=WHITE, font=fonts["med"])

    # Card WiFi
    rr(draw, (236, 62, 470, 110), 8, CARD_BG, border=(60, 55, 90), border_width=1)
    draw.text((246, 68), "WIFI", fill=LILAC_L, font=fonts["label"])
    wifi = get_wifi_name()
    draw.text((246, 82), wifi, fill=WHITE, font=fonts["med"])

    # ── Fila 2: Alert level (ancho completo) ─────────────────
    if alert_level == "LOW":
        ac, abg = GREEN, GREEN_BG
    elif alert_level == "MEDIUM":
        ac, abg = YELLOW, YELLOW_BG
    else:
        ac, abg = RED, RED_BG

    rr(draw, (10, 118, 470, 210), 10, abg, border=ac, border_width=2)
    # Barra izquierda de color
    rr(draw, (10, 118, 16, 210), 4, ac)
    draw.text((26, 124), "NIVEL DE ALERTA", fill=GRAY, font=fonts["label"])
    draw.text((26, 140), alert_level, fill=ac, font=fonts["big"])
    draw.text((26, 184), status, fill=WHITE, font=fonts["small"])
    # Score al lado derecho del alert
    draw.text((340, 124), "SCORE", fill=GRAY, font=fonts["label"])
    draw.text((340, 140), str(score), fill=WHITE, font=fonts["big"])
    # Mini barra score
    bar_total = 118
    bar_w = int((score / 100) * bar_total)
    rr(draw, (340, 184, 458, 194), 4, (50, 45, 75))
    if bar_w > 0:
        rr(draw, (340, 184, 340+bar_w, 194), 4, ac)

    # ── Fila 3: Sistema + Sensores ───────────────────────────
    rr(draw, (10, 218, 228, 270), 8, CARD_BG, border=(60,55,90), border_width=1)
    draw.text((20, 224), "SISTEMA", fill=LILAC_L, font=fonts["label"])
    draw.text((20, 238), "● Activo", fill=GREEN, font=fonts["small"])

    rr(draw, (236, 218, 470, 270), 8, CARD_BG, border=(60,55,90), border_width=1)
    draw.text((246, 224), "SENSORES", fill=LILAC_L, font=fonts["label"])
    draw.text((246, 238), "CO2 · GPS · Semáforo", fill=WHITE, font=fonts["small"])

    # ── Footer ───────────────────────────────────────────────
    draw.rectangle([0, 278, WIDTH, 280], fill=(50, 45, 80))
    draw.text((14, 284), "Raspberry Pi 5", fill=GRAY, font=fonts["label"])
    # Hora
    hora = time.strftime("%H:%M:%S")
    draw.text((390, 284), hora, fill=LILAC_L, font=fonts["label"])

    with open(FB_PATH, "wb") as fb:
        fb.write(to_rgb565(img))

levels = [
    ("LOW",    15, "Monitoreando..."),
    ("MEDIUM", 48, "Bostezo detectado"),
    ("HIGH",   82, "Riesgo microsueño!"),
]
i = 0
while True:
    alert, score, status = levels[i % len(levels)]
    draw_dashboard(alert, score, status)
    i += 1
    time.sleep(2)
