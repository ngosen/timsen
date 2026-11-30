# Choosing a table

Tim Sen has two tables in the same file format, used with the same personal dictionary. **The small
table is the default**, and the one the first release ships; the large one is an option for people
who mostly write long edited text.

| | Small (default) | Large |
| --- | --- | --- |
| File | 12.31 MB | 49.69 MB |
| Chat + personal | 89.49% | 88.98% |
| Chat | 83.15% | 84.14% |
| Wikipedia | 95.89% | 96.95% |
| Subtitles | 94.98% | 95.63% |
| Forum | 93.34% | 94.38% |
| Dialogue | 92.47% | 93.71% |

On edited prose, and on chat before the personal dictionary has learned anything, the large table
gets about one more word in 100 right. Once it has learned, the small table is ahead on chat. Keeping every n-gram of the
model would add 0.5 points on Wikipedia, 0.3 on subtitles and nothing on forum text ("Where accuracy
stops rising, and what fits under 50 MB" in [`EXPERIMENTS.md`](EXPERIMENTS.md)), so the large table
is close to what this model can do.

These are version 2 of both tables (releases `table-small-v2` and `table-large-v2`). They are built
from the model trained on Wikipedia and, from FineWeb-2, forum pages of files 1 to 5, technology
forums of files 1 to 29 and lines of dialogue from stories in files 1 to 8 (`python -m
research.train MODEL.npz wiki forum tech dialogue`), in format version 3:

```
python -m research.prune MODEL.npz small.timsen --bytes 12374504 --min-plain 1000
python -m research.prune MODEL.npz large.timsen --bytes 50000000 --min-plain 1000
```

The figures are from "Dialogue from stories in place of subtitles" and "Tables without subtitles on
chat" in [`EXPERIMENTS.md`](EXPERIMENTS.md), on the frozen test files.

Version 1 (`table-small-v1`, `table-large-v1`) also held counts from OpenSubtitles, which has no
licence a Linux distribution can accept; subtitles are now a test file only. Against version 1 the
new tables lose 0.76 and 0.92 points on subtitles and 0.14 and 0.09 on Wikipedia, and gain on chat
(0.33 and 0.25 alone, 0.07 and 0.17 with the personal dictionary), forum text and dialogue. Version
1 scored, small and large: chat with the personal dictionary 89.42% and 88.81%, chat 82.82% and
83.89%, Wikipedia 96.03% and 97.04%, subtitles 95.74% and 96.55%, forum 93.27% and 94.26%.

Chat is 17,453 sentences from one writer's Messenger messages ("Tables without subtitles on chat"),
so it may differ for other people. Version 1 was first measured on a set built from the same
messages with an older script (18,553 sentences), where it scored within 0.32 points of the figures
above (89.24% and 88.49% with the personal dictionary, 82.92% and 83.93% alone). It is a different set from the 2,604 prompts
to a coding assistant used in version 2, where the small table scored 90.61% and 92.91% with the
personal dictionary and the 130.96 MB table 90.65% and 92.78% ("Forum pages from every FineWeb-2
file"); figures on the two sets are not comparable. How each step got here, from the count-pruned tables of 2026-10-15: choosing n-grams by weight ("Keeping the n-grams that matter instead of the frequent ones"), the
leftover backoff ("Backoff that knows how much of a context was pruned"), the personal weight, now
min(3000, table total / tokens learned) ("A personal weight that falls as the dictionary grows"), the denser format ("A denser table file") and the
technology forums ("A technology-forum slice"; forum pages from the other files made it worse).

They differ in how many rare word sequences they keep. Both leave out unmarked words seen fewer than
1,000 times whose only spelling is themselves (English words, typos); those are restored as typed
either way, and leaving them out cost nothing measurable ("Trimming the table vocabulary" in
[`EXPERIMENTS.md`](EXPERIMENTS.md)).

## The extras file

Each version 2 release also has an extras file (`small.extras`, `large.extras`; the two are the
same, 2.54 MB), read with `Table::load_extras`. With it a capital typed mid-sentence counts as
evidence for a name, and a run takes the marks of a listed saying or line of verse once four of its
words match, and of a listed name typed with capitals. It holds 39,533 words with capital counts,
30,204 sayings and lines of verse, and the 15,625 names the corpora write one way:

```
python -m research.extras TABLE.timsen OUT.extras capitals.npz sayings.txt --names trusted.txt
```

| | Small | Small + extras | Large | Large + extras |
| --- | --- | --- | --- | --- |
| Wikipedia | 95.89% | 96.26% | 96.95% | 97.21% |
| Subtitles | 94.98% | 94.99% | 95.63% | 95.63% |
| Forum | 93.34% | 93.81% | 94.38% | 94.69% |
| Dialogue | 92.47% | 92.73% | 93.71% | 93.91% |
| Sayings on the list | 76.69% | 97.30% | 81.11% | 97.73% |

A saying not on the list gets what the table alone gives. On chat, mostly typed in lower case, the
file still helps: 83.15% to 83.37% for the small table alone and 89.49% to 89.59% with the personal
dictionary; 84.14% to 84.34% and 88.98% to 89.04% for the large one ("The extras file on chat").
The file costs 0.05 ms per key or less and about 22 MB once
loaded ("The extras file for the version 2 tables" and "Capitals and sayings in the crate" in
[`EXPERIMENTS.md`](EXPERIMENTS.md)).

## How the sizes were chosen

The two sizes were chosen on 2026-10-15 from tables pruned by count, in format version 1 and before
the trimming above, so the sizes and figures below are older than the ones at the top; the two
chosen levels are in bold.

| File | 3-word ≥ | 2-word ≥ | Chat + personal | Chat | Wikipedia | Forum |
| --- | --- | --- | --- | --- | --- | --- |
| 1.5 GB (unpruned) | 1 | 1 | 91.79% | 89.13% | 97.61% | 94.47% |
| 278 MB | 3 | 2 | 92.23% | 89.24% | 96.94% | 94.02% |
| **177 MB** (large) | 5 | 3 | 92.16% | 89.00% | 96.58% | 93.76% |
| 108 MB | 10 | 5 | 92.06% | 88.90% | 96.06% | 93.21% |
| 68 MB | 20 | 10 | 91.96% | 88.59% | 95.57% | 92.55% |
| 51 MB | 30 | 20 | 91.87% | 88.43% | 95.10% | 92.13% |
| **44 MB** (small) | 50 | 20 | 91.81% | 88.41% | 94.82% | 91.82% |
| 38 MB | 50 | 50 | 91.68% | 88.05% | 94.52% | 91.48% |

Each figure is the share of words restored exactly after every mark is removed. "3-word ≥" and
"2-word ≥" are how many times a sequence must appear in the training text to be kept. The test sets
are described in [`EXPERIMENTS.md`](EXPERIMENTS.md); the chat set is one writer's messages, so the
chat figures may differ for other people.

What the table shows:

- **Chat with the personal dictionary barely depends on size.** Every table is within half a point,
  and the pruned ones from 108 MB up do better than the unpruned model.
- **Edited prose does.** Each step up adds about half a point on Wikipedia and forum text, where the
  personal dictionary helps less.

At the time the large table got about 1.7 more words in 100 right on edited prose; since weighted
pruning and the denser format, the gap is about one word in 100.

The whole file is read into memory when it opens, so its size is also the memory it takes: the small
table opens in about 17 ms and holds 19 MB once typing has touched it, the large one in about 44 ms
and 56 MB ("Format version 3: one byte per count, under 50 MB").

Measured on 2026-10-15 with `research.evaluate` and `research.personal` (5-fold, weight 100); see
"Pruned table for shipping" in [`EXPERIMENTS.md`](EXPERIMENTS.md).
