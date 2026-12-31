"""Line up several transcripts of one clip and pick the best word at each place.

1. Typists are weighed by how often they agree with the merged text of all their clips.
2. The transcript closest to the others is the starting line. The rest are lined up to it, closest first.
3. At each place every typed word, and "nothing here", gets a score from a few plain facts, and the scores become chances.
"""
import math
import re
from collections import Counter, defaultdict
from functools import lru_cache

# Fitted on the dev parts of CrowdSpeech by scripts/fit.py. See FACTS for the meaning of each.
FACTS = ["trusted votes", "plain votes", "nothing here", "spelling support", "in the closest transcript"]
FIT = [4.421, 0.603, -0.609, 0.513, 0.542]


def words(text):
    """Lower case, letters, digits and apostrophes. A dash splits words."""
    text = (text or "").lower().replace("\u2019", "'").replace("\u2018", "'")
    out = re.sub(r"[^\w' ]", lambda m: "" if m[0] in ".,!?;:\"" else " ", text.replace("_", " ")).split()
    return [w for w in (x.strip("'") if x.strip("'") == "" or x[0] == x[-1] == "'" else x for x in out) if w]


@lru_cache(200_000)
def alike(a, b):
    """Shared letter pairs, 0 to 1."""
    if a == b:
        return 1.0
    p, q = (Counter(zip("^" + w, w + "$")) for w in (a, b))
    return 2 * sum((p & q).values()) / (len(a) + len(b) + 2)


def distance(a, b):
    """Words to change, add or drop to turn a into b."""
    row = list(range(len(b) + 1))
    for i, x in enumerate(a, 1):
        prev, row[0] = row[0], i
        for j, y in enumerate(b, 1):
            prev, row[j] = row[j], min(row[j] + 1, row[j - 1] + 1, prev + (x != y))
    return row[-1]


def fit_to(slots, line):
    """Line a transcript up with the slots so far. Returns [(slot number or None, word or None)]."""
    n, m = len(slots), len(line)
    skip = [1.0 - 0.6 * (("" in s) and s[""] / sum(s.values())) for s in slots]
    # cheapest way to pair the first i slots with the first j words
    cost = [[0.0] * (m + 1) for _ in range(n + 1)]
    for j in range(1, m + 1):
        cost[0][j] = cost[0][j - 1] + 1
    for i in range(1, n + 1):
        s, up, here, gap = slots[i - 1], cost[i - 1], cost[i], skip[i - 1]
        here[0] = up[0] + gap
        for j in range(1, m + 1):
            w = line[j - 1]
            c = up[j - 1] + (0.0 if w in s else 1.3 - 0.8 * max((alike(w, x) for x in s if x), default=0.0))
            if up[j] + gap < c:
                c = up[j] + gap
            if here[j - 1] + 1 < c:
                c = here[j - 1] + 1
            here[j] = c
    out, i, j = [], n, m
    while i or j:
        if i and j:
            s, w = slots[i - 1], line[j - 1]
            if abs(cost[i][j] - cost[i - 1][j - 1] - (0.0 if w in s else 1.3 - 0.8 * max((alike(w, x) for x in s if x), default=0.0))) < 1e-9:
                i, j = i - 1, j - 1
                out.append((i, w))
                continue
        if i and abs(cost[i][j] - cost[i - 1][j] - skip[i - 1]) < 1e-9:
            i -= 1
            out.append((i, None))
        else:
            j -= 1
            out.append((None, line[j]))
    return out[::-1]


def line_up(lines):
    """Slots across all transcripts: a list of {word or "": [transcript numbers]}, and the number of the closest one."""
    gaps = [[distance(a, b) / max(1, len(a), len(b)) for b in lines] for a in lines]
    order = sorted(range(len(lines)), key=lambda i: (sum(gaps[i]), i))
    slots, done = [{w: [order[0]]} for w in lines[order[0]]], [order[0]]
    for i in order[1:]:
        counts = [{w: len(v) for w, v in s.items()} for s in slots]
        new = []
        for at, w in fit_to(counts, lines[i]):
            if at is None:
                new.append({"": list(done), w: [i]})
            else:
                slots[at].setdefault(w or "", []).append(i)
                new.append(slots[at])
        slots = new
        done.append(i)
    return slots, order[0], [1 - sum(g) / max(1, len(lines) - 1) for g in gaps]


def facts(slots, closest, near, trust):
    """For each slot, its candidate words and five numbers for each (see FACTS)."""
    weight = [t * (0.25 + n) for t, n in zip(trust, near)]
    total = sum(weight) or 1.0
    out = []
    for s in slots:
        share = {w: sum(weight[i] for i in who) / total for w, who in s.items()}
        out.append({w: [share[w], len(who) / len(trust), float(w == ""),
                        sum(share[x] * alike(w, x) for x in s if x and x != w) if w else 0.0, float(closest in who)] for w, who in s.items()})
    return out


def choose(rows, fit=None):
    """[(word, chance, {other: chance})] from facts."""
    fit = fit or FIT
    out = []
    for r in rows:
        score = {w: sum(a * b for a, b in zip(fit, v)) for w, v in r.items()}
        high = max(score.values())
        e = {w: math.exp(s - high) for w, s in score.items()}
        total = sum(e.values())
        best = max(e, key=lambda w: (e[w], w))
        out.append((best, e[best] / total, {w: x / total for w, x in e.items() if w != best}))
    return out


def trust_from(errors):
    """Typist weights from (words wrong, words typed) by typist, pulled toward the average for people with little work."""
    wrong, typed = (sum(x[i] for x in errors.values()) for i in (0, 1))
    mean = min(0.9, max(0.01, wrong / max(1, typed)))
    out = {}
    for who, (w, n) in errors.items():
        rate = min(0.95, max(0.01, (w + 50 * mean) / (n + 50)))
        out[who] = max(0.05, math.log((1 - rate) / rate) + 1.5)
    return out


def merge_all(clips, fit=None, rounds=2):
    """clips: {clip: [(typist, text), ...]}. Returns {clip: result} and typist weights.

    A result is {"words": [...], "places": [(word, chance, others)], "typists": [...], "lines": [...]}.
    """
    lines = {c: [(who, words(t)) for who, t in v] for c, v in clips.items()}
    lines = {c: [(who, l) for who, l in v if l] for c, v in lines.items()}
    lined = {c: line_up([l for _, l in v]) for c, v in lines.items() if v}
    trust, out = {}, {}
    for turn in range(rounds):
        errors = defaultdict(lambda: [0, 0])
        for c, v in lines.items():
            if not v:
                out[c] = {"words": [], "places": [], "typists": [], "lines": []}
                continue
            slots, closest, near = lined[c]
            t = [trust.get(who, 1.0) for who, _ in v]
            places = choose(facts(slots, closest, near, t), fit)
            text = [w for w, _, _ in places if w]
            out[c] = {"words": text, "places": places, "typists": [who for who, _ in v], "lines": [l for _, l in v]}
            for who, l in v:
                if who is not None and turn < rounds - 1:
                    errors[who][0] += distance(l, text)
                    errors[who][1] += max(1, len(text))
        if turn < rounds - 1:
            trust = trust_from(errors)
    return out, trust
