"""How the result changes with fewer typists, on the half of dev-other not used for fitting."""
import hashlib, json, pathlib, sys
sys.path[:0] = [str(pathlib.Path(__file__).resolve().parent.parent / "src"), str(pathlib.Path(__file__).resolve().parent)]
from data import load  # noqa: E402
from heardright import merge as M  # noqa: E402
clips, truth, _ = load("dev-other")
keep = [k for k in truth if int(hashlib.sha256(k.encode()).hexdigest(), 16) % 2]
total = sum(len(M.words(truth[k])) for k in keep); out = {}
for n in (1, 2, 3, 4, 5, 7):
    res, _ = M.merge_all({k: clips[k][:n] for k in keep})
    sure = [0, 0]
    for k in keep:
        pl = res[k]["places"]
        for at, w in M.fit_to([{x: 1} for x, _, _ in pl], M.words(truth[k])) if pl else []:
            if at is not None and .9 <= pl[at][1] < .99:
                sure[0] += 1; sure[1] += (w or "") == pl[at][0]
    out[n] = {"wer": round(sum(M.distance(M.words(truth[k]), res[k]["words"]) for k in keep) / total, 4), "marked 0.90 to 0.99": sure[0], "of these right": round(sure[1] / max(1, sure[0]), 3)}
    print(n, out[n], flush=True)
(pathlib.Path(__file__).resolve().parent.parent / "study/fewer.json").write_text(json.dumps(out, indent=1) + "\n")
