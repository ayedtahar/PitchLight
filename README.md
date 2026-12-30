# PitchLight

**Understand a football match, and prepare for the next one.**

![A football match with every player marked, and the same players seen from above](docs/video-demo.gif)

*PitchLight finds the players in a drawn match, and shows them from above.*

Professional clubs pay analysts to study matches. PitchLight is a free tool that does a small part of that work for everyone else. You give it a match, and it writes a short report in plain English: what happened, what to change, and how sure it is.

You do not need to know football tactics or programming. Just follow the steps.

## What can it do?

| Your question | Go to | You need |
|---|---|---|
| What happened in this match? | [Understand a match](#understand-a-match) | Internet |
| How does our next opponent play? | [Prepare for an opponent](#prepare-for-an-opponent) | Internet |
| Where was everybody on the pitch? | [See the match from above](#see-the-match-from-above) | A video |
| How did the two teams stand? | [Compare two teams on video](#compare-two-teams-on-video) | A video |
| What does a team always do? | [Find a team's habits on video](#find-a-teams-habits-on-video) | 4 videos or more |

Start with the first one. It takes a minute once PitchLight is installed.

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

## Understand a match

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

## Prepare for an opponent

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

**Step 1. Find the competition.** Type:

```
python -m pitchlight.matches
```

You get a list like this. The two numbers on the left are the competition:

```
43 3        FIFA World Cup 2018
55 282      UEFA Euro 2024
72 107      Women's World Cup 2023
```

**Step 2. Find the match.** Type the same line, then the two numbers:

```
python -m pitchlight.matches 43 3
```

You get every match. The number on the left is the match:

```
8656      11 Jul 2018   Croatia 2-1 England
8658      15 Jul 2018   France 4-2 Croatia
```

**Step 3. Use them.**

| You want to | Type | With |
|---|---|---|
| Understand one match | `python -m pitchlight 8658` | the match number |
| Study one team | `python -m pitchlight.scout 43 3 Croatia` | the competition numbers, then the team |

Write the team as in the list. If it has several words, add quotes: `"Spain Women's"`.

The numbers come from StatsBomb, and only its free matches are listed.

## Use your own videos

The next three tools work with a video file. They are **new and still being tested**.

**The video must be filmed like on television:** from the side of the pitch, high up, with a wide view. Use only videos you are allowed to use.

**Install the video tools (once).** It is a big download, so give it time.

```
python -m pip install -r requirements-video.txt
python scripts/get_models.py
```

Then copy your video into the PitchLight folder. Below, replace `match.mp4` with the name of your file.

## See the match from above

**What is it for?** To show players where everybody was, as on the small map in a video game.

**Type this:**

```
python -m pitchlight.radar match.mp4 --start 12:30 --seconds 10
```

It takes 10 seconds of the match, starting at 12 minutes 30. Expect to wait a few minutes.

**You get** a video like the one at the top of this page, and a page of advice.

**How to read it:** each dot is a player, in the colour of the shirt. The yellow dot is the ball, when PitchLight can see it.

**In an analyst's words** ([optional](#get-the-advice-in-an-analysts-words)), about the video at the top of this page:

> **Against team A**
>
> In one passage, team A plays higher up the pitch than the other team: 63 m from its own goal on average, against 28 m for the other team. Look for the space behind their defence.
>
> **Against team B**
>
> In one passage, team B stays narrower than the other team: 35 m from side to side, against 50 m for the other team. Use the wings.

A few seconds are not a habit. Use this to talk about one moment, not to judge a team.

## Compare two teams on video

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
> In one match, team A plays higher up the pitch than the other team: 64 m from its own goal on average, against 24 m for the other team. Look for the space behind their defence.
>
> **Against team B**
>
> In one match, team B defends deeper than the other team: 24 m from its own goal on average, against 64 m for the other team. You will often have the ball: be patient when you attack.

## Find a team's habits on video

**What is it for?** The same as [Prepare for an opponent](#prepare-for-an-opponent), but with your own videos: your next opponent, or your own team.

Put **at least 4 matches** of that team in a folder called `matches`, one video per match.

**Type this**, with the colour of the team's shirt:

```
python -m pitchlight.video_scout matches --team red
```

**You get** what the team does in nearly every match, and what to do against it.

![Habits of a team, with a short text at the top](docs/habits-report.png)

**How to read it:** the table shows each habit and the advice. *(Invented matches.)*

**In an analyst's words** ([optional](#get-the-advice-in-an-analysts-words)), as in the green box:

> The opponent defends deeper than its opponents in 7 of 7 matches. The average gap is 6 m. You will often have the ball: be patient when you attack.
>
> The opponent plays more on its left than on its right in 6 of 7 matches, with an average gap of 27 points. Reinforce your right side.
>
> The opponent drops back in the last third of the match in 6 of 7 matches, with an average gap of 6 meters. Attack with more players at the end of the match.

## Get the advice in an analyst's words

**What is it for?** Tables are precise, but not pleasant to read. An artificial intelligence (AI) can turn them into sentences, like the ones quoted on this page. It runs on your own computer, for free. This is optional: the advice is the same without it.

**1.** Install [Ollama](https://ollama.com/download), the free program that runs the AI.

**2.** Download the AI (once, 4.7 GB):

```
ollama pull qwen2.5:7b
```

**3.** Add `--narrate` at the end of the line you type. For example:

```
python -m pitchlight 8658 --narrate
```

**You get** the same report, with a part called "In short" at the top. It works with every tool on this page.

**Can you trust it?** PitchLight finds the facts and chooses the advice. The AI only writes the sentences, and PitchLight refuses those that change a figure or the advice. It can still be clumsy or wrong: if a sentence surprises you, trust the table. If the AI fails three times, PitchLight uses its own sentence instead. On this page, that is the case for one sentence, the first one about [habits](#find-a-teams-habits-on-video). The others are shown exactly as the AI wrote them.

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
- **Without a video, you can only study the matches that StatsBomb shares for free**, not last night's game. [See which ones](#where-to-find-the-numbers).
- **The video tools have only been tried on short clips**, never on a full match.

Want the technical side? Read [PitchLight in detail](docs/details.md).

## Credits and license

Match data provided by StatsBomb.

<img src="https://raw.githubusercontent.com/statsbomb/open-data/master/img/SB%20-%20Icon%20Lockup%20-%20Colour%20positive.png" alt="StatsBomb" width="220">

The code is free to use under the [MIT License](LICENSE). The StatsBomb data, and the reports made from it, **cannot be used to make money**. The video tools have their own rules: [see all licenses](docs/details.md#license).
