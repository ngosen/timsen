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
