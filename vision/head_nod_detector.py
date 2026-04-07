# la idea es detectar el movimiento de la cabeza hacia abajo (asintiendo) como un indicador de somnolencia
class HeadNodDetector:
    def __init__(self):
        self.prev_y = None
        self.state = "UP"
        self.nod_count = 0

    def detect(self, face):
        x, y, w, h = face

        nod_detected = False

        if self.prev_y is None:
            self.prev_y = y
            return False, self.nod_count

        # suavizado para evitar ruido - el valor actual es una combinación del valor detectado y el valor anterior
        # el 0.7 y 0.3 se eligen para dar mas peso al valor actual pero mantener algo de influencia del valor anterior
        y_smooth = 0.7 * y + 0.3 * self.prev_y

        delta_y = y_smooth - self.prev_y

        threshold = 10

        if delta_y > threshold and self.state == "UP":
            self.state = "DOWN"

        elif delta_y < -threshold and self.state == "DOWN":
            self.state = "UP"
            self.nod_count += 1
            nod_detected = True

        # actualizamos el valor anterior con el valor suavizado para la próxima detección
        self.prev_y = y_smooth

        return nod_detected, self.nod_count