"""Writes and reads the extras file the crate takes beside a table: capital evidence, sayings and names.

usage: python -m research.extras TABLE.timsen OUT CAPITALS.npz SAYINGS [--names NAMES] [--min-match K]

A text file, so a packager can read what ships:

    timsen-extras 1
    capitals N DEFAULT     N lines of word<TAB>log share; DEFAULT for table words not listed
    sayings K N            N runs of a saying or verse line, matched K words at a time
    names N                N names, each one run

Words are as research.text.segments(tone_style=True) writes them: lower case, new tone placement,
one run per line, so the crate needs no tokenizer. Log shares are written with repr, which reads
back to the same float, so the crate scores exactly like research.model.
"""

import argparse

import numpy as np

from . import table
from .text import segments

MAGIC = "timsen-extras 1"


def runs_of(lines):
    return [" ".join(run) for line in lines for run in segments(line, tone_style=True)]


def write(path, cap_logp, default, sayings, min_match, names):
    """cap_logp maps table words to their log share; sayings and names are lines of text."""
    # research.names matches names of two words or more.
    sayings, names = runs_of(sayings), [r for r in runs_of(names) if " " in r]
    with open(path, "w", encoding="utf-8") as f:
        f.write(f"{MAGIC}\ncapitals {len(cap_logp)} {default!r}\n")
        f.writelines(f"{w}\t{float(v)!r}\n" for w, v in cap_logp.items())
        f.write(f"sayings {min_match} {len(sayings)}\n")
        f.writelines(f"{s}\n" for s in sayings)
        f.write(f"names {len(names)}\n")
        f.writelines(f"{n}\n" for n in names)


def read(path):
    """(cap_logp, default, sayings runs, min_match, names runs), as write was given them."""
    lines = iter(open(path, encoding="utf-8").read().splitlines())
    if next(lines) != MAGIC:
        raise ValueError("not an extras file")
    _, n, default = next(lines).split(" ")
    cap_logp = {}
    for _ in range(int(n)):
        w, v = next(lines).split("\t")
        cap_logp[w] = float(v)
    _, k, n = next(lines).split(" ")
    sayings = [next(lines) for _ in range(int(n))]
    _, n = next(lines).split(" ")
    names = [next(lines) for _ in range(int(n))]
    return cap_logp, float(default), sayings, int(k), names


def capital_shares(m, path):
    """Log share of capitalized mid-sentence uses for the table's words, from research.capitals."""
    z = np.load(path)
    return {
        w: float(np.log((cap + 0.5) / (mid + 1))) for w, cap, mid in zip(z["words"], z["cap"], z["mid"]) if w in m.id
    }


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("table")
    ap.add_argument("out")
    ap.add_argument("capitals")
    ap.add_argument("sayings")
    ap.add_argument("--names")
    ap.add_argument("--min-match", type=int, default=4)
    a = ap.parse_args()
    m = table.read(a.table)
    cap_logp = capital_shares(m, a.capitals)
    sayings = open(a.sayings, encoding="utf-8").read().splitlines()
    names = open(a.names, encoding="utf-8").read().splitlines() if a.names else []
    write(a.out, cap_logp, float(np.log(0.25)), sayings, a.min_match, names)
    print(f"{len(cap_logp):,} words with capital counts, {len(sayings):,} sayings, {len(names):,} names")


if __name__ == "__main__":
    main()
