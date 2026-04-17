from threading import Lock

class SystemState:
    def __init__(self):
        self.lock = Lock()
        self.configuration_requested = False
        self.configuration_running = False

    def request_configuration(self):
        with self.lock:
            if self.configuration_running:
                print("Configuración ya en progreso")
                return False
            self.configuration_requested = True
            print("Configuración solicitada")
            return True

    def start_configuration(self):
        with self.lock:
            if not self.configuration_requested or self.configuration_running:
                return False
            self.configuration_requested = False
            self.configuration_running = True
            print("Iniciando configuración")
            return True

    def finish_configuration(self):
        with self.lock:
            self.configuration_running = False
            print("Configuración finalizada")

    def is_configuration_requested(self):
        with self.lock:
            return self.configuration_requested

    def is_configuration_running(self):
        with self.lock:
            return self.configuration_running