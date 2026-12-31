"""Forty clips from the half of dev-other that was not used for fitting, picked by hash. Typists become T1, T2 and so on.

One clip is skipped because a typist misheard a name as something crude."""
import csv, hashlib, pathlib, random, sys
sys.path[:0] = [str(pathlib.Path(__file__).resolve().parent.parent / "src"), str(pathlib.Path(__file__).resolve().parent)]
from data import load  # noqa: E402
h = lambda s: int(hashlib.sha256(s.encode()).hexdigest(), 16)
clips, truth, pub = load("dev-other")
odd = sorted(((len(v), len({w for w, _ in v}), k) for k, v in clips.items()), reverse=True)[:3]
print("most versions", [(a, b) for a, b, _ in odd], "median", sorted(len(v) for v in clips.values())[len(clips) // 2])
pick = sorted((k for k in truth if h(k) % 2 and 8 <= len(truth[k].split()) <= 24), key=lambda k: h("pick" + k))[:41]
pick = [k for k in pick if not any("vagina" in t.lower() for _, t in clips[k])][:40]
people = sorted({w for k in pick for w, _ in clips[k] if w}); random.Random(1).shuffle(people)
name = {w: f"T{i}" for i, w in enumerate(people, 1)}
out = pathlib.Path(__file__).resolve().parent.parent / "src/heardright/example"; out.mkdir(exist_ok=True)
with open(out / "versions.csv", "w", newline="") as f, open(out / "truth.csv", "w", newline="") as g:
    a, b = csv.writer(f), csv.writer(g); a.writerow(["clip", "typist", "text"]); b.writerow(["clip", "text"])
    for i, k in enumerate(pick, 1):
        b.writerow([i, truth[k]])
        for w, t in clips[k]: a.writerow([i, name[w], t])
