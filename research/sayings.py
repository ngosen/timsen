"""Takes the marks of a known saying or verse line when enough of its words are typed in a row.

A saying puts common syllables in an order prose rarely uses, so restore reads each one the
everyday way. A list of sayings is matched beside the table instead of counted into it: one
occurrence in hundreds of millions of words would be pruned away.
"""

from .text import segments, strip_marks

AMBIGUOUS = ()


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
