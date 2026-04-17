from datetime import datetime, timezone
from storage.db import get_connection
from config.config_loader import load_device_config
from storage.services.event_service import insert_event
from storage.services.alert_service import insert_alert, get_active_alert

def now():
    return datetime.now(timezone.utc).isoformat()

def enqueue(entity_type, entity_id, created_at, status="P"):
    conn = get_connection()
    try:
        cursor = conn.cursor()
        cursor.execute(
            """
            INSERT INTO sync_outbox (entity_type, entity_id, status, attempt_count, last_error, created_at, sent_at)
            VALUES (?, ?, ?, 0, NULL, ?, NULL)
            """,
            (entity_type, entity_id, status, created_at),
        )
        conn.commit()
        return cursor.lastrowid
    finally:
        conn.close()

# Funciones de suba de Eventos y Alertas

def handle_event(event_type, payload=None, severity=None, gps_lat=None, gps_lon=None):
    config = load_device_config()

    event_id = insert_event(
        event_type=event_type,
        severity=severity,
        timestamp=now(),
        payload=payload,
        gps_lat=gps_lat,
        gps_lon=gps_lon,
    )

    if config["configured"]:
        enqueue(entity_type="E", entity_id=event_id, created_at=now())
        print(f"Evento {event_type} '{event_id}' encolado")
    else:
        print("Dispositivo no configurado")

    return event_id


def handle_alert(alert_type, trigger_mode, trigger_context=None):
    config = load_device_config()

    active_alert = get_active_alert()
    if active_alert is not None:
        return active_alert["alert_id"]

    alert_id = insert_alert(
        alert_type=alert_type,
        trigger_mode=trigger_mode,
        created_at=now(),
        trigger_context=trigger_context,
        status="A",
    )

    if config["configured"]:
        enqueue(entity_type="A", entity_id=alert_id, created_at=now())
        print(f"Alerta {alert_type} '{alert_id}' encolada")
    else:
        print("Dispositivo no configurado")

    return alert_id

# Funciones de Estado

def list_pending(limit=10):
    conn = get_connection()
    try:
        cursor = conn.cursor()
        cursor.execute(
            """
            SELECT * FROM sync_outbox
            WHERE status IN ('P', 'F')
            ORDER BY created_at ASC
            LIMIT ?
            """,
            (limit,),
        )
        rows = cursor.fetchall()
        return [dict(row) for row in rows]
    finally:
        conn.close()


def mark_in_progress(outbox_id):
    conn = get_connection()
    try:
        cursor = conn.cursor()
        cursor.execute(
            """
            UPDATE sync_outbox
            SET status = 'I'
            WHERE outbox_id = ?
            """,
            (outbox_id,),
        )
        conn.commit()
    finally:
        conn.close()


def mark_sent(outbox_id, sent_at):
    conn = get_connection()
    try:
        cursor = conn.cursor()
        cursor.execute(
            """
            UPDATE sync_outbox
            SET status = 'S', sent_at = ?, last_error = NULL
            WHERE outbox_id = ?
            """,
            (sent_at, outbox_id),
        )
        conn.commit()
    finally:
        conn.close()


def mark_failed(outbox_id, last_error):
    conn = get_connection()
    try:
        cursor = conn.cursor()
        cursor.execute(
            """
            UPDATE sync_outbox
            SET status = 'F',
                attempt_count = attempt_count + 1,
                last_error = ?
            WHERE outbox_id = ?
            """,
            (last_error, outbox_id),
        )
        conn.commit()
    finally:
        conn.close()