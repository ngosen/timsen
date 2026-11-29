import gzip
import random
import sys

import numpy as np
import pytest

from research import paths, train
from research import telex_typo as tt
from research.model import UNK, Model

CORPUS = ["tôi gõ phím rất nhanh", "bàn phím này gõ rất êm"] * 10


@pytest.fixture
def model(tmp_path, monkeypatch):
    monkeypatch.setattr(paths, "DATA", tmp_path)
    with gzip.open(tmp_path / "tiny.txt.gz", "wt", encoding="utf-8") as f:
        f.write("\n".join(CORPUS) + "\n")
    out = tmp_path / "tiny.npz"
    monkeypatch.setattr(sys, "argv", ["train", str(out), "tiny"])
    monkeypatch.setattr(train, "WORKERS", 1)
    train.main()
    return Model(out)


@pytest.fixture
def driver(tmp_path):
    """A stand-in core: it shows the keys as typed, and knows the words near two key strings."""
    path = tmp_path / "driver"
    path.write_text(
        f"#!{sys.executable}\n"
        "import sys\n"
        "near = {'phin': 'phím=n,nn phin=e', 'xyzzy': ''}\n"
        "for line in sys.stdin:\n"
        "    keys = line.strip()\n"
        "    print(keys + '\\t' + near.get(keys, '') if len(sys.argv) > 1 else keys)\n",
        encoding="utf-8",
    )
    path.chmod(0o755)
    return [str(path)]


def test_neighbours_follow_the_stagger_of_the_rows():
    assert all(b in tt.NEAR[a] and a in tt.NEAR[b] for a, b in ["mn", "bn", "df", "op", "aq", "sx"])
    assert "e" not in tt.NEAR["a"] and "c" not in tt.NEAR["s"] and "a" not in tt.NEAR["a"]


def test_each_kind_of_slip_changes_the_keys_its_own_way():
    rng = random.Random(3)
    keys = "nguowif"
    for _ in range(100):
        assert (
            len(tt.slip(keys, rng, "near"))
            == len(keys)
            != sum(a == b for a, b in zip(tt.slip(keys, rng, "near"), keys))
        )
        assert sorted(tt.slip(keys, rng, "swap")) == sorted(keys)
        assert len(tt.slip(keys, rng, "beside")) == len(tt.slip(keys, rng, "twice")) == len(keys) + 1
        assert len(tt.slip(keys, rng, "drop")) == len(keys) - 1
        assert tt.slip(keys, rng, "shape") == "nguooif"
    assert tt.slip("nguooif", rng, "shape") == "nguowif"


def test_a_mistyped_word_differs_from_its_keys():
    rng = random.Random(5)
    drawn = [tt.mistype("tieengs", rng) for _ in range(300)]
    assert all(bad != "tieengs" for bad, _ in drawn)
    assert {kind for _, kind in drawn} == {*tt.KINDS, "two"}


def test_reads_a_line_of_the_driver():
    shown, words = tt.read_near("nguồi\tngười=f,s hòa=nn hoà=n\n".rstrip("\n"))
    assert shown == "nguồi"
    assert words == {"người": ["f", "s"], "hoà": ["nn", "n"]}
    assert tt.read_near("khogn\t") == ("khogn", {})


def test_the_cheapest_way_to_a_word_counts():
    assert tt.units(["f", "s"]) == 1
    assert tt.units(["nn", "e"]) == 2
    assert tt.units(["f"]) == 2.5


def test_the_driver_answers_in_order(driver):
    assert tt.through(driver, ["b", "a", "c"]) == ["b", "a", "c"]
    assert tt.through(driver, []) == []


def test_fixes_a_slip_in_context_and_a_cost_can_stop_it(model):
    left = [model.id["tôi"], model.id["gõ"]]
    cands = tt.nearby_words(model, "phin", {"phím": ["n"]}, 0)
    stay, rated = tt.rate(model, left, UNK, cands)
    margin, word = tt.choose(stay, rated, 0)
    assert word == "phím" and margin > 0
    assert tt.choose(stay, rated, 100)[0] < 0 < margin
    assert tt.choose(stay, [], 0) is None


