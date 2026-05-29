import yaml
import requests
from pathlib import Path
API_URL = "https://aibxx03q32.execute-api.us-east-2.amazonaws.com/default/ingestConfig"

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
        "username": config.get("user", {}).get("username"),
        "configured": config.get("configured"),
        "installed_at": config.get("installed_at"),
    }

    response = requests.post(API_URL, json=payload, timeout=5)

    if response.status_code not in [200, 201]:
        print("[CONFIG] Error enviando config a AWS:", response.status_code, response.text)
        return False

    print("[CONFIG] Config enviada a AWS")
    return True