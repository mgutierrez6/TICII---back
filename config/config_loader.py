import yaml
import requests
from pathlib import Path

CONFIG_PATH = Path("config/device.yaml")

def load_device_config():
    with open(CONFIG_PATH, "r", encoding="utf-8") as f:
        return yaml.safe_load(f)

def save_device_config(config):
    with open(CONFIG_PATH, "w", encoding="utf-8") as f:
        yaml.safe_dump(config, f, sort_keys=False, allow_unicode=True)
    
    payload = {
        "device_id": config.get("device_id"),
        "vehicle_plate": config.get("vehicle_plate"),
        "configured": config.get("configured"),
        "installed_at": config.get("installed_at"),
    }
    print("[CONFIG] Enviando config a AWS:", payload)
    response = requests.get(config.get("aws_api2"), params=payload, timeout=5)

    if response.status_code not in [200, 201]:
        print("[CONFIG] Error enviando config a AWS:", response.status_code, response.text)
        return False

    print("[CONFIG] Config enviada a AWS")
    return True