def test_the_word_after_decides_what_the_words_before_could_not(model):
    cands = tt.nearby_words(model, "phin", {"phím": ["n"]}, 0)
    rated = tt.rate(model, [], UNK, cands)
    later = tt.rate(model, [], UNK, cands, [model.id["này"]])
    first, second = tt.choose(*rated, 0), tt.choose(*later, 0)
    assert first[1] == second[1] == "phím" and second[0] > first[0]
    between = (first[0] + second[0]) / 2
    assert tt.staged(rated, later, 0, None) == first
    assert tt.staged(rated, later, 0, between) == second
    assert tt.staged(rated, later, 0, first[0]) == (np.inf, "phím")
    assert tt.staged(rated, None, 0, between) is None
    assert tt.staged(tt.rate(model, [], UNK, {}), None, 0, 0) is None


def test_two_words_after_decide_what_one_could_not(model):
    cands = tt.nearby_words(model, "phin", {"phím": ["n"]}, 0)
    rated = tt.rate(model, [], UNK, cands)
    later = tt.rate(model, [], UNK, cands, [model.id["này"]])
    latest = tt.rate(model, [], UNK, cands, [model.id["này"], model.id["gõ"]])
    first, second, third = (tt.choose(*r, 0) for r in (rated, later, latest))
    assert first[0] < second[0] < third[0]
    between = (second[0] + third[0]) / 2
    assert tt.staged(rated, later, 0, between, latest=latest) == second
    assert tt.staged(rated, later, 0, between, latest=latest, third=True) == third
    assert tt.staged(rated, later, 0, second[0], latest=latest, third=True) == (np.inf, "phím")
    assert tt.staged(rated, later, 0, between, after=True, latest=latest, third=True) == third
    # One word after and no second: a second decision short of the margin is no fix.
    assert tt.staged(rated, later, 0, between, third=True) is None
    assert tt.staged(rated, None, 0, between, third=True) is None


def test_a_third_decision_needs_two_words_after(model):
    truth = ["bàn", "phím", "này", "gõ"]
    nearby = {"phin": ("phin", {"phím": ["n"]})}
    cands = tt.nearby_words(model, "phin", nearby["phin"][1], 0)
    left, after = [model.id["bàn"]], [model.id["này"]]
    second = tt.choose(*tt.rate(model, left, UNK, cands, after), 0)
    then = second[0] + 0.01
    cases = [(truth, 1, "phin", "near"), (truth[:3], 1, "phin", "near")]
    bad = tt.judge(model, cases, nearby, 0, False, then=then, third=True)[0][0][1]
    assert (bad.n, bad.made[0], bad.right[0]) == (2, 1, 1)
    typed = ["bàn", "phin", "này", "gõ"]
    listed = list(tt.changed(model, [(typed, 1, "phin", None)], nearby, 0, 0, 0, False, then, third=True))
    assert [(a, b, around) for a, b, _, around in listed] == [("phin", "phím", "bàn phin này gõ")]
    # Without the third decision the second, short of `then`, is all there is.
    assert list(tt.changed(model, [(typed, 1, "phin", None)], nearby, 0, then, 0, False, then)) == []


def test_a_second_decision_fixes_a_word_once_the_next_is_typed(model, driver, tmp_path):
    truth = ["bàn", "phím", "này"]
    cases = [(truth, 1, "phin", "near"), (["bàn", "phím"], 1, "phin", "near")]
    nearby = {"phin": ("phin", {"phím": ["n"]})}
    at_end = tt.choose(*tt.rate(model, [model.id["bàn"]], UNK, tt.nearby_words(model, "phin", nearby["phin"][1], 0)), 0)
    out, _, _ = tt.judge(model, cases, nearby, 0, False, then=at_end[0] + 0.01)
    bad = out[0][1]
    # Only the word with one after it gets a second decision.
    assert (bad.n, bad.made[0], bad.right[0]) == (2, 1, 1)
    assert tt.judge(model, cases, nearby, 0, False, then=at_end[0])[0][0][1].made[0] == 2
    assert tt.judge(model, cases, nearby, 0, False)[0][0][1].made[0] == 2
    typed = ["bàn", "phin", "này"]
    listed = list(tt.changed(model, [(typed, 1, "phin", None)], nearby, 0, 0, 0, False, at_end[0] + 0.01))
    assert [(a, b, around) for a, b, _, around in listed] == [("phin", "phím", "bàn phin này")]
    assert list(tt.changed(model, [(typed[:2], 1, "phin", None)], nearby, 0, 0, 0, False, at_end[0] + 0.01)) == []


