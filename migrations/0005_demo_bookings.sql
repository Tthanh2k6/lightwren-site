-- Live demo on /dat-lich/: one row per half hour taken, so the primary key itself refuses a double booking, partial overlaps included.
-- Rows older than 24 h are hidden, then deleted at the next booking. No phone number is ever stored.
CREATE TABLE IF NOT EXISTS demo_bookings (
  s    TEXT    NOT NULL,   -- session id made in the visitor's browser
  d    TEXT    NOT NULL,   -- day page, YYYY-MM-DD in Vietnam
  k    TEXT    NOT NULL,   -- nail | san | kham | lop
  c    INTEGER NOT NULL,   -- column: staff member, court, doctor or teacher
  t    INTEGER NOT NULL,   -- half hour taken, counted from opening time
  t0   INTEGER NOT NULL,   -- first half hour of this booking
  v    INTEGER NOT NULL,   -- service index
  dev  TEXT    NOT NULL,   -- random id kept in the booking browser: one live booking per device
  ts   INTEGER NOT NULL,   -- unix ms
  may  TEXT    NOT NULL,   -- iPhone | Android | Máy tính
  name TEXT,               -- typed by the visitor, optional
  PRIMARY KEY (s, d, k, c, t)
);
CREATE INDEX IF NOT EXISTS demo_bookings_ts ON demo_bookings(ts);
