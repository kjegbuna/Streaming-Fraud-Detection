"""Run the rules and the anomaly model, then score both against the labels.

Usage:  python src/run_detection.py            (baseline data)
        python src/run_detection.py _stealth   (data with stealth bots)
"""
import sys

import pandas as pd
from evaluate import by_pattern, metrics, ranking_quality, rule_breakdown
from model import BASE_FEATURES, EXTRA_FEATURES, score_accounts
from rules import apply_rules

suffix = sys.argv[1] if len(sys.argv) > 1 else ""
f = pd.read_csv(f"data/features{suffix}.csv")

V1 = ("Rules v1 (naive travel rule)", dict(), BASE_FEATURES, 0.010)
V2 = ("Rules v2 (tuned travel rule)", dict(tuned_travel=True), BASE_FEATURES, 0.010)
V3 = ("Rules v3 (+ coordination rule and features)", dict(tuned_travel=True, coordination=True),
      BASE_FEATURES + EXTRA_FEATURES, 0.015)
CONFIGS = {"": [V1, V2], "_stealth": [V2, V3]}[suffix]

for label, rule_opts, features, contamination in CONFIGS:
    rules = apply_rules(f, **rule_opts)
    model = score_accounts(f, features=features, contamination=contamination)
    d = f[["account_id", "pattern", "is_fraud"]].merge(rules, on="account_id").merge(model, on="account_id")
    d["either"] = ((d.rule_flag == 1) | (d.model_flag == 1)).astype(int)

    print(f"\n=== {label}")
    print(pd.DataFrame([metrics(d.is_fraud, d.rule_flag, "rules"),
                        metrics(d.is_fraud, d.model_flag, "isolation forest"),
                        metrics(d.is_fraud, d.either, "either")]).to_string(index=False))
    print("\nRecall by fraud pattern")
    print(pd.concat([by_pattern(d, "rule_flag").rename("rules"),
                     by_pattern(d, "model_flag").rename("model")], axis=1).to_string())
    print("\nPer-rule hits")
    print(rule_breakdown(d, [c for c in rules.columns if c.isupper()]).to_string(index=False))
    print("\nModel ranking quality (average precision):", ranking_quality(d, "anomaly_score"))