def test_a_word_the_table_knows_is_no_target_until_it_counts_as_rare(model):
    assert tt.nearby_words(model, "phím", {"nhanh": ["f"]}, 0) == {}
    assert set(tt.nearby_words(model, "phím", {"nhanh": ["f"]}, 10**6)) == {"nhanh"}
    assert tt.nearby_words(model, "phin", {"zzz": ["n"]}, 0) == {}


def test_a_word_seen_under_marks_is_a_target_for_its_marks_only(model):
    words = {"phim": ["n"], "nhanh": ["n"]}
    assert set(tt.nearby_words(model, "phím", words, 0, 10**6)) == {"phim"}
    assert set(tt.nearby_words(model, "phím", {"nhanh": ["k"]}, 0, 10**6)) == {"nhanh"}
    assert tt.nearby_words(model, "phím", words, 0, 0) == {}


def test_a_key_left_out_that_changes_only_marks():
    assert tt.mark_spots("nguowif") == [4, 6]
    assert tt.mark_spots("ddoongf") == [1, 3, 6]
    assert tt.mark_spots("sao") == []


def test_judges_clean_and_mistyped_words_apart(model, driver, tmp_path):
    test = tmp_path / "test"
    test.write_text("tôi gõ phím\n", encoding="utf-8")
    cases = [c for c in tt.cases_of(test, plain=True) if c[3] is None]
    truth = cases[0][0]
    cases += [(truth, 2, "phin", "near"), (truth, 2, "xyzzy", "far"), (truth, 2, "phim", "drop")]
    out, kinds, counts = tt.judge(model, cases, tt.read_nearby(model, driver, cases, 0), 0, plain=True)
    clean, bad = out[0]
    assert (clean.n, clean.made[0]) == (3, 0)
    assert counts == dict(absorbed=1, known=0, reachable=1)
    assert (bad.n, bad.made[0], bad.right[0]) == (2, 1, 1)
    assert kinds[0, "near"].right[0] == 1 and kinds[0, "far"].made[0] == 0
    # phin is one letter from phim, so today's fix reaches it too; it has nothing for xyzzy either.
    assert np.array_equal(out["today"][1].made, out["today"][1].right) and out["today"][1].right[0] == 1


def test_a_put_back_key_meets_wrong_fixes_by_where_the_intended_word_ranks(model):
    truth = ["tôi", "gõ", "nhanh"]
    nearby = {
        "xxx": ("xxx", {"phím": ["n"], "nhanh": ["f"]}),
        "yyy": ("yyy", {"phím": ["n"], "êm": ["n"], "nhanh": ["f"]}),
        "www": ("www", {"êm": ["n"]}),
        "zzz": ("zzz", {"phím": ["n"]}),
        "phin": ("phin", {"phím": ["n"]}),
    }
    cases = [(truth, 2, k, "near") for k in ["xxx", "yyy", "www"]]
    cases += [(["tôi", "gõ", "phím"], 2, "zzz", "near"), (["gõ", "phin"], 1, "phin", None)]
    got = tt.wrongs(model, cases, nearby, 2, 0, 0, False)
    assert got == dict(clean=1, mistyped=4, changed=1, right=1, second=1, third=1, absent=1, missed_first=0)
    # Short of the margin nothing is changed, and only zzz had the intended word first.
    got = tt.wrongs(model, cases, nearby, 2, 1000, 0, False)
    assert (got["changed"], got["right"], got["second"], got["missed_first"]) == (0, 0, 0, 1)


def test_a_hint_line_shows_words_left_alone_by_where_the_intended_word_ranks(model):
    truth = ["tôi", "gõ", "nhanh"]
    nearby = {
        "xxx": ("xxx", {"phím": ["n"], "nhanh": ["f"]}),
        "www": ("www", {"êm": ["n"]}),
        "zzz": ("zzz", {"phím": ["n"]}),
        "phin": ("phin", {"phím": ["n"]}),
    }
    cases = [(truth, 2, k, "near") for k in ["xxx", "www"]]
    cases += [(["tôi", "gõ", "phím"], 2, "zzz", "near"), (["gõ", "phin"], 1, "phin", None)]
    out, shown = tt.flags(model, cases, nearby, 2, 1000, 0, False)
    assert out == dict(clean=1, mistyped=3, fixed=0)
    assert shown[tt.FLOORS[0]] == dict(clean=1, first=1, second=1, third=0, absent=1)
    for low, high in zip(tt.FLOORS, tt.FLOORS[1:]):
        assert all(shown[low][k] >= shown[high][k] for k in shown[low])
    # A word the fix changes is no hint.
    out, shown = tt.flags(model, cases, nearby, 2, 0, 0, False)
    assert out["fixed"] == 3 and sum(shown[tt.FLOORS[0]].values()) == 0


