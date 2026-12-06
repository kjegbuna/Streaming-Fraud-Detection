"""Turn raw stream logs into one row of behavior features per account."""
import sys

import duckdb

FEATURES_SQL = """
WITH base AS (
  SELECT account_id, ts, track_id, device_id, ip_prefix, country, duration_sec,
         LAG(country)  OVER w AS prev_country,
         LAG(track_id) OVER w AS prev_track,
         date_diff('second', LAG(ts) OVER w, ts) AS gap_s
  FROM streams
  WINDOW w AS (PARTITION BY account_id ORDER BY ts)
),
agg AS (
  SELECT account_id,
    COUNT(*)                                                  AS plays,
    COUNT(DISTINCT CAST(ts AS DATE))                          AS active_days,
    AVG((duration_sec BETWEEN 30 AND 35)::INT)                AS just_over_share,
    AVG((hour(ts) < 6)::INT)                                  AS night_share,
    COUNT(DISTINCT device_id)                                 AS devices,
    COUNT(DISTINCT ip_prefix)                                 AS prefixes,
    COUNT(DISTINCT country)                                   AS countries,
    SUM((country <> prev_country AND gap_s < 3600)::INT)      AS travel_events,
    AVG((prev_track = track_id AND gap_s < 120)::INT)         AS repeat_share
  FROM base GROUP BY account_id
),
device_use AS (
  SELECT device_id, COUNT(DISTINCT account_id) AS accounts_on_device
  FROM streams GROUP BY device_id
),
sharing AS (
  SELECT a.account_id, MAX(d.accounts_on_device) AS max_device_sharing
  FROM (SELECT DISTINCT account_id, device_id FROM streams) a
  JOIN device_use d USING (device_id) GROUP BY a.account_id
),
track_counts AS (
  SELECT account_id, track_id, COUNT(*) AS c FROM streams GROUP BY account_id, track_id
),
focus AS (
  SELECT account_id,
         MAX(c) * 1.0 / SUM(c)      AS top_track_share,
         COUNT(*)                   AS unique_tracks,
         ARG_MAX(track_id, c)       AS top_track
  FROM track_counts GROUP BY account_id
),
reach AS (
  SELECT track_id, COUNT(DISTINCT account_id) AS listeners FROM streams GROUP BY track_id
),
peers AS (
  SELECT focus.account_id,
         CASE WHEN top_track_share >= 0.2
              THEN COUNT(*) OVER (PARTITION BY top_track, top_track_share >= 0.2) - 1
              ELSE 0 END AS peer_count,
         reach.listeners AS top_track_listeners
  FROM focus JOIN reach ON reach.track_id = focus.top_track
)
SELECT agg.*,
       agg.plays * 1.0 / agg.active_days AS plays_per_active_day,
       sharing.max_device_sharing,
       focus.top_track_share, focus.unique_tracks, peers.peer_count,
       peers.peer_count * 1.0 / peers.top_track_listeners AS peer_ratio
FROM agg
JOIN sharing USING (account_id)
JOIN focus   USING (account_id)
JOIN peers   USING (account_id)
ORDER BY account_id
"""


def build_features(streams_csv="data/streams.csv", labels_csv="data/labels.csv"):
    con = duckdb.connect()
    con.execute(f"CREATE VIEW streams AS SELECT * FROM read_csv_auto('{streams_csv}')")
    feats = con.execute(FEATURES_SQL).df()
    labels = con.execute(f"SELECT account_id, pattern, is_fraud FROM read_csv_auto('{labels_csv}')").df()
    return feats.merge(labels, on="account_id")


if __name__ == "__main__":
    suffix = sys.argv[1] if len(sys.argv) > 1 else ""
    df = build_features(f"data/streams{suffix}.csv", f"data/labels{suffix}.csv")
    df.to_csv(f"data/features{suffix}.csv", index=False)
    print(df.shape)
    print(df.groupby("pattern").median(numeric_only=True).T.round(3).to_string())