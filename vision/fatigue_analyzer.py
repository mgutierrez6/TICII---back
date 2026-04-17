import time

class FatigueAnalyzer:
    def __init__(self):
        self.yawn_count = 0
        self.blink_count = 0
        self.last_reset = time.time()

        self.prev_eyes_closed = False

    def update(self, yawn, eyes_closed, closed_frames, nod, mouth_open):
        events = []

        # -------- PARPADEO --------
        if eyes_closed and not self.prev_eyes_closed:
            self.blink_count += 1

        self.prev_eyes_closed = eyes_closed

        # -------- BOSTEZO --------
        if yawn:
            self.yawn_count += 1
            events.append("YAWN")
            
        if mouth_open:
            closed_frames = max(0, closed_frames - 3) # relajamos el contador un poco para que no nos diga que estamos dormidas

        # -------- DORMIDA --------
        if closed_frames > 40 and not mouth_open:
            events.append("DROWSY")

        # -------- CABECEO --------
        if nod:
            events.append("HEAD_NOD")

        # -------- VENTANA DE TIEMPO --------
        now = time.time()
        if now - self.last_reset > 10:

            if self.yawn_count >= 3:
                events.append("FATIGUE_YAWN")

            if self.blink_count >= 15:
                events.append("FATIGUE_BLINK")

            # reset
            self.yawn_count = 0
            self.blink_count = 0
            self.last_reset = now

        return events
