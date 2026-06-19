from PIL import Image, ImageDraw, ImageFont
import numpy as np
import threading
import struct
import time

from storage.services.user_service import get_all_users
import glob

def _find_spi_framebuffer():
    for fb in sorted(glob.glob("/sys/class/graphics/fb*/name")):
        with open(fb) as f:
            if "ili9486" in f.read():
                return fb.replace("/name", "").replace("/sys/class/graphics", "/dev")
    return "/dev/fb0"  # fallback

FB_PATH = _find_spi_framebuffer()

def _find_touch_device():
    for dev_dir in sorted(glob.glob("/sys/class/input/event*")):
        name_path = dev_dir + "/device/name"
        try:
            with open(name_path) as f:
                name = f.read().strip()
            if "ads7846" in name.lower() or "touch" in name.lower():
                event_num = dev_dir.split("event")[-1]
                return f"/dev/input/event{event_num}"
        except FileNotFoundError:
            continue
    return "/dev/input/event9"  # fallback

TOUCH_DEV = _find_touch_device()

WIDTH, HEIGHT = 480, 320

# Calibración touch — ajustar si los taps no registran bien
TOUCH_X_MIN, TOUCH_X_MAX = 200, 3900
TOUCH_Y_MIN, TOUCH_Y_MAX = 200, 3900

# Colores
BG        = (26, 23, 48)
CARD_BG   = (35, 30, 60)
HEADER    = (30, 25, 55)
LILAC     = (124, 58, 237)
LILAC_L   = (167, 139, 250)
WHITE     = (255, 255, 255)
GRAY      = (156, 163, 175)
GREEN     = (16, 185, 129)
GREEN_BG  = (12, 50, 38)
YELLOW    = (234, 179, 8)
YELLOW_BG = (50, 42, 8)
RED       = (244, 63, 94)
RED_BG    = (60, 15, 25)

# Formato struct input_event (64-bit Linux)
EVENT_FORMAT = "llHHi"
EVENT_SIZE   = struct.calcsize(EVENT_FORMAT)
EV_KEY, EV_ABS       = 0x01, 0x03
BTN_TOUCH            = 0x14a
ABS_X, ABS_Y         = 0x00, 0x01


def to_rgb565(img):
    arr = np.array(img.convert("RGB"), dtype=np.uint16)
    r = (arr[:,:,0] >> 3)
    g = (arr[:,:,1] >> 2)
    b = (arr[:,:,2] >> 3)
    return ((r << 11) | (g << 5) | b).tobytes()


def write_fb(img):
    with open(FB_PATH, "wb") as fb:
        fb.write(to_rgb565(img))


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
        return {k: f for k in ("title","big","med","small","label")}


def rr(draw, xy, radius, fill, border=None, border_width=1):
    x1, y1, x2, y2 = xy
    draw.rectangle([x1+radius, y1, x2-radius, y2], fill=fill)
    draw.rectangle([x1, y1+radius, x2, y2-radius], fill=fill)
    for cx, cy in [(x1,y1),(x2-2*radius,y1),(x1,y2-2*radius),(x2-2*radius,y2-2*radius)]:
        draw.ellipse([cx, cy, cx+2*radius, cy+2*radius], fill=fill)
    if border:
        draw.rounded_rectangle([x1, y1, x2, y2], radius=radius,
                                outline=border, width=border_width)


