from collections import Counter

from research.fetch_names import names_in
from research.names import Names, trusted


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
