from research import fetch_sayings
from research.fetch_sayings import verse_line


def test_the_verse_list_leaves_out_prose_on_a_poem_page(monkeypatch):
    page = "<poem>\nTrăm năm trong cõi người ta\nBàng quang là phủ của thận cũng ở đấy\n</poem>"
    monkeypatch.setattr(fetch_sayings, "WORKS", ["Work"])
    monkeypatch.setattr(fetch_sayings, "AUTHORS", [])
    monkeypatch.setattr(fetch_sayings, "wikitext", lambda site, title: page if title == "Work" else "")
    assert fetch_sayings.verse() == ["Trăm năm trong cõi người ta"]


def test_lines_in_verse_meter_are_kept():
    assert verse_line("Trăm năm trong cõi người ta")
    assert verse_line("Chữ tài chữ mệnh khéo là ghét nhau.")
    # Hyphens join the syllables of one word in older editions; each still counts.
    assert verse_line("Phùng-công mừng-rỡ cố-nhân")


def test_prose_on_a_poem_page_is_dropped():
    assert not verse_line("Bàng quang là phủ của thận cũng ở đấy")
    assert not verse_line("Câu thơ này là một trong những câu thơ tiêu biểu cho bút pháp đặc sắc của Nguyễn Gia Thiều")
    assert not verse_line("Bản thảo dẫn")


def test_a_note_run_into_its_line_is_dropped():
    assert not verse_line("Cầm kính, tình xưaDo câu ca dao")