class TouchReader:
    """Lee eventos de /dev/input/eventX y entrega taps (x, y) en coords de pantalla."""

    def __init__(self, device=TOUCH_DEV):
        self.device   = device
        self._x_raw   = 0
        self._y_raw   = 0
        self._pending = threading.Event()
        self._last_tap = None
        self._lock    = threading.Lock()
        self._running = False
        self._thread  = None

    def start(self):
        self._running = True
        self._thread  = threading.Thread(target=self._read_loop, daemon=True)
        self._thread.start()

    def stop(self):
        self._running = False

    def _map(self, val, in_min, in_max, out_max):
        val = max(in_min, min(in_max, val))
        return int((val - in_min) / (in_max - in_min) * out_max)

    def _read_loop(self):
        print("[TouchReader] hilo iniciado")
        try:
            with open(self.device, "rb") as f:
                while self._running:
                    data = f.read(EVENT_SIZE)
                    if len(data) < EVENT_SIZE:
                        continue
                    _, _, etype, code, value = struct.unpack(EVENT_FORMAT, data)

                    if etype == EV_ABS and code == ABS_X:
                        self._x_raw = value
                    elif etype == EV_ABS and code == ABS_Y:
                        self._y_raw = value
                    elif etype == EV_KEY and code == BTN_TOUCH and value == 0:
                        sx = WIDTH - self._map(self._x_raw, TOUCH_X_MIN, TOUCH_X_MAX, WIDTH)
                        sy = self._map(self._y_raw, TOUCH_Y_MIN, TOUCH_Y_MAX, HEIGHT)
                        print(f"[TouchReader] tap sx={sx} sy={sy}")  # <-- ver si llega
                        with self._lock:
                            self._last_tap = (sx, sy)
                        self._pending.set()
        except Exception as e:
            print(f"[TouchReader] CRASH: {e}")
        print("[TouchReader] hilo terminado")  # si aparece esto, el hilo murió
    
    
    def wait_tap(self, timeout=None):
        """Bloquea hasta que haya un tap y lo devuelve como (x, y)."""
        self._pending.clear()
        fired = self._pending.wait(timeout=timeout)
        if not fired:
            return None
        with self._lock:
            tap = self._last_tap
            self._last_tap = None
        return tap

    def get_tap(self):
        """No bloqueante — devuelve tap pendiente o None."""
        with self._lock:
            tap = self._last_tap
            self._last_tap = None
        if tap:
            self._pending.clear()
        return tap


