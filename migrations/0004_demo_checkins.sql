-- Live demo on /diem-danh/: one row per device per demo session. Rows older than 24 h are hidden, then deleted at the next check-in.
CREATE TABLE IF NOT EXISTS demo_checkins (
  s    TEXT    NOT NULL,   -- session id made in the visitor's browser
  dev  TEXT    NOT NULL,   -- random id kept in the scanning browser, so one phone counts once
  ts   INTEGER NOT NULL,   -- unix ms of the first scan
  kind TEXT    NOT NULL,   -- iPhone | Android | máy tính
  name TEXT,               -- typed by the visitor, optional
  PRIMARY KEY (s, dev)
);
CREATE INDEX IF NOT EXISTS demo_checkins_ts ON demo_checkins(ts);
