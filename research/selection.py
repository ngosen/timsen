"""Marks for a run of words a user selected, typed with some marks or none: which words take marks at
once and which to ask about. Ngó Sen's Cứu dấu does this for a selection; the crate's
`Table::restore_selection` must pick exactly as `select` does.

What was typed is evidence, not fixed. A letter mark the user typed (đ, â, ơ...) is never dropped. A
word may gain marks at once when the model is sure of it; a typed mark is never changed or dropped
without asking.

usage: python -m research.selection TABLE LINES TYPIST [N]
       python -m research.selection --write LINES TYPIST RUNS [N]
       python -m research.selection --check TABLE RUNS PICKS
The first scores the first N lines of LINES (default all) typed as TYPIST would type them (see
TYPISTS). --write writes those runs as typed, one per line, for the crate's `selection` example;
--check compares its output PICKS with `select`, word for word.
"""

import random
import sys
import unicodedata
from dataclasses import dataclass

import numpy as np

from . import table
from .model import BOS, EOS, UNK
from .text import canon, segments, strip_marks

TONES = "̣́̀̉̃"
SHAPES = "̛̂̆"
# What keeping a word as typed is worth, in nats: a plain word in a run at least half marked (in a
# run with fewer marks a plain word says nothing), a marked word that only gains marks, and one
# whose typed marks would change.
PLAIN, ADD, CHANGE = 4.0, 4.0, 10.0
# How sure the model must be of a word to change it without asking.
SURE = 0.98
# Spellings that drop a typed letter mark stay in the lattice, so the word still gives its
# neighbours context, but never win.
DROPPED = -1e6


def parts(word):
    """(tone, letters without the tone) of a lowercase word, wherever the tone was placed; a word
    with two tones keeps both, so it matches no Vietnamese word."""
    d = unicodedata.normalize("NFD", canon(word))
    tone = "".join(c for c in d if c in TONES)
    return tone, unicodedata.normalize("NFC", "".join(c for c in d if c not in TONES))


def tones(word):
    return sum(c in TONES for c in unicodedata.normalize("NFD", canon(word)))


def is_marked(typed):
    return typed != ("", strip_marks(typed[1]))


def keeps_letters(typed, letters):
    """Whether letters keeps every letter mark of the typed letters, adding marks at most."""
    return len(typed) == len(letters) and all(x == y or x == strip_marks(y) for x, y in zip(typed, letters))


def only_adds(typed, word):
    """Whether word is typed with marks added and none changed or dropped."""
    return typed[0] in ("", word[0]) and keeps_letters(typed[1], word[1])


@dataclass
class Pick:
    shown: tuple  # what to write: the best spelling, or the word as typed when asking would change it
    best: tuple
    sure: bool  # whether to write it without asking
    choices: list  # at most three spellings to offer, best first, the word as typed among them
    confidence: float
    top3: set  # the model's three best spellings, for scoring the box without the typed slot


def lattice(m, typed, plain):
    """Candidates, their (tone, letters), and the bonus of each, as select scores them."""
    opts = [m.options(p) for p in plain]
    shapes = [[parts(m.word(i, p)) for i in o] for o, p in zip(opts, plain)]
    plain_bonus = PLAIN if 2 * sum(map(is_marked, typed)) >= len(typed) else 0.0
    bonus = []
    for t, own in zip(typed, shapes):
        b = np.zeros(len(own))
        if not any(keeps_letters(t[1], w[1]) for w in own):
            # Nothing to choose from: the candidates only give the other words context.
            bonus.append(b)
            continue
        for k, w in enumerate(own):
            if not keeps_letters(t[1], w[1]):
                b[k] = DROPPED
            elif w != t:
                b[k] = -plain_bonus if not is_marked(t) else (-ADD if only_adds(t, w) else -CHANGE)
        bonus.append(b)
    return opts, shapes, bonus


def transitions(m, opts, bonus):
    """T[i][a, b, c]: score of candidate c at i after candidates a (i - 2) and b (i - 1)."""
    pp, p = np.array([BOS]), np.array([BOS])
    steps = []
    for o, b in zip(opts, bonus):
        steps.append(m.logp(pp[:, None, None], p[None, :, None], o[None, None, :]) + b[None, None, :])
        pp, p = p, o
    return steps, m.logp(pp[:, None], p[None, :], np.int64(EOS))