class DisplayService:

    def __init__(self):
        self._username    = None
        self._touch       = TouchReader()
        self._touch.start()
        self._fonts       = load_fonts()
        self._lock        = threading.Lock()
        self._dashboard_thread = None
        self._dashboard_running = False
        self._busy = False 
        self._dashboard_state = {
            "alert_level": "NORMAL",
            "score":       0,
            "status":      "Monitoreando...",
        }

    # ─────────────────────────────────────────────
    #  PÚBLICO
    # ─────────────────────────────────────────────

    def start(self):
        """Muestra selección de usuario. Si no hay, espera hasta que se registre uno."""
        # Resetear estado anterior
        self._username = None
        self._busy = True 
        self._dashboard_running = False
        if self._dashboard_thread and self._dashboard_thread.is_alive():
            self._dashboard_thread.join(timeout=2)
        self._dashboard_thread = None

        while True:
            users = self._fetch_users()
            if users:
                self._username = self._user_selection_screen(users)
                print("usuario:",self._username)
                self._busy = False 
                return
            self._show_no_users()
            time.sleep(3)
        
    def get_username(self):
        return self._username

    def update(self, alert_level, score, status):
        """Llamar desde el loop principal para actualizar el dashboard."""
        if self._busy:
            return 
        with self._lock:
            self._dashboard_state["alert_level"] = alert_level
            self._dashboard_state["score"]       = score
            self._dashboard_state["status"]      = status

        if not self._dashboard_running:
            self._start_dashboard_thread()

    def stop(self):
        """Para el dashboard y limpia estado."""
        self._dashboard_running = False
        if self._dashboard_thread and self._dashboard_thread.is_alive():
            self._dashboard_thread.join(timeout=2)
        self._dashboard_thread = None
        self._username = None
        # Limpiar pantalla
        img = Image.new("RGB", (WIDTH, HEIGHT), BG)
        write_fb(img)

    def pause_dashboard(self):
        """Frena el hilo del dashboard SIN limpiar usuario/trip.
        Usar antes de mostrar pantallas propias (ej: QR setup) para
        que no compitan escribiendo al framebuffer al mismo tiempo."""
        self._busy = True 
        self._dashboard_running = False
        if self._dashboard_thread and self._dashboard_thread.is_alive():
            self._dashboard_thread.join(timeout=2)
        self._dashboard_thread = None

    def resume_dashboard(self):
        self._busy = False  

    # ─────────────────────────────────────────────
    #  PANTALLAS DE FEEDBACK (QR setup, etc.)
    # ─────────────────────────────────────────────

    def show_feedback_screen(self, title, message, color=LILAC, sub=None):
        """Pantalla genérica de feedback de un paso: título + color + mensaje.
        Usada para todo el flujo de QR (buscando, detectado, error, ok)."""
        img  = Image.new("RGB", (WIDTH, HEIGHT), BG)
        draw = ImageDraw.Draw(img)
        f    = self._fonts

        rr(draw, (0, 0, WIDTH, 52), 0, HEADER)
        draw.rectangle([0, 0, WIDTH, 3], fill=color)
        draw.text((14, 14), "Configuración", fill=WHITE, font=f["med"])

        cx, cy = WIDTH // 2, HEIGHT // 2

        # Tarjeta central
        rr(draw, (30, 80, WIDTH - 30, HEIGHT - 30), 14, CARD_BG,
           border=color, border_width=2)

        draw.text((cx - len(title) * 6, cy - 50), title, fill=color, font=f["title"])

        # Wrap simple del mensaje en hasta 2 líneas
        lines = self._wrap_text(message, max_chars=34)
        y = cy - 5
        for line in lines[:3]:
            draw.text((cx - len(line) * 4, y), line, fill=WHITE, font=f["small"])
            y += 20

        if sub:
            draw.text((cx - len(sub) * 3, HEIGHT - 50), sub, fill=GRAY, font=f["label"])

        write_fb(img)

    def _wrap_text(self, text, max_chars=34):
        words = text.split(" ")
        lines, current = [], ""
        for w in words:
            if len(current) + len(w) + 1 <= max_chars:
                current = (current + " " + w).strip()
            else:
                lines.append(current)
                current = w
        if current:
            lines.append(current)
        return lines

    def show_qr_searching(self, remaining=None):
        sub = f"{remaining}s restantes" if remaining is not None else None
        self.show_feedback_screen(
            "Buscá el QR",
            "Acercá el código QR a la cámara",
            color=LILAC,
            sub=sub
        )

    def show_qr_detected(self):
        self.show_feedback_screen(
            "QR detectado",
            "Procesando información...",
            color=YELLOW
        )

    def show_qr_success(self, message):
        self.show_feedback_screen(
            "¡Listo!",
            message,
            color=GREEN
        )

    def show_qr_error(self, message):
        self.show_feedback_screen(
            "QR inválido",
            message,
            color=RED
        )

    # ─────────────────────────────────────────────
    #  SELECCIÓN DE USUARIOS
    # ─────────────────────────────────────────────

    def _fetch_users(self):
        try:
            rows = get_all_users()
            return [r["username"] for r in rows] if rows else []
        except:
            return []

    def _user_selection_screen(self, users):
        hitboxes = self._draw_user_selection(users)

        while True:
            tap = self._touch.wait_tap(timeout=0.5)

            if tap is None:
                continue

            print("tap:", tap)

            tx, ty = tap
            
            print("HITBOXES:")
            for username, (x1, y1, x2, y2) in hitboxes.items():
                print("user:",username,x1,y1,x2,y2)
                if x1 <= tx <= x2 and y1 <= ty <= y2:
                    print("seleccion:", username)

                    self._draw_user_confirmed(username)
                    time.sleep(0.8)
                    return username

    def _draw_user_selection(self, users):
        """
        Dibuja la pantalla y devuelve dict {username: (x1,y1,x2,y2)}.
        Soporta hasta 6 usuarios en grilla 2 columnas.
        """
        img  = Image.new("RGB", (WIDTH, HEIGHT), BG)
        draw = ImageDraw.Draw(img)
        f    = self._fonts

        # Header
        rr(draw, (0, 0, WIDTH, 52), 0, HEADER)
        draw.rectangle([0, 0, WIDTH, 3], fill=LILAC)
        draw.text((14, 10), "¿Quién maneja?", fill=WHITE, font=f["title"])
        draw.text((14, 36), "Tocá tu nombre para comenzar", fill=LILAC_L, font=f["label"])

        hitboxes = {}
        COLS     = 2
        CARD_W   = 220
        CARD_H   = 60
        PAD_X    = 12
        PAD_Y    = 10
        START_Y  = 62

        for i, username in enumerate(users[:6]):
            col = i % COLS
            row = i // COLS
            x1  = PAD_X + col * (CARD_W + PAD_X)
            y1  = START_Y + row * (CARD_H + PAD_Y)
            x2  = x1 + CARD_W
            y2  = y1 + CARD_H

            rr(draw, (x1, y1, x2, y2), 10, CARD_BG,
               border=LILAC, border_width=1)

            # Inicial en círculo
            draw.ellipse([x1+10, y1+10, x1+40, y1+50],
                         fill=LILAC)
            draw.text((x1+17, y1+16), username[0].upper(),
                      fill=WHITE, font=f["med"])

            draw.text((x1+50, y1+14), username, fill=WHITE, font=f["med"])
            draw.text((x1+50, y1+34), "Tocá para seleccionar",
                      fill=GRAY, font=f["label"])

            hitboxes[username] = (x1, y1, x2, y2)

        # Footer
        draw.rectangle([0, HEIGHT-28, WIDTH, HEIGHT], fill=HEADER)
        draw.text((14, HEIGHT-20), "Raspberry Pi 5  ·  Grupo 4",
                  fill=GRAY, font=f["label"])
        hora = time.strftime("%H:%M")
        draw.text((WIDTH-50, HEIGHT-20), hora, fill=LILAC_L, font=f["label"])

        write_fb(img)
        return hitboxes

    def _draw_user_confirmed(self, username):
        img  = Image.new("RGB", (WIDTH, HEIGHT), BG)
        draw = ImageDraw.Draw(img)
        f    = self._fonts

        rr(draw, (0, 0, WIDTH, 52), 0, HEADER)
        draw.rectangle([0, 0, WIDTH, 3], fill=GREEN)

        cx, cy = WIDTH//2, HEIGHT//2
        draw.ellipse([cx-45, cy-75, cx+45, cy+15], fill=GREEN)
        draw.text((cx-30, cy-60), username[0].upper(),
                  fill=WHITE, font=f["big"])

        draw.text((cx - len(username)*6, cy+28),
                  username, fill=WHITE, font=f["title"])
        draw.text((cx-55, cy+58),
                  "Detección iniciada ✓", fill=GREEN, font=f["small"])

        write_fb(img)

    def _show_no_users(self):
        img  = Image.new("RGB", (WIDTH, HEIGHT), BG)
        draw = ImageDraw.Draw(img)
        f    = self._fonts

        rr(draw, (0, 0, WIDTH, 52), 0, HEADER)
        draw.rectangle([0, 0, WIDTH, 3], fill=YELLOW)
        draw.text((14, 14), "Sin usuarios registrados", fill=WHITE, font=f["med"])

        rr(draw, (40, 80, WIDTH-40, 240), 12, CARD_BG,
           border=YELLOW, border_width=2)
        draw.text((70, 100), "Escaneá el QR", fill=YELLOW, font=f["title"])
        draw.text((55, 135),
                  "Para registrarte, usá la app\ny escaneá el código QR\ndel dispositivo.",
                  fill=WHITE, font=f["small"])

        write_fb(img)

    # ─────────────────────────────────────────────
    #  DASHBOARD (corre en hilo separado)
    # ─────────────────────────────────────────────

    def _start_dashboard_thread(self):
        if self._dashboard_thread and self._dashboard_thread.is_alive():
            return  # ya está corriendo
        self._dashboard_running = True
        self._dashboard_thread = threading.Thread(
            target=self._dashboard_loop, daemon=True)
        self._dashboard_thread.start()

    def _dashboard_loop(self):
        while self._dashboard_running:
            with self._lock:
                state = dict(self._dashboard_state)
            self._draw_dashboard(**state)
            time.sleep(1)

    def _draw_dashboard(self, alert_level, score, status):
        img  = Image.new("RGB", (WIDTH, HEIGHT), BG)
        draw = ImageDraw.Draw(img)
        f    = self._fonts

        # Header
        rr(draw, (0, 0, WIDTH, 52), 0, HEADER)
        draw.rectangle([0, 0, WIDTH, 3], fill=LILAC)
        draw.text((14, 10), "Driver Monitor", fill=WHITE, font=f["title"])
        draw.text((14, 36), "Grupo 4  ·  Fatigue Detection",
                  fill=LILAC_L, font=f["label"])

        dot = GREEN if alert_level=="NORMAL" else (YELLOW if alert_level=="ATENCION" else RED)
        rr(draw, (370, 12, 468, 32), 8, (40,35,75), border=LILAC, border_width=1)
        draw.ellipse([378, 19, 386, 27], fill=dot)
        draw.text((390, 18), "LIVE", fill=LILAC_L, font=f["label"])

        # Cards fila 1
        rr(draw, (10, 62, 228, 110), 8, CARD_BG, border=(60,55,90))
        draw.text((20, 68), "USUARIO", fill=LILAC_L, font=f["label"])
        draw.text((20, 82), self._username or "—", fill=WHITE, font=f["med"])

        rr(draw, (236, 62, 470, 110), 8, CARD_BG, border=(60,55,90))
        draw.text((246, 68), "HORA", fill=LILAC_L, font=f["label"])
        draw.text((246, 82), time.strftime("%H:%M:%S"), fill=WHITE, font=f["med"])

        # Alert
        if alert_level == "NORMAL":
            ac, abg = GREEN, GREEN_BG
        elif alert_level == "ATENCION":
            ac, abg = YELLOW, YELLOW_BG
        else:
            ac, abg = RED, RED_BG

        rr(draw, (10, 118, 470, 210), 10, abg, border=ac, border_width=2)
        draw.rectangle([10, 118, 16, 210], fill=ac)
        draw.text((26, 124), "NIVEL DE ALERTA", fill=GRAY, font=f["label"])
        draw.text((26, 140), alert_level, fill=ac, font=f["big"])
        draw.text((26, 184), status, fill=WHITE, font=f["small"])

        draw.text((340, 124), "SCORE", fill=GRAY, font=f["label"])
        draw.text((340, 140), str(score), fill=WHITE, font=f["big"])
        bar_w = int((score / 100) * 118)
        rr(draw, (340, 184, 458, 194), 4, (50,45,75))
        if bar_w > 8:  # solo dibuja si hay suficiente ancho para el radio
            rr(draw, (340, 184, 340+bar_w, 194), 4, ac)

        # Cards fila 2
        rr(draw, (10, 218, 228, 270), 8, CARD_BG, border=(60,55,90))
        draw.text((20, 224), "SISTEMA", fill=LILAC_L, font=f["label"])
        draw.text((20, 238), "● Activo", fill=GREEN, font=f["small"])

        rr(draw, (236, 218, 470, 270), 8, CARD_BG, border=(60,55,90))
        draw.text((246, 224), "SENSORES", fill=LILAC_L, font=f["label"])
        draw.text((246, 238), "CO2 · GPS · Semáforo", fill=WHITE, font=f["small"])

        # Footer
        draw.rectangle([0, 278, WIDTH, 280], fill=(50,45,80))
        draw.text((14, 284), "Raspberry Pi 5", fill=GRAY, font=f["label"])
        hora = time.strftime("%H:%M:%S")
        draw.text((390, 284), hora, fill=LILAC_L, font=f["label"])

        write_fb(img)
