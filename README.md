# PitchLight

**Football match analysis that shows its evidence.**

PitchLight turns match data into plain-language tactical advice for coaches and fans who don't have an analyst. Every suggestion comes with the numbers behind it, so you can check it, challenge it or ignore it.

![Passing networks of the 2018 World Cup final, France and Croatia](reports/8658-passing-networks.png)

*Passing networks of the 2018 World Cup final, as drawn by PitchLight.*

> **Status: early version.** Reports from StatsBomb Open Data work on whole matches and tournaments. Reports from video are experimental and have only been tried on short clips. No football coach has reviewed the advice yet.

| You have | You get | Command |
|---|---|---|
| One StatsBomb match | Key numbers, passing networks, suggestions | `python -m pitchlight` |
| A team in a StatsBomb tournament | Its habits, to prepare for it | `python -m pitchlight.scout` |
| A match video | The shape of both teams | `python -m pitchlight.video` |
| A passage of a match video | The same passage with a radar | `python -m pitchlight.radar` |
| Several videos of one team | Its habits, with an optional written summary | `python -m pitchlight.video_scout` |

## Quick start

### Analyse one match

```bash
git clone https://github.com/ayedtahar/PitchLight.git
cd PitchLight
pip install -r requirements.txt
python -m pitchlight 8658     # 2018 World Cup final
```

The report and the passing networks are written to `reports/`. See the [example report](reports/8658.md).

![Two suggestions for France, each with evidence, confidence and a counterpoint](docs/match-report.png)

### Prepare for an opponent

```bash
python -m pitchlight.scout 43 106 France   # competition, season, team
```

It reads every match of the tournament and lists what the team does nearly every time. See the [example opponent report](reports/scouting-france-43-106.md).

![Opponent report on France at the 2022 World Cup: team habits and players to watch](docs/opponent-report.png)

