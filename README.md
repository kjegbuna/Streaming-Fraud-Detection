# Streaming Fraud Detection

A detection pipeline for the trust and safety team of a fictional music streaming platform. It analyzes activity across listener accounts and songs, flags accounts whose streams look artificial (bot farms, playlist stuffing, and hijacked accounts), and ranks the alerts so an analyst can review them. The pipeline does not remove streams or songs itself. Analysts decide what happens next, such as withholding royalties or suspending accounts, because fake streams take money from real artists and a wrong decision can hurt a legitimate listener.
## Why I built this

(Your own words: your connection to music and the industry behind it.)

## Threat model

**Platform:** (the fictional streaming service, from Phase 2 step 1)

**Assets:** (royalty pool, chart integrity, artist income, user accounts)

**Adversaries:** (bot-farm operator, paying artist or label, account hijacker)

**Fraud definition:** (your one-sentence definition)

**Attack patterns and signals:** (the table from Phase 2 step 5)

**Assumptions:** (accounts, days, tracks, fraud rate, all invented)

**Success criteria:** (the targets you set before testing)