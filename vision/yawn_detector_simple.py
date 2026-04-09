# yawn_detector_simple.py
import cv2
class YawnDetector:
    def __init__(self):
        self.base_variance = None
        self.frame_count = 0
        
    def detect(self, frame, face):
        gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
        x, y, w, h = face
        
        yawn_detected = False
        
        mouth_y = y + int(h * 0.65)
        mouth_h = int(h * 0.25)
        mouth_region = gray[mouth_y:mouth_y+mouth_h, x:x+w]
        mouth_blur = cv2.GaussianBlur(mouth_region, (5, 5), 0)
        
        variance = mouth_blur.var()
        self.frame_count += 1
        
        # CALIBRACIÓN (primeros frames) - establecer un baseline de varianza para la persona detectada
        if self.frame_count < 30:
            if self.base_variance is None:
                self.base_variance = variance
            else:
                self.base_variance = 0.9*self.base_variance + 0.1*variance
            return frame, False
        
        # actualización lenta del baseline - si la persona tiene la boca abierta por mucho tiempo, el baseline se ajusta para evitar falsos positivos
        self.base_variance = 0.95*self.base_variance + 0.05*variance
        print("Var:", variance, "| Base:", self.base_variance)
        
        # detección real - si la varianza es significativamente mayor que el baseline, consideramos que es un bostezo
        if variance > self.base_variance * 1.3:
            yawn_detected = True
        
        return frame, yawn_detected
