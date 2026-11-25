"""Generate synthetic streaming logs with planted fraud. All data is fake."""
import argparse
from pathlib import Path

import numpy as np
import pandas as pd

SEED = 42
N_ACCOUNTS = 10_000
N_BOTS, N_STUFFERS, N_HIJACKED, N_STEALTH = 60, 15, 15, 40
N_TRACKS = 2_000
DAYS = 30
START = pd.Timestamp("2026-01-01")
COUNTRIES = np.array(["US", "GB", "DE", "BR", "NG", "JP"])
COUNTRY_P = [0.45, 0.15, 0.10, 0.10, 0.10, 0.10]
N_PREFIXES = 4_000  # synthetic /24 networks, written as 10.x.y.0/24

rng = np.random.default_rng(SEED)

# Relative listening volume for each hour of the day (quiet at night, busy in the evening)
HOUR_W = np.array([.5, .3, .2, .15, .15, .2, .4, .7, .9, 1, 1, 1,
                   1, 1, 1, 1.1, 1.2, 1.3, 1.5, 1.6, 1.7, 1.6, 1.3, .9])
HOUR_P = HOUR_W / HOUR_W.sum()

# Track popularity: a few hits, a long tail (Zipf-like). Track 0 is the biggest hit.
ZIPF_W = 1 / np.arange(1, N_TRACKS + 1) ** 0.9
ZIPF_P = ZIPF_W / ZIPF_W.sum()
TRACK_LEN = rng.integers(120, 300, N_TRACKS)


def frame(account, ts, track, device, prefix, country, duration):
    return pd.DataFrame({"account_id": account, "ts": ts, "track_id": track,
                         "device_id": device, "prefix": prefix,
                         "country": country, "duration": duration})


