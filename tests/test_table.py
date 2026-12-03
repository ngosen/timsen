import gzip
import sys

import numpy as np
import pytest

from research import model, paths, personal, table, text, train
from research.model import Model

# "gỗ" ends up below the candidate threshold, so the table drops it and the n-grams that use it.
CORPUS = ["tôi gõ phím rất nhanh", "bàn phím này gõ rất êm", "cái bàn bằng gỗ lim"] * 4
RUNS = [
    ["toi", "go", "phim"],
    ["ban", "bang", "go", "lim"],
    ["phim", "nay", "rat", "em"],
    ["toi", "commit", "code"],
    ["lim"],
]


@pytest.fixture
def model_path(tmp_path, monkeypatch):
    monkeypatch.setattr(paths, "DATA", tmp_path)
    with gzip.open(tmp_path / "tiny.txt.gz", "wt", encoding="utf-8") as f:
        f.write("\n".join(CORPUS) + "\n")
    out = tmp_path / "tiny.npz"
    monkeypatch.setattr(sys, "argv", ["train", str(out), "tiny"])
    monkeypatch.setattr(train, "WORKERS", 1)
    train.main()
    return out


@pytest.mark.parametrize(("min_tri", "min_bi"), [(1, 1), (5, 1), (5, 5)])
def test_table_restores_exactly_like_the_pruned_model(model_path, tmp_path, min_tri, min_bi, monkeypatch):
    # The table drops n-grams of words restore never picks, so its unkept shares differ by design.
    monkeypatch.setattr(model, "LEFTOVER", 0.0)
    m = Model(model_path, min_tri, min_bi)
    table.write(m, tmp_path / "t.timsen")
    t = table.read(tmp_path / "t.timsen")
    assert t.total == m.total
    for run in RUNS:
        assert t.restore(run) == m.restore(run)
        for w in [*run, "<unk>"]:
            ids = m.options(w)
            assert [t.words[i] for i in t.options(w)] == [m.words[i] for i in ids]
            # A table stores each count as the nearest of 256 levels.
            assert np.abs(t.logp(t.options(w), t.options(w), t.options(w)) - m.logp(ids, ids, ids)).max() < 0.05


def test_table_drops_words_restore_never_picks(model_path, tmp_path):
    m = Model(model_path)
    table.write(m, tmp_path / "t.timsen")
    t = table.read(tmp_path / "t.timsen")
    assert "gỗ" in m.words and "gỗ" not in t.words
    assert len(t.bk) < len(m.bk) and len(t.tk) < len(m.tk)


def test_min_plain_drops_rare_words_that_restore_as_typed(model_path, tmp_path):
    m = Model(model_path)
    table.write(m, tmp_path / "t.timsen", min_plain=9)
    t = table.read(tmp_path / "t.timsen")
    assert "lim" in m.words and "lim" not in t.words  # seen 4 times, unmarked
    assert t.restore(["ban", "bang", "go", "lim"])[-1] == "lim"
    # gõ is seen 8 times, under the threshold, but a marked spelling never restores as typed
    assert "go" in t.cand and "gõ" in t.words


def test_personal_scores_a_table_file_like_its_model(model_path, tmp_path, monkeypatch, capsys):
    table.write(Model(model_path), tmp_path / "t.timsen")
    chat = tmp_path / "chat"
    chat.write_text("\n".join(CORPUS) + "\n", encoding="utf-8")
    out = []
    for path in (model_path, tmp_path / "t.timsen"):
        monkeypatch.setattr(sys, "argv", ["personal", str(path), str(chat), "1"])
        personal.main()
        out.append(capsys.readouterr().out)
    assert "word" in out[0] and out[0] == out[1]


def test_personal_counts_add_to_the_table_total(model_path, tmp_path):
    # The table leaves out gỗ, lim and tôi, so its total is more than the sum of the counts it keeps.
    table.write(Model(model_path), tmp_path / "t.timsen", min_plain=9)
    t = table.read(tmp_path / "t.timsen")
    base = t.snapshot()
    personal.personalize(t, base, ["tôi gõ phím"], 2)
    assert "tôi" not in t.id
    assert t.total == base[6] + 2 * (2 + 1)  # gõ, phím and one end of run; tôi is unknown


def test_stored_floats_do_not_depend_on_the_last_bit_of_exp_and_log(model_path, tmp_path):
    table.write(Model(model_path), tmp_path / "t.timsen")
    t = table.read(tmp_path / "t.timsen")
    assert (t.left_uni < 0).any()
    for a in (table.count_levels(123457.0), table.LEFT_LEVELS, t.left_uni, np.array([t.left_bos])):
        assert (a == a.astype(np.float32)).all()


def stub(counts):
    """A model with only the words, counts and spellings drop_typos reads."""
    m = Model.__new__(Model)
    m.words = ["<s>", "</s>", "<unk>", *counts]
    m.id = {w: i for i, w in enumerate(m.words)}
    m.uni = np.array([0, 0, 0, *counts.values()], dtype=np.float64)
    m.cand = {}
    for i, w in enumerate(m.words[3:], 3):
        m.cand.setdefault(text.strip_marks(w), []).append(i)
    return m


def test_drop_typos_takes_out_rare_typos_of_a_common_syllable():
    m = stub({"không": 50000, "khôgn": 100, "khogn": 16, "sôcôla": 300, "đc": 400, "dc": 300, "đặc": 9000})
    assert table.drop_typos(m, 1000) == 1
    assert m.cand["khogn"] == [m.id["khogn"]]
    # No syllable one edit away (sôcôla), or none seen ten times as often (đc beside đặc, 9,000 < 10,000).
    assert m.cand["socola"] == [m.id["sôcôla"]]
    assert m.cand["dc"] == [m.id["đc"], m.id["dc"]]


def test_drop_typos_keeps_common_forms_and_does_nothing_at_zero():
    m = stub({"không": 50000, "khôgn": 1000})
    assert table.drop_typos(m, 0) == 0
    assert table.drop_typos(m, 1000) == 0
    assert m.cand["khogn"] == [m.id["khôgn"]]


def test_keep_marked_takes_out_unlisted_marked_spellings_only():
    m = stub({"đường": 900, "đuờng": 80, "duong": 70, "đc": 400, "dc": 300, "nghiệ": 20, "hoà": 50, "facebook": 60})
    # The list may hold the old tone placement.
    assert table.keep_marked(m, {"đường", "hòa"}) == 3
    assert m.cand["duong"] == [m.id["đường"], m.id["duong"]]
    assert m.cand["dc"] == [m.id["dc"]]
    assert "nghie" not in m.cand
    assert m.cand["hoa"] == [m.id["hoà"]]
    assert m.cand["facebook"] == [m.id["facebook"]]


def test_keep_marked_leaves_the_unmarked_words_a_table_would_hold():
    m = stub({"tea": 60, "téa": 20, "word": 60, "đường": 900})
    before = {p for p, ids in table.options_table(m, 1000).items() if m.id.get(p) in ids}
    assert before == {"tea"}
    table.keep_marked(m, {"đường"})
    assert table.options_table(m, 1000) == {"duong": [m.id["đường"]], "tea": [m.id["tea"]]}


def test_keep_marked_adds_no_unmarked_word():
    m = stub({"go": 4, "gõ": 14, "đường": 900})
    m.cand["go"] = [m.id["gõ"]]  # as Model leaves it: go is too rare beside gõ
    assert table.options_table(m)["go"] == [m.id["gõ"]]
    table.keep_marked(m, {"đường"})
    assert "go" not in table.options_table(m)
