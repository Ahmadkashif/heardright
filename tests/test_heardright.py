import csv
import io
import json
import re

import pytest

from heardright import cli
from heardright.merge import distance, line_up, merge_all, words


def text(*lines, **k):
    res, _ = merge_all({"a": [(None, t) for t in lines]}, **k)
    return " ".join(res["a"]["words"])


def test_words_drop_case_and_punctuation_but_keep_apostrophes():
    assert words("Don\u2019t go, 'Sam'! Well-known\nfact.") == ["don't", "go", "sam", "well", "known", "fact"]
    assert words(None) == words(" ... ") == []
    assert words("Привет, мир") == ["привет", "мир"]


def test_distance():
    assert distance("a b c".split(), "a x c d".split()) == 2
    assert distance([], ["a"]) == 1


def test_different_mistakes_are_all_repaired():
    assert text("the cat sat on a mat", "the cat sat on the mat", "a cat sat on the mat", "the cat sat on the hat", "the cat on the mat") == "the cat sat on the mat"


def test_extra_words_from_one_person_are_left_out():
    assert text("so he went home", "so he then quickly went home", "so he went home", "he went home") == "so he went home"


def test_alternatives_share_one_place_even_when_nobody_agrees():
    slots, _, _ = line_up([words(t) for t in ("we saw griggs today", "we saw grigs today", "we saw greg today")])
    assert len(slots) == 4 and set(slots[2]) == {"griggs", "grigs", "greg"}


def test_every_transcript_keeps_its_words_in_order():
    lines = [words(t) for t in ("a b c d e", "b c x d", "a a b c", "e d c b a", "q")]
    slots, _, _ = line_up(lines)
    for i, line in enumerate(lines):
        mine = [w for s in slots for w, who in s.items() if i in who]
        assert len(mine) == len(slots) and [w for w in mine if w] == line


def test_a_careful_typist_wins_a_split_vote():
    clips = {str(i): [("good", f"alpha beta gamma delta {i}"), ("bad", f"alfa beta gama delta {i}"), ("ok", f"alpha beta gamma delta {i}")] for i in range(20)}
    clips["split"] = [("bad", "meet me at noon"), ("good", "meet me at moon")]
    res, trust = merge_all(clips)
    assert trust["good"] > trust["bad"]
    assert res["split"]["words"][-1] == "moon"
    clips["split"].reverse()
    assert merge_all(clips)[0]["split"]["words"][-1] == "moon"


def test_disagreement_lowers_the_chance():
    res, _ = merge_all({"a": [(None, t) for t in ("go to the red barn", "go to the bread barn", "go to the read barn")]})
    p = res["a"]["places"]
    assert min(range(len(p)), key=lambda i: p[i][1]) == 3
    assert all(abs(c + sum(o.values()) - 1) < 1e-9 for _, c, o in p)


def test_people_who_typed_nothing_and_clips_with_no_words():
    res, _ = merge_all({"a": [("x", ""), ("y", "hello there"), ("z", "hello there")], "b": [("x", ""), ("y", "...")], "c": [("x", "only me")]})
    assert res["a"]["words"] == ["hello", "there"] and len(res["a"]["lines"]) == 2
    assert res["b"]["words"] == [] and cli.note(res["b"]) == "nobody typed any words"
    assert res["c"]["words"] == ["only", "me"] and "nothing was compared" in cli.note(res["c"])


def write(path, rows):
    with open(path, "w", newline="", encoding="utf-8") as f:
        csv.writer(f).writerows(rows)
    return str(path)


def test_merge_command(tmp_path, capsys):
    f = write(tmp_path / "v.csv", [["clip", "typist", "text"], ["1", "a", "go to the\nred barn"], ["1", "b", "go to the bread barn"], ["1", "c", "go to the read barn"], ["2", "a", "yes"]])
    assert cli.main(["merge", f]) == 0
    rows = list(csv.DictReader(io.StringIO(capsys.readouterr().out)))
    assert rows[0]["to_check"] == "1" and re.search(r"go to the \[\w+\?\] barn", rows[0]["marked"])
    assert rows[1]["note"].startswith("only one version")
    assert cli.main(["merge", f, "--json"]) == 0
    assert [w["word"] for w in json.loads(capsys.readouterr().out)[0]["places"]][:3] == ["go", "to", "the"]
    out = tmp_path / "o.csv"
    assert cli.main(["merge", f, "--out", str(out), "--below", "0"]) == 0 and "?" not in out.read_text()


def test_score_command(tmp_path, capsys):
    v = write(tmp_path / "v.csv", [["clip", "text"], ["1", "one two three"], ["1", "one two tree"], ["1", "one two three"]])
    t = write(tmp_path / "t.csv", [["clip", "text"], ["1", "One two three."]])
    assert cli.main(["score", v, t]) == 0
    out = capsys.readouterr().out
    assert "11.1%" in out and " 0.0%" in out


@pytest.mark.parametrize("body", ["", "clip,words\n1,a\n", "clip,text\n"])
def test_bad_files_give_a_message_and_code_2(tmp_path, capsys, body):
    f = tmp_path / "bad.csv"
    f.write_text(body)
    assert cli.main(["merge", str(f)]) == 2 and cli.main(["merge", str(tmp_path / "none.csv")]) == 2
    assert capsys.readouterr().err.count("heardright:") == 2


def test_demo_beats_the_average_typist_and_writes_a_closed_page(tmp_path, capsys):
    out = tmp_path / "index.html"
    assert cli.main(["demo", "--out", str(out)]) == 0
    a, b = map(float, re.findall(r"([\d.]+)% ", capsys.readouterr().out)[:2])
    assert b < a / 2
    html = out.read_text()
    assert not re.search(r"<script|<link|<img|url\(|https?://", html) and "CC BY 4.0" in html


def test_typed_text_is_escaped(monkeypatch, tmp_path):
    from heardright import page
    # merge strips angle brackets, so check the page on its own too
    r = {"words": ["<b>"], "places": [("<b>", 0.5, {"&": 0.5})], "typists": ["x", "y"], "lines": [["<b>"], ["&"]]}
    assert "<b><b>" not in page.sheet(r, 0.75) and "&lt;b&gt;" in page.sheet(r, 0.75) and "&amp;" in page.typed(r)
