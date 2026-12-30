# PitchLight

**Understand a football match, and prepare for the next one.**

![A football match with every player marked, and the same players seen from above](docs/video-demo.gif)

*PitchLight finds the players in a drawn match, and shows them from above.*

Professional clubs pay analysts to study matches. PitchLight is a free tool that does a small part of that work for everyone else. You give it a match, and it writes a short report in plain English: what happened, what to change, and how sure it is.

You do not need to know football tactics or programming. Just follow the steps.

## What can it do?

| Your question | Go to | You need |
|---|---|---|
| What happened in this match? | [1. Understand a match](#1-understand-a-match) | Internet |
| How does our next opponent play? | [2. Prepare for an opponent](#2-prepare-for-an-opponent) | Internet |
| Where was everybody on the pitch? | [3. See the match from above](#3-see-the-match-from-above) | A video |
| How did the two teams stand? | [4. Compare two teams on video](#4-compare-two-teams-on-video) | A video |
| What does a team always do? | [5. Find a team's habits on video](#5-find-a-teams-habits-on-video) | 4 videos or more |

Start with number 1. It takes a minute once PitchLight is installed.

## Install it (once)

**1. Install Python**, the free program that runs PitchLight. Download it from [python.org](https://www.python.org/downloads/) and open the file. On Windows, tick **Add python.exe to PATH** on the first screen.

**2. Download PitchLight.** [Click here for the ZIP file](https://github.com/ayedtahar/PitchLight/archive/refs/heads/main.zip), then unzip it. Open the folders until you see a file called `README.md`.

**3. Open a command window in that folder.** This is a window where you type instructions instead of clicking.

- **Windows:** click the address bar at the top of the folder, type `cmd` and press Enter.
- **Mac:** right-click the folder and choose **Services**, then **New Terminal at Folder**.

**4. Type this line and press Enter.** It downloads what PitchLight needs.

```
python -m pip install -r requirements.txt
```

> On a Mac, type `python3` instead of `python`, here and in every line below.

That's it. Next time, you only need step 3.

## 1. Understand a match

**What is it for?** The score does not tell you how the match was played. This helps you see it.

**Type this:**

```
python -m pitchlight 8658
```

`8658` is the number of the 2018 World Cup final. It comes from **StatsBomb**, a company that records every pass and every shot of a match. It shares some matches for free, and each one has a number. Here are others to try:

| Match | Number |
|---|---|
| Argentina - France, 2022 World Cup final | `3869685` |
| Spain - England, Euro 2024 final | `3943043` |
| Spain - England, 2023 Women's World Cup final | `3906390` |

Want another match? See [where to find the numbers](#where-to-find-the-numbers).

**You get** a report and a picture, in the folder called `reports`.

![Who passed to whom in the 2018 World Cup final](reports/8658-passing-networks.png)

**How to read it:** each circle is a player, and each line shows passes between two players. A big circle or a thick line means many passes. Here, Croatia (red) passed a lot, with Brozović at the centre of everything. France (blue) passed much less, and still won.

The report then gives advice. Each piece comes with its proof, how sure it is, and a reason to doubt it.

![Two pieces of advice for France](docs/match-report.png)

**In an analyst's words** ([optional](#get-the-advice-in-an-analysts-words)):

> France scored 3 goals, with their chances worth only 1.10 goals. Do not count on finishing like this again. But remember, excellent finishers can score more than their chances are worth for a long time, though one match cannot show it.
>
> Marcelo Brozović played or received 35% of Croatia's completed passes, compared to 27% usually for the busiest midfielder or forward. Cut the supply to Marcelo Brozović. Marking one player frees space elsewhere, and a high pass count does not mean dangerous passes.
>
> France tried to win the ball back only after 20.8 passes of Croatia on average, compared to usual around 13.4. Decide whether to press higher. Sitting deep can be deliberate, especially when leading or looking to counter-attack.

## 2. Prepare for an opponent

**What is it for?** One match can be luck. If a team does the same thing in nearly every match, you can prepare for it.

**Type this:**

```
python -m pitchlight.scout 43 106 France
```

`43 106` means the 2022 World Cup: `43` is the competition and `106` is the year, in StatsBomb's own numbering. For Euro 2024, use `55 282`, with `Spain` for example. Others are [just below](#where-to-find-the-numbers).

**You get** the team's habits, what to do against them, and the players to watch.

![Report on France at the 2022 World Cup](docs/opponent-report.png)

**How to read it:** "above in 7 of 7" means it happened in all seven matches. Here, half of France's danger came from their left, so the advice is to protect your right.

**In an analyst's words** ([optional](#get-the-advice-in-an-analysts-words)):

> 50% of the danger France create comes from their left side; 37% is usual. It was more than usual in 7 of 7 matches. Reinforce your right side when defending.
>
> 21% of the danger against France comes through the middle, compared to 26% usually, and it was less than usual in 6 of 7 matches. Go around them, using the wings.
>
> Kylian Mbappé of France was among their three most dangerous passers and carriers in 6 of 7 matches. Plan extra cover for this player.
>
> Aurélien Tchouaméni of France was their busiest midfielder or forward in 6 of 7 matches. Press this player to disturb their build-up.

## Where to find the numbers

StatsBomb chose these numbers, and publishes them in free lists online. You need them for parts 1 and 2 only.

| Competition | Numbers for part 2 | Its matches, for part 1 |
|---|---|---|
| World Cup 2022 | `43 106` | [open the list](https://github.com/statsbomb/open-data/blob/master/data/matches/43/106.json) |
| World Cup 2018 | `43 3` | [open the list](https://github.com/statsbomb/open-data/blob/master/data/matches/43/3.json) |
| Euro 2024 | `55 282` | [open the list](https://github.com/statsbomb/open-data/blob/master/data/matches/55/282.json) |
| Euro 2020 | `55 43` | [open the list](https://github.com/statsbomb/open-data/blob/master/data/matches/55/43.json) |
| Women's World Cup 2023 | `72 107` | [open the list](https://github.com/statsbomb/open-data/blob/master/data/matches/72/107.json) |
| Women's World Cup 2019 | `72 30` | [open the list](https://github.com/statsbomb/open-data/blob/master/data/matches/72/30.json) |

For part 2, put the team's name in quotes if it has several words. In the women's competitions, add `Women's`:

```
python -m pitchlight.scout 72 107 "Spain Women's"
```

If the name is wrong, PitchLight shows the list of names you can use.

**To find the number of a match:**

1. Open the list of its competition in the table above. It looks like computer code: this is normal.
2. Press **Ctrl + F** (**Cmd + F** on a Mac) and type the name of a team, in English.
3. Check that the other team is the right one, a little above or below.
4. Go up to the line that says `match_id`, just above the date. The number next to it is the one you need.

**Another competition?** Look in the [full list](https://github.com/statsbomb/open-data/blob/master/data/competitions.json). `competition_id` is the first number and `season_id` is the second. For some leagues, only a few matches are free.

## Use your own videos

Parts 3, 4 and 5 work with a video file. They are **new and still being tested**.

**The video must be filmed like on television:** from the side of the pitch, high up, with a wide view. Use only videos you are allowed to use.

**Install the video tools (once).** It is a big download, so give it time.

```
python -m pip install -r requirements-video.txt
python scripts/get_models.py
```

Then copy your video into the PitchLight folder. Below, replace `match.mp4` with the name of your file.

## 3. See the match from above

**What is it for?** To show players where everybody was, as on the small map in a video game.

**Type this:**

```
python -m pitchlight.radar match.mp4 --start 12:30 --seconds 10
```

It takes 10 seconds of the match, starting at 12 minutes 30. Expect to wait a few minutes.

**You get** a video like the one at the top of this page.

**How to read it:** each dot is a player, in the colour of the shirt. The yellow dot is the ball, when PitchLight can see it.

**In an analyst's words:** not here. This part only makes a video, it does not give advice. For advice on the same match, use part 4.

## 4. Compare two teams on video

**What is it for?** To see whether a team plays close to its own goal or far from it, and whether its players stay together or spread out.

**Type this:**

```
python -m pitchlight.video match.mp4
```

A full match can take an hour and a half or more. You can leave the computer working.

**You get** what sets each team apart, what to do against it, and this picture.

![Where the players of two teams stood](docs/video-shape.png)

**How to read it:** the brighter the green, the more often players were there. Both teams attack to the right. Here, team A plays high up the pitch and team B stays near its own goal. *(Invented match.)*

**In an analyst's words** ([optional](#get-the-advice-in-an-analysts-words)):

> **Against team A**
>
> In one match, team A played higher up the pitch than the other team: 64 m from its own goal on average, against 24 m for the other team. Look for the space behind their defence.
>
> **Against team B**
>
> In one match, team B defends deeper than the other team: 24 m from its own goal on average, against 64 m for the other team. You will often have the ball: be patient when you attack.

## 5. Find a team's habits on video

**What is it for?** The same as part 2, for a team you have filmed yourself: your next opponent, or your own team.

Put **at least 4 matches** of that team in a folder called `matches`, one video per match.

**Type this**, with the colour of the team's shirt:

```
python -m pitchlight.video_scout matches --team red
```

**You get** what the team does in nearly every match, and what to do against it.

![Habits of a team, with a short text at the top](docs/habits-report.png)

**How to read it:** the table shows each habit and the advice. The green box is the same thing [in an analyst's words](#get-the-advice-in-an-analysts-words). *(Invented matches.)*

## Get the advice in an analyst's words

**What is it for?** Tables are precise, but not pleasant to read. An artificial intelligence (AI) can turn them into sentences, like the ones quoted on this page. It runs on your own computer, for free. This is optional: the advice is the same without it.

**1.** Install [Ollama](https://ollama.com/download), the free program that runs the AI.

**2.** Download the AI (once, 4.7 GB):

```
ollama pull qwen2.5:7b
```

**3.** Add `--narrate` at the end of the line you type in part 1, 2, 4 or 5. For example:

```
python -m pitchlight 8658 --narrate
```

**You get** the same report, with a part called "In short" at the top.

**Can you trust it?** PitchLight finds the facts and chooses the advice. The AI only writes the sentences, and PitchLight refuses those that change a figure or the advice. It can still be clumsy or wrong: if a sentence surprises you, trust the table. The texts on this page are shown exactly as the AI wrote them.

## Words you will meet

| Word | Meaning |
|---|---|
| **xG** (expected goals) | How many goals a team's chances were worth. More goals than xG: good finishing, or luck. |
| **xT** (expected threat) | How much a pass or a run brought the ball closer to a goal. |
| **PPDA** | How many passes a team lets the opponent make before trying to win the ball back. Low means it chases the ball hard. |
| **Block** | The team seen as a group. A "low block" stays near its own goal. |

## If something goes wrong

| You see | Do this |
|---|---|
| `python` is not recognized, or not found | On a Mac, type `python3`. On Windows, install Python again and tick **Add python.exe to PATH**. |
| `No module named pitchlight` | The command window is not in the right folder. Do step 3 of the installation again. |
| `No module named` followed by another name | Do step 4 of the installation again. |
| `No video found` | Check that the video is in the PitchLight folder, and that you typed its full name. |
| `No usable picture` | The video is too close to the players, or not filmed from the side. |
| `Report written without the text` | Start Ollama, then type the line again. The rest of the report is complete. |
| The report looks like plain text with symbols | This is normal: the files ending in `.md` open in any text editor. |

## Good to know

- **It gives ideas, not certainties.** No football coach has checked the advice yet.
- **Parts 1 and 2 only know the matches that StatsBomb shares for free**, not last night's game. [See which ones](#where-to-find-the-numbers).
- **Parts 3, 4 and 5 have only been tried on short clips**, never on a full match.

Want the technical side? Read [PitchLight in detail](docs/details.md).

## Credits and license

Match data provided by StatsBomb.

<img src="https://raw.githubusercontent.com/statsbomb/open-data/master/img/SB%20-%20Icon%20Lockup%20-%20Colour%20positive.png" alt="StatsBomb" width="220">

The code is free to use under the [MIT License](LICENSE). The StatsBomb data, and the reports made from it, **cannot be used to make money**. The video tools have their own rules: [see all licenses](docs/details.md#license).
