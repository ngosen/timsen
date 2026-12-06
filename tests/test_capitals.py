import gzip
import sys

import numpy as np
import pytest

from research import capitals, paths, train
from research.model import Model
from research.text import cased_segments, segments

# `nguyên` is the everyday reading; written with a capital mid-sentence it is the surname `Nguyễn`.
CORPUS = [
    "anh ấy là nguyên giám đốc",
    "nguyên nhân là do mưa",
    "đây là nguyên liệu tốt",
    "ông Nguyễn đã đến",
    "bà Nguyễn đi chợ",
] * 10


def test_cased_segments_split_like_segments():
    line = "Hôm qua, ông Nguyễn Văn An nói: Tôi đi. HÀ NỘI mưa!"
    assert [run for run, _ in cased_segments(line)] == list(segments(line))


def test_a_letter_in_a_heading_is_not_flagged():
    flags = [f for _, fl in cased_segments("nên CHÚ Ý mưa, ông Ý nói") for f in fl]
    # nên chú ý mưa | ông ý nói
    assert flags == [None, None, None, False, False, True, False]


def test_only_a_capital_mid_sentence_is_flagged():
    line = "Hôm qua ông Nguyễn nói: Tôi đi. HÀ NỘI mưa"
    flags = [f for _, fl in cased_segments(line) for f in fl]
    # hôm qua ông nguyễn nói | tôi đi | hà nội mưa
    assert flags == [None, False, False, True, False, None, False, None, None, False]


@pytest.fixture
def model_and_capitals(tmp_path, monkeypatch):
    monkeypatch.setattr(paths, "DATA", tmp_path)
    with gzip.open(tmp_path / "tiny.txt.gz", "wt", encoding="utf-8") as f:
        f.write("\n".join(CORPUS) + "\n")
    model = tmp_path / "tiny.npz"
    monkeypatch.setattr(sys, "argv", ["train", str(model), "tiny"])
    monkeypatch.setattr(train, "WORKERS", 1)
    train.main()
    counts = tmp_path / "capitals.npz"
    monkeypatch.setattr(sys, "argv", ["capitals", str(counts), "tiny"])
    monkeypatch.setattr(capitals, "Pool", FakePool)
    capitals.main()
    return model, counts


class FakePool:
    def __init__(self, n):
        pass

    def __enter__(self):
        return self

    def __exit__(self, *exc):
        return False

    def imap_unordered(self, f, items):
        return map(f, items)


def test_capitals_counts_mid_sentence_uses(model_and_capitals):
    _, counts = model_and_capitals
    z = np.load(counts)
    row = {w: (c, m) for w, c, m in zip(z["words"], z["cap"], z["mid"])}
    assert row["nguyễn"] == (20, 20)
    assert row["nguyên"] == (0, 20)


def test_a_capital_turns_the_everyday_reading_into_the_name(model_and_capitals):
    model, counts = model_and_capitals
    m = Model(model)
    m.load_capitals(counts)
    # After a word the table has never seen, only how often each reading occurs decides.
    run = ["qwerty", "nguyen"]
    assert m.restore(run)[1] == "nguyên"
    assert m.restore(run, capitals=[False, True])[1] == "nguyễn"
    # Lower case says nothing: the table alone decides.
    assert m.restore(run, capitals=[False, False])[1] == "nguyên"
