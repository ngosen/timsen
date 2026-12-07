from research.sayings import Sayings, clean, fix
from research.text import strip_marks


def plain(text):
    return [strip_marks(w) for w in text.split()]


def test_a_matching_window_takes_the_sayings_marks():
    s = Sayings(["Ai đem con sáo sang sông"], 3)
    typed = plain("ai dem con sao sang song")
    got = s.apply(typed, ["ai", "đem", "con", "sao", "sang", "sông"])
    assert got == ["ai", "đem", "con", "sáo", "sang", "sông"]


def test_fewer_words_than_the_minimum_change_nothing():
    s = Sayings(["Ai đem con sáo sang sông"], 4)
    got = ["ngôi", "sao", "sang"]
    assert s.apply(plain("ngoi sao sang"), got) == got


def test_two_sayings_that_read_a_window_differently_leave_it_alone():
    s = Sayings(["con sáo sang sông", "con sao sáng sông"], 3)
    got = ["con", "sao", "sang", "song"]
    assert s.apply(plain("con sao sang song"), got) == got


def test_old_and_new_tone_placement_are_one_reading():
    s = Sayings(["hòa cả làng đi", "hoà cả làng đi"], 3)
    assert s.apply(plain("hoa ca lang"), ["hoa", "ca", "lang"]) == ["hoà", "cả", "làng"]


KNOWN = {
    "lìa": 500,
    "lià": 6,
    "người": 900,
    "ngườị": 20,
    "mùa": 90,
    "nhân": 900,
    "nhơn": 5,
    "bá": 80,
    "tính": 700,
    "tánh": 30,
    "ai": 999,
    "đi": 999,
}


def test_a_tone_on_the_wrong_vowel_moves_to_a_known_word():
    kept, dropped, moved, _ = clean(["ai đi lià"], KNOWN)
    assert kept == ["ai đi lìa"]
    assert (dropped, moved) == (0, 1)


def test_a_line_with_a_word_that_cannot_be_repaired_is_dropped():
    # Two words run together and two tones on one word are not guessed at.
    kept, dropped, _, _ = clean(["ai đi bannàng", "ai đi vừạ", "ai đi ngườị"], KNOWN)
    assert kept == []
    assert dropped == 3


def test_an_old_spelling_adds_a_modern_copy():
    kept, _, _, copies = clean(["Bá nhơn, bá tánh"], KNOWN)
    assert kept == ["bá nhơn, bá tánh", "bá nhân, bá tính"]
    assert copies == 1


def test_the_same_line_from_two_sources_is_kept_once():
    kept, _, _, _ = clean(["Ai đi mùa", "ai đi mùa."], KNOWN)
    assert kept == ["ai đi mùa"]


def test_a_misspelled_copy_of_a_saying_reads_like_the_saying():
    words = {w: 100 for w in "con cò cái lặn lội bờ sông song".split()}
    kept, _, moved, _ = clean(["Con cò lặn lội bờ sông", "Cái cò lặn lội bờ song"], words)
    assert kept == ["con cò lặn lội bờ sông", "cái cò lặn lội bờ sông"]
    assert moved == 0
    s = Sayings(kept, 4)
    assert s.apply(plain("lan loi bo song"), plain("lan loi bo song")) == "lặn lội bờ sông".split()


def test_a_typo_repeated_back_to_back_is_fixed_both_times():
    assert fix("bờ song bờ song".split()) == "bờ sông bờ sông".split()


def test_a_fix_needs_its_whole_phrase():
    words = {w: 100 for w in "nhớ song cửa sổ".split()}
    kept, _, _, _ = clean(["nhớ song cửa sổ"], words)
    assert kept == ["nhớ song cửa sổ"]
