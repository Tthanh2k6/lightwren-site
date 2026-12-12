CREATE TABLE IF NOT EXISTS leads (
  id     INTEGER PRIMARY KEY AUTOINCREMENT,
  ts     INTEGER NOT NULL,          -- unix ms
  source TEXT NOT NULL,             -- appleakcheck
  plan   TEXT NOT NULL,
  email  TEXT NOT NULL,
  target TEXT,                      -- app the visitor checked
  scan   TEXT,
  mailed INTEGER NOT NULL DEFAULT 0 -- 1 once the owner was emailed
);
CREATE INDEX IF NOT EXISTS leads_ts ON leads(ts);
