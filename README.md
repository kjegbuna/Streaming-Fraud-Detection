# Streaming Fraud Detection

A detection pipeline for the trust and safety team of a fictional music streaming platform. It analyzes activity across listener accounts and streamed songs, flags accounts whose streams look artificial (bot farms, playlist stuffing, and hijacked accounts), and ranks the alerts so an analyst can review them. The pipeline does not remove streams or songs itself. Analysts decide what happens next, such as withholding royalties or suspending accounts, because fake streams take money from real artists and a wrong decision can hurt a real listener.

> 🔗 **Live demo:** https://kjegbuna.github.io/Streaming-Fraud-Detection/

## Why I Built This

I've always been fascinated by music and the industry behind it. It's one of my deepest passions. I've gone out of my way to learn how to make my own music, and I study how distribution affects both listeners and artists. This project let me apply my technical background and sharpen my skills in a field that genuinely excites me. It also showed me that my interests and my work don't have to be separate.

*All numbers are invented for this project. Results describe this simulation, not a forecast for a real platform.*

## Threat Model

**PLATFORM**

Headbop is a fictional music streaming service with two tiers. The free tier lets listeners play any song in the catalog, with ads between tracks. Free listeners can't add songs to a playlist and can't save music for later. The Premium tier removes ads and lets listeners build playlists. Premium listeners also get a personal listening dashboard, showing their most-played songs and artists, their listening hours, and a leaderboard that ranks songs and artists by the listener's own play counts. Headbop collects the monthly subscription revenue from Premium and free-tier ad revenue into a single royalty pool. Each artist's share of the pool depends on their share of total qualifying streams, and a play counts toward royalties only after it lasts at least 30 seconds. The catalog includes independent and label-signed artists, and Headbop's public charts are built from total play counts. This project models a small slice of the service: 2,000 tracks and 10,000 listener accounts over 30 days.




**ASSETS**

The royalty pool, the integrity of charts and recommendations, real artists' income, and real listeners' accounts.



**ADVERSARIES**

- A bot-farm operator who sells streams using dozens of fake Headbop accounts.
- An artist or label that pays for fake streams to inflate a catalog's play counts and royalties. This is the party that benefits most, and the current detector does not directly link artificial streams to a specific artist.
- An account hijacker who uses a real listener's login information to play tracks from a new device.



**FRAUD DEFINITION**

A stream is artificial when automation or coordinated accounts produce it to inflate a track's play count.



**ATTACK PATTERNS AND SIGNALS**

| Attack pattern | What the attacker wants | Signals in the logs |
| --- | --- | --- |
| Bot farm | Cheap, high-volume streams on target tracks | Many accounts sharing a few devices or one network, plays of 30 to 32 seconds, activity at all hours |
| Playlist stuffing | Fast repeat plays of one track | The same account replaying one track with very short gaps |
| Account hijacking | Streams that look like they come from real listeners | One account playing from two countries within an hour, on a new device |
| Stealth bots | Evade the signals above | Varied durations and devices, spread across many networks, still coordinated on target tracks |



**ASSUMPTIONS**

- **Listener accounts:** The simulation covers 10,000 listener accounts. It's a sample, not Headbop's full user base, and every account is a person or a bot acting as one.
- **Tracks:** The catalog has 2,000 tracks, a small sample of the full service. Most plays go to popular tracks, while the fraud targets the less-played tail, since inflating a rarely heard song is easier to notice.
- **Activity window:** The stream log covers 30 days of listener activity. The detector analyzes the full log in one batch after the fact, not as a live system.
- **Fraud rate:** About 0.9 percent of listener accounts (90 of 10,000) are fraudulent in the original scenario. The stealth-bot scenario raises that to 1.3 percent (130 accounts). The rate is chosen by the simulation, not measured from real data.
- **Artists:** Artists and labels are not modeled as accounts. The detector only sees listener-side activity.



**SUCCESS CRITERIA**

Catch at least 80 percent of bot-farm accounts while at least 70 percent of flagged accounts are truly fraudulent.



## Results

The detector was tested on two synthetic datasets. The baseline dataset has 10,000 accounts and 90 fraudulent ones. The stealth dataset adds 40 stealth bots, for 130 fraudulent accounts in total. The fraud patterns are bot farms, playlist stuffing, hijacked accounts, and stealth bots.



**BASELINE DATASET**

| Detector | Flagged | True positives | False positives | Precision | Recall |
| --- | --- | --- | --- | --- | --- |
| Rules | 96 | 90 | 6 | 0.938 | 1.000 |
| Isolation Forest | 100 | 90 | 10 | 0.900 | 1.000 |
| Rules or model | 106 | 90 | 16 | 0.849 | 1.000 |

The model ranks accounts well, with an average precision of 1.00. Every fraud pattern was caught by both the rules and the model.



**STEALTH DATASET**

The stealth bots show what a rules-only detector misses. With the first version of the rules, none of the 40 stealth bots were flagged. Adding a coordination rule (accounts that repeatedly play the same small set of tracks at the same time) and extra model features fixed this.

| Detector | Flagged | True positives | False positives | Precision | Recall |
| --- | --- | --- | --- | --- | --- |
| Rules (with coordination) | 130 | 124 | 6 | 0.954 | 0.954 |
| Isolation Forest (with extra features) | 150 | 130 | 20 | 0.867 | 1.000 |
| Rules or model | 156 | 130 | 26 | 0.833 | 1.000 |

Stealth bot recall was 0.85 for the rules and 1.00 for the model. The model's average precision on this dataset is 0.995.



**ANALYST QUEUE**

The triage script combines the rules and the model into one queue and ranks each account by severity:

- **HIGH:** Flagged by both the rules and the model. On the baseline dataset, 90 accounts were HIGH, and all 90 were fraudulent. On the stealth dataset, 124 accounts were HIGH, and all 124 were fraudulent.
- **LOW:** Flagged only by the model. On the baseline dataset, 16 accounts were LOW, and none were fraudulent. On the stealth dataset, 32 accounts were LOW, and 6 were fraudulent.



**SUCCESS CRITERIA RESULTS**

The project set two goals. The first was to catch at least 80 percent of bot-farm accounts. The detector caught 100 percent. The second was to make sure at least 70 percent of flagged accounts were truly fraudulent. The combined detector reached 85 percent precision on the baseline dataset and 83 percent on the stealth dataset, and the HIGH queue reached 100 percent precision on both.



**LIMITATIONS**

These results come from synthetic data that I generated, and real fraud may look different. The model was tuned to these patterns, so the numbers should be treated as a starting point rather than proof of performance on live traffic.
