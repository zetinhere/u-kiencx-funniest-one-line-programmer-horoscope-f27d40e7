#!/usr/bin/env python3
"""Funniest One-Line Programmer Horoscope — make.fun entry.

Writes one original horoscope line to /output/entry.txt.

The program holds a pool of original candidate lines (all written for this
entry, none copied from anywhere) and scores each one against the published
judge brief, most important first:

  1. horoscope framing (star sign / forecast) with coding work at the centre
  2. laugh-out-loud surprise: a sharp turn or a truth that stings
  3. freshness: no stock horoscope phrases, no stock programmer jokes
  4. horoscope voice: second person, a forecast about the days ahead
  5. real developer life: standups, deploys, code review, on-call, ...

The highest-scoring line wins and is written to /output/entry.txt.
Gate: UTF-8, 1-159 characters, not only whitespace.
"""

import os
import sys

OUTPUT_PATH = "/output/entry.txt"
MAX_CHARS = 159

# --- candidate pool: original lines written for this entry -----------------
CANDIDATES = [
    # A: standup truth — the sting lands after the colon.
    "The stars align your standup with the truth: today you will say "
    "'almost done' about a task you have not started.",
    # B: on-call silence — the dread is the joke.
    "Venus crosses your on-call rotation: the pager stays silent all week, "
    "and you will spend the silence waiting for it to ring.",
    # C: the unread review — short, sharp, true.
    "Jupiter blesses your pull request: it will be approved in minutes by "
    "someone who read only the title.",
    # D: the unowned file — classic horoscope opening, dev-life sting.
    "Your sign's lucky number is the line count of the file nobody owns: "
    "touch it, and three teams will appear in your DMs.",
    # E: the incident that ends twice.
    "The moon enters your incident channel: the outage will be declared "
    "over twice before anyone finds what actually broke.",
    # F: the 2am commit returns.
    "Mercury retrograde hits your git history: the commit message "
    "'fix stuff' you wrote at 2am returns to haunt your review.",
    # G: the January quick win grows teeth.
    "Saturn enters your backlog: the ticket marked 'quick win' since "
    "January finally grows teeth and asks for a deadline.",
    # H: the sprint that ends in a meeting you were not invited to.
    "The stars say your sprint ends Thursday, but fate has already moved "
    "the goalposts to a meeting you were not invited to.",
    # I: the emoji approval.
    "This week a senior dev will approve your PR with a single emoji, and "
    "you will spend the day wondering what it meant.",
    # J: the quiet deploy you cannot trust.
    "The stars predict a quiet deploy: nothing breaks, and you will spend "
    "the whole evening suspicious of the silence.",
    # K: code-review karma.
    "Your ruling planet enters code review: every comment you left last "
    "week returns as a question about your own code.",
    # L: the one-variable refactor.
    "The stars say today is your day to refactor: by noon you will have "
    "renamed one variable and broken everything it touched.",
    # M: the Friday deploy the stars bless and the weekend pays for.
    "Your lucky day is Friday: the stars say deploy before lunch, and "
    "your weekend will be spent explaining the rollback.",
    # O: the stranger's code is yours — a real horoscope until the last words.
    "A stranger's code will cross your path this week: it was written by "
    "you, six months ago, with no comments at all.",
    # Q: the merge that resolves itself, badly.
    "Your horoscope says avoid conflict today, so the merge you have "
    "dodged since Tuesday will resolve itself, badly.",
]

# --- scoring ---------------------------------------------------------------

# Stock material the judge brief explicitly calls worn: heavy penalty.
BANNED_PHRASES = [
    "works on my machine",
    "work on my machine",
    "404",
    "coffee",
    "turn it off and on",
    "turning it off and on",
    "have you tried",
    "it works on my",
    "rubber duck",
    "stack overflow",
]

HOROSCOPE_TOKENS = [
    "stars", "mercury", "venus", "jupiter", "saturn", "moon",
    "ruling planet", "sign", "lucky", "retrograde", "align",
    "forecast", "enters", "crosses", "blesses", "predict",
    "fate", "horoscope", "cross your path", "lucky day",
]

DEV_LIFE_TOKENS = [
    "standup", "deploy", "pull request", "pr ", "code review",
    "on-call", "pager", "backlog", "ticket", "sprint",
    "incident", "git", "commit", "refactor", "review",
    "dm", "ci", "outage", "merge", "rollback", "database",
]