def normal_traffic(n_normal):
    ids = np.arange(n_normal)
    country = rng.choice(COUNTRIES, n_normal, p=COUNTRY_P)
    device = ids.copy()
    prefix = rng.integers(0, N_PREFIXES, n_normal)

    # Households: ~8% of accounts share a device and network with 2-3 others.
    members = rng.choice(n_normal, int(0.08 * n_normal), replace=False)
    for chunk in np.array_split(members, len(members) // 3):
        device[chunk], prefix[chunk], country[chunk] = (
            device[chunk[0]], prefix[chunk[0]], country[chunk[0]])

    # How much each account listens: median about 5 plays per day.
    per_day = rng.lognormal(np.log(5), 0.7, n_normal)
    totals = rng.poisson(per_day * DAYS)
    acc = np.repeat(ids, totals)
    n = len(acc)

    # When: random day, hour weighted by HOUR_P, random second within the hour.
    ts = (START.value // 10**9 + rng.integers(0, DAYS, n) * 86400
          + rng.choice(24, n, p=HOUR_P) * 3600 + rng.integers(0, 3600, n))

    # What: 60% of plays come from the account's 25 favorite tracks, 40% from the global charts.
    favs = rng.choice(N_TRACKS, (n_normal, 25), p=ZIPF_P)
    track = np.where(rng.random(n) < 0.6,
                     favs[acc, rng.integers(0, 25, n)],
                     rng.choice(N_TRACKS, n, p=ZIPF_P))

    # How long: 20% skips, 15% partial listens, 65% near-complete listens.
    u, tl = rng.random(n), TRACK_LEN[track]
    duration = np.where(u < 0.20, rng.uniform(2, 29, n),
                        np.where(u < 0.35, rng.uniform(30, tl), tl * rng.uniform(0.9, 1.0, n)))

    # Where from: home network, but 15% of plays come from a random (mobile) network.
    pfx = np.where(rng.random(n) < 0.15, rng.integers(0, N_PREFIXES, n), prefix[acc])
    ctry = country[acc].copy()

    # About 1% of accounts use a VPN, which sometimes shows a different country.
    vpn = (rng.random(n_normal) < 0.01)[acc] & (rng.random(n) < 0.10)
    ctry[vpn] = rng.choice(COUNTRIES, vpn.sum())
    return frame(acc, ts, track, device[acc], pfx, ctry, duration.round(1)), country


def tail_tracks(k):
    return rng.choice(np.arange(1500, N_TRACKS), k, replace=False)


def bot_farm(first_id):
    """60 accounts, 4 shared devices, 2 networks, 24/7 plays of 3 target tracks, 30-32 s each."""
    ids, targets = np.arange(first_id, first_id + N_BOTS), tail_tracks(3)
    devices, prefixes = 1_000_000 + np.arange(4), rng.integers(0, N_PREFIXES, 2)
    n_per = rng.poisson(80 * DAYS, N_BOTS)
    acc = np.repeat(ids, n_per)
    n = len(acc)
    ts = (START.value // 10**9 + rng.integers(0, DAYS * 86400, n))  # uniform: any hour, any day
    return frame(acc, ts, rng.choice(targets, n), rng.choice(devices, n),
                 rng.choice(prefixes, n), "US", rng.uniform(30, 32, n).round(1))


def playlist_stuffing(first_id):
    """15 accounts that replay one track every 31-60 s in long sessions."""
    rows = []
    for i, acc_id in enumerate(range(first_id, first_id + N_STUFFERS)):
        track, device = tail_tracks(1)[0], 2_000_000 + i
        prefix, country = rng.integers(0, N_PREFIXES), rng.choice(COUNTRIES)
        for day in rng.choice(DAYS, 10, replace=False):
            n = rng.integers(100, 200)
            start = START.value // 10**9 + day * 86400 + 18 * 3600
            ts = start + np.cumsum(rng.integers(31, 61, n))
            rows.append(frame(acc_id, ts, track, device, prefix, country,
                              rng.uniform(31, 45, n).round(1)))
    return pd.concat(rows)


def hijacked(victims, home_country):
    """Real accounts that also stream target tracks from a new device in another country."""
    rows, targets = [], tail_tracks(3)
    for i, acc_id in enumerate(victims):
        foreign = rng.choice(COUNTRIES[COUNTRIES != home_country[acc_id]])
        for day in rng.choice(DAYS, 5, replace=False):
            n = 40
            ts = START.value // 10**9 + day * 86400 + rng.integers(0, 86400, n)
            rows.append(frame(acc_id, ts, rng.choice(targets, n), 3_000_000 + i,
                              rng.integers(0, N_PREFIXES), foreign,
                              rng.uniform(30, 35, n).round(1)))
    return pd.concat(rows)


def stealth_bots(first_id):
    """40 harder-to-spot bots: own device each, many networks, human hours, varied durations."""
    rows, targets = [], tail_tracks(3)
    for i, acc_id in enumerate(range(first_id, first_id + N_STEALTH)):
        n = rng.poisson(30 * DAYS)
        ts = (START.value // 10**9 + rng.integers(0, DAYS, n) * 86400
              + rng.choice(24, n, p=HOUR_P) * 3600 + rng.integers(0, 3600, n))
        track = np.where(rng.random(n) < 0.8, rng.choice(targets, n),
                         rng.choice(N_TRACKS, n, p=ZIPF_P))
        rows.append(frame(acc_id, ts, track, 4_000_000 + i, rng.integers(0, N_PREFIXES, n),
                          rng.choice(COUNTRIES), rng.uniform(45, 150, n).round(1)))
    return pd.concat(rows)


def main(variant):
    n_new = N_BOTS + N_STUFFERS + (N_STEALTH if variant == "stealth" else 0)
    n_normal = N_ACCOUNTS - n_new
    normal, home = normal_traffic(n_normal)
    victims = rng.choice(n_normal, N_HIJACKED, replace=False)

    parts = [normal]
    labels = {a: "normal" for a in range(n_normal)}
    first = n_normal

    parts.append(bot_farm(first))
    labels.update({a: "bot_farm" for a in range(first, first + N_BOTS)})
    first += N_BOTS

    parts.append(playlist_stuffing(first))
    labels.update({a: "playlist_stuffing" for a in range(first, first + N_STUFFERS)})
    first += N_STUFFERS

    parts.append(hijacked(victims, home))
    labels.update({int(a): "hijacked" for a in victims})

    if variant == "stealth":
        parts.append(stealth_bots(first))
        labels.update({a: "stealth_bot" for a in range(first, first + N_STEALTH)})

    df = pd.concat(parts, ignore_index=True)
    df["ts"] = pd.to_datetime(df["ts"], unit="s")
    df = df.sort_values("ts").reset_index(drop=True)
    df["ip_prefix"] = "10." + (df["prefix"] // 256).astype(str) + "." + (df["prefix"] % 256).astype(str) + ".0/24"
    df["asn"] = 64512 + df["prefix"] % 500  # private-use ASN range, so no real network is implied
    out = Path("data")
    out.mkdir(exist_ok=True)
    suffix = "" if variant == "baseline" else f"_{variant}"
    cols = ["ts", "account_id", "track_id", "device_id", "ip_prefix", "asn", "country", "duration"]
    df[cols].rename(columns={"duration": "duration_sec"}).to_csv(out / f"streams{suffix}.csv", index=False)
    lab = pd.DataFrame({"account_id": list(labels), "pattern": list(labels.values())})
    lab["is_fraud"] = (lab["pattern"] != "normal").astype(int)
    lab.sort_values("account_id").to_csv(out / f"labels{suffix}.csv", index=False)
    print(f"{variant}: {len(df):,} streams, {len(lab):,} accounts, {lab.is_fraud.sum()} fraudulent")


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--variant", choices=["baseline", "stealth"], default="baseline")
    main(ap.parse_args().variant)