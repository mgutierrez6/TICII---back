# la idea es detectar el movimiento de la cabeza hacia abajo (asintiendo) como un indicador de somnolencia
class HeadNodDetector:
    def __init__(self, threshold=8, history_size=10):
        self.prev_y_smooth = None
        self.state = "UP"
        self.nod_count = 0
        self.threshold = threshold
        self.face_height_history = []
        self.history_size = history_size

    def detect(self, face):
        x, y, w, h = face
        nod_detected = False

        # Umbral adaptativo según tamaño de cara (más cerca = cara más grande)
        self.face_height_history.append(h)
        if len(self.face_height_history) > self.history_size:
            self.face_height_history.pop(0)
        avg_h = sum(self.face_height_history) / len(self.face_height_history)
        adaptive_threshold = max(6, avg_h * 0.08)

        if self.prev_y_smooth is None:
            self.prev_y_smooth = float(y)
            return False, self.nod_count

        # Suavizado correcto: mezclar nuevo valor con el suavizado anterior
        y_smooth = 0.6 * float(y) + 0.4 * self.prev_y_smooth
        delta_y = y_smooth - self.prev_y_smooth

        if delta_y > adaptive_threshold and self.state == "UP":
            self.state = "DOWN"
        elif delta_y < -adaptive_threshold and self.state == "DOWN":
            self.state = "UP"
            self.nod_count += 1
            nod_detected = True

        self.prev_y_smooth = y_smooth
        return nod_detected, self.nod_count
