from datetime import datetime, timezone
from storage.db import get_connection
from config.config_loader import load_device_config
from storage.services.event_service import insert_event
from storage.services.alert_service import insert_alert, get_active_alert
from storage.services.trip_service import end_trip, insert_trip
 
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
def handle_event(e_or_a, trip_id, type, payload=None, severity=None, gps_lat=None, gps_lon=None):
    config = load_device_config()
 
    if e_or_a == "A":
        active_alert = get_active_alert()
        if active_alert is not None and active_alert["type"] == type:
            print(f"Alerta '{type}' ya activa, no se crea una nueva")
            return active_alert["alert_id"]
 
        id = insert_alert(
            trip_id=trip_id,
            type=type,
            created_at=now(),
            trigger_context=payload,
            gps_lat=gps_lat,
            gps_lon=gps_lon,
        )
 
        enqueue(entity_type="A", entity_id=id, created_at=now())
        print(f"Alerta '{type}' encolada para sync con ID {id}")
 
        return id
   
    elif e_or_a == "E":
        id = insert_event(
            trip_id=trip_id,
            type=type,
            severity=severity,
            created_at=now(),
            payload=payload,
            gps_lat=gps_lat,
            gps_lon=gps_lon,
        )
 
        enqueue(entity_type="E", entity_id=id, created_at=now())
        print(f"Evento {type} '{id}' encolado para sync")
 
        return id
   
    else:
        raise ValueError("Tipo desconocido, debe ser 'E' para evento o 'A' para alerta")
    
def handle_new_trip(trip_data):
    trip_id = insert_trip(
        start_time=trip_data["start_time"],
        start_lat=trip_data["start_lat"],
        start_lon=trip_data["start_lon"]
    )
    enqueue(entity_type="T", entity_id=trip_id, created_at=now())
    print(f"Trip '{trip_id}' encolado para sync")
    return trip_id

def handle_trip(trip_data):
    end_trip(
        start_time = trip_data["start_time"],
        end_time = trip_data["end_time"],
        end_lat = trip_data["end_lat"],
        end_lon = trip_data["end_lon"],
        speed_sum = trip_data["speed_sum"],
        speed_samples = trip_data["speed_samples"],
        max_speed = trip_data["max_speed"],
        username = trip_data["username"]
    )
    enqueue(entity_type="T", entity_id=trip_data["trip_id"], created_at=now())
    print(f"Trip '{trip_data['trip_id']}' encolado para sync")
 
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