def test_writes_each_decision_once_for_the_rust_check(model, tmp_path):
    truth = ["tôi", "gõ", "phin"]
    cases = [
        (truth, 2, "phin", None),
        (truth, 2, "phin", "near"),
        (truth, 1, "gox", None),
        (["xyzzy"], 0, "xyzzy", None),
    ]
    nearby = {
        "phin": ("phin", {"phím": ["n", "nn"], "zzz": ["f"]}),
        "gox": ("gõ", {}),
        "xyzzy": ("xyzzy", {"zzz": ["n"]}),
    }
    with open(tmp_path / "fixes", "w", encoding="utf-8") as out:
        tt.write_fixes(model, cases, nearby, out)
    first, second = (tmp_path / "fixes").read_text(encoding="utf-8").splitlines()
    before, shown, near, fix, margin = first.split("\t")
    assert (before, shown, near, fix) == ("tôi gõ", "phin", "phím:1 zzz:2.5", "phím") and float(margin) > 0
    assert second == "\txyzzy\tzzz:1\t-\t-"
    with open(tmp_path / "after", "w", encoding="utf-8") as out:
        tt.write_fixes(model, [(["bàn", "phin", "này"], 1, "phin", None), *cases], nearby, out, after=True)
    (only,) = (tmp_path / "after").read_text(encoding="utf-8").splitlines()
    before, shown, near, after, fix, later = only.split("\t")
    assert (before, shown, after, fix) == ("bàn", "phin", "này", "phím")
    at_end = tt.choose(*tt.rate(model, [model.id["bàn"]], UNK, tt.nearby_words(model, "phin", nearby["phin"][1], 0)), 2)
    assert float(later) > at_end[0]


def test_shows_the_fix_of_keys_typed_after_some_words(model, driver, capsys):
    tt.show(model, driver, ["tôi", "gõ"], ["phin", "xyzzy"], 0, "all")
    first, second = capsys.readouterr().out.splitlines()
    assert first.startswith("phin -> phin: phím +")
    assert second == "xyzzy -> xyzzy: "


def test_lists_the_words_typed_right_that_the_fix_changes(model, driver):
    truth = ["tôi", "gõ", "phin"]
    cases = [(truth, i, w, None) for i, w in enumerate(["tooi", "gox", "phin"])] + [(truth, 2, "phin", "near")]
    nearby = {"tooi": ("tôi", {}), "gox": ("gõ", {}), "phin": ("phin", {"phím": ["n"]})}
    (was, now, won, _), *rest = tt.changed(model, cases, nearby, 0, 0, 0, False)
    assert (was, now, rest) == ("phin", "phím", []) and won > 0
    assert list(tt.changed(model, cases, nearby, 0, won + 1, 0, False)) == []
    assert [(a, b) for a, b, _, _ in tt.changed(model, cases, nearby, None, 0, 0, False)] == [("phin", "phím")]


def test_a_narrower_search_keeps_only_the_ways_it_would_try():
    words = {"người": ["f", "s"], "hoà": ["nn"], "ngồi": ["i", "nt"], "mười": ["e", "n"]}
    assert tt.only(words, "all") == words
    assert tt.only(words, "one") == {"người": ["f", "s"], "ngồi": ["i"], "mười": ["e", "n"]}
    assert tt.only(words, "narrow") == {"người": ["s"], "mười": ["e", "n"]}
    assert tt.only({"người": ["k"], "ngồi": ["i"]}, "marks") == {"người": ["k"]}
    assert tt.only({"người": ["k"]}, "narrow") == {}


def test_the_ways_reach_the_candidates_read_from_the_driver(model, driver):
    cases = [(None, None, "phin", None)]
    assert tt.read_nearby(model, driver, cases, 0, "all")["phin"][1] == {"phím": ["n", "nn"], "phin": ["e"]}
    assert tt.read_nearby(model, driver, cases, 0, "narrow")["phin"][1] == {"phím": ["n"], "phin": ["e"]}
