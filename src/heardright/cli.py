"""Command line: merge, score, demo."""
import argparse
import csv
import json
import sys
from pathlib import Path

from . import page
from .merge import distance, merge_all, words

EXAMPLE = Path(__file__).parent / "example"


class BadInput(Exception):
    pass


def read(path, need):
    """Rows of a CSV or TSV file as dicts, checked for the columns we need."""
    try:
        with (sys.stdin if str(path) == "-" else open(path, encoding="utf-8-sig", newline="")) as f:
            text = f.read()
    except (OSError, UnicodeDecodeError) as e:
        raise BadInput(f"cannot read {path}: {e}") from None
    head = text.split("\n", 1)[0]
    csv.field_size_limit(10_000_000)
    try:
        rows = list(csv.DictReader(text.splitlines(keepends=True), delimiter="\t" if "\t" in head else ","))
    except csv.Error as e:
        raise BadInput(f"{path}: {e}") from None
    missing = [c for c in need if c not in head.strip().replace('"', "").replace("\t", ",").split(",")]
    if missing:
        raise BadInput(f"{path} needs a column called {' and '.join(missing)}")
    if not rows:
        raise BadInput(f"{path} has no rows")
    return rows


def versions(path):
    clips = {}
    for r in read(path, ["clip", "text"]):
        clips.setdefault(r["clip"], []).append((r.get("typist") or None, r["text"] or ""))
    return clips


def flagged(result, below):
    """Places to listen to again: [(place, word or "", chance, others)]. A place left empty shows the word it nearly was."""
    return [(i, w, c, o) for i, (w, c, o) in enumerate(result["places"]) if c < below]


def marked(result, below):
    """The merged text with [word?] where someone should listen, and [?] where a word may be missing."""
    out = []
    for w, c, _ in result["places"]:
        if c >= below:
            out += [w] if w else []
        elif not (w == "" and out and out[-1] == "[?]"):
            out.append(f"[{w}?]")
    return " ".join(out)


def note(result):
    n = len(result["lines"])
    return "nobody typed any words" if n == 0 else "only one version, so nothing was compared" if n == 1 else ""


def cmd_merge(a):
    clips = versions(a.versions)
    results, _ = merge_all(clips)
    out = open(a.out, "w", encoding="utf-8", newline="") if a.out else sys.stdout
    try:
        if a.json:
            json.dump([{"clip": k, "text": " ".join(r["words"]), "versions": len(r["lines"]), "note": note(r),
                        "places": [{"word": w, "chance": round(c, 3), "others": {x: round(v, 3) for x, v in sorted(o.items(), key=lambda t: -t[1])}}
                                   for w, c, o in r["places"]]} for k, r in results.items()], out, indent=1, ensure_ascii=False)
            out.write("\n")
        else:
            w = csv.writer(out)
            w.writerow(["clip", "text", "marked", "to_check", "versions", "note"])
            for k, r in results.items():
                w.writerow([k, " ".join(r["words"]), marked(r, a.below), len(flagged(r, a.below)), len(r["lines"]), note(r)])
    finally:
        if a.out:
            out.close()
    places = sum(len(r["places"]) for r in results.values())
    n = sum(len(flagged(r, a.below)) for r in results.values())
    print(f"{len(results)} clips merged. {n} of {places} places to listen to again.", file=sys.stderr)
    return 0


def tally(clips, truth, below):
    """Compare the merged text and each typist with the right text."""
    both = [k for k in clips if k in truth]
    if not both:
        raise BadInput("no clip has the same name in both files")
    results, _ = merge_all(clips)
    n = sum(len(truth[k]) for k in both)
    if not n:
        raise BadInput("the right texts are empty")
    typed = {k: [distance(truth[k], words(t)) for _, t in clips[k]] for k in both}
    return {"results": results, "clips": len(both), "words": n, "merged": sum(distance(truth[k], results[k]["words"]) for k in both),
            "typist": sum(sum(v) / len(v) for v in typed.values()), "places": sum(len(results[k]["places"]) for k in both),
            "check": sum(len(flagged(results[k], below)) for k in both)}


def truths(path):
    return {r["clip"]: words(r["text"]) for r in read(path, ["clip", "text"])}


def cmd_score(a):
    t = tally(versions(a.versions), truths(a.truth), a.below)
    print(f"{t['clips']} clips, {t['words']} words")
    print(f"one typist, on average   {t['typist'] / t['words']:6.1%} of words wrong")
    print(f"merged                   {t['merged'] / t['words']:6.1%} of words wrong")
    return 0


def cmd_demo(a):
    truth = truths(EXAMPLE / "truth.csv")
    t = tally(versions(EXAMPLE / "versions.csv"), truth, a.below)
    print(f"{t['clips']} audiobook clips, typed by seven people each.")
    print(f"One typist gets {t['typist'] / t['words']:.1%} of words wrong on average. The merged text gets {t['merged'] / t['words']:.1%} wrong.")
    print(f"{t['check']} of {t['places']} places are marked to listen to again.")
    out = Path(a.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(page.build(t, truth, a.below), encoding="utf-8")
    print(f"Wrote {out}")
    return 0


def chance(x):
    v = float(x)
    if not 0 <= v <= 1:
        raise argparse.ArgumentTypeError("must be from 0 to 1")
    return v


def main(argv=None):
    p = argparse.ArgumentParser(prog="heardright", description="Merges several typed versions of one recording into one better version.")
    sub = p.add_subparsers(dest="cmd", required=True)
    m = sub.add_parser("merge", help="merge a CSV with the columns clip, text and, if you have it, typist")
    m.add_argument("versions")
    m.add_argument("--out", help="write here instead of the screen")
    m.add_argument("--json", action="store_true", help="give every place with its chance and the other words")
    s = sub.add_parser("score", help="compare with the right text, a CSV with the columns clip and text")
    s.add_argument("versions")
    s.add_argument("truth")
    d = sub.add_parser("demo", help="merge the example clips and write a page")
    d.add_argument("--out", default="demo/index.html")
    for x, f in ((m, cmd_merge), (s, cmd_score), (d, cmd_demo)):
        x.add_argument("--below", type=chance, default=0.75, help="mark places with a lower chance than this (0.75)")
        x.set_defaults(run=f)
    a = p.parse_args(argv)
    try:
        return a.run(a)
    except (BadInput, OSError) as e:
        print(f"heardright: {e}", file=sys.stderr)
        return 2
