"""Unsupervised anomaly detection with an Isolation Forest."""
import numpy as np
import pandas as pd
from sklearn.ensemble import IsolationForest
from sklearn.preprocessing import StandardScaler

BASE_FEATURES = ["plays_per_active_day", "just_over_share", "night_share", "devices", "prefixes",
                 "countries", "travel_events", "repeat_share", "max_device_sharing"]
EXTRA_FEATURES = ["top_track_share", "unique_tracks", "peer_ratio"]  # added in Phase 8


def score_accounts(f: pd.DataFrame, features=BASE_FEATURES, contamination=0.01, seed=42):
    X = np.log1p(f[features].astype(float))          # tame heavy right tails
    X = StandardScaler().fit_transform(X)            # put features on one scale
    forest = IsolationForest(n_estimators=300, contamination=contamination, random_state=seed)
    forest.fit(X)                                    # note: no labels are passed in
    out = f[["account_id"]].copy()
    out["anomaly_score"] = -forest.score_samples(X)  # higher = more unusual
    out["model_flag"] = (forest.predict(X) == -1).astype(int)
    return out 