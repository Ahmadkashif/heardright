import csv, pathlib
DATA = pathlib.Path(__file__).resolve().parent.parent / "data"

def load(part, limit=None):
    """clips {id: [(typist, text)]}, truth {id: text}, published {id: {method: text}}"""
    rd = lambda f: csv.DictReader(open(DATA / f"{part}-{f}.tsv", encoding="utf-8", newline=""), delimiter="\t")
    truth = dict(l.rstrip("\n").split("\t", 1) for l in open(DATA / f"{part}-gt.txt", encoding="utf-8"))
    keep = sorted(truth)[:limit]
    clips = {k: [] for k in keep}
    for r in rd("crowd"):
        if r["INPUT:audio"] in clips:
            clips[r["INPUT:audio"]].append((r["ASSIGNMENT:worker_id"], r["OUTPUT:transcription"] or ""))
    pub = {r["audio"]: r for r in rd("baselines")}
    return clips, {k: truth[k] for k in keep}, pub