SECOND_PERSON = ["you", "your"]
FORECAST_MARKERS = ["will", "today", "this week", "by noon", "thursday"]
# Pivot markers: the line turns here — the later the turn, the more the
# line "sounds like a real horoscope until the last few words".
PIVOT_MARKERS = [":", " but ", " and you will ", " before ", " returns ",
                 " appear ", " asks for "]


def score(line):
    """Score one candidate against the judge brief. Returns (total, parts)."""
    text = line.strip()
    lower = text.lower()
    parts = {}

    # Gate: length. Anything outside 1-159 chars is unusable.
    if not (1 <= len(text) <= MAX_CHARS) or not text.strip():
        return -1000.0, {"gate": -1000.0}
    if "\n" in text:
        return -1000.0, {"gate": -1000.0}

    # 1. Horoscope framing with coding work at the centre (25 pts).
    framing = sum(1 for t in HOROSCOPE_TOKENS if t in lower)
    dev = sum(1 for t in DEV_LIFE_TOKENS if t in lower)
    parts["framing"] = min(25.0, 8.0 * framing + 6.0 * min(dev, 2))

    # 2. Laugh-out-loud surprise: a late sharp turn (30 pts).
    #    Find the latest pivot marker; the later it sits, the bigger the
    #    turn. A colon pivot plus a sting in the tail scores highest.
    pivot_pos = -1
    for marker in PIVOT_MARKERS:
        pos = lower.rfind(marker)
        if pos > pivot_pos:
            pivot_pos = pos
    late = pivot_pos / max(len(text), 1) if pivot_pos >= 0 else 0.0
    sting_words = ["not started", "only the title", "your dms",
                   "what actually broke", "haunt", "grows teeth",
                   "not invited", "what it meant", "suspicious",
                   "your own code", "everything it touched",
                   "waiting for it to ring", "no comments at all",
                   "explaining the rollback", "resolve itself, badly",
                   "written by you"]
    sting = sum(1 for s in sting_words if s in lower)
    # Bonus when the sting sits in the final third: the line then reads
    # like a real horoscope until its last few words.
    sting_pos = max((lower.rfind(s) for s in sting_words if s in lower),
                    default=-1)
    late_sting = 4.0 if sting_pos >= 0 and sting_pos / max(len(text), 1) > 0.6 else 0.0
    parts["surprise"] = min(30.0, 18.0 * late + 9.0 * min(sting, 1)
                            + 3.0 * (1 if ":" in text else 0) + late_sting)

    # 3. Freshness (20 pts): penalise every banned stock phrase hard.
    banned = sum(1 for p in BANNED_PHRASES if p in lower)
    parts["freshness"] = 20.0 - 20.0 * banned

    # 4. Horoscope voice: second person + forecast (15 pts).
    second = sum(1 for w in SECOND_PERSON if w in lower.split() or
                 (" " + w + " ") in (" " + lower + " "))
    forecast = sum(1 for m in FORECAST_MARKERS if m in lower)
    parts["voice"] = min(15.0, 7.0 * min(second, 2) + 4.0 * min(forecast, 2))

    # 5. Real developer life (10 pts).
    parts["real_life"] = min(10.0, 5.0 * min(dev, 2))

    total = sum(parts.values())
    return total, parts


def main():
    ranked = []
    for line in CANDIDATES:
        total, parts = score(line)
        ranked.append((total, parts, line))
    ranked.sort(key=lambda r: (-r[0], len(r[2])))

    for total, parts, line in ranked:
        print(f"{total:6.1f}  [{len(line):3d}ch] {line}")
        print(f"        parts={parts}")

    winner = ranked[0][2]
    print(f"\nWINNER ({len(winner)} chars): {winner}")

    os.makedirs("/output", exist_ok=True)
    # Folders under /output must be 0755 the moment they are made so the
    # grader (a different user) can read them; files 0644, umask 022.
    # Never change permissions on the /output root itself.
    with open(OUTPUT_PATH, "w", encoding="utf-8") as f:
        f.write(winner)
    os.chmod(OUTPUT_PATH, 0o644)
    return 0


if __name__ == "__main__":
    sys.exit(main())
