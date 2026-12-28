# PitchLight

**Football match analysis that shows its evidence.**

PitchLight turns match data into plain-language tactical advice for coaches and fans who don't have an analyst. Every suggestion comes with the numbers behind it, so you can check it, challenge it or ignore it.

> **Status: early version.** It analyses one match from StatsBomb Open Data with simple written rules that speak only when a team is unusual compared with the 2018 World Cup. The advice has not yet been reviewed by a football coach.

## Quick start

```bash
pip install -r requirements.txt
python -m pitchlight 8658     # 2018 World Cup final
```

The report and the passing networks are written to `reports/`. See the [example report](reports/8658.md).

### Prepare for an opponent

```bash
python -m pitchlight.scout 43 106 France   # competition, season, team
```

It reads every match of the tournament and lists what the team does nearly every time. See the [example opponent report](reports/scouting-france-43-106.md).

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

### Measure team shape from video (experimental)

```bash
pip install -r requirements-video.txt
python scripts/get_models.py                # about 280 MB, once
python -m pitchlight.video match.mp4        # or a folder: one report per file
```

It reads one frame every 2 seconds, drops close-ups, crowd shots and views where the pitch cannot be placed, and reports for both teams the height, length and width of the block and where the play was, in 15-minute periods.

- It needs the usual television view: a high camera on the side of the pitch. Footage filmed from the stands with zoom is rejected.
- It has only been tried on five 30-second television clips, never on a full match.
- Replays filmed from the main camera are not recognised.
- Without a graphics card, expect about 2 seconds per frame, so around an hour and a half for a full match.
- Use only video you have the right to use.

### Find a team's habits across several videos (experimental)

```bash
python -m pitchlight.video_scout matches/ --team red
python -m pitchlight.video_scout matches/ --team red --shirt match3=white   # another shirt that day
```

One video per match, at least four matches. The team is found by its shirt colour; a match where that is unclear is left out and the colours seen are listed, so you can give the right one with `--shirt`. Each video is processed once and its measurements are kept in `.cache/video`.

This has not yet been tried on several matches of the same team.

Add `--narrate` for a short text a coach can read. It is written by a language model of your choice. By default that is a free one running on your own computer with [Ollama](https://ollama.com):

```bash
ollama pull qwen2.5:3b
python -m pitchlight.video_scout matches/ --team red --narrate
```

Any server with an OpenAI-style API works too: set `PITCHLIGHT_LLM_URL`, `PITCHLIGHT_LLM_MODEL` and, if needed, `PITCHLIGHT_LLM_KEY`. The model receives only the table of habits, never the video. A text with a figure that is not in the table is refused, and the report is then written without it. The wording itself is not checked, so the table stays the reference.

The text is in English only: in French, the free models tried (`qwen2.5` 3b and 7b) changed the meaning of some habits.

## Analysis

- **Passing networks**: who connects with whom, and who is isolated
- **Expected goals (xG)**: the quality of the chances, beyond the scoreline
- **Expected threat (xT)**: which passes and carries actually create danger
- **Pressing intensity (PPDA)**: how hard a team hunts the ball
- **Opponent report**: the habits of a team across several matches
- **Before and after**: what changed around goals, sendings off and substitutions

## How it works

```mermaid
flowchart LR
    A[Match data] --> B[Metrics] --> C[Rules] --> D[Report with evidence]
```

The current version uses written rules, so each conclusion can be traced back to the data.

## Roadmap

- [x] Load a match from StatsBomb open data
- [x] Passing network, xG and xT
- [x] Single-match report with evidence and confidence levels
- [ ] Review of the advice by a football coach
- [x] Natural-language text in the video habits report (experimental)
- [ ] The same for the other reports
- [x] Team shape from match video (experimental)
- [x] Habits of a team across several videos (experimental)
- [ ] Trial on full matches of one team

## Limits

One match is a small sample. Data does not show the coach's instructions, injuries or fatigue. PitchLight offers reasoned hypotheses, not verdicts.

## Data

Data provided by [StatsBomb](https://github.com/statsbomb/open-data), subject to their terms of use.

<img src="https://raw.githubusercontent.com/statsbomb/open-data/master/img/SB%20-%20Icon%20Lockup%20-%20Colour%20positive.png" alt="StatsBomb" width="220">

xG values are StatsBomb's. The xT grid is computed from the 64 matches of the 2018 World Cup (`python scripts/train_xt.py`), including the final shown in the example. The tournament norms come from the same matches (`python scripts/train_norms.py`).

## Tests

```bash
python -m unittest
```

## License

The source code is released under the [MIT License](LICENSE).

The MIT License does **not** cover StatsBomb data or anything derived from it, including `pitchlight/xt_grid.json`, `pitchlight/norms.json` and the contents of `reports/`. These remain subject to the [StatsBomb Public Data User Agreement](https://github.com/statsbomb/open-data/blob/master/LICENSE.pdf), which among other things forbids redistributing the data or commercially exploiting it or analysis derived from it, and requires published analysis to credit StatsBomb with their logo.

The optional video module relies on [Ultralytics](https://github.com/ultralytics/ultralytics), which is licensed under AGPL-3.0, and on models published by [Roboflow](https://github.com/roboflow/sports). Check their terms before distributing or selling anything built on it.
