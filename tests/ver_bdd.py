import sqlite3

DB_PATH = "./runtime/data.db"

def tabla(titulo, query, conn):
    print(f"\n{'='*55}")
    print(f"  {titulo}")
    print(f"{'='*55}")
    rows = conn.execute(query).fetchall()
    if not rows:
        print("  (vacío)")
        return
    keys = rows[0].keys()
    print("  " + " | ".join(f"{k:<18}" for k in keys))
    print("  " + "-" * (21 * len(keys)))
    for r in rows:
        print("  " + " | ".join(f"{str(r[k]):<18}" for k in keys))

conn = sqlite3.connect(DB_PATH)
conn.row_factory = sqlite3.Row

tabla("EVENTOS",
    "SELECT * FROM events ORDER BY event_id",
    conn)

tabla("ALERTAS",
    "SELECT * FROM alerts ORDER BY alert_id",
    conn)

tabla("SYNC OUTBOX",
    "SELECT * FROM sync_outbox ORDER BY outbox_id",
    conn)
    
tabla("USERS",
    "SELECT * FROM users",
    conn)
    
tabla("TRIPS",
    "SELECT * FROM trips",
    conn)

conn.close()
