"""Builds lists of known sayings and verse lines from Wikimedia projects into sayings/<source>.txt.

usage: python -m research.fetch_sayings

Sources (see docs/DATA_SOURCES.md): ca dao and tục ngữ pages on Vietnamese Wikiquote, idioms and
proverbs on Vietnamese and English Wiktionary, Huình Tịnh Của's "Tục ngữ, cổ ngữ, gia ngôn" (1896)
and classic verse on Vietnamese Wikisource. One saying or verse line per line, marks as written.
"""

import html
import json
import re
import time
import urllib.parse
import urllib.request

from . import paths

UA = {"User-Agent": "timsen-research/0.1 (sayings list)"}
WIKIQUOTE = [
    "Ca dao tục ngữ Việt Nam",
    "Tục ngữ Việt Nam",
    "Ca dao tục ngữ",
    "Tục ngữ Việt Nam về thiên nhiên và lao động sản xuất",
    "Ca dao, tục ngữ, thành ngữ nói về tỉnh Hải Dương",
    "Ca dao tục ngữ Bình Định",
    "Ca dao Việt Nam",
    "Ca dao Việt Nam châm biếm, hài hước",
    "Ca dao Việt Nam về chống áp bức phong kiến và chống thực dân, đế quốc",
    "Ca dao Việt Nam về chủ đề than thân",
    "Ca dao Việt Nam về lao động và văn hóa",
    "Ca dao Việt Nam về quan hệ xã hội",
    "Ca dao Việt Nam về tình cảm gia đình",
    "Ca dao Việt Nam về tình yêu",
    "Ca dao Việt Nam về tình yêu quê hương, đất nước, con người",
    "Ca dao hát ru",
    "Đồng dao",
    "Thành ngữ Việt Nam",
    "Tục ngữ Hán Việt",
    "Tục ngữ Việt Nam về Con người và Xã hội",
    "Tục ngữ Việt Nam về tình cảm gia đình",
]
WIKTIONARY = [
    ("vi.wiktionary.org", "Thể loại:Thành ngữ tiếng Việt"),
    ("vi.wiktionary.org", "Thể loại:Tục ngữ tiếng Việt"),
    ("en.wiktionary.org", "Category:Vietnamese idioms"),
    ("en.wiktionary.org", "Category:Vietnamese proverbs"),
]
HUYNH_1896 = "Tục ngữ, cổ ngữ, gia ngôn"
# Works whose text is on the page or its subpages, and author pages whose links are single poems.
WORKS = [
    "Truyện Kiều",
    "Chinh phụ ngâm (Đoàn Thị Điểm dịch)",
    "Lục Vân Tiên (bản Quốc ngữ 2082 câu)",
    "Cung oán ngâm khúc (bản phổ biến)",
    "Hoa tiên",
    "Nhị độ mai",
]
AUTHORS = [
    "Tác gia:Hồ Xuân Hương",
    "Tác gia:Nguyễn Khuyến",
    "Tác gia:Trần Tế Xương",
    "Tác gia:Nguyễn Công Trứ",
    "Tác gia:Nguyễn Đình Chiểu",
]
HAN = re.compile(r"[一-鿿]")
MIN_WORDS = 3
# Lục bát, song thất, thất ngôn and ngũ ngôn lines; the notes and prose that some pages put inside
# <poem> are longer or shorter.
VERSE_SYLLABLES = range(4, 9)


def api(site, **params):
    params |= {"format": "json", "formatversion": "2"}
    url = f"https://{site}/w/api.php?{urllib.parse.urlencode(params)}"
    # Wikimedia throttles bursts from one client, so requests are spaced and retried slowly.
    for attempt in range(6):
        time.sleep(1)
        try:
            with urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=60) as r:
                return json.load(r)
        except OSError:
            time.sleep(10 * 2**attempt)
    raise RuntimeError(f"giving up on {url}")


def wikitext(site, title):
    r = api(site, action="parse", page=title, prop="wikitext")
    return r.get("parse", {}).get("wikitext", "")


