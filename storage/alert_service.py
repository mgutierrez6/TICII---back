import json
from storage.db import get_connection


def insert_alert(alert_type, trigger_mode, created_at, trigger_context=None, status="A"):
    conn = get_connection()
    try:
        cursor = conn.cursor()
        cursor.execute(
            """
            INSERT INTO alerts (alert_type, trigger_mode, trigger_context_json, status, created_at, resolved_at)
            VALUES (?, ?, ?, ?, ?, ?)
            """,
            (
                alert_type,
                trigger_mode,
                json.dumps(trigger_context) if trigger_context is not None else None,
                status,
                created_at,
                None,
            ),
        )
        conn.commit()
        return cursor.lastrowid
    finally:
        conn.close()


def resolve_alert(alert_id, resolved_at, status="R"):
    conn = get_connection()
    try:
        cursor = conn.cursor()
        cursor.execute(
            """
            UPDATE alerts
            SET status = ?, resolved_at = ?
            WHERE alert_id = ?
            """,
            (status, resolved_at, alert_id),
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