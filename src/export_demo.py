"""Export detector results to docs/data.js so the static demo page can run without a server.

Usage:  python src/export_demo.py        (after ./run_all.sh has produced data/features*.csv)
"""
import json
from pathlib import Path

import pandas as pd
from model import BASE_FEATURES, EXTRA_FEATURES, score_accounts
from rules import apply_rules

PATTERNS = ["normal", "bot_farm", "playlist_stuffing", "hijacked", "stealth_bot"]
RULES = [  # (code, plain-English meaning); the position in this list is the bit in each row's mask
    ("DEVICE_SHARING", "One device is used by 8 or more accounts"),
    ("JUST_OVER_30S", "20% or more of plays last 30 to 35 seconds"),
    ("REPEAT_PLAYS", "30% or more of plays repeat the previous track within 2 minutes"),
    ("HIGH_VOLUME", "Plays per active day far above the median account"),
    ("ALWAYS_ON", "20% or more of plays between midnight and 6 a.m., at 40+ plays a day"),
    ("IMPOSSIBLE_TRAVEL", "10+ plays from a different country within an hour, on 2+ devices"),
    ("IMPOSSIBLE_TRAVEL_NAIVE", "Same travel test without the device condition (VPN users trip it)"),
    ("COORDINATED_TARGETING", "Many accounts focus on the same obscure track"),
]
EVIDENCE = ["plays_per_active_day", "max_device_sharing", "just_over_share", "night_share",
            "travel_events", "repeat_share", "top_track_share", "peer_ratio", "devices"]
KEEP_TOP = 600  # accounts ranked below this can never be flagged by the demo's cutoff slider (max 400)


def rule_masks(f, coordination):
    """One integer per account: bit i is set when RULES[i] fires."""
    tuned = apply_rules(f, tuned_travel=True, coordination=coordination)
    naive = apply_rules(f, tuned_travel=False)
    fired = {c: tuned[c] for c in tuned.columns if c.isupper()}
    fired["IMPOSSIBLE_TRAVEL_NAIVE"] = naive["IMPOSSIBLE_TRAVEL"]
    mask = pd.Series(0, index=f.index)
    for bit, (code, _) in enumerate(RULES):
        if code in fired:
            mask += fired[code].astype(int) * (1 << bit)
    return mask


def build_dataset(suffix):
    f = pd.read_csv(f"data/features{suffix}.csv")
    f["pat"] = f["pattern"].map(PATTERNS.index)
    versions, keep_ids = {}, set()
    for name, coordination, feats in [("v2", False, BASE_FEATURES), ("v3", True, BASE_FEATURES + EXTRA_FEATURES)]:
        score = score_accounts(f, features=feats)["anomaly_score"]
        d = pd.DataFrame({"id": f.account_id, "score": score.round(4), "fraud": f.is_fraud,
                          "pat": f.pat, "mask": rule_masks(f, coordination)})
        d = d.sort_values("score", ascending=False).reset_index(drop=True)
        d["rank"] = d.index
        keep = d[(d["rank"] < KEEP_TOP) | (d["mask"] > 0) | (d["fraud"] == 1)]
        keep_ids |= set(keep.id)
        versions[name] = {
            "rows": [[int(r), int(i), float(sc), int(fr), int(pt), int(mk)] for r, i, sc, fr, pt, mk in
                     zip(keep["rank"], keep.id, keep.score, keep.fraud, keep.pat, keep["mask"])],
            "omitted": int(len(d) - len(keep)),   # plain normal accounts that no setting can flag
        }
    ev = f[f.account_id.isin(keep_ids)].set_index("account_id")[EVIDENCE].round(3)
    normal = f[f.is_fraud == 0][EVIDENCE].median().round(3)
    return {
        "accounts": int(len(f)),
        "fraud": {p: int((f.pattern == p).sum()) for p in PATTERNS if p != "normal"},
        "evidence": {str(i): r for i, r in zip(ev.index, ev.values.tolist())},
        "normalMedian": normal.tolist(),
        "versions": versions,
    }


if __name__ == "__main__":
    data = {
        "patterns": PATTERNS,
        "rules": [{"code": c, "text": t} for c, t in RULES],
        "evidence": EVIDENCE,
        "datasets": {"baseline": build_dataset(""), "stealth": build_dataset("_stealth")},
    }
    out = Path("docs")
    out.mkdir(exist_ok=True)
    (out / "data.js").write_text("window.DEMO = " + json.dumps(data, separators=(",", ":")) + ";\n")
    print("Wrote docs/data.js", (out / "data.js").stat().st_size // 1024, "KB")
