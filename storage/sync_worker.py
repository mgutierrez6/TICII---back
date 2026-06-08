import threading
import requests
from time import sleep
from connectivity.connectivity_checker import is_connected
from config.config_loader import load_device_config
from storage.services.outbox_service import (
    list_pending, mark_in_progress, mark_sent, mark_failed, now
)
from storage.services.event_service import get_event_by_id
from storage.services.alert_service import get_alert_by_id
from storage.services.trip_service import get_trip_by_id


class SyncWorker(threading.Thread):
    def __init__(self, interval=5):
        super().__init__(daemon=True)
        self.interval = interval
        self._stop_event = threading.Event()

    def run(self):
        print("[SyncWorker] Iniciado en background")
        while not self._stop_event.is_set():
            try:
                if not is_connected():
                    self._stop_event.wait(self.interval)
                    continue

                items = list_pending()

                for item in items:
                    if self._stop_event.is_set():
                        break
                    try:
                        mark_in_progress(item["outbox_id"])
                        self._send_to_cloud(item)
                        mark_sent(item["outbox_id"], sent_at=now())
                    except Exception as e:
                        print(f"[SyncWorker] Error enviando {item['outbox_id']}: {e}")
                        mark_failed(item["outbox_id"], str(e))

            except Exception as e:
                print(f"[SyncWorker] Error general: {e}")

            self._stop_event.wait(self.interval)

    def stop(self):
        self._stop_event.set()

    def _build_payload(self, item):
        """Busca la entidad completa en la BDD y arma el payload."""
        config = load_device_config()
        device_id = config.get("device_id")

        entity_type = item["entity_type"]
        entity_id   = item["entity_id"]

        if entity_type == "E":
            entity = get_event_by_id(entity_id)
            if entity is None:
                raise ValueError(f"Evento {entity_id} no encontrado en BDD")
            return {
                "device_id":   device_id,
                "entity_type": "event",
                "data":        entity,
            }

        elif entity_type == "A":
            entity = get_alert_by_id(entity_id)
            if entity is None:
                raise ValueError(f"Alerta {entity_id} no encontrada en BDD")
            return {
                "device_id":   device_id,
                "entity_type": "alert",
                "data":        entity,
            }
        
        elif entity_type == "T":
            entity = get_trip_by_id(entity_id)
            return {
                "device_id":   device_id,
                "entity_type": "trip",
                "data":        entity,
            }

        else:
            raise ValueError(f"entity_type desconocido: {entity_type}")

    def _send_to_cloud(self, item):
        config  = load_device_config()
        api_url = config.get("aws_api_url")
        api_key = config.get("aws_api_key")

        if not api_url or not api_key:
            raise RuntimeError("aws_api_url o aws_api_key no configurados")

        payload = self._build_payload(item)

        # print("[DEBUG] payload:", payload)
        # print("[DEBUG] api_key presente:", bool(api_key))
        
        response = requests.post(
            f"{api_url}/ingestData",
            json=payload,
            headers={
                "x-api-key":    api_key,
                "Content-Type": "application/json",
            },
            timeout=10,
        )
        
        # print("[DEBUG] URL:", f"{api_url}/ingestData")
        # print("[DEBUG] status:", response.status_code)
        # print("[DEBUG] text:", response.text)

        if response.status_code not in (200, 201):
            raise RuntimeError(
                f"HTTP {response.status_code}: {response.text[:200]}"
            )

        print(
            f"[SyncWorker] Enviado: {item['entity_type']} "
            f"id={item['entity_id']} → HTTP {response.status_code}"
        )
