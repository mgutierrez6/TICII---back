from connectivity import is_connected
from storage.services.outbox_service import list_pending, send_to_cloud
from time import sleep

while True:
    if not is_connected():
        sleep(5)
        continue

    items = list_pending()

    for item in items:
        send_to_cloud(item)

    sleep(2)