"""
test_db.py — prueba la BDD local sin Raspi, sin venv, sin cámara.

Corre con Python puro:
    python test_db.py

Crea un archivo fatigue_test.db en la misma carpeta.
Al final imprime un resumen de todo lo que guardó.
"""

import sqlite3
import json
import time
import random
from datetime import datetime, timezone
from pathlib import Path

# ── Configuración ──────────────────────────────────────────────────────────────

DB_PATH = Path(__file__).parent / "fatigue_test.db"

SCHEMA = """
CREATE TABLE IF NOT EXISTS events (
    event_id     INTEGER PRIMARY KEY AUTOINCREMENT,
    type         TEXT NOT NULL,
    created_at   TEXT NOT NULL,
    severity     TEXT NOT NULL CHECK (severity IN ('L','M','H')),
    gps_lat      REAL,
    gps_lon      REAL,
    payload_json TEXT,
    sync_status  TEXT NOT NULL CHECK (sync_status IN ('P','I','F','D'))
);

CREATE TABLE IF NOT EXISTS alerts (
    alert_id             INTEGER PRIMARY KEY AUTOINCREMENT,
    type                 TEXT NOT NULL,
    trigger_context_json TEXT,
    created_at           TEXT NOT NULL,
    status               TEXT NOT NULL DEFAULT 'A' CHECK (status IN ('A','R','E')),
    resolved_at          TEXT,
    gps_lat              REAL,
    gps_lon              REAL,
    sync_status          TEXT NOT NULL CHECK (sync_status IN ('P','I','F','D'))
);

CREATE TABLE IF NOT EXISTS sync_outbox (
    outbox_id     INTEGER PRIMARY KEY AUTOINCREMENT,
    entity_type   TEXT NOT NULL CHECK (entity_type IN ('E','A')),
    entity_id     INTEGER NOT NULL,
    status        TEXT NOT NULL DEFAULT 'P' CHECK (status IN ('P','I','S','F')),
    attempt_count INTEGER NOT NULL DEFAULT 0,
    last_error    TEXT,
    created_at    TEXT NOT NULL,
    sent_at       TEXT
);

CREATE INDEX IF NOT EXISTS idx_events_timestamp ON events(created_at);
CREATE INDEX IF NOT EXISTS idx_alerts_status    ON alerts(status);
CREATE INDEX IF NOT EXISTS idx_outbox_status    ON sync_outbox(status);
"""

# ── Helpers ────────────────────────────────────────────────────────────────────

def now():
    return datetime.now(timezone.utc).isoformat()

def get_conn():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    return conn

def init_db():
    conn = get_conn()
    conn.executescript(SCHEMA)
    conn.commit()
    conn.close()
    print(f"[DB] Inicializada en {DB_PATH}\n")

# ── Operaciones (espejo de tus services reales) ────────────────────────────────

def insert_event(type, severity="L", payload=None, gps_lat=None, gps_lon=None):
    conn = get_conn()
    try:
        cur = conn.cursor()
        cur.execute(
            """
            INSERT INTO events (type, created_at, severity, gps_lat, gps_lon, payload_json, sync_status)
            VALUES (?, ?, ?, ?, ?, ?, 'P')
            """,
            (type, now(), severity,
             gps_lat, gps_lon,
             json.dumps(payload) if payload else None),
        )
        conn.commit()
        return cur.lastrowid
    finally:
        conn.close()

def insert_alert(type, trigger_context=None):
    conn = get_conn()
    try:
        cur = conn.cursor()
        cur.execute(
            """
            INSERT INTO alerts (type, trigger_context_json, created_at, status, sync_status)
            VALUES (?, ?, ?, 'A', 'P')
            """,
            (type, json.dumps(trigger_context) if trigger_context else None, now()),
        )
        conn.commit()
        return cur.lastrowid
    finally:
        conn.close()

def enqueue(entity_type, entity_id):
    conn = get_conn()
    try:
        conn.execute(
            """
            INSERT INTO sync_outbox (entity_type, entity_id, status, created_at)
            VALUES (?, ?, 'P', ?)
            """,
            (entity_type, entity_id, now()),
        )
        conn.commit()
    finally:
        conn.close()

