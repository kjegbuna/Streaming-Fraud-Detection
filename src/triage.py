import sys
import pandas as pd

from rules import apply_rules
from model import score_accounts, BASE_FEATURES, EXTRA_FEATURES

# Rules that describe a specific behavior, as opposed to volume alone
SPECIFIC_RULES = [
    "DEVICE_SHARING",
    "JUST_OVER_30S",
    "REPEAT_PLAYS",
    "ALWAYS_ON",
    "IMPOSSIBLE_TRAVEL",
    "COORDINATED_TARGETING",
]
SEVERITY_RANK = {"HIGH": 0, "MEDIUM": 1, "LOW": 2}


def severity(row):
    specific = any(bool(row.get(r, False)) for r in SPECIFIC_RULES)
    if row["rule_flag"] and row["model_flag"]:
        return "HIGH"
    if specific:
        return "MEDIUM"
    return "LOW"


def build_queue(f, coordination=False, contamination=0.01):
    rules_out = apply_rules(f, tuned_travel=True, coordination=coordination)
    features = BASE_FEATURES + EXTRA_FEATURES if coordination else BASE_FEATURES
    scoring = score_accounts(f, features=features, contamination=contamination)

    merged = rules_out.merge(scoring, on="account_id")
    if "is_fraud" not in merged.columns:
        merged = merged.merge(f[["account_id", "is_fraud"]], on="account_id")
    merged["severity"] = merged.apply(severity, axis=1)
    queue = merged[merged["rule_flag"].astype(bool) | merged["model_flag"].astype(bool)].copy()
    queue["rank"] = queue["severity"].map(SEVERITY_RANK)
    queue = queue.sort_values(["rank", "anomaly_score"], ascending=[True, False])
    return queue, scoring


if __name__ == "__main__":
    suffix = sys.argv[1] if len(sys.argv) > 1 else ""
    coordination = suffix == "_stealth"
    contamination = 0.015 if coordination else 0.010

    f = pd.read_csv(f"data/features{suffix}.csv")
    queue, scoring = build_queue(f, coordination=coordination, contamination=contamination)

    cols = ["account_id", "severity", "rules_fired", "anomaly_score", "is_fraud"]
    cols = [c for c in cols if c in queue.columns]
    queue[cols].to_csv(f"reports/alert_queue{suffix}.csv", index=False)

    print("Alert queue" + suffix + ": " + str(len(queue)) + " accounts")

    summary = queue.groupby("severity").agg(
        accounts=("account_id", "count"),
        fraud=("is_fraud", "sum"),
    )
    summary["precision"] = (summary["fraud"] / summary["accounts"]).round(3)
    print(summary.to_string())

    total_fraud = int(f["is_fraud"].sum())
    print("Total fraud in queue: " + str(int(queue["is_fraud"].sum())) + " of " + str(total_fraud))