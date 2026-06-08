from storage.db import get_connection
from config.config_loader import load_device_config


def insert_trip(start_time, start_lat, start_lon):
    conn = get_connection()
    try:
        cursor = conn.cursor()
        cursor.execute(
            """
            INSERT INTO trips (start_time, start_lat, start_lon, status)
            VALUES (?, ?, ?, 'A')
            """,
            (
                start_time,
                start_lat,
                start_lon
            ),
        )
        conn.commit()
        return cursor.lastrowid
    finally:
        conn.close()

def end_trip(trip_id, end_time, end_lat, end_lon, speed_sum, speed_samples, max_speed, username):
    config = load_device_config()
    conn = get_connection()
    try:
        cursor = conn.cursor()
        cursor.execute(
            """
            UPDATE trips
            SET end_time = ?, end_lat = ?, end_lon = ?, avg_speed = ?, max_speed = ?, status = 'D', username = ?, vehicle_plate = ?
            WHERE trip_id = ?
            """,
            (
                end_time,
                end_lat,
                end_lon,
                speed_sum / speed_samples if speed_samples > 0 else 0,
                max_speed,
                username,
                config["vehicle_plate"],
                trip_id
            ),
        )
        conn.commit()
    
    finally:
        conn.close()
        
def get_trip_by_id(trip_id):
    conn = get_connection()
    try:
        cursor = conn.cursor()
        cursor.execute(
            """
            SELECT * FROM trips
            WHERE trip_id = ?
            """,
            (trip_id,),
        )
        row = cursor.fetchone()
        if row is None:
            return None

        result = dict(row)
        return result
    finally:
        conn.close()
