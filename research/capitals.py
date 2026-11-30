"""Counts, for each word, its mid-sentence uses and how many of them are written with a capital.

usage: python -m research.capitals OUT.npz NAME...   (NAME as for research.train: data/NAME*.txt.gz)

A typed capital in mid-sentence marks a name: `Nguyen` there is almost always `Nguyễn`, while
`nguyên` is rarely capitalized. Model.load_capitals turns these counts into that evidence.
"""

import gzip
import sys
from collections import Counter
from multiprocessing import Pool

import numpy as np

from . import paths
from .text import canon, cased_segments

MIN_MID = 5  # rarer words are left to the default share


def count_file(path):
    cap, mid = Counter(), Counter()
    with gzip.open(path, "rt", encoding="utf-8", errors="ignore") as f:
        for line in f:
            for run, flags in cased_segments(line):
                for w, flag in zip(run, flags):
                    if flag is None:
                        continue
                    w = canon(w)
                    mid[w] += 1
                    cap[w] += flag
    return cap, mid


def main():
    out, names = sys.argv[1], sys.argv[2:]
    files = [p for name in names for p in sorted(paths.DATA.glob(f"{name}*.txt.gz"))]
    cap, mid = Counter(), Counter()
    with Pool(8) as pool:
        for c, m in pool.imap_unordered(count_file, files):
            cap.update(c)
            mid.update(m)
            print(f"{len(mid):,} words so far", flush=True)
    words = sorted(w for w, n in mid.items() if n >= MIN_MID)
    np.savez_compressed(
        out,
        words=np.array(words),
        cap=np.array([cap[w] for w in words], dtype=np.int64),
        mid=np.array([mid[w] for w in words], dtype=np.int64),
    )
    print(f"{len(words):,} words, {sum(cap.values()):,} capitalized mid-sentence uses of {sum(mid.values()):,}")


if __name__ == "__main__":
    main()
