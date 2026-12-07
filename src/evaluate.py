"""Score detectors against the hidden labels."""
import pandas as pd
from sklearn.metrics import average_precision_score, confusion_matrix, precision_score, recall_score


def metrics(y_true, y_flag, name):
    tn, fp, fn, tp = confusion_matrix(y_true, y_flag).ravel()
    return {"detector": name, "flagged": int(tp + fp), "true_pos": int(tp), "false_pos": int(fp),
            "missed": int(fn), "precision": round(precision_score(y_true, y_flag), 3),
            "recall": round(recall_score(y_true, y_flag), 3)}


def by_pattern(df, flag_col):
    """Recall for each fraud pattern, so you can see which attacks slip through."""
    return df[df.is_fraud == 1].groupby("pattern")[flag_col].mean().round(2)


def rule_breakdown(df, rule_cols):
    """For each rule: how many fraudulent and how many normal accounts it fired on."""
    rows = [{"rule": c,
             "fired_on_fraud": int(((df[c] == 1) & (df.is_fraud == 1)).sum()),
             "fired_on_normal": int(((df[c] == 1) & (df.is_fraud == 0)).sum())} for c in rule_cols]
    return pd.DataFrame(rows)


def ranking_quality(df, score_col):
    """Average precision: 1.0 means every fraudulent account is ranked above every normal one."""
    return round(average_precision_score(df.is_fraud, df[score_col]), 3)