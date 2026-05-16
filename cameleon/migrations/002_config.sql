CREATE TABLE IF NOT EXISTS config_versions (
    id TEXT PRIMARY KEY,
    ts TEXT NOT NULL,
    change_summary TEXT NOT NULL DEFAULT '',
    triggered_by TEXT NOT NULL DEFAULT '',
    routing_state TEXT NOT NULL DEFAULT '{}',
    pinned INTEGER NOT NULL DEFAULT 0
);
CREATE INDEX IF NOT EXISTS idx_config_pinned ON config_versions(pinned, ts DESC);
