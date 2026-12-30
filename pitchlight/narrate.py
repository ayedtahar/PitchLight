"""Turn findings into a short text for a coach, with a language model.

The code measures and chooses the advice, the model only writes. It receives one finding
at a time and nothing else. A text with a figure, a name or an idea that is not in the
finding is refused; after three refusals, the finding itself is used as it is.

Any server with an OpenAI-style chat API works. The default is a model running
on this computer with Ollama, so nothing leaves it. Settings, as environment variables:

    PITCHLIGHT_LLM_URL     default http://localhost:11434/v1
    PITCHLIGHT_LLM_MODEL   default qwen2.5:7b
    PITCHLIGHT_LLM_KEY     only for servers that need one
"""
import json
import os
import re
import sys
import urllib.error
import urllib.request
from dataclasses import dataclass

URL = "http://localhost:11434/v1"
MODEL = "qwen2.5:7b"
ATTEMPTS = 3
LONGEST = 80  # words for one finding
NEW_WORDS = 1  # words a text may add to those of the finding, common ones aside
COMMON = set("""
about above after against also although among average averaging because been before being below between both
came come compared could does doing down during each even ever every from have having here however into just less
like made make makes many matches might more most much must only onto other over same should since some such
team teams than that their them then there these they this those though through time times typical typically under
until upon usual usually very want well were what when where whereas which while will with within without would your
""".split())

RULES = """You are a football analyst. You turn notes into one short paragraph for {reader}. \
The notes are correct: your work is only to make them pleasant to read.

- Keep the order of the notes: what was seen, the advice, then the doubt if there is one.
- Keep the exact meaning of every note. Who does what must not change. Copy the advice word for word.
- Speak to the reader as "you" in the advice.
- Add nothing: no cause, no opinion, no question, no player, no football term that is not in the notes.
- Keep every figure, in digits. No title, no list, no introduction."""

EXAMPLE = [
    {"role": "user", "content": "SEEN: The Reds take 40% of their corners short; 20% is usual. It was more than usual "
                                "in 5 of 6 matches.\nADVICE: Keep a player near the corner flag.\n"
                                "DOUBT: Short corners may depend on the wind."},
    {"role": "assistant", "content": "The Reds take 40% of their corners short, against 20% usually, and it was more "
                                     "than usual in 5 of 6 matches. Keep a player near the corner flag. But short "
                                     "corners may depend on the wind."},
]

NOTE = ("*Put into words by a language model from the findings below. Its figures and words were checked against "
        "them, but it can still make mistakes: the findings are the reference.*")


@dataclass
class Point:
    """One finding to put into words."""

    reader: str  # who the text is for, such as "the coach of France"
    seen: str
    advice: str
    must: str  # figure the text has to give, such as "35%" or "6 of 7"
    doubt: str = ""


class NarrationError(Exception):
    """No usable text; the message says why."""


def notes(point):
    lines = [f"SEEN: {point.seen}", f"ADVICE: {point.advice}"]
    return "\n".join(lines + ([f"DOUBT: {point.doubt}"] if point.doubt else []))


def as_it_is(point):
    """The finding itself, for when the model does not do better."""
    return " ".join(part for part in (point.seen, point.advice, point.doubt) if part)


def stems(text):
    """Beginnings of the words that carry meaning."""
    return {word[:5] for word in re.findall(r"[^\W\d_]{4,}", text.lower()) if word not in COMMON}


def figures(text):
    """Figures of a text, with their percent sign."""
    text = re.sub(r"\s*(%|per ?cent\b)", "%", text)
    return re.findall(r"\d+(?:[.,]\d+)*%?", text)


def plain(text):
    return " ".join(re.findall(r"\w+", text.lower()))


def scope(point):
    """"In one match" or "In one passage" when the finding starts so, or nothing."""
    start = re.match(r"In one \w+", point.seen)
    return start.group() if start else ""


