# RUNBOOK: Reviewing the Streaming Fraud Alert Queue

## WHAT THIS IS

This runbook explains how to run the detector, read the alert queue, and decide what to do with each flagged account. It is written for an analyst who is picking up this project for the first time.

The detector looks at listening activity on the Headbop platform and flags accounts that behave like fraud. It does not block anyone on its own. Every flagged account needs a person to review it.

In the commands below, replace `/path/to/stream-fraud-detection` with the folder where you cloned or saved this project.

## WHAT THE QUEUE CONTAINS

The queue is a list of accounts that either the rules or the model flagged. Each row has an account ID, a severity, the rules that fired (if any), an anomaly score, and, in the test data, the true label.

Severity is set like this:

HIGH means a rule and the model both flagged the account. These are the strongest signals and should be reviewed first.

MEDIUM means a specific rule fired (for example, several accounts sharing one device, or plays landing just over 30 seconds), but the model did not flag it. Review these next.

LOW means only the model flagged the account, and no rule fired. These are the weakest signals and should be reviewed by sampling, not one by one.

The queue is sorted with HIGH first and the most unusual accounts at the top of each group.

## HOW TO RUN IT

Open Terminal and go to the project folder, then activate the virtual environment:

```
cd /path/to/stream-fraud-detection && source .venv/bin/activate
```

Generate the data and features for the baseline dataset (skip these if the files already exist in the data folder):

```
python src/generate_data.py
python src/features.py
```

Generate the data and features for the stealth dataset (skip if they already exist):

```
python src/generate_data.py --variant stealth
python src/features.py _stealth
```

Run the triage for the baseline data:

```
python src/triage.py
```

Run the triage for the stealth data:

```
python src/triage.py _stealth
```

Each run writes a CSV to the reports folder: `reports/alert_queue.csv` for the baseline and `reports/alert_queue_stealth.csv` for the stealth data. Each run also prints a summary showing how many accounts are in each severity group, how many of them are fraudulent, and the precision for each group.

## CURRENT RESULTS

On the baseline data, the queue has 106 accounts. The 90 HIGH accounts are all fraudulent (precision 1.00). The 16 LOW accounts are all false positives (precision 0.00). All 90 fraudulent accounts in the data are in the queue.

On the stealth data, the queue has 156 accounts. The 124 HIGH accounts are all fraudulent (precision 1.00). The 32 LOW accounts contain 6 fraudulent accounts and 26 false positives (precision 0.19). All 130 fraudulent accounts in the data are in the queue.

Expect the stealth queue to be larger than the baseline queue. That is the cost of catching coordinated bots that look normal on their own. The LOW group on the stealth data is where most of the review effort will go. Six of its accounts are real stealth bots that the rules missed, so LOW is not noise, but most of it is.

## HOW TO REVIEW AN ACCOUNT

Open the queue file in Numbers or Excel, or in Terminal with `head -20 reports/alert_queue.csv`.

For each account, look at the rules that fired. The rule names explain the reason for the flag. Then check the account's features in `data/features.csv` (or `data/features_stealth.csv`) for context: plays per active day, how many devices it uses, whether it plays from several countries, and how concentrated its plays are on one track.

HIGH accounts should be reviewed one at a time. Confirm that the reasons make sense for the account's pattern before taking any action.

MEDIUM accounts should be reviewed one at a time as well. A single rule can have an innocent explanation, such as a family sharing one device, so look for a second signal before escalating.

LOW accounts should be sampled. Review about ten at random. If most of the sample looks normal, the model is picking up unusual but legitimate listening, and the threshold may be too sensitive. If most of the sample looks suspicious, consider raising the review priority for the whole group.

## WHAT TO DO WITH A FLAG

Do not suspend or block an account based on the queue alone. Document what you found, then escalate.

For a HIGH account where the reasons are clear, escalate for a fraud decision and record the account ID, the rules that fired, and your reasoning.

For a MEDIUM or LOW account where the reasons are unclear, note it and move on, or ask for more data before deciding.

If many HIGH accounts share a device, a track, or a country, treat that as a campaign and escalate it as a group.

## LIMITATIONS

The detector was tested on synthetic data that I generated. The patterns are based on how fraud is commonly described, but real fraud may look different.

The labels in the test data are used only to measure performance. The queue itself is built without them, so the queue is the same whether or not the labels exist.

The model's threshold is set by an assumed fraud rate (1 percent for the baseline, 1.5 percent for the stealth data). If the real fraud rate is different, the number of flagged accounts will be different too.

Stealth bots are caught mainly by the coordination rule and the model together. If someone changes how coordinated bots behave, the coordination rule may stop catching them.

## FILES

`src/triage.py` builds the queue.
`src/rules.py` contains the rules.
`src/model.py` contains the Isolation Forest.
`reports/alert_queue.csv` is the baseline queue.
`reports/alert_queue_stealth.csv` is the stealth queue.
`reports/results_baseline.txt` and `reports/results_stealth.txt` are the evaluation results.