Only matches in StatsBomb Open Data can be used. Competition and season numbers are in its [list of competitions](https://github.com/statsbomb/open-data/blob/master/data/competitions.json) (`competition_id`, `season_id`); match numbers are in `data/matches/<competition>/<season>.json` of the same repository (`match_id`).

### Measure team shape from video (experimental)

```bash
pip install -r requirements-video.txt
python scripts/get_models.py                # about 280 MB, once
python -m pitchlight.video match.mp4        # or a folder: one report per file
```

It reads one frame every 2 seconds, drops close-ups, crowd shots and views where the pitch cannot be placed, and reports for both teams the height, length and width of the block and where the play was, in 15-minute periods.

![Where the players of two teams stood, as heat maps](docs/video-shape.png)

*The picture that comes with the video report, here with invented data.*

- It needs the usual television view: a high camera on the side of the pitch. Footage filmed from the stands with zoom is rejected.
- It has only been tried on five 30-second television clips, never on a full match.
- Replays filmed from the main camera are not recognised.
- Without a graphics card, expect about 2 seconds per frame, so around an hour and a half for a full match.
- Use only video you have the right to use.

### See a passage with a radar (experimental)

```bash
python -m pitchlight.radar match.mp4 --start 12:30 --seconds 10
```

![A drawn match with the players PitchLight detects, and their positions on a radar below](docs/video-demo.gif)

It makes a video with the players marked and a radar below, as in a video game. Close-ups and other views it cannot place leave the radar empty. Without a graphics card, 10 seconds take a few minutes; `--fps 5` halves that.

*The match above is drawn, so no television footage is used, but the animation is what the command produced. On this scene, PitchLight found 97% of the outfield players in view, with a median error of 0.2 m before the radar steadies them. Real footage is harder. The referee is sometimes taken for a player, as you can see here.*

### Find a team's habits across several videos (experimental)

```bash
python -m pitchlight.video_scout matches/ --team red
python -m pitchlight.video_scout matches/ --team red --shirt match3=white   # another shirt that day
```

One video per match, at least four matches. The team is found by its shirt colour; a match where that is unclear is left out and the colours seen are listed, so you can give the right one with `--shirt`. Each video is processed once and its measurements are kept in `.cache/video`.

This has not yet been tried on several matches of the same team.

Add `--narrate` for a short text a coach can read. It is written by a language model of your choice. By default that is a free one running on your own computer with [Ollama](https://ollama.com):

```bash
ollama pull qwen2.5:7b      # 4.7 GB, once
python -m pitchlight.video_scout matches/ --team red --narrate
```

![Habits report: a short text written by the language model, then the table it comes from](docs/habits-report.png)

*The matches are invented, but the text in the green box is what the default model wrote from the table.*

Any server with an OpenAI-style API works too: set `PITCHLIGHT_LLM_URL`, `PITCHLIGHT_LLM_MODEL` and, if needed, `PITCHLIGHT_LLM_KEY`. The model receives only the table of habits, never the video. A text with a figure that is not in the table is refused and asked for again; after three refusals the report is written without it. The wording itself is not checked, so the table stays the reference.

The text is in English only: in French, the free models tried (`qwen2.5` 3b and 7b) changed the meaning of some habits.

## Why

Football metrics are everywhere. Advice you can trust is not.

Passing networks and expected goals describe what happened. A coach needs to know what to do about it, and why. PitchLight aims to close that gap.

## What a match suggestion contains

| Part | Question it answers |
|---|---|
| **Advice** | What should change? |
| **Evidence** | Which numbers support it? |
| **Confidence** | How much should you trust it? |
| **Counterpoint** | What could prove it wrong? |

Advice in the opponent and video reports is simpler: a habit, how often it was seen, and one line of advice.

## Analysis

- **Passing networks**: who connects with whom, and who is isolated
- **Expected goals (xG)**: the quality of the chances, beyond the scoreline
- **Expected threat (xT)**: which passes and carries actually create danger
- **Pressing intensity (PPDA)**: how hard a team hunts the ball
- **Opponent report**: the habits of a team across several matches
- **Before and after**: what changed around goals, sendings off and substitutions
- **Team shape from video**: height, length and width of the block, and where the play was

## How it works

```mermaid
flowchart LR
    A[Match data or video] --> B[Metrics] --> C[Rules] --> D[Report with evidence]
```

Conclusions come from written rules, so each one can be traced back to the data. In match reports, a rule speaks only when a team is unusual compared with the 2018 World Cup. A language model is only used if you ask for it, to reword the habits found in videos.

## Roadmap

- [x] Load a match from StatsBomb open data
- [x] Passing network, xG and xT
- [x] Single-match report with evidence and confidence levels
- [ ] Review of the advice by a football coach
- [x] Natural-language text in the video habits report (experimental)
- [ ] The same for the other reports
- [x] Team shape from match video (experimental)
- [x] Radar video of a passage (experimental)
- [x] Habits of a team across several videos (experimental)
- [ ] Trial on full matches of one team

## Limits

One match is a small sample. Data does not show the coach's instructions, injuries or fatigue. PitchLight offers reasoned hypotheses, not verdicts.

Video shows only the players on screen, and PitchLight does not know which team has the ball.

## Data

Data provided by [StatsBomb](https://github.com/statsbomb/open-data), subject to their terms of use.

<img src="https://raw.githubusercontent.com/statsbomb/open-data/master/img/SB%20-%20Icon%20Lockup%20-%20Colour%20positive.png" alt="StatsBomb" width="220">

xG values are StatsBomb's. The xT grid is computed from the 64 matches of the 2018 World Cup (`python scripts/train_xt.py`), including the final shown in the example. The tournament norms come from the same matches (`python scripts/train_norms.py`).

## Tests

```bash
python -m unittest
```

Tests that need the video tools are skipped when those are not installed.

## License

The source code is released under the [MIT License](LICENSE).

The MIT License does **not** cover StatsBomb data or anything derived from it, including `pitchlight/xt_grid.json`, `pitchlight/norms.json`, the contents of `reports/`, and `docs/match-report.png` and `docs/opponent-report.png`. These remain subject to the [StatsBomb Public Data User Agreement](https://github.com/statsbomb/open-data/blob/master/LICENSE.pdf), which among other things forbids redistributing the data or commercially exploiting it or analysis derived from it, and requires published analysis to credit StatsBomb with their logo.

### Third-party tools, models and data

The tools, the models and the raw match data are not included in this repository. This table is a summary, not legal advice: check the original terms.

| What | Used for | License | Commercial use |
|---|---|---|---|
| matplotlib, NumPy, SciPy, OpenCV, gdown | Everything / video | Permissive (PSF-style, BSD, Apache-2.0, MIT) | Yes |
| [imageio-ffmpeg](https://github.com/imageio/imageio-ffmpeg) | Radar | BSD-2-Clause; it downloads FFmpeg, a separate program under the GPL | Yes, following the GPL if you redistribute FFmpeg |
| [StatsBomb Open Data](https://github.com/statsbomb/open-data) | Match and opponent reports | StatsBomb Public Data User Agreement | **No**, analysis included |
| [Ultralytics](https://github.com/ultralytics/ultralytics) | Video | AGPL-3.0, or a paid license | Only under AGPL-3.0 terms, or with the paid license |
| Player and pitch models from [Roboflow sports](https://github.com/roboflow/sports) | Video | AGPL-3.0, as stated in the model files | Same as Ultralytics |
| [Qwen2.5 7B](https://github.com/QwenLM/Qwen3/tree/v2.5) | Optional written summary | Apache-2.0 | Yes |

- **Video and AGPL-3.0.** The PitchLight source files are MIT. Once the video module runs with Ultralytics, the combination has to follow the AGPL-3.0: if you distribute it, or let people use it over a network, you must offer them the complete source code.
- **Other sizes of Qwen2.5.** The 3B and 72B versions are not under Apache-2.0. Check their terms before using them.
- **Your videos.** Rights to the footage are separate: use only video you are allowed to use.
