CREATE TABLE IF NOT EXISTS events (
    event_id INTEGER PRIMARY KEY AUTOINCREMENT,
    event_type TEXT NOT NULL,
    severity TEXT CHECK (severity IN ('L','M','H','C')), -- L = low, M = medium, H = high, C = critical
    timestamp TEXT NOT NULL,
    payload_json TEXT,
    gps_lat REAL,
    gps_lon REAL
);

CREATE TABLE IF NOT EXISTS alerts (
    alert_id INTEGER PRIMARY KEY AUTOINCREMENT,
    alert_type TEXT NOT NULL,
    trigger_mode TEXT NOT NULL,
    trigger_context_json TEXT,
    status TEXT NOT NULL DEFAULT 'A'
        CHECK (status IN ('A','R','E')), -- A = active, R = resolved, E = escalated
    created_at TEXT NOT NULL,
    resolved_at TEXT
);

CREATE TABLE IF NOT EXISTS connectivity_log (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    status TEXT NOT NULL,
    timestamp TEXT NOT NULL,
    details TEXT
);

CREATE TABLE IF NOT EXISTS sync_outbox (
    outbox_id INTEGER PRIMARY KEY AUTOINCREMENT,
    entity_type TEXT NOT NULL
        CHECK (entity_type IN ('E','A')),
    entity_id INTEGER NOT NULL,
    status TEXT NOT NULL
        CHECK (status IN ('P','I','S','F','D')), -- P = pending, I = in progress, S = sent, F = failed, D = dead
    attempt_count INTEGER NOT NULL DEFAULT 0,
    last_error TEXT,
    created_at TEXT NOT NULL,
    sent_at TEXT
);

CREATE INDEX If NOT EXISTS idx_events_timestamp ON events(timestamp, created_at);
CREATE INDEX If NOT EXISTS idx_outbox_status ON sync_outbox(status);
CREATE INDEX If NOT EXISTS idx_alerts_status ON alerts(status);