import threading
import time

try:
    import pygame
    PYGAME_AVAILABLE = True
except ImportError:
    PYGAME_AVAILABLE = False

try:
    import subprocess
    SUBPROCESS_AVAILABLE = True
except ImportError:
    SUBPROCESS_AVAILABLE = False

class Alarm:
    def __init__(self, sound_file=None, frequency=880, duration=1.0):
        self.sound_file = sound_file
        self.frequency = frequency
        self.duration = duration
        self.is_playing = False
        self._thread = None

        if PYGAME_AVAILABLE:
            pygame.mixer.init(frequency=44100, size=-16, channels=1, buffer=512)

    def _play_beep_pygame(self):
        import numpy as np
        sample_rate = 44100
        t = np.linspace(0, self.duration, int(sample_rate * self.duration))
        wave = (np.sin(2 * np.pi * self.frequency * t) * 32767).astype(np.int16)
        sound = pygame.sndarray.make_sound(wave)
        while self.is_playing:
            sound.play()
            time.sleep(self.duration + 0.1)

    def _play_beep_subprocess(self):
        # Funciona en Raspberry Pi con el speaker integrado
        while self.is_playing:
            subprocess.run(
                ['python3', '-c',
                 f'import os; os.system("aplay -q -t raw -r 8000 -e signed -b 16 /dev/urandom 2>/dev/null")'],
                timeout=1, capture_output=True
            )
            # Alternativa simple con beep del sistema
            subprocess.run(['beep', '-f', str(self.frequency), '-l', '500'],
                           capture_output=True, timeout=2)
            time.sleep(0.7)

    def _play_system(self):
        """Fallback: genera tono con sox si está disponible"""
        while self.is_playing:
            subprocess.run(
                ['play', '-n', 'synth', str(self.duration),
                 'sine', str(self.frequency)],
                capture_output=True, timeout=3
            )
            time.sleep(0.2)

    def start(self):
        if self.is_playing:
            return
        self.is_playing = True
        if PYGAME_AVAILABLE:
            self._thread = threading.Thread(target=self._play_beep_pygame, daemon=True)
        elif SUBPROCESS_AVAILABLE:
            self._thread = threading.Thread(target=self._play_system, daemon=True)
        if self._thread:
            self._thread.start()

    def stop(self):
        self.is_playing = False
        if self._thread:
            self._thread.join(timeout=2)

    def trigger_once(self):
        """Suena una vez sin loop"""
        if PYGAME_AVAILABLE:
            import numpy as np
            sample_rate = 44100
            t = np.linspace(0, 0.8, int(sample_rate * 0.8))
            wave = (np.sin(2 * np.pi * self.frequency * t) * 32767).astype(np.int16)
            sound = pygame.sndarray.make_sound(wave)
            sound.play()
