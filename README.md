# Streaming Fraud Detection

A detection pipeline for the trust and safety team of a fictional music streaming platform. It analyzes activity across listener accounts and streamed songs, flags accounts whose streams look artificial (bot farms, playlist stuffing, and hijacked accounts), and ranks the alerts so an analyst can review them. The pipeline does not remove streams or songs itself. Analysts decide what happens next, such as withholding royalties or suspending accounts, because fake streams take money from real artists and a wrong decision can hurt a real listener.



## Why I Built This

I've always been fascinated by music and the industry behind it. It's one of my deepest passions. I've gone out of my way to learn how to make my own music, and I study how distribution affects both listeners and artists. This project let me apply my technical background and sharpen my skills in a field that genuinely excites me. It also showed me that my interests and my work don't have to be separate.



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

---

*All numbers are invented for this project. Results describe this simulation, not a forecast for a real platform.*