import random

from research import fixture, table
from research.selection import TYPISTS, keeps_letters, only_adds, parts, select, spell, typed_as


def tiny():
    return table.read(fixture.OUT / "tiny.timsen")


def test_parts_ignore_where_the_tone_sits():
    assert parts("hòa") == parts("hoà") == ("̀", "hoa")
    assert parts("đường") == ("̀", "đương")


def test_a_typed_letter_mark_must_be_kept():
    assert keeps_letters("đa", "đa") and keeps_letters("da", "đa")
    assert not keeps_letters("đa", "da")
    assert only_adds(parts("go"), parts("gỗ")) and not only_adds(parts("gỏ"), parts("gõ"))


def test_a_mistyped_tone_is_asked_about_and_kept_until_then():
    words = ["tôi", "da", "gỏ", "phim"]
    picks = select(tiny(), words)
    assert [p.shown for p in picks] == [parts(w) for w in ["tôi", "da", "gỏ", "phím"]]
    assert [p.sure for p in picks] == [True, True, False, True]
    assert picks[2].choices == [parts(w) for w in ["gõ", "gỗ", "gỏ"]]


def test_a_plain_run_takes_the_marks_restore_gives():
    m = tiny()
    words = ["toi", "da", "go", "phim"]
    assert [p.best for p in select(m, words)] == [parts(w) for w in m.restore(words)]


def test_the_word_as_typed_is_always_offered():
    for words in (["toi", "da", "go"], ["tối", "đà"], ["xyz", "da"], ["đa", "go"]):
        for t, p in zip(map(parts, words), select(tiny(), words)):
            assert len(p.choices) <= 3 and t in p.choices


def test_every_typist_spells_back_to_the_letters_typed():
    rng = random.Random(1)
    for typist in TYPISTS:
        for word in ("người", "hoà", "đặng", "phím", "ta"):
            typed = typed_as(word, typist, rng)
            assert parts(spell(word, typed)) == typed


def test_the_box_never_drops_a_typed_letter_mark():
    pick = select(tiny(), ["gố"])[0]
    assert all(c[1] == "gô" for c in pick.choices), pick.choices


def test_a_word_with_nothing_to_choose_from_is_kept_without_asking():
    pick = select(tiny(), ["gơ", "go"])[0]
    assert (pick.shown, pick.sure, pick.choices, pick.confidence) == (parts("gơ"), True, [parts("gơ")], 1.0)


def test_a_word_with_two_tones_is_kept_as_typed():
    pick = select(tiny(), ["hòá"])[0]
    assert (pick.sure, pick.choices, pick.confidence) == (True, [pick.shown], 1.0)


def test_an_empty_run_gives_nothing():
    assert select(tiny(), []) == []


def test_a_word_with_nothing_to_choose_from_scores_no_differently_from_the_crate():
    # Pinned on the same run in the crate: an offset on all of gơ's candidates once broke the tie.
    pick = select(tiny(), ["nguoi", "tôi", "go", "quy", "gơ"])[2]
    assert pick.choices == [parts(w) for w in ["gỗ", "gõ", "go"]]


def test_two_tones_stay_apart_from_one():
    assert parts("hòá") != parts("hoà")
    assert select(tiny(), ["hòá"])[0].shown == parts("hòá")
