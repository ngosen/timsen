import pytest

pytest.importorskip("pyarrow")
pytest.importorskip("huggingface_hub")

from research.fetch_fineweb import (  # noqa: E402
    FILE,
    FILES_PER_PREFIX,
    dialogue_host,
    forum_host,
    speech_lines,
    tech_host,
)


def test_a_technology_forum_page_goes_to_one_corpus_only():
    for url in ["https://voz.vn/t/ban-phim-co.123/", "https://www.tinhte.vn/thread/may-tinh.456/"]:
        assert tech_host(url)
        assert forum_host(url) is None


def test_other_forums_stay_in_the_forum_corpus():
    assert forum_host("https://www.otofun.net/threads/xe-cu.789/") == "otofun.net"
    assert tech_host("https://www.otofun.net/threads/xe-cu.789/") is None


def test_file_index_walks_every_prefix():
    names = [FILE.format(*divmod(i, FILES_PER_PREFIX)).rsplit("/", 1)[1] for i in (0, 5, 6, 29)]
    assert names == ["000_00000.parquet", "000_00005.parquet", "001_00000.parquet", "004_00005.parquet"]


STORY = """Trời đã tối. Bà mẹ ngồi chờ ở hiên.
- Con đi đâu mà về muộn thế?
- Con sang nhà bạn học bài, mẹ ạ.
- Ăn cơm chưa con?
- Dạ, con ăn rồi.
Bà thở dài rồi đứng dậy.
- Lần sau về sớm nhé!
- Mẹ ơi, con đói!"""

RECIPE = """Cách làm:
- Rửa sạch thịt, để ráo.
- Ướp thịt với hành, tỏi trong 30 phút.
- Phi thơm hành rồi cho thịt vào xào.
- Nêm nếm vừa ăn.
- Hỏi đáp: thịt có cần luộc trước không?
- Bày ra đĩa."""


def test_speech_lines_keep_dialogue_without_its_dashes():
    lines = speech_lines(STORY)
    assert lines[0] == "Con đi đâu mà về muộn thế?"
    # The plain answer ends on no marker and is the one line left out.
    assert len(lines) == 5
    assert all(not line.startswith("-") for line in lines)


def test_a_bullet_list_is_not_dialogue():
    assert speech_lines(RECIPE) == []


def test_dialogue_leaves_forums_and_adult_sites_out():
    assert dialogue_host("https://truyenfull.vn/mot-truyen/chuong-1/") == "truyenfull.vn"
    assert dialogue_host("https://www.otofun.net/threads/xe-cu.789/") is None
    assert dialogue_host("https://voz.vn/t/ban-phim-co.123/") is None
    assert dialogue_host("https://truyensex.example/abc") is None
