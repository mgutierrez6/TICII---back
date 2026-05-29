-- schema.sql
CREATE TABLE IF NOT EXISTS events (
    event_id INTEGER PRIMARY KEY AUTOINCREMENT,
    type TEXT NOT NULL,
    created_at TEXT NOT NULL,
    severity TEXT NOT NULL CHECK (severity IN ('L','M','H')), -- L = low, M = medium, H = high
    gps_lat REAL,
    gps_lon REAL,
    payload_json TEXT,
    sync_status TEXT NOT NULL
        CHECK (sync_status IN ('P','I','F','D')), -- P = pending, I = in progress, F = failed, D = dead
    trip_id INTEGER,
    FOREIGN KEY (trip_id) REFERENCES trips(trip_id)
);
 
CREATE TABLE IF NOT EXISTS alerts (
    alert_id INTEGER PRIMARY KEY AUTOINCREMENT,
    type TEXT NOT NULL,
    trigger_context_json TEXT,
    created_at TEXT NOT NULL,
    status        TEXT NOT NULL DEFAULT 'A' CHECK (status IN ('A','R','E')), -- A = active, R = resolved, E = escalated
    resolved_at TEXT,
    gps_lat     REAL,
    gps_lon     REAL,
    sync_status TEXT NOT NULL
        CHECK (sync_status IN ('P','I','F','D')), -- P = pending, I = in progress, F = failed, D = dead
    trip_id INTEGER,
    FOREIGN KEY (trip_id) REFERENCES trips(trip_id)
);
 
CREATE TABLE IF NOT EXISTS connectivity_log (
    id INTEGER  PRIMARY KEY AUTOINCREMENT,
    timestamp   TEXT NOT NULL,
    ssid TEXT   NOT NULL
);

CREATE TABLE IF NOT EXISTS sync_outbox (
    outbox_id     INTEGER PRIMARY KEY AUTOINCREMENT,
    entity_type   TEXT NOT NULL CHECK (entity_type IN ('E', 'A')),
    entity_id     INTEGER NOT NULL,
    status        TEXT NOT NULL DEFAULT 'P'
                  CHECK (status IN ('P','I','S','F')),
                  -- P=pending, I=in_progress, S=sent, F=failed
    attempt_count INTEGER NOT NULL DEFAULT 0,
    last_error    TEXT,
    created_at    TEXT NOT NULL,
    sent_at       TEXT
);

CREATE TABLE IF NOT EXISTS users (
    username            TEXT PRIMARY KEY,
    hotspot_ssid        TEXT,
    hotspot_password    TEXT
);

CREATE TABLE IF NOT EXISTS trips (
    trip_id INTEGER PRIMARY KEY AUTOINCREMENT,
    status TEXT NOT NULL CHECK (status IN ('A', 'D')), -- A = active, D = done
    username TEXT,
    start_time TEXT NOT NULL,
    end_time TEXT,
    start_lat float,
    start_lon float,
    end_lat float,
    end_lon float,
    avg_speed float,
    max_speed float
);

CREATE TABLE IF NOT EXISTS trips (
    trip_id INTEGER PRIMARY KEY AUTOINCREMENT,
    status TEXT NOT NULL CHECK (status IN ('A', 'D')), -- A = active, D = done
    username TEXT,
    start_time TEXT NOT NULL,
    end_time TEXT NOT ,
    start_lat float,
    start_lon float,
    end_lat float,
    end_lon float,
    avg_speed float,
    max_speed float
)

CREATE INDEX IF NOT EXISTS idx_outbox_status ON sync_outbox(status);
CREATE INDEX If NOT EXISTS idx_events_timestamp ON events(created_at);
CREATE INDEX If NOT EXISTS idx_alerts_status ON alerts(status);
