"""Score the frozen method on the test parts of CrowdSpeech: score.py test-clean test-other"""
import json, pathlib, random, sys
sys.path[:0] = [str(pathlib.Path(__file__).resolve().parent.parent / "src"), str(pathlib.Path(__file__).resolve().parent)]
from data import load  # noqa: E402
from heardright import merge as M  # noqa: E402

for part in sys.argv[1:]:
    clips, truth, pub = load(part)
    plain, kept = M.line_up, {}

    def line_up(lines):
        k = tuple(map(tuple, lines))
        if k not in kept:
            kept[k] = plain(lines)
        return kept[k]

    M.line_up = line_up
    res, _ = M.merge_all(clips)
    flat, _ = M.merge_all(clips, rounds=1)
    M.line_up = plain
    methods = {"heardright": lambda k: res[k]["words"], "heardright, all typists equal": lambda k: flat[k]["words"],
               **{n: (lambda k, m=m: M.words(pub[k][m])) for n, m in (("ROVER", "rover_result"), ("RASA", "rasa_result"), ("HRRASA", "hrrasa_result"), ("T5, trained", "t5_result"))}}
    err = {m: [] for m in methods}; one, best, size, place = [], [], [], []
    for k, t in truth.items():
        t = M.words(t); size.append(len(t))
        for m, f in methods.items():
            err[m].append(M.distance(t, f(k)))
        each = [M.distance(t, M.words(x)) for _, x in clips[k]]
        one.append(sum(each) / len(each)); best.append(min(each))
        pl = res[k]["places"]
        for at, w in M.fit_to([{w: 1} for w, _, _ in pl], t) if pl else []:
            if at is not None:
                place.append((pl[at][1], (w or "") != pl[at][0]))
    n = sum(size); place.sort(key=lambda r: r[0]); bad = sum(b for _, b in place)
    rng = random.Random(0); ids = range(len(size)); gains = {"ROVER": [], "T5, trained": []}
    for _ in range(1000):
        s = rng.choices(ids, k=len(size)); d = sum(size[i] for i in s)
        for m in gains:
            gains[m].append(sum(err[m][i] - err["heardright"][i] for i in s) / d)
    out = {"part": part, "clips": len(size), "words": n, "versions": sum(map(len, clips.values())),
           "wer": {**{m: round(sum(e) / n, 4) for m, e in err.items()}, "one typist, on average": round(sum(one) / n, 4), "best typist of each clip, known only with the answer": round(sum(best) / n, 4)},
           "lead_over": {m: [round(sum(err[m]) / n - sum(err["heardright"]) / n, 4)] + [round(sorted(g)[i], 4) for i in (25, 974)] for m, g in gains.items()},
           "marks": {str(f): round(sum(b for _, b in place[:int(len(place) * f)]) / bad, 3) for f in (.05, .1, .2)},
           "chance_bands": [[lo, hi, len(g), round(1 - sum(b for _, b in g) / max(1, len(g)), 3)] for lo, hi in ((0, .5), (.5, .7), (.7, .9), (.9, .99), (.99, 1.01)) for g in [[r for r in place if lo <= r[0] < hi]]]}
    (pathlib.Path(__file__).resolve().parent.parent / "study" / f"{part}.json").write_text(json.dumps(out, indent=1) + "\n")
    print(json.dumps(out))