def best_path(steps, end):
    score, back = steps[0][0], [None]
    for t in steps[1:]:
        s = score[:, :, None] + t
        back.append(s.argmax(axis=0))
        score = s.max(axis=0)
    final = score + end
    a, b = np.unravel_index(final.argmax(), final.shape)
    picks = [b, a]
    for bp in reversed(back[2:]):
        a, b = bp[a, b], a
        picks.append(a)
    return picks[: len(steps)][::-1]


def max_marginals(steps, end):
    """For each word, the best whole-run score through each of its candidates."""
    fwd = [steps[0][0]]
    for t in steps[1:]:
        fwd.append((fwd[-1][:, :, None] + t).max(axis=0))
    bwd = [None] * len(steps)
    bwd[-1] = end
    for i in range(len(steps) - 1, 0, -1):
        bwd[i - 1] = (steps[i] + bwd[i][None, :, :]).max(axis=2)
    return [(f + b).max(axis=0) for f, b in zip(fwd, bwd)]


def select(m, words):
    """A Pick for each lowercase word of a run as the user typed it."""
    if len(words) == 0:
        return []
    typed = [parts(w) for w in words]
    opts, shapes, bonus = lattice(m, typed, [strip_marks(w) for w in words])
    steps, end = transitions(m, opts, bonus)
    path = best_path(steps, end)
    out = []
    for w, t, o, own, k, mm in zip(words, typed, opts, shapes, path, max_marginals(steps, end)):
        keeps = [j for j, s in enumerate(own) if keeps_letters(t[1], s[1])]
        # A word with nothing to choose from, or two tones, is kept as typed without asking.
        if (len(o) == 1 and o[0] == UNK) or not keeps or tones(w) > 1:
            out.append(Pick(t, t, True, [t], 1.0, {t}))
            continue
        out.append(pick(t, own, keeps, k, mm))
    return out


def pick(t, own, keeps, k, mm):
    """The Pick of a word with candidates own, of which keeps keep its typed letter marks."""
    # Scores apart only by rounding are a tie, which table order breaks, so the crate offers the same.
    order = sorted(keeps, key=lambda j: -np.rint(mm[j] * 1e9))
    best = own[k if k in keeps else order[0]]
    # Each spelling counts once, by its best candidate: two placements of one tone are one choice.
    ranked = list(dict.fromkeys([best] + [own[j] for j in order]))
    top = {}
    for j in order:
        top[own[j]] = max(top.get(own[j], -np.inf), mm[j])
    lead = mm[order[0]]
    confidence = 1.0 / sum(np.exp(v - lead) for v in top.values())
    sure = confidence >= SURE and only_adds(t, best)
    choices = ranked[:3] if t in ranked[:3] else ranked[:2] + [t]
    shown = best if only_adds(t, best) else t
    return Pick(shown, best, sure, choices, confidence, set(ranked[:3]))


def typed_as(word, typist, rng):
    """(tone, letters) of word as a typist types it; rng draws are part of each typist's definition."""
    tone, letters = parts(word)
    if typist == "every mark":
        return tone, letters
    if typist == "no marks":
        return "", strip_marks(letters)
    if typist == "tones only":
        return tone, strip_marks(letters)
    if typist == "no breve or horn":
        d = unicodedata.normalize("NFD", letters)
        return tone, unicodedata.normalize("NFC", "".join(c for c in d if c not in SHAPES[1:]))
    if typist == "1 wrong tone in 10":
        if tone and rng.random() < 0.1:
            return rng.choice([t for t in TONES if t != tone]), letters
        return tone, letters
    raise ValueError(typist)


TYPISTS = ["every mark", "no marks", "tones only", "no breve or horn", "1 wrong tone in 10"]


def spell(truth, typed):
    """The typed (tone, letters) as a word, the tone on the letter that carries it in truth."""
    tone, letters = typed
    if not tone:
        return letters
    at = next(i for i, c in enumerate(canon(truth)) if any(x in TONES for x in unicodedata.normalize("NFD", c)))
    word = letters[:at] + unicodedata.normalize("NFC", letters[at] + tone) + letters[at + 1 :]
    assert parts(word) == typed, (truth, typed, word)
    return word