def rendered(site, title):
    return api(site, action="parse", page=title, prop="text")["parse"]["text"]


def category(site, cat):
    titles, cont = [], {}
    while True:
        r = api(site, action="query", list="categorymembers", cmtitle=cat, cmlimit="500", **cont)
        titles += [m["title"] for m in r["query"]["categorymembers"]]
        if "continue" not in r:
            return titles
        cont = r["continue"]


def clean(line):
    """Wiki markup, notes and trailing punctuation off one line."""
    line = re.sub(r"\[\[(?:[^|\]]*\|)?([^\]]*)\]\]", r"\1", line)
    line = re.sub(r"<ref.*?</ref>|<[^>]+>|\{\{[^}]*\}\}|\([^)]*\)|'''?", "", line)
    return " ".join(html.unescape(line).split()).strip(" .,;:-–")


def wikiquote():
    out = []
    for title in WIKIQUOTE:
        for line in wikitext("vi.wikiquote.org", title).splitlines():
            # A verse starts with * and goes on in lines indented with :, or after <br> on one line;
            # a Sino-Vietnamese saying is followed by = and its meaning.
            if line[:1] in "*:":
                line = line.lstrip("*: ").split(" = ")[0]
                out += [clean(v) for v in re.split(r"<br\s*/?>|/", line)]
    return out


def wiktionary():
    return [t for site, cat in WIKTIONARY for t in category(site, cat)]


def huynh_1896():
    out = []
    for title in api("vi.wikisource.org", action="query", list="allpages", apprefix=HUYNH_1896 + "/", aplimit="50")[
        "query"
    ]["allpages"]:
        # Each item is the saying, a line break, then the explanation in a smaller span.
        for item in re.findall(r"<li>(.*?)<br", rendered("vi.wikisource.org", title["title"]), re.S):
            out.append(clean(item))
    return out


def poem_lines(text, first_only=False):
    poems = re.findall(r"<poem>(.*?)</poem>", text, re.S)
    if first_only:
        # A page of a Hán poem holds its modern translations after it; only an original in quốc ngữ is kept.
        poems = [p for p in poems[:1] if not HAN.search(p)]
    return [clean(line) for p in poems for line in p.splitlines()]


def subpages(title, text):
    return [title + link for link in re.findall(r"\[\[(/[^]|#]+)", text)]


def verse_line(line):
    """Whether a line from a poem page reads as verse rather than a note or prose."""
    syllables = [t for t in re.split(r"[\s-]+", line) if re.search(r"[^\W\d_]", t)]
    # A note run into its line leaves a lower-case letter right before a capital.
    glued = any(a.islower() and b.isupper() for a, b in zip(line, line[1:]))
    return len(syllables) in VERSE_SYLLABLES and not glued


def verse():
    out = []
    for title in WORKS:
        text = wikitext("vi.wikisource.org", title)
        out += poem_lines(text)
        for sub in subpages(title, text):
            out += poem_lines(wikitext("vi.wikisource.org", sub))
    for author in AUTHORS:
        for poem in re.findall(r"\[\[([^]|#:]+)", wikitext("vi.wikisource.org", author)):
            out += poem_lines(wikitext("vi.wikisource.org", poem.strip()), first_only=True)
    return [line for line in out if verse_line(line)]


def write(name, lines):
    seen, kept = set(), []
    for line in lines:
        if len(line.split()) >= MIN_WORDS and line.lower() not in seen:
            seen.add(line.lower())
            kept.append(line)
    path = paths.ROOT / "sayings" / f"{name}.txt"
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("\n".join(kept) + "\n", encoding="utf-8")
    print(f"{name}: {len(kept):,} lines {sum(len(k.split()) for k in kept):,} words")


def main():
    for name, fetch in [
        ("wikiquote", wikiquote),
        ("wiktionary", wiktionary),
        ("huynh1896", huynh_1896),
        ("verse", verse),
    ]:
        if (paths.ROOT / "sayings" / f"{name}.txt").exists():
            print(f"{name}: kept from an earlier run")
            continue
        write(name, fetch())


if __name__ == "__main__":
    main()
