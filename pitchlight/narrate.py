"""Turn a table of habits into a short text for a coach, with a language model.

The code measures, the model only writes. It receives the habits and nothing else,
and a text containing a figure that is not in the habits is thrown away.

Any server with an OpenAI-style chat API works. The default is a model running
on this computer with Ollama, so nothing leaves it. Settings, as environment variables:

    PITCHLIGHT_LLM_URL     default http://localhost:11434/v1
    PITCHLIGHT_LLM_MODEL   default qwen2.5:3b
    PITCHLIGHT_LLM_KEY     only for servers that need one
"""
import json
import os
import re
import urllib.error
import urllib.request

URL = "http://localhost:11434/v1"
MODEL = "qwen2.5:3b"
ATTEMPTS = 3
LONGEST = 70  # words for one habit

RULES = """You help a football coach prepare a match. You get one habit of the OPPONENT and one advice \
for OUR team. Write two short sentences for the coach.

- Sentence 1: what the opponent does, and in how many matches out of how many.
- Sentence 2: the advice, with exactly the same meaning. It is about our team, not the opponent.
- Use only what is given. Do not add causes, players, formations or anything else.
- Write figures in digits, exactly as given. Plain words. No title, no list, no introduction."""


class NarrationError(Exception):
    """No usable text; the message says why."""


def facts(habit):
    return {"opponent": f"The opponent {habit['statement']}.",
            "how_often": f"{habit['count']} of {habit['matches']} matches",
            "average_gap": habit["gap"], "advice_for_our_team": habit["advice"]}


def problem(text, habit):
    """Why a text cannot be used, or None."""
    if not text:
        return "it is empty"
    if len(text.split()) > LONGEST:
        return "it is too long"
    if "%" in text:
        return "it contains a percentage, and none was measured"
    often = re.compile(rf"(?<![\d.,]){habit['count']}\D{{1,20}}{habit['matches']}(?!\d|[.,]\d)")
    if not often.search(text):
        return f"it does not say {habit['count']} of {habit['matches']} matches in digits"
    # the only other figure allowed is the average gap
    wrong = set(re.findall(r"\d+(?:[.,]\d+)*", often.sub("", text))) - set(re.findall(r"\d+", habit["gap"]))
    if wrong:
        return f"it contains figures that were not measured: {', '.join(sorted(wrong))}"
    return None


def ask(messages):
    url = os.environ.get("PITCHLIGHT_LLM_URL", URL).rstrip("/") + "/chat/completions"
    headers = {"Content-Type": "application/json"}
    if os.environ.get("PITCHLIGHT_LLM_KEY"):
        headers["Authorization"] = f"Bearer {os.environ['PITCHLIGHT_LLM_KEY']}"
    body = {"model": os.environ.get("PITCHLIGHT_LLM_MODEL", MODEL), "messages": messages,
            "temperature": 0.2}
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


def describe(habit, ask):
    messages = [{"role": "system", "content": RULES},
                {"role": "user", "content": json.dumps(facts(habit), indent=1)}]
    for _ in range(ATTEMPTS):
        text = " ".join(ask(messages).split())
        wrong = problem(text, habit)
        if wrong is None:
            return text
        messages = messages[:2] + [{"role": "assistant", "content": text},
                                   {"role": "user", "content": f"This text cannot be used: {wrong}. Write it again."}]
    raise NarrationError(f"text refused {ATTEMPTS} times, the last time because {wrong}")


def narrate(habits, ask=ask):
    """One checked paragraph per habit, or NarrationError.

    Habits are sent one by one, so a figure cannot move from one to another.
    """
    if not habits:
        raise NarrationError("there is no habit to describe")
    return "\n\n".join(describe(habit, ask) for habit in habits)
