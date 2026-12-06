"""Takes the marks of a listed person or place when its whole name is typed.

A name is a few common syllables in an order the table may never have counted, so restore reads
each one the everyday way. Like research.sayings, the list is matched beside the table. With the
capital gate, a name matches only where every word of it is written with a capital (the first may
start the sentence), so `Hà Nội` matches and `ha noi` typed in lower case is left to the table.
"""

import gzip
import sys
from collections import Counter, defaultdict
from multiprocessing import Pool

from . import paths
from .sayings import AMBIGUOUS
from .text import canon, cased_segments, segments, strip_marks

# A listed name is trusted when the corpora write its letters, capitalized, with its marks at
# least this often, in at least MIN_SEEN runs.
MIN_SHARE = 0.9
MIN_SEEN = 5


class Names:
    def __init__(self, names, gate=True, min_words=2):
        """gate: match only capitalized runs; min_words: shortest name matched."""
        self.gate = gate
        # Unmarked name -> its marked reading, or AMBIGUOUS when two names read it differently.
        self.index = {}
        for name in names:
            for run in segments(name, tone_style=True):
                if len(run) < min_words:
                    continue
                marked = tuple(run)
                key = tuple(strip_marks(w) for w in marked)
                self.index[key] = marked if self.index.get(key, marked) == marked else AMBIGUOUS
        self.lengths = sorted({len(k) for k in self.index}, reverse=True)

    @classmethod
    def load(cls, paths, gate=True, min_words=2):
        names = []
        for path in paths:
            with open(path, encoding="utf-8") as f:
                names += f.read().splitlines()
        return cls(names, gate, min_words)

    def apply(self, plain, got, flags):
        """got, with the marks of each name typed in plain, longest first, left to right.

        flags as in text.cased_segments, one per word.
        """
        out = list(got)
        i = 0
        while i < len(plain):
            for n in self.lengths:
                window = slice(i, i + n)
                if i + n > len(plain) or (self.gate and not capitalized(flags[window])):
                    continue
                marked = self.index.get(tuple(plain[window]))
                if marked:
                    out[window] = marked
                    i += n
                    break
            else:
                i += 1
        return out


def capitalized(flags):
    """Every word capitalized or starting the sentence (flag None), and at least one capital."""
    return all(f is not False for f in flags) and any(f is True for f in flags)


_keys = set()
_lengths = []


def _init(keys):
    global _keys, _lengths
    _keys = keys
    _lengths = sorted({len(k) for k in keys})


def count_file(path):
    """Readings of each listed name's letters in one corpus file: those written with capitals, and
    those written in lower case mid-sentence."""
    seen, lower = Counter(), Counter()
    with gzip.open(path, "rt", encoding="utf-8", errors="ignore") as f:
        for line in f:
            for run, flags in cased_segments(line):
                plain = [strip_marks(w) for w in run]
                for n in _lengths:
                    for i in range(len(run) - n + 1):
                        key = tuple(plain[i : i + n])
                        if key not in _keys:
                            continue
                        reading = (key, tuple(canon(w) for w in run[i : i + n]))
                        if capitalized(flags[i : i + n]):
                            seen[reading] += 1
                        elif all(f is False for f in flags[i : i + n]):
                            lower[reading] += 1
    return seen, lower


def trusted(index, seen, lower=None, capital_share=0.0):
    """For each listed name's letters, the reading the corpora write with capitals, when one reading
    dominates. Two listed names with the same letters can then still match: the corpora decide.
    With `lower`, the same readings in lower case mid-sentence, keep only those written with
    capitals at least `capital_share` of the time: a name, not an ordinary word (`hỗ trợ`)."""
    readings = defaultdict(Counter)
    for (key, marked), n in seen.items():
        readings[key][marked] += n
    out = []
    for key in index:
        total = sum(readings[key].values())
        best, n = readings[key].most_common(1)[0] if total else ((), 0)
        if total < MIN_SEEN or n < MIN_SHARE * total:
            continue
        lowered = lower[key, best] if lower else 0
        if n < capital_share * (n + lowered):
            continue
        out.append(" ".join(best))
    return out


def share(text):
    """`text` as a share from 0 to 1."""
    value = float(text)
    # Written so that nan fails too.
    if not 0 <= value <= 1:
        raise ValueError(f"share must be from 0 to 1, not {text}")
    return value


def main():
    """usage: python -m research.names OUT NAMES... --corpora NAME... [--capital-share S]
    [--counts TSV]  (keeps the trusted names; TSV gets each listed reading's capital and lower-case
    uses)"""
    args = sys.argv[1:]
    options = {}
    for flag in ("--capital-share", "--counts"):
        if flag in args:
            i = args.index(flag)
            options[flag] = args[i + 1]
            del args[i : i + 2]
    capital_share = share(options.get("--capital-share", "0"))
    cut = args.index("--corpora")
    out, lists, corpora = args[0], args[1:cut], args[cut + 1 :]
    index = Names.load(lists).index
    files = [p for name in corpora for p in sorted(paths.DATA.glob(f"{name}*.txt.gz"))]
    seen, lower = Counter(), Counter()
    with Pool(8, initializer=_init, initargs=(set(index),)) as pool:
        for s, low in pool.imap_unordered(count_file, files):
            seen.update(s)
            lower.update(low)
            print(f"{len(seen):,} readings so far", flush=True)
    if "--counts" in options:
        with open(options["--counts"], "w", encoding="utf-8") as f:
            for reading in sorted(set(seen) | set(lower)):
                f.write(f"{' '.join(reading[1])}\t{seen[reading]}\t{lower[reading]}\n")
    names = trusted(index, seen, lower, capital_share)
    with open(out, "w", encoding="utf-8") as f:
        f.write("\n".join(names) + "\n")
    print(f"{len(index):,} listed, {len(names):,} trusted")


if __name__ == "__main__":
    main()
