"""Fit the five weights on half of the dev clips, and score every method on the other half."""
import hashlib, pathlib, sys, time
import numpy as np
sys.path[:0] = [str(pathlib.Path(__file__).resolve().parent.parent / "src"), str(pathlib.Path(__file__).resolve().parent)]
from data import load  # noqa: E402
from heardright import merge as M  # noqa: E402

LIMIT = int(sys.argv[1]) if len(sys.argv) > 1 else None

def wer(truth, get):
    e = n = 0
    for k, t in truth.items():
        t = M.words(t); e += M.distance(t, get(k)); n += len(t)
    return e / n

def problems(clips, truth, trust):
    """Facts for each slot with a disagreement, and which candidate is right."""
    lines = {c: [(w, M.words(t)) for w, t in v] for c, v in clips.items()}
    lines = {c: [(w, l) for w, l in v if l] for c, v in lines.items()}
    out = []
    for c, v in lines.items():
        if not v: continue
        slots, closest, near = M.line_up([l for _, l in v])
        rows = M.facts(slots, closest, near, [trust.get(w, 1.0) for w, _ in v])
        right = [""] * len(slots)
        for at, w in M.fit_to([{x: len(i) for x, i in s.items()} for s in slots], M.words(truth[c])):
            if at is not None: right[at] = w or ""
        out += [(np.array(list(r.values())), list(r).index(g)) for r, g in zip(rows, right) if len(r) > 1 and g in r]
    return out

def fit(probs, l2=1e-3, steps=400):
    k = max(len(x) for x, _ in probs); X = np.zeros((len(probs), k, len(M.FACTS))); mask = np.zeros((len(probs), k), bool)
    for i, (x, _) in enumerate(probs): X[i, :len(x)] = x; mask[i, :len(x)] = True
    y = np.array([g for _, g in probs]); w = np.zeros(X.shape[2]); m = v = 0
    for t in range(1, steps + 1):
        s = np.where(mask, X @ w, -1e9); p = np.exp(s - s.max(1, keepdims=True)); p /= p.sum(1, keepdims=True)
        g = (np.einsum("ij,ijk->k", p, X) - X[np.arange(len(y)), y].sum(0)) / len(y) + l2 * w
        m = .9 * m + .1 * g; v = .99 * v + .01 * g * g
        w -= .1 * (m / (1 - .9 ** t)) / (np.sqrt(v / (1 - .99 ** t)) + 1e-9)
    return w

def marks(truth, res):
    """How well a low chance points at wrong places, next to the plain share of votes."""
    rows = []
    for k, t in truth.items():
        pl = res[k]["places"]
        got = [w for w, _, _ in pl]
        n = 0
        for at, w in M.fit_to([{x: 1} for x in got], M.words(t)) if pl else []:
            if at is None: n += 1
            else: rows.append((pl[at][1], (w or "") != got[at], len(pl[at][2]) == 0))
    rows.sort(key=lambda r: r[0])
    bad = sum(r[1] for r in rows)
    for f in (.05, .1, .2):
        c = int(len(rows) * f); print("   least sure", f, "hold", round(sum(r[1] for r in rows[:c]) / bad, 3), "of wrong places, up to chance", round(rows[c][0], 3))
    for lo, hi in ((0, .5), (.5, .7), (.7, .9), (.9, .99), (.99, 1.01)):
        g = [r for r in rows if lo <= r[0] < hi]; print("   chance", lo, hi, len(g), "right", round(1 - sum(r[1] for r in g) / max(1, len(g)), 3))
    print("   all agree and wrong", sum(r[1] and r[2] for r in rows), "of", bad)


if __name__ == "__main__":
    plain, kept = M.line_up, {}
    M.line_up = lambda lines: kept.setdefault(k, None) or kept.__setitem__(k, plain(lines)) or kept[k] if (k := tuple(map(tuple, lines))) else None
    half = lambda k: int(hashlib.sha256(k.encode()).hexdigest(), 16) % 2
    data = {p: load(p, LIMIT) for p in ("dev-clean", "dev-other")}
    t0 = time.time(); w = None
    for turn in range(2):
        probs = []; score = {}
        for p, (clips, truth, pub) in data.items():
            res, trust = M.merge_all(clips, w)
            val = {k: v for k, v in truth.items() if half(k)}
            score[p] = wer(val, lambda k: res[k]["words"])
            probs += problems({k: v for k, v in clips.items() if not half(k)}, truth, trust)
        print("turn", turn, score, round(time.time() - t0)); w = list(fit(probs)); print(dict(zip(M.FACTS, np.round(w, 2))), len(probs))
    for p, (clips, truth, pub) in data.items():
        val = {k: v for k, v in truth.items() if half(k)}
        res, _ = M.merge_all(clips, w)
        print(p, len(val), "ours", round(wer(val, lambda k: res[k]["words"]), 4), "votes only", round(score[p], 4),
              {m: round(wer(val, lambda k: M.words(pub[k][m])), 4) for m in ("rover_result", "rasa_result", "hrrasa_result", "t5_result")},
              "first typist", round(wer(val, lambda k: M.words(clips[k][0][1])), 4))
        marks(val, res)
    print("FIT =", [round(float(x), 3) for x in w], round(time.time() - t0))