def typed_runs(lines, typist):
    """Each run of lines as written and as typist types it."""
    rng = random.Random(7)
    for line in lines:
        for run in segments(line):
            if run:
                yield run, [typed_as(w, typist, rng) for w in run]


def score(m, lines, typist):
    n = runs = sure = sure_right = changed = changed_right = harmed = asked = in3 = in3_typed = 0
    wrong = wrong_asked = wrong_in3 = wrong_kept = 0
    for truth, typed in typed_runs(lines, typist):
        runs += 1
        for want, t, p in zip(map(parts, truth), typed, select(m, [spell(w, t) for w, t in zip(truth, typed)])):
            n += 1
            right = p.best == want
            wrong += t != want
            if p.sure:
                sure += 1
                sure_right += right
                changed += p.best != t
                changed_right += p.best != t and right
                harmed += p.best != t and t == want
                wrong_kept += t != want and not right
            else:
                asked += 1
                in3 += want in p.top3
                in3_typed += want in p.choices
                wrong_asked += t != want
                wrong_in3 += t != want and want in p.top3
    print(f"{typist}: {len(lines)} lines, {runs} runs, {n} words")
    print(f"  sure {sure / n:.1%}, right {sure_right / max(sure, 1):.2%}; ", end="")
    print(f"changes right {changed_right / max(changed, 1):.2%}")
    print(f"  right words changed: {1000 * harmed / n:.2f} per 1,000")
    print(f"  asked {asked / n:.1%}, {asked / len(lines):.2f} per line; truth in the best 3 {in3 / max(asked, 1):.1%}")
    print(f"  truth in the box with a slot for the word as typed: {in3_typed / max(asked, 1):.1%}")
    if wrong:
        print(f"  mistyped words {wrong}: asked {wrong_asked / wrong:.1%}, truth in the best 3 of those")
        print(f"    {wrong_in3 / max(wrong_asked, 1):.1%}; kept wrong without asking {wrong_kept / wrong:.1%}")


def read_picks(line):
    """Words of one line of the crate's `selection` example: shown|best|sure|c1,c2,c3|confidence."""
    out = []
    for field in line.split("\t"):
        shown, best, sure, choices, confidence = field.split("|")
        out.append((parts(shown), parts(best), sure == "1", [parts(c) for c in choices.split(",")], float(confidence)))
    return out


def check(table_path, runs_path, picks_path):
    m = table.read(table_path)
    words = differ = 0
    runs = open(runs_path, encoding="utf-8").read().splitlines()
    picks = open(picks_path, encoding="utf-8").read().splitlines()
    assert len(runs) == len(picks), (len(runs), len(picks))
    for run, line in zip(runs, picks):
        for p, (shown, best, sure, choices, confidence) in zip(
            select(m, run.split(" ")), read_picks(line), strict=True
        ):
            words += 1
            same = (p.shown, p.best, p.sure, p.choices) == (shown, best, sure, choices)
            if not same or abs(p.confidence - confidence) > 1e-9:
                differ += 1
                if differ <= 10:
                    print("differs:", run, "|", p, "|", (shown, best, sure, choices, confidence))
    print(f"{words} words, {differ} differ")
    return differ == 0


def main(argv):
    if argv[0] == "--write":
        lines, typist, out = argv[1], argv[2], argv[3]
        lines = open(lines, encoding="utf-8").read().splitlines()[: int(argv[4]) if len(argv) > 4 else None]
        with open(out, "w", encoding="utf-8") as f:
            for truth, typed in typed_runs(lines, typist):
                f.write(" ".join(spell(w, t) for w, t in zip(truth, typed)) + "\n")
        return 0
    if argv[0] == "--check":
        return 0 if check(*argv[1:4]) else 1
    lines = open(argv[1], encoding="utf-8").read().splitlines()[: int(argv[3]) if len(argv) > 3 else None]
    score(table.read(argv[0]), lines, argv[2])
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