def handle_event(e_or_a, type, payload=None, severity="L"):
    """Espejo simplificado de tu outbox_service.handle_event"""
    if e_or_a == "E":
        eid = insert_event(type, severity=severity, payload=payload)
        enqueue("E", eid)
        print(f"  [outbox] Evento '{type}' guardado → event_id={eid}")
        return eid
    elif e_or_a == "A":
        aid = insert_alert(type, trigger_context=payload)
        enqueue("A", aid)
        print(f"  [outbox] Alerta '{type}' guardada → alert_id={aid}")
        return aid

def mark_sent(outbox_id):
    conn = get_conn()
    try:
        conn.execute(
            "UPDATE sync_outbox SET status='S', sent_at=? WHERE outbox_id=?",
            (now(), outbox_id),
        )
        conn.commit()
    finally:
        conn.close()

def mark_failed(outbox_id, error):
    conn = get_conn()
    try:
        conn.execute(
            """UPDATE sync_outbox
               SET status='F', attempt_count=attempt_count+1, last_error=?
               WHERE outbox_id=?""",
            (error, outbox_id),
        )
        conn.commit()
    finally:
        conn.close()

# ── Simulación ─────────────────────────────────────────────────────────────────

class FakeScoreEngine:
    """
    Simula el FatigueScoreEngine sin importar nada del proyecto.
    Genera señales aleatorias con probabilidades realistas.
    """
    LEVELS = [
        (30,  "NORMAL"),
        (55,  "ATENCION"),
        (75,  "FATIGADO"),
        (90,  "MUY_FATIGADO"),
        (101, "CRITICO"),
    ]

    def __init__(self):
        self.score   = 0.0
        self._asleep = False
        self._last_yawn = False
        self._last_nod  = False

    def tick(self):
        """Un tick = un frame simulado. Devuelve lista de eventos igual que el real."""
        events = []

        yawn         = random.random() < 0.04   # 4% por frame
        eyes_closed  = random.random() < 0.08
        closed_frames = random.randint(25, 35) if eyes_closed else 0
        nod          = random.random() < 0.03

        # Asleep
        asleep_now = closed_frames >= 20
        if asleep_now and not self._asleep:
            events.append("ASLEEP_START")
            self.score = min(100, self.score + 10)
        elif not asleep_now and self._asleep:
            events.append("ASLEEP_END")
        self._asleep = asleep_now

        if yawn and not self._last_yawn:
            events.append("YAWN")
            self.score = min(100, self.score + 5)
        if nod and not self._last_nod:
            events.append("NOD")
            self.score = min(100, self.score + 3)

        self._last_yawn = yawn
        self._last_nod  = nod
        self.score = max(0, self.score - 0.3)  # decay

        return events, closed_frames

    @property
    def level(self):
        for threshold, label in self.LEVELS:
            if self.score < threshold:
                return label
        return "CRITICO"


def simulate(n_frames=150, fps_delay=0.05):
    """
    Simula n_frames frames del sistema principal.
    fps_delay=0 para correr instantáneo, >0 para verlo en tiempo real.
    """
    print("=" * 55)
    print("  SIMULACIÓN DE SESIÓN DE CONDUCCIÓN")
    print(f"  {n_frames} frames  |  delay={fps_delay}s por frame")
    print("=" * 55)

    engine = FakeScoreEngine()
    last_alarm_time = 0
    ALARM_INTERVALS = {
        "ATENCION": 30, "FATIGADO": 20,
        "MUY_FATIGADO": 10, "CRITICO": 5,
    }

    for frame in range(n_frames):
        events, closed_frames = engine.tick()

        # ── Eventos de detección ──
        for event in events:
            sev = "H" if "ASLEEP" in event else "M" if event in ("YAWN","NOD") else "L"
            handle_event("E", event,
                         payload={"closed_frames": closed_frames} if "ASLEEP" in event else None,
                         severity=sev)

        # ── Lógica de alarmas (espejo de AlarmScheduler) ──
        asleep = "ASLEEP_START" in events
        t = time.time()

        if asleep and t - last_alarm_time >= 4:
            handle_event("A", "ASLEEP_ALARM",
                         payload={"reason": "ASLEEP", "frame": frame})
            last_alarm_time = t

        elif not asleep:
            interval = ALARM_INTERVALS.get(engine.level)
            if interval and t - last_alarm_time >= interval:
                handle_event("A", f"{engine.level}_ALARM",
                             payload={"level": engine.level, "score": round(engine.score, 1)})
                last_alarm_time = t

        # ── Detección de teléfono ocasional ──
        if random.random() < 0.01:
            handle_event("E", "PHONE_DETECTED", severity="H",
                         payload={"frame": frame})
            handle_event("A", "PHONE_ALARM",
                         payload={"frame": frame})

        if fps_delay:
            time.sleep(fps_delay)

    print(f"\n  Score final: {engine.score:.1f} | Nivel: {engine.level}")
    print("=" * 55)