def problem(text, point):
    """Why a text cannot be used, or None."""
    if not text:
        return "it is empty"
    if len(text.split()) > LONGEST:
        return "it is too long"
    given = as_it_is(point)
    wanted = figures(point.must)
    found = figures(text)
    if not any(found[i:i + len(wanted)] == wanted for i in range(len(found))):
        return f"it does not say {point.must} in digits"
    wrong = set(found) - set(figures(given))
    if wrong:
        return f"it contains figures that were not measured: {', '.join(sorted(wrong))}"
    if plain(point.advice) not in plain(text):
        return f"it changes the advice, which must stay: {point.advice}"
    if not text.startswith(scope(point)):
        return f'it does not start with "{scope(point)}", as if it were always true'
    if point.doubt and len(stems(point.doubt) & stems(text)) < len(stems(point.doubt)) / 2:
        return "it leaves out the doubt"
    # "27% more than usual" is not "27% is usual"
    gap = re.search(r"\d%?(?: m| met(?:er|re)s| points)? (?:more|less|fewer|higher|lower|deeper|wider)\b", text)
    if gap and gap.group() not in given:
        return f"it turns a value into a difference: {gap.group()}"
    # "your" on the wrong word swaps the teams
    swapped = set(re.findall(r"\byour \w+", text.lower())) - set(re.findall(r"\byour \w+", given.lower()))
    if swapped:
        return f"it mixes up the teams: {', '.join(sorted(swapped))}"
    # capital letters inside a sentence are names
    names = set(re.findall(r"(?<![.!?:]\s)(?<!^)\b[A-Z]\w+", text)) - set(re.findall(r"\w+", given))
    if names:
        return f"it contains names that were not given: {', '.join(sorted(names))}"
    added = stems(text) - stems(given)
    if len(added) > NEW_WORDS:
        words = [w for w in re.findall(r"[^\W\d_]{4,}", text) if w.lower()[:5] in added]
        return f"it adds ideas that are not in the notes: {', '.join(words)}"
    return None


def ask(messages):
    url = os.environ.get("PITCHLIGHT_LLM_URL", URL).rstrip("/") + "/chat/completions"
    headers = {"Content-Type": "application/json"}
    if os.environ.get("PITCHLIGHT_LLM_KEY"):
        headers["Authorization"] = f"Bearer {os.environ['PITCHLIGHT_LLM_KEY']}"
    body = {"model": os.environ.get("PITCHLIGHT_LLM_MODEL", MODEL), "messages": messages,
            "temperature": 0}
    request = urllib.request.Request(url, json.dumps(body).encode(), headers)
    try:
        with urllib.request.urlopen(request, timeout=300) as response:
            return json.load(response)["choices"][0]["message"]["content"] or ""
    except urllib.error.HTTPError as error:
        raise NarrationError(f"the model server answered {error.code}: {error.read(300).decode(errors='replace')}")
    except OSError as error:
        raise NarrationError(f"no model server at {url} ({error})")
    except (ValueError, KeyError, IndexError, TypeError):
        raise NarrationError(f"{url} did not answer like a chat API")


def describe(point, ask=ask):
    """A checked text about one finding, or the finding itself."""
    rules = RULES.format(reader=point.reader)
    if scope(point):
        rules += f'\n- Start with "{scope(point)}": it was seen once, it is not a habit.'
    messages = [{"role": "system", "content": rules}, *EXAMPLE,
                {"role": "user", "content": notes(point)}]
    start = len(messages)
    for _ in range(ATTEMPTS):
        text = " ".join(ask(messages).split())
        wrong = problem(text, point)
        if wrong is None:
            return text
        messages = messages[:start] + [
            {"role": "assistant", "content": text},
            {"role": "user", "content": f"This text cannot be used: {wrong}. Write it again, closer to the notes."}]
    return as_it_is(point)


def section(groups, ask=ask):
    """The "In short" part of a report, as lines, or nothing if it cannot be written.

    `groups` is a list of (heading or None, points). Findings are sent one by one, so a
    figure cannot move from one to another.
    """
    groups = [(heading, points) for heading, points in groups if points]
    if not groups:
        print("Report written without the text: there is nothing to describe", file=sys.stderr)
        return []
    lines = ["## In short", ""]
    try:
        for heading, points in groups:
            if heading:
                lines += [f"**{heading}**", ""]
            for point in points:
                lines += [describe(point, ask), ""]
    except NarrationError as error:
        print(f"Report written without the text: {error}", file=sys.stderr)
        return []
    return lines + [NOTE, ""]


def add_option(parser):
    parser.add_argument("--narrate", action="store_true",
                        help="add a short text written by a language model (see pitchlight/narrate.py)")
