from research.sayings import Sayings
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
