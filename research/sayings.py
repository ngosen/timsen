"""Takes the marks of a known saying or verse line when enough of its words are typed in a row.

A saying puts common syllables in an order prose rarely uses, so restore reads each one the
everyday way. A list of sayings is matched beside the table instead of counted into it: one
occurrence in hundreds of millions of words would be pruned away.
"""

import sys
import unicodedata

from . import paths, table
from .text import VOWELS, segments, strip_marks

AMBIGUOUS = ()
SOURCES = ["wikiquote", "wiktionary", "huynh1896", "verse"]
MOVE_RATIO = 20
TONES = "\u0301\u0300\u0309\u0303\u0323"
# Old southern spellings, each with the one word written today; a line holding one is also listed
# in the modern spelling, so either way of typing it matches.
MODERN = {
    "nhơn": "nhân",
    "chơn": "chân",
    "chưn": "chân",
    "sanh": "sinh",
    "bịnh": "bệnh",
    "nhựt": "nhật",
    "hườn": "hoàn",
    "đờn": "đàn",
    "quới": "quý",
    "tánh": "tính",
}
# Misspellings in the sources, each with enough words around it to mean only that saying. Left in, a
# saying typed without marks reads two ways and takes no marks at all.
FIXES = {
    "đếm long": "đếm lông",
    "êch ngồi": "ếch ngồi",
    "chử dạ": "chữ dạ",
    "huynh đẹ": "huynh đệ",
    "hải đường là ngọn": "hải đường lả ngọn",
    "nói pho rõ": "nói phô rõ",
    "bờ song": "bờ sông",
    "già trẽ": "già trẻ",
    "rừng nhu biển": "rừng nho biển",
    "rừng như biển thánh": "rừng nho biển thánh",
    "con sải ở chùa": "con sãi ở chùa",
    "sầu đong vời": "sầu đong vơi",
    "sông sao thác": "sống sao thác",
    "đả vậy": "đã vậy",
    "đắng đả tật": "đắng dã tật",
    "vất vả chán tay": "vất vả chân tay",
    "ý cẩm dạ hành": "y cẩm dạ hành",
}


class Sayings:
    def __init__(self, lines, min_match):
        """min_match: how many words in a row must match before a saying's marks are taken."""
        self.k = min_match
        # Unmarked window -> its marked reading, or AMBIGUOUS when two sayings read it differently.
        self.index = {}
        for line in lines:
            for run in segments(line, tone_style=True):
                for i in range(len(run) - self.k + 1):
                    marked = tuple(run[i : i + self.k])
                    key = tuple(strip_marks(w) for w in marked)
                    self.index[key] = marked if self.index.get(key, marked) == marked else AMBIGUOUS

    @classmethod
    def load(cls, paths, min_match):
        lines = []
        for path in paths:
            with open(path, encoding="utf-8") as f:
                lines += f.read().splitlines()
        return cls(lines, min_match)

    def apply(self, plain, got):
        """got, with the marks of every window of plain that matches one reading of a saying."""
        out = list(got)
        for i in range(len(plain) - self.k + 1):
            marked = self.index.get(tuple(plain[i : i + self.k]))
            if marked:
                out[i : i + self.k] = marked
        return out


def tone_moves(word):
    """word with its one tone mark on each other vowel; none when it has no tone or more than one."""
    letters = unicodedata.normalize("NFD", word)
    tones = [c for c in letters if c in TONES]
    if len(tones) != 1:
        return []
    bare = unicodedata.normalize("NFC", letters.replace(tones[0], ""))
    return [
        unicodedata.normalize("NFC", bare[: i + 1] + tones[0] + bare[i + 1 :])
        for i, c in enumerate(bare)
        if strip_marks(c) in VOWELS
    ]


def repair(word, known):
    """word, or the word its tone belongs on, or None when it cannot be trusted.

    The corpora hold the same miscopies a few times (`lià` beside `lìa`), so a known word still
    moves when the tone elsewhere gives a word far more common; tones never move between two real
    words, as the spelling fixes where the tone goes.
    """
    if sum(c in TONES for c in unicodedata.normalize("NFD", word)) > 1:
        return None
    n = known.get(word, 0)
    moved = [w for w in tone_moves(word) if known.get(w, 0) > MOVE_RATIO * n]
    if moved:
        return max(moved, key=known.get)
    return word if n else None


def fix(run):
    """run with the misspellings in FIXES written right."""
    out = list(run)
    for wrong, right in FIXES.items():
        wrong, right = wrong.split(), right.split()
        i = 0
        while i + len(wrong) <= len(out):
            if out[i : i + len(wrong)] == wrong:
                out[i : i + len(wrong)] = right
                i += len(right)
            else:
                i += 1
    return out


def clean(lines, known):
    """Lines as runs joined by commas, misspellings fixed, misplaced tones moved, plus a modern copy of
    old spellings.

    known maps each word to its count. Returns the lines kept and counts of lines dropped, tones moved
    and modern copies added.
    """
    kept, seen = [], set()
    dropped = moved = copies = 0
    for line in lines:
        fixed = [fix(run) for run in segments(line, tone_style=True)]
        runs = [[repair(w, known) for w in run] for run in fixed]
        if not runs or any(w is None for run in runs for w in run):
            dropped += 1
            continue
        moved += sum(a != b for a, b in zip(sum(fixed, []), sum(runs, [])))
        text = ", ".join(" ".join(run) for run in runs)
        modern = ", ".join(" ".join(MODERN.get(w, w) for w in run) for run in runs)
        copies += modern != text
        for t in dict.fromkeys([text, modern]):
            if t not in seen:
                seen.add(t)
                kept.append(t)
    return kept, dropped, moved, copies


def main():
    """usage: python -m research.sayings TABLE  (merges sayings/<source>.txt into sayings.txt)"""
    m = table.read(sys.argv[1])
    known = dict(zip(m.words, m.uni))
    lines = []
    for source in SOURCES:
        lines += (paths.ROOT / "sayings" / f"{source}.txt").read_text(encoding="utf-8").splitlines()
    kept, dropped, moved, copies = clean(lines, known)
    (paths.ROOT / "sayings.txt").write_text("\n".join(kept) + "\n", encoding="utf-8")
    print(
        f"read {len(lines):,} lines, dropped {dropped:,}, moved {moved:,} tones, "
        f"added {copies:,} modern copies, wrote {len(kept):,} lines"
    )


if __name__ == "__main__":
    main()
