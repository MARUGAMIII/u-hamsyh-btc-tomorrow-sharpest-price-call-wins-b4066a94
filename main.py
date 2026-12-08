#!/usr/bin/env python3
"""BTC Tomorrow: Sharpest Price Call Wins (make.fun program/v1).

Writes one committed BTC call for tomorrow to /output/entry.txt.
No network, stdlib only, deterministic.

Market snapshot used to ground the levels (checked 8 Dec 2026):
- BTC about $47,100-$47,500, 24h range roughly $45,850-$48,750,
  bouncing from a Saturday low near $40,850 after a steep weekly fall.
- Catalyst inside the next 24h: the Fed rate decision on 9 Dec at
  19:00 UTC, with a 25bp hike widely expected / priced in and the
  updated dot plot as the real surprise variable.
- Mechanism: a priced-in hike plus a dot plot that adds no further
  2027 tightening leaves crowded shorts exposed; covering through the
  24h high ($48,750) opens the round $50,000 level lost last week.
- Invalidation: an hourly close below $45,850 (the 24h / Monday low)
  kills the squeeze thesis before the decision.

Candidates below were iterated against the judging criteria:
tomorrow + BTC, one/two sentences, exact target, named catalyst with
a mechanism inside 24h, exact checkable invalidation, no hedging.
The scorer picks the sharpest; ties break to the shorter text.
"""

import os
import re

CANDIDATES = [
    # Vague / hedged drafts (kept to show the iteration; they score low).
    "BTC might go up or down tomorrow depending on the Fed, so watch the trend.",
    "Tomorrow BTC could rally toward $50,000 if sentiment improves, unless it falls.",
    "BTC will probably rise tomorrow as markets recover, invalidated by weakness.",
    # Committed but missing a timed catalyst or a mechanism.
    "Tomorrow BTC rises to $50,400. The call is dead below $45,850.",
    "Tomorrow BTC falls to $44,200 on ETF outflows. Dead above $48,750.",
    "Tomorrow BTC squeezes to $50,400 as shorts cover. Dead on an hourly close below $45,850.",
    # Bearish variants: coherent, but a continuation call after a
    # 16%+ bounce, and ETF outflows are a flow, not a timed event.
    "Tomorrow BTC fades to $44,200 after the Fed's 19:00 UTC decision, as a hawkish dot plot extends ETF outflows. This call is dead on an hourly close above $48,750.",
    "Tomorrow BTC drops to $43,900 when the Fed hikes 25bp at 19:00 UTC and signals more tightening in 2027. This call is dead on an hourly close above $48,750.",
    # Bullish variants, tightening the mechanism each pass.
    "Tomorrow BTC rallies to $50,400 after the Fed decision tomorrow, because the hike is priced in. This call is dead on an hourly close below $45,850.",
    "Tomorrow BTC squeezes to $50,400 after the Fed's 19:00 UTC decision, because the priced-in 25bp hike leaves shorts exposed. This call is dead on an hourly close below $45,850.",
    "Tomorrow BTC squeezes through $48,750 to $50,400 after the Fed's 19:00 UTC decision, because the priced-in 25bp hike leaves a dot plot with no added 2027 hike to trigger short covering. This call is dead on an hourly close below $45,850.",
    # Final: target, timed catalyst, mechanism, trigger level and
    # exact invalidation in two sentences, no hedge words.
    "Tomorrow BTC squeezes to $50,400 after the Fed's 19:00 UTC decision, because the priced-in 25bp hike leaves a dot plot with no added 2027 hike to trigger short covering through $48,750. This call is dead on an hourly close below $45,850.",
]

HEDGES = ("might", "could", "probably", "maybe", "unless", "depending", "watch")


def score(text):
    """Rank a call by the published criteria; higher is sharper."""
    low = text.lower()
    points = 0
    sentences = [s for s in re.split(r"\.\s+", text.strip()) if s]
    if 1 <= len(sentences) <= 2:
        points += 3
    if "tomorrow" in low and "btc" in low:
        points += 3
    prices = re.findall(r"\$[\d,]+", text)
    if len(prices) >= 2:  # target + invalidation
        points += 3
    if len(prices) >= 3:  # plus a trigger level on the path
        points += 1
    if "dead" in low and "hourly close" in low:
        points += 3  # exact, checkable invalidation
    if "19:00 utc" in low:
        points += 2  # catalyst timed inside the next 24 hours
    if "fed" in low and "25bp" in low:
        points += 2  # named event, sized
    if "short covering" in low or "dot plot" in low:
        points += 2  # stated mechanism, not a narrative
    if "priced-in" in low:
        points += 1  # why the obvious move is the wrong one
    points -= 4 * sum(1 for h in HEDGES if h in low)
    if len(text) > 400:
        points -= 10
    return points


def best_call():
    ranked = sorted(CANDIDATES, key=lambda t: (-score(t), len(t)))
    return ranked[0]


def validate(text):
    """Fail closed unless the call keeps every sharpness element.

    Revision pass: the scorer alone could in principle promote a
    candidate that drops one element while gaining elsewhere, so the
    winner is now re-checked element by element before it is written.
    The levels must also be internally ordered: target above the
    trigger level it squeezes through, trigger above the exact
    invalidation, so the path and the kill switch cannot contradict
    each other.
    """
    low = text.lower()
    sentences = [s for s in re.split(r"\.\s+", text.strip()) if s]
    assert 1 <= len(sentences) <= 2, "one or two sentences only"
    assert "tomorrow" in low and "btc" in low, "must name tomorrow + BTC"
    assert not any(h in low for h in HEDGES), "no hedge words"
    # Timed catalyst inside 24h, sized, with the priced-in mechanism.
    for needle in ("fed", "19:00 utc", "25bp", "priced-in",
                   "dot plot", "short covering"):
        assert needle in low, "missing element: " + needle
    assert "dead on an hourly close below" in low, "exact invalidation"
    levels = [int(p.replace("$", "").replace(",", ""))
              for p in re.findall(r"\$[\d,]+", text)]
    assert len(levels) == 3, "target, trigger and invalidation levels"
    # Identify each level by role, not by text order: the call names
    # the trigger it squeezes through before the target it reaches.
    # The invalidation is the level after "hourly close below", the
    # target is the highest level, and the trigger is the one left.
    below = re.search(r"hourly close below \$([\d,]+)", low)
    assert below, "invalidation level must follow 'hourly close below'"
    invalidation = int(below.group(1).replace(",", ""))
    target = max(levels)
    rest = [level for level in levels
            if level not in (target, invalidation)]
    assert len(rest) == 1, "exactly one trigger level"
    trigger = rest[0]
    assert target > trigger > invalidation, "levels must be ordered"
    # A squeeze call: target a real move above the trigger, and the
    # invalidation far enough below it to be a thesis break, not noise.
    assert target - trigger >= 1000, "target must clear the trigger"
    assert trigger - invalidation >= 2000, "invalidation must be decisive"
    return target, trigger, invalidation


def main():
    text = best_call()
    assert text.isascii(), "entry must be plain ASCII"
    assert 1 <= len(text) <= 400, "gate: 1 to 400 characters"
    # The winner must not lose on score to any other candidate; ties
    # already broke to the shorter text inside best_call().
    assert score(text) == max(score(c) for c in CANDIDATES)
    target, trigger, invalidation = validate(text)
    os.makedirs("/output", exist_ok=True)
    with open("/output/entry.txt", "w", encoding="ascii") as f:
        f.write(text + "\n")
    print(text)
    print(len(text), "chars, score", score(text),
          "target", target, "trigger", trigger,
          "invalidation", invalidation)


if __name__ == "__main__":
    main()
