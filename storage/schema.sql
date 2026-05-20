CREATE TABLE IF NOT EXISTS events (
    event_id INTEGER PRIMARY KEY AUTOINCREMENT,
    type TEXT NOT NULL,
    created_at TEXT NOT NULL,
    severity TEXT NOT NULL CHECK (severity IN ('L','M','H')), -- L = low, M = medium, H = high
    gps_lat REAL,
    gps_lon REAL,
    payload_json TEXT,
    sync_status TEXT NOT NULL
        CHECK (sync_status IN ('P','I','F','D')) -- P = pending, I = in progress, F = failed, D = dead
);
 
CREATE TABLE IF NOT EXISTS alerts (
    alert_id INTEGER PRIMARY KEY AUTOINCREMENT,
    type TEXT NOT NULL,
    trigger_context_json TEXT,
    created_at TEXT NOT NULL,
    status TEXT NOT NULL DEFAULT 'A' CHECK (status IN ('A','R','E')), -- A = active, R = resolved, E = escalated
    resolved_at TEXT,
    gps_lat REAL,
    gps_lon REAL,
    sync_status TEXT NOT NULL
        CHECK (sync_status IN ('P','I','F','D')) -- P = pending, I = in progress, F = failed, D = dead
);
 
CREATE TABLE IF NOT EXISTS connectivity_log (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    timestamp TEXT NOT NULL,
    ssid TEXT NOT NULL
);
 
CREATE INDEX If NOT EXISTS idx_events_timestamp ON events(created_at);
CREATE INDEX If NOT EXISTS idx_alerts_status ON alerts(status);