from storage.db import get_connection

def get_user(username):
    conn = get_connection()
    try:
        cursor = conn.cursor()
        cursor.execute(
            """
            SELECT * FROM users WHERE username = ?
            """,
            (username,)
        )
        return cursor.fetchone()
    finally:
        conn.close()

def get_all_users():
    conn = get_connection()
    try:
        cursor = conn.cursor()
        cursor.execute(
            """
            SELECT * FROM users
            """
        )
        return cursor.fetchall()
    finally:
        conn.close()

def get_all_networks():
    conn = get_connection()
    try:
        cursor = conn.cursor()
        cursor.execute(
            """
            SELECT hotspot_ssid, hotspot_password FROM users
            """
        )
        return cursor.fetchall()
    finally:
        conn.close()

def add_user(username, hotspot_ssid, hotspot_password):
    conn = get_connection()
    try:
        cursor = conn.cursor()

        cursor.execute(
            """
            SELECT * FROM users WHERE username = ?
            """,
            (username,)
        )
        if cursor.fetchone() is not None:
            cursor.execute(
                """
                UPDATE users
                SET hotspot_ssid = ?, hotspot_password = ?
                WHERE username = ?
                """,
                (hotspot_ssid, hotspot_password, username)
            )
            conn.commit()
            return True

        cursor.execute(
            """
            INSERT INTO users (username, hotspot_ssid, hotspot_password)
            VALUES (?, ?, ?)
            """,
            (username, hotspot_ssid, hotspot_password)
        )
        conn.commit()
        return True
    finally:
        conn.close()
    
            