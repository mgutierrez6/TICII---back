from storage.db import get_connection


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

def end_trip(start_time, end_time, end_lat, end_lon, speed_sum, speed_samples, max_speed, username):
    conn = get_connection()
    try:
        cursor = conn.cursor()
        cursor.execute(
            """
            UPDATE trips
            SET end_time = ?, end_lat = ?, end_lon = ?, avg_speed = ?, max_speed = ?, status = 'D', username = ?
            WHERE start_time = ?
            """,
            (
                end_time,
                end_lat,
                end_lon,
                speed_sum / speed_samples if speed_samples > 0 else 0,
                max_speed,
                start_time,
                username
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
