"""Strips marks from held-out sentences, restores them and scores the result.

usage: python -m research.evaluate MODEL.npz|TABLE.timsen TESTFILE... [--min-tri N] [--min-bi N]
       [--backoff X] [--leftover GAMMA] [--breaks] [--sayings FILE... --min-match K] [--capitals NPZ]
       [--names FILE... [--names-anywhere] [--names-min N]] [--extras FILE]
Test files hold one sentence per line. hoà/hòa count as the same word. With --breaks, runs go on
across commas, digits and symbols (see text.segments), for a model trained with --breaks; the
<p> they become is not scored. "names" scores the words written with a capital mid-sentence; with
--capitals, restore uses that capital as evidence (see research.capitals). With --sayings, a run
that matches K words in a row of a listed saying or verse line takes their marks (see
research.sayings). With --names, a listed name typed whole takes its marks, by default only where
it is written with capitals (see research.names). --extras takes all three from the file the crate
reads (see research.extras).
"""

import argparse
import os

import numpy as np

from . import extras, table
from . import model as model_mod
from .model import Model
from .names import Names
from .sayings import Sayings
from .text import BREAK, MARKED, cased_segments, same, segments, strip_marks


def runs_with_case(line, breaks):
    """(run, flags) per run; flags as in text.cased_segments, all None when runs go on across breaks."""
    if breaks:
        return ((run, [None] * len(run)) for run in segments(line, breaks=True))
    return cased_segments(line)


def evaluate(model, path, restore, breaks=False, capitals=False):
    """Scores restore on path. With capitals, restore also takes each run's flags (text.cased_segments)."""
    words = right = sents = sents_right = marked = marked_right = plain = plain_changed = names = names_right = 0
    for line in open(path, encoding="utf-8"):
        ok = True
        for run, flags in runs_with_case(line, breaks):
            plain_run = [strip_marks(w) for w in run]
            got = restore(plain_run, flags) if capitals else restore(plain_run)
            # zip would score only the words returned, so a shortened run would look right.
            if len(got) != len(run):
                raise ValueError(f"restore returned {len(got)} words for {len(run)}")
            for truth, g, flag in zip(run, got, flags):
                if truth == BREAK:
                    continue
                hit = same(truth, g)
                words += 1
                right += hit
                ok &= hit
                names += flag is True
                names_right += hit and flag is True
                if MARKED.search(truth):
                    marked += 1
                    marked_right += hit
                else:
                    plain += 1
                    plain_changed += not hit
        sents += 1
        sents_right += ok
    return dict(
        sents=sents,
        words=words,
        word=right / words,
        sent=sents_right / sents,
        marked_right=marked_right / max(marked, 1),
        plain_changed=plain_changed / max(plain, 1),
        names=names_right / max(names, 1),
        name_words=names,
    )


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("model")
    ap.add_argument("tests", nargs="+")
    ap.add_argument("--min-tri", type=int, default=1)
    ap.add_argument("--min-bi", type=int, default=1)
    ap.add_argument("--backoff", type=float, default=0.4, help="weight of each step down to a shorter n-gram")
    ap.add_argument("--leftover", type=float, default=0.5, help="see Model.index_leftover; 0 is plain backoff")
    ap.add_argument("--breaks", action="store_true")
    ap.add_argument("--sayings", nargs="+", default=[], help="files of sayings and verse lines to match")
    ap.add_argument("--min-match", type=int, default=4)
    ap.add_argument("--capitals", help="research.capitals counts: a capital mid-sentence marks a name")
    ap.add_argument("--names", nargs="+", default=[], help="files of names of people and places to match")
    ap.add_argument("--names-anywhere", action="store_true", help="match names typed in lower case too")
    ap.add_argument("--names-min", type=int, default=2, help="shortest name matched, in words")
    ap.add_argument("--extras", help="capitals, sayings and names from a research.extras file")
    a = ap.parse_args()
    model_mod.BACKOFF = np.log(a.backoff)
    model_mod.LEFTOVER = a.leftover
    m = table.read(a.model) if a.model.endswith(".timsen") else Model(a.model, a.min_tri, a.min_bi)
    print(
        f"{a.model}: vocab {len(m.words):,} bigrams {len(m.bk):,} trigrams {len(m.tk):,} "
        f"({os.path.getsize(a.model) / 1e6:.1f} MB file)",
        flush=True,
    )
    if a.capitals:
        m.load_capitals(a.capitals)
    sayings = Sayings.load(a.sayings, a.min_match) if a.sayings else None
    names = Names.load(a.names, not a.names_anywhere, a.names_min) if a.names else None
    if a.extras:
        cap_logp, default, said, a.min_match, named = extras.read(a.extras)
        m.set_capitals(cap_logp, default)
        a.capitals = a.extras
        sayings, names = Sayings(said, a.min_match), Names(named)
    if sayings:
        print(f"  sayings: {len(sayings.index):,} windows of {a.min_match} words", flush=True)
    if names:
        print(f"  names: {len(names.index):,}", flush=True)

    def restore(plain, flags):
        got = m.restore(plain, capitals=[f is True for f in flags] if a.capitals else None)
        got = names.apply(plain, got, flags) if names else got
        return sayings.apply(plain, got) if sayings else got

    for test in a.tests:
        r = evaluate(m, test, restore, a.breaks, capitals=True)
        print(
            f"  {test.rsplit('/', 1)[-1]:12} sents {r['sents']:5} words {r['words']:6} word {r['word']:.2%} "
            f"sent {r['sent']:.2%} marked-right {r['marked_right']:.2%} plain-changed {r['plain_changed']:.2%} "
            f"names {r['names']:.2%} of {r['name_words']}",
            flush=True,
        )


if __name__ == "__main__":
    main()
