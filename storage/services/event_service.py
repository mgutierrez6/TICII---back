import json
from storage.db import get_connection
 
def insert_event(trip_id, type, created_at, payload, severity, gps_lat, gps_lon):
    conn = get_connection()
    try:
        cursor = conn.cursor()
        cursor.execute(
            """
            INSERT INTO events (trip_id, type, severity, created_at, payload_json, gps_lat, gps_lon, sync_status)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                trip_id,
                type,
                severity or "L",      # default bajo si no se especifica
                created_at,
                json.dumps(payload) if payload is not None else None,
                gps_lat,
                gps_lon,
                "P",                  # pending sync por defecto
            ),
        )
        conn.commit()
        return cursor.lastrowid
    finally:
        conn.close()
 
def get_event_by_id(event_id):
    conn = get_connection()
    try:
        cursor = conn.cursor()
        cursor.execute(
            """
            SELECT * FROM events
            WHERE event_id = ?
            """,
            (event_id,),
        )
        row = cursor.fetchone()
        if row is None:
            return None
 
        result = dict(row)
        if result.get("payload_json"):
            result["payload_json"] = json.loads(result["payload_json"])
        return result
    finally:
        conn.close()
 
 
def list_recent_events(limit=20):
    conn = get_connection()
    try:
        cursor = conn.cursor()
        cursor.execute(
            """
            SELECT * FROM events
            ORDER BY created_at DESC
            LIMIT ?
            """,
            (limit,),
        )
        rows = cursor.fetchall()
 
        results = []
        for row in rows:
            item = dict(row)
            if item.get("payload_json"):
                item["payload_json"] = json.loads(item["payload_json"])
            results.append(item)
 
        return results
    finally:
        conn.close()
