# PitchLight

**Football match analysis that shows its evidence.**

PitchLight turns match data into plain-language tactical advice for coaches and fans who don't have an analyst. Every suggestion comes with the numbers behind it, so you can check it, challenge it or ignore it.

> **Status: early development.** This page describes what PitchLight is being built to do. There is no runnable code yet.

## Why

Football metrics are everywhere. Advice you can trust is not.

Passing networks and expected goals describe what happened. A coach needs to know what to do about it, and why. PitchLight aims to close that gap.

## What every suggestion will contain

| Part | Question it answers |
|---|---|
| **Advice** | What should change? |
| **Evidence** | Which numbers support it? |
| **Confidence** | How much should you trust it? |
| **Counterpoint** | What could prove it wrong? |

## Planned analysis

- **Passing networks**: who connects with whom, and who is isolated
- **Expected goals (xG)**: the quality of the chances, beyond the scoreline
- **Expected threat (xT)**: which passes and carries actually create danger
- **Pressing intensity**: where and how hard a team hunts the ball

## How it will work

```mermaid
flowchart LR
    A[Match data] --> B[Metrics] --> C[Rules] --> D[Report with evidence]
```

The first version will use written rules, so each conclusion can be traced back to the data.

## Roadmap

- [ ] Load a match from StatsBomb open data
- [ ] Passing network, xG and xT
- [ ] Single-match report with evidence and confidence levels
- [ ] Review of the advice by a football coach
- [ ] Natural-language reports
- [ ] Player positions from match video

## Limits

One match is a small sample. Data does not show the coach's instructions, injuries or fatigue. PitchLight offers reasoned hypotheses, not verdicts.

## Data

The first version will be built on [StatsBomb Open Data](https://github.com/statsbomb/open-data). Data provided by StatsBomb, subject to their terms of use.