def simulate_sync():
    """
    Simula el SyncWorker: toma los pendientes del outbox
    y los marca como enviados (o falla algunos al azar).
    """
    print("\n── Simulando SyncWorker ──")
    conn = get_conn()
    rows = conn.execute(
        "SELECT * FROM sync_outbox WHERE status='P' LIMIT 50"
    ).fetchall()
    conn.close()

    sent = failed = 0
    for row in rows:
        if random.random() < 0.15:   # 15% falla de red
            mark_failed(row["outbox_id"], "Simulated network timeout")
            failed += 1
        else:
            mark_sent(row["outbox_id"])
            sent += 1

    print(f"  Enviados: {sent}  |  Fallidos: {failed}")


# ── Reporte final ──────────────────────────────────────────────────────────────

def print_report():
    conn = get_conn()

    print("\n" + "=" * 55)
    print("  REPORTE DE LA BDD")
    print("=" * 55)

    # Eventos por tipo
    rows = conn.execute(
        "SELECT type, severity, COUNT(*) as n FROM events GROUP BY type, severity ORDER BY n DESC"
    ).fetchall()
    print(f"\n  EVENTOS ({sum(r['n'] for r in rows)} total)")
    print(f"  {'Tipo':<22} {'Sev':>4} {'Count':>6}")
    print(f"  {'-'*22} {'-'*4} {'-'*6}")
    for r in rows:
        print(f"  {r['type']:<22} {r['severity']:>4} {r['n']:>6}")

    # Alertas por tipo y estado
    rows = conn.execute(
        "SELECT type, status, COUNT(*) as n FROM alerts GROUP BY type, status ORDER BY n DESC"
    ).fetchall()
    print(f"\n  ALERTAS ({sum(r['n'] for r in rows)} total)")
    print(f"  {'Tipo':<22} {'Estado':>6} {'Count':>6}")
    print(f"  {'-'*22} {'-'*6} {'-'*6}")
    for r in rows:
        print(f"  {r['type']:<22} {r['status']:>6} {r['n']:>6}")

    # Estado del outbox
    rows = conn.execute(
        "SELECT status, COUNT(*) as n FROM sync_outbox GROUP BY status"
    ).fetchall()
    labels = {"P": "Pendiente", "I": "En progreso", "S": "Enviado", "F": "Fallido"}
    print(f"\n  SYNC OUTBOX")
    print(f"  {'Estado':<12} {'Count':>6}")
    print(f"  {'-'*12} {'-'*6}")
    for r in rows:
        print(f"  {labels.get(r['status'], r['status']):<12} {r['n']:>6}")

    # Últimos 5 eventos
    rows = conn.execute(
        "SELECT type, severity, created_at FROM events ORDER BY event_id DESC LIMIT 5"
    ).fetchall()
    print(f"\n  ÚLTIMOS 5 EVENTOS")
    for r in rows:
        ts = r["created_at"][11:19]  # solo HH:MM:SS
        print(f"  [{ts}] {r['type']:<22} sev={r['severity']}")

    conn.close()
    print("\n" + "=" * 55)
    print(f"  Archivo BDD: {DB_PATH}")
    print("=" * 55 + "\n")


# ── Entry point ────────────────────────────────────────────────────────────────

if __name__ == "__main__":
    # Borrar BDD anterior si existe (para empezar limpio)
    if DB_PATH.exists():
        DB_PATH.unlink()
        print(f"[DB] BDD anterior borrada\n")

    init_db()
    simulate(n_frames=150, fps_delay=0)   # fps_delay=0 → corre instantáneo
    simulate_sync()
    print_report()