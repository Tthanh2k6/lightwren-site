CREATE TABLE IF NOT EXISTS hits (
  ts      INTEGER NOT NULL,          -- unix ms
  day     TEXT    NOT NULL,          -- YYYY-MM-DD (UTC+7)
  host    TEXT    NOT NULL,          -- lightwren.com, browser.lightwren.com ...
  path    TEXT    NOT NULL,
  event   TEXT    NOT NULL,          -- 'view' or the clicked element's name
  ref     TEXT,                      -- referrer host, only on views from another site
  country TEXT,
  device  TEXT,                      -- mobile | desktop
  visitor TEXT                       -- daily hash of country+ua+day, no IP stored
);
CREATE INDEX IF NOT EXISTS hits_day ON hits(day);
CREATE INDEX IF NOT EXISTS hits_path ON hits(path, event);
