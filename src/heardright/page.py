"""The demo page: merged text laid out like a song sheet, with the words people typed instead underneath."""
from collections import Counter
from html import escape

from .merge import distance, line_up

CSS = """
:root{--ink:#14213d;--dim:#5b6785;--paper:#eaf0fb;--card:#fff;--mark:#ffd23f;--line:#c5d1ea;--blue:#2448c8}
*{box-sizing:border-box}body{margin:0;background:var(--paper);color:var(--ink);font:16px/1.5 "Trebuchet MS","Segoe UI",sans-serif}
main{max-width:960px;margin:0 auto;padding:36px 20px 60px}h1{font-size:clamp(28px,5.4vw,46px);line-height:1.1;margin:0 0 12px;letter-spacing:-.02em;max-width:17em}
h2{font-size:21px;margin:44px 0 6px}p{margin:0 0 12px;max-width:42em}.tag{color:var(--blue);font-weight:700;margin:0 0 10px}
.card{background:var(--card);border-radius:14px;padding:20px 20px 16px;margin:14px 0}
.typed{margin:0;padding:0;list-style:none;color:var(--dim);font-size:15px}.typed li{padding:5px 0;border-bottom:1px solid var(--line)}.typed li:last-child{border:0}.typed b{color:#b3261e;font-weight:400;text-decoration:underline;text-underline-offset:3px}
.sheet{display:flex;flex-wrap:wrap;gap:12px 11px;align-items:flex-start}.w{display:flex;flex-direction:column;font-size:21px;line-height:1.25}
.w>span{align-self:flex-start;border-radius:4px}.w small{font-size:13px;color:var(--dim);line-height:1.35}.q>span{background:var(--mark);padding:0 5px;margin:0 -5px}.none>span{color:var(--dim)}
.say{margin:14px 0 0;font-size:14.5px;color:var(--dim)}.say b{color:var(--ink)}
.bars{display:grid;grid-template-columns:auto 1fr;gap:9px 14px;align-items:center;margin:0}.bars dt{text-align:right}.bars dd{margin:0;display:flex;align-items:center;gap:8px;font-weight:700}.bars i{display:block;height:20px;background:#9fb1dc;border-radius:3px}.bars .me i{background:var(--blue)}
.key{font-size:14.5px;color:var(--dim)}.key mark{background:var(--mark);color:var(--ink);padding:0 5px;border-radius:4px}
footer{margin-top:44px;font-size:14px;color:var(--dim)}
@media(max-width:560px){.bars{grid-template-columns:1fr;gap:2px}.bars dt{text-align:left}.bars dd{margin-bottom:9px}.w{font-size:19px}.card{padding:16px 14px}}
"""


def sheet(result, below):
    slots = line_up(result["lines"])[0]
    out = []
    for (word, chance, _), s in zip(result["places"], slots):
        if not word and chance >= below:
            continue
        rest = Counter({w: len(v) for w, v in s.items() if w != word}).most_common(3)
        low = "".join(f"<small>{escape(w) or 'nothing'}{f' &times;{n}' if n > 1 else ''}</small>" for w, n in rest)
        out.append(f'<div class="w{" q" if chance < below else ""}{"" if word else " none"}"><span>{escape(word) or "&ndash;"}</span>{low}</div>')
    return f'<div class="sheet">{"".join(out)}</div>'


def typed(result):
    """Each typed version, with the words that differ from the merged text underlined."""
    out = []
    slots = line_up(result["lines"])[0]
    for i in range(len(result["lines"])):
        row = []
        for (word, _, _), s in zip(result["places"], slots):
            mine = next((w for w, v in s.items() if i in v), "")
            if mine:
                row.append(escape(mine) if mine == word else f"<b>{escape(mine)}</b>")
        out.append(f"<li>{' '.join(row)}</li>")
    return f'<ol class="typed">{"".join(out)}</ol>'


def build(t, truth, below):
    results = t["results"]
    gain = {k: (min(distance(truth[k], l) for l in r["lines"]) - distance(truth[k], r["words"]), len(truth[k])) for k, r in results.items()}
    first = max(gain, key=lambda k: gain[k])
    r = results[first]
    slips = [distance(truth[first], l) for l in r["lines"]]
    wrong = distance(truth[first], r["words"])
    top = max(t["typist"], t["merged"]) / t["words"]

    def bar(name, x, me=""):
        return f'<dt>{name}</dt><dd class="{me}"><i style="width:{x / t["words"] / top * 72:.1f}%"></i>{x / t["words"]:.1%}</dd>'

    more = []
    for k in [k for k in results if k != first][:6]:
        d = distance(truth[k], results[k]["words"])
        right = "Every word is right." if d == 0 else f"Off by {d} word{'s' * (d > 1)}. The right text: <b>{escape(' '.join(truth[k]))}</b>"
        more.append(f'<div class="card">{sheet(results[k], below)}<p class="say">{right}</p></div>')
    verdict = "gets every word right" if wrong == 0 else f"is off by {wrong}"
    return f"""<!doctype html><html lang="en"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>heardright</title><style>{CSS}</style><main>
<p class="tag">heardright</p>
<h1>Seven people typed this clip. None got it all right.</h1>
<p>Each made between {min(slips)} and {max(slips)} mistakes. The merged version {verdict}. This is the tool's best result among the {t["clips"]} example clips. Others are below.</p>
<div class="card">{typed(r)}</div>
<h2>Merged</h2>
<div class="card">{sheet(r, below)}</div>
<p class="key">Small words are what other people typed at that place. <mark>Yellow</mark> means the tool is less than {below:.0%} sure, so someone should listen again. A dash means it left out a word that some people typed.</p>
<h2>Words wrong, {t["clips"]} example clips</h2>
<div class="card"><dl class="bars">{bar("One typist, on average", t["typist"])}{bar("Merged", t["merged"], "me")}</dl></div>
<p>It marks {t["check"]} of {t["places"]} places to listen to again.</p>
<h2>More clips</h2>
{"".join(more)}
<footer>Typed versions: CrowdSpeech, &copy; YANDEX LLC, 2021, CC BY 4.0. Right texts: LibriSpeech, CC BY 4.0. Capitals and punctuation removed. These clips were not used to tune the tool, but they are a small sample. The full test is in the README.</footer>
</main></html>
"""
