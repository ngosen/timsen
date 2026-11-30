"""Fetches names of people and places from Wikidata (CC0) for research.names.

usage: python -m research.fetch_names  (writes TIMSEN_DIR/names/{people,places}.txt)

The names are the titles of Vietnamese Wikipedia articles about people and about places (items
with coordinates), as Wikidata lists them. Only names written wholly in Vietnamese syllables with
at least one mark are kept: a foreign name is typed as it is spelled, so it needs no list.
"""

import re
import time
import urllib.parse
import urllib.request

from . import paths
from .text import MARKED, is_syllable, normalize

URL = "https://query.wikidata.org/sparql"
USER_AGENT = "timsen-research/0.1 (diacritic restore research)"
KINDS = {
    "people": "?p wdt:P31 wd:Q5",
    "places": "?p wdt:P625 []",
}
QUERY = "SELECT ?t WHERE {{ ?a schema:about ?p; schema:isPartOf <https://vi.wikipedia.org/>; schema:name ?t. {} }}"
# Leading words that say what kind of place a name is; the name is listed with and without them.
KIND_WORDS = re.compile(
    r"^(?:xã|phường|thị trấn|thị xã|huyện|quận|tỉnh|thành phố|sông|núi|hồ|đảo|vịnh|đèo|chùa|đình|đền|"
    r"cầu|chợ|làng|vườn quốc gia) ",
    re.I,
)
PARENS = re.compile(r"\s*\([^)]*\)")


def fetch(kind, attempts=4):
    """Article titles for one kind; the query service allows about one minute per query."""
    url = URL + "?" + urllib.parse.urlencode({"query": QUERY.format(KINDS[kind])})
    req = urllib.request.Request(url, headers={"Accept": "text/tab-separated-values", "User-Agent": USER_AGENT})
    for attempt in range(attempts):
        try:
            body = urllib.request.urlopen(req, timeout=120).read().decode("utf-8")
            break
        except OSError:
            if attempt == attempts - 1:
                raise
            time.sleep(10 * 2**attempt)
    # Each row is a quoted literal with a language tag: "Hà Nội"@vi
    return [line.rsplit("@", 1)[0].strip('"') for line in body.splitlines()[1:]]


def names_in(title):
    """The names a title gives: each comma-separated part without the bracketed note, also without
    a leading kind word, when it has two or more syllables and a mark."""
    out = []
    for part in PARENS.sub("", normalize(title)).split(","):
        part = " ".join(part.split())
        for name in dict.fromkeys([part, KIND_WORDS.sub("", part)]):
            words = name.split()
            if len(words) >= 2 and all(is_syllable(w.lower()) for w in words) and MARKED.search(name.lower()):
                out.append(name)
    return out


def main():
    out_dir = paths.ROOT / "names"
    out_dir.mkdir(parents=True, exist_ok=True)
    for kind in KINDS:
        titles = fetch(kind)
        names = list(dict.fromkeys(n for t in titles for n in names_in(t)))
        (out_dir / f"{kind}.txt").write_text("\n".join(names) + "\n", encoding="utf-8")
        print(f"{kind}: {len(titles):,} titles, {len(names):,} names", flush=True)


if __name__ == "__main__":
    main()
