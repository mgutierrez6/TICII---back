from PIL import Image, ImageDraw, ImageFont
import time
import subprocess
FB_PATH = "/dev/fb1"
WIDTH, HEIGHT = 480, 320
users = ["Sofi", "Cami", "Grupo 4"]
selected_user = 0
def get_wifi_name():
   try:
       result = subprocess.check_output(
           "nmcli -t -f active,ssid dev wifi | grep '^yes' | cut -d: -f2",
           shell=True
       ).decode().strip()
       return result if result else "No connected"
   except:
       return "Unknown"
def draw_dashboard(alert_level="LOW", score=15, status="Monitoring..."):
   img = Image.new("RGB", (WIDTH, HEIGHT), (15, 18, 25))
   draw = ImageDraw.Draw(img)
   try:
       font_big = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf", 32)
       font_med = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf", 22)
       font_small = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf", 17)
   except:
       font_big = font_med = font_small = None
   wifi = get_wifi_name()
   user = users[selected_user]
   # Header
   draw.rectangle((0, 0, 480, 55), fill=(35, 45, 70))
   draw.text((20, 12), "Driver Monitor", fill="white", font=font_big)
   # User box
   draw.rounded_rectangle((20, 75, 220, 140), radius=12, fill=(30, 35, 50))
   draw.text((35, 85), "USER", fill=(160, 170, 190), font=font_small)
   draw.text((35, 108), user, fill="white", font=font_med)
   # WiFi box
   draw.rounded_rectangle((250, 75, 460, 140), radius=12, fill=(30, 35, 50))
   draw.text((265, 85), "WIFI", fill=(160, 170, 190), font=font_small)
   draw.text((265, 108), wifi[:16], fill="white", font=font_small)
   # Alert level
   if alert_level == "LOW":
       color = (40, 180, 90)
   elif alert_level == "MEDIUM":
       color = (230, 170, 30)
   else:
       color = (220, 60, 60)
   draw.rounded_rectangle((20, 160, 460, 235), radius=14, fill=color)
   draw.text((40, 172), "ALERT LEVEL", fill="white", font=font_small)
   draw.text((40, 195), alert_level, fill="white", font=font_big)
   # Score and status
   draw.text((30, 255), f"Fatigue score: {score}", fill="white", font=font_med)
   draw.text((30, 285), status, fill=(180, 190, 210), font=font_small)
   # Send to framebuffer
   img = img.convert("RGB")
   with open(FB_PATH, "wb") as fb:
       fb.write(img.tobytes())
# Demo loop
levels = [("LOW", 15, "Monitoring..."),
         ("MEDIUM", 48, "Yawn detected"),
         ("HIGH", 82, "Microsleep risk!")]
i = 0
while True:
   alert, score, status = levels[i % len(levels)]
   draw_dashboard(alert, score, status)
   i += 1
   time.sleep(2)
