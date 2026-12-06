"""Explainable detection rules. Each rule has a reason code and a plain-English meaning."""
import numpy as np
import pandas as pd


def robust_z(s: pd.Series) -> pd.Series:
    """How many 'typical spreads' a value sits above the median. Resistant to outliers."""
    med = s.median()
    mad = (s - med).abs().median()          # median absolute deviation
    return (s - med) / (1.4826 * mad)       # 1.4826 makes MAD comparable to a standard deviation


def apply_rules(f: pd.DataFrame, tuned_travel: bool = False, coordination: bool = False) -> pd.DataFrame:
    out = f[["account_id"]].copy()
    z_volume = robust_z(np.log1p(f["plays_per_active_day"]))

    rules = {
        "DEVICE_SHARING":  f["max_device_sharing"] >= 8,
        "JUST_OVER_30S":   f["just_over_share"] >= 0.20,
        "REPEAT_PLAYS":    f["repeat_share"] >= 0.30,
        "HIGH_VOLUME":     z_volume > 3.5,
        "ALWAYS_ON":       (f["night_share"] >= 0.20) & (f["plays_per_active_day"] >= 40),
        "IMPOSSIBLE_TRAVEL": (f["travel_events"] >= 10) & ((f["devices"] >= 2) if tuned_travel else True),
    }
    if coordination:  # added in Phase 8
        rules["COORDINATED_TARGETING"] = (f["top_track_share"] >= 0.20) & (f["peer_count"] >= 10) & (f["peer_ratio"] >= 0.05)

    for name, mask in rules.items():
        out[name] = mask.astype(int)
    codes = list(rules)
    out["rules_fired"] = out[codes].sum(axis=1)
    out["reasons"] = out[codes].apply(lambda r: ",".join(c for c in codes if r[c]), axis=1)
    out["rule_flag"] = (out["rules_fired"] > 0).astype(int)
    return out