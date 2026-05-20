from connectivity import is_connected
from storage.services.outbox_service import list_pending,mark_in_progress,mark_sent,mark_failed,now
from time import sleep
 
class SyncWorker:
    def __init__(self):
        pass
 
    def start(self):
         while True:
            if not is_connected():
                sleep(5)
                continue
 
            items = list_pending()
 
            for item in items:
                try:
                    mark_in_progress(item["outbox_id"])
                    self._send_to_cloud(item)
                    mark_sent(item["outbox_id"], sent_at=now())
 
                except Exception as e:
                    mark_failed(item["outbox_id"], str(e))
 
            sleep(2)
 
    def _send_to_cloud(self, item):
        # x ahora simulamos que se manda bien
        print(f"Enviando {item['entity_type']} '{item['entity_id']}' al servidor...")
        sleep(1)