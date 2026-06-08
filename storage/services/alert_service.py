import json
from storage.db import get_connection


def insert_alert(trip_id, type, created_at, trigger_context=None, status="A", gps_lat=None, gps_lon=None):
    conn = get_connection()
    try:
        print(gps_lat)
        cursor = conn.cursor()
        cursor.execute(
            """
            INSERT INTO alerts (trip_id, type, trigger_context_json, created_at, status, resolved_at, gps_lat, gps_lon, sync_status)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                trip_id,
                type,
                json.dumps(trigger_context) if trigger_context is not None else None,
                created_at,
                status,
                None,
                gps_lat,
                gps_lon,
                "P",
            ),
        )
        conn.commit()
        return cursor.lastrowid
    finally:
        conn.close()

def resolve_alert(alert_id, resolved_at):
    conn = get_connection()
    try:
        cursor = conn.cursor()
        cursor.execute(
            """
            UPDATE alerts
            SET status = ?, resolved_at = ?
            WHERE alert_id = ?
            """,
            ("R", resolved_at, alert_id),
        )
        conn.commit()
    finally:
        conn.close()

def escalate_alert(alert_id, resolved_at):
    conn = get_connection()
    try:
        cursor = conn.cursor()
        cursor.execute(
            """
            UPDATE alerts
            SET status = ?, resolved_at = ?
            WHERE alert_id = ?
            """,
            ("E", resolved_at, alert_id),
        )
        conn.commit()
    finally:
        conn.close()

def get_active_alert():
    conn = get_connection()
    try:
        cursor = conn.cursor()
        cursor.execute(
            """
            SELECT * FROM alerts
            WHERE status = 'A'
            ORDER BY created_at DESC
            LIMIT 1
            """
        )
        row = cursor.fetchone()
        if row is None:
            return None

        result = dict(row)
        if result.get("trigger_context_json"):
            result["trigger_context_json"] = json.loads(result["trigger_context_json"])
        return result
    finally:
        conn.close()

def get_alert_by_id(alert_id):
    conn = get_connection()
    try:
        cursor = conn.cursor()
        cursor.execute(
            """
            SELECT * FROM alerts
            WHERE alert_id = ?
            """,
            (alert_id,),
        )
        row = cursor.fetchone()
        if row is None:
            return None

        result = dict(row)
        if result.get("trigger_context_json"):
            result["trigger_context_json"] = json.loads(result["trigger_context_json"])
        return result
    finally:
        conn.close()
