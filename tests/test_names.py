import gzip
from collections import Counter

import pytest

from research.fetch_names import names_in
from research.names import Names, main, share, trusted


def test_trusted_takes_the_reading_the_corpora_use():
    index = Names(["Đồng Đức", "Hà Nội", "Văn Lang", "Văn Lãng", "Gia Lâm"]).index
    key = {k[0]: k for k in index}
    seen = Counter(
        {
            # The corpora write these letters as another name than the list's.
            (key["dong"], ("đông", "đức")): 50,
            (key["dong"], ("đồng", "đức")): 1,
            (key["ha"], ("hà", "nội")): 9,
            (key["ha"], ("hả", "nội")): 1,
            # Ambiguous on the list, but the corpora decide.
            (key["van"], ("văn", "lang")): 20,
            # Too few uses.
            (key["gia"], ("gia", "lâm")): 4,
        }
    )
    assert sorted(trusted(index, seen)) == ["hà nội", "văn lang", "đông đức"]


def test_trusted_can_keep_only_names_written_with_capitals():
    index = Names(["Hà Nội", "Hỗ Trợ"]).index
    key = {k[0]: k for k in index}
    seen = Counter({(key["ha"], ("hà", "nội")): 90, (key["ho"], ("hỗ", "trợ")): 20})
    # The same words in lower case mid-sentence: an ordinary word, not a name.
    lower = Counter({(key["ha"], ("hà", "nội")): 10, (key["ho"], ("hỗ", "trợ")): 900})
    assert sorted(trusted(index, seen)) == ["hà nội", "hỗ trợ"]
    assert trusted(index, seen, lower, capital_share=0.9) == ["hà nội"]
    assert trusted(index, seen, lower, capital_share=0.95) == []


def test_share_must_be_from_0_to_1():
    assert share("0.5") == 0.5
    for text in ("nan", "-0.1", "1.5", "inf"):
        with pytest.raises(ValueError):
            share(text)


def test_a_bad_share_stops_before_writing_anything(tmp_path, monkeypatch):
    names = tmp_path / "names.txt"
    names.write_text("Hà Nội\n", encoding="utf-8")
    counts = tmp_path / "counts.tsv"
    counts.write_text("kept\n", encoding="utf-8")
    argv = ["names", str(tmp_path / "out.txt"), str(names), "--corpora", "no-such-corpus"]
    monkeypatch.setattr("sys.argv", argv + ["--counts", str(counts), "--capital-share", "nan"])
    with pytest.raises(ValueError):
        main()
    assert counts.read_text(encoding="utf-8") == "kept\n"
    assert not (tmp_path / "out.txt").exists()


def test_count_file_counts_lower_case_uses(tmp_path):
    from research import names as module

    path = tmp_path / "c.txt.gz"
    with gzip.open(path, "wt", encoding="utf-8") as f:
        f.write("tôi ở Hà Nội và hà nội\nnói hỗ trợ\n")
    index = Names(["Hà Nội", "Hỗ Trợ"]).index
    module._init(set(index))
    seen, lower = module.count_file(path)
    assert seen == Counter({(("ha", "noi"), ("hà", "nội")): 1})
    assert lower == Counter({(("ha", "noi"), ("hà", "nội")): 1, (("ho", "tro"), ("hỗ", "trợ")): 1})


def test_names_in_splits_parts_and_drops_notes():
    assert names_in("Đỗ Hoài Nam (chính khách)") == ["đỗ hoài nam"]
    assert names_in("Huyện Gia Lâm, Hà Nội") == ["huyện gia lâm", "gia lâm", "hà nội"]


def test_names_in_skips_foreign_and_single_words():
    assert names_in("Paul Werbos") == []
    assert names_in("Xã Liberty, Quận Jackson, Ohio") == []
    assert names_in("Huế") == []


def test_gated_match_needs_capitals():
    names = Names(["Hà Nội"])
    plain = ["o", "ha", "noi"]
    got = ["ở", "hả", "nói"]
    assert names.apply(plain, got, [None, True, True]) == ["ở", "hà", "nội"]
    assert names.apply(plain, got, [None, False, False]) == got
    # One lower-case word is enough to leave the run to the table.
    assert names.apply(plain, got, [None, True, False]) == got


def test_sentence_start_counts_as_capital():
    names = Names(["Hà Nội"])
    assert names.apply(["ha", "noi"], ["hả", "nói"], [None, True]) == ["hà", "nội"]
    # A heading in capitals says nothing about names.
    assert names.apply(["ha", "noi"], ["hả", "nói"], [None, None]) == ["hả", "nói"]


def test_anywhere_and_shortest_name():
    names = Names(["Hà Nội", "Trần Hưng Đạo"], gate=False, min_words=3)
    assert names.apply(["ha", "noi"], ["hả", "nói"], [False, False]) == ["hả", "nói"]
    got = names.apply(["tran", "hung", "dao"], ["trần", "hùng", "đạo"], [False] * 3)
    assert got == ["trần", "hưng", "đạo"]


def test_longest_name_wins_and_ambiguous_is_skipped():
    names = Names(["Văn Lang", "Văn Lãng", "Nguyễn Văn Lang"], gate=False)
    plain = ["nguyen", "van", "lang"]
    assert names.apply(plain, ["x", "y", "z"], [False] * 3) == ["nguyễn", "văn", "lang"]
    assert names.apply(["van", "lang"], ["x", "y"], [False] * 2) == ["x", "y"]
