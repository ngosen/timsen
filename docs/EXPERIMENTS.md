# Experiments

One entry per question, newest last. Each entry: question, setup, prediction (written before the run),
result, conclusion. "Words right" is the share of syllables restored exactly after stripping every mark
from held-out text; `hoà`/`hòa` count as the same word.

Test sets (held out by the fetch scripts, 3+ words, at least one mark):

| Name | Source | Sentences | Words |
| --- | --- | --- | --- |
| `wiki` | Wikipedia, articles with id % 1000 == 7 | 4,000 | 73,604 |
| `subs` | OpenSubtitles, lines n % 1000 == 7 | 4,000 | 31,845 |
| `web` | FineWeb-2 file 0, pages n % 1000 == 7 | 4,000 | 87,833 |
| `forum` | FineWeb-2 files 1–4, forum pages n % 1000 == 7 | 4,000 | 92,220 |
| `chat` | The maintainer's own messages (private, never committed) | 3,749 | 51,807 |

`chat` is the set that matters: it is how a user of the input method writes. It was frozen on
2026-10-15; results before that date used earlier, smaller copies and are only compared within an entry.

## 2026-10-14 · Baseline trigram model

Setup: syllable 1/2/3-grams, stupid backoff (0.4), Viterbi over candidates (same unmarked form, seen
5+ times). Trained on Wikipedia (233M words) and OpenSubtitles (34M words).

| Trained on | wiki | subs | chat (3,385 sentences) |
| --- | --- | --- | --- |
| Wikipedia, most frequent spelling, no context | 72.6% | 66.5% | 76.0% |
| Subtitles | 87.4% | 97.5% | 85.3% |
| Wikipedia | 97.7% | 90.8% | 86.1% |
| Wikipedia + subtitles | 97.6% | 97.0% | 87.4% |

- 99.95% of chat words have the right spelling among the candidates; 76% have more than one.
- Pruning to 3-grams ≥ 20, 2-grams ≥ 10 (37 MB at 12 bytes per entry) costs 0.6 points on chat.
- Personal dictionary (counts from the user's other messages, weight 100, 5-fold): 86.1% → 90.4%.

## 2026-10-15 · Context spell check

Question: can the same model flag a marked word whose context prefers another spelling (`gỗ phím`)?
Setup: `research.spellcheck`, pruned model, one injected error per sentence.

Prediction: at ≤ 1% false alarms, catch 70–85% on wiki and 40–55% on chat; chat false alarms 2–3× wiki.

Result (errors drawn by frequency, i.e. realistic):

| Margin | wiki false alarm / caught | chat false alarm / caught |
| --- | --- | --- |
| 3 | 0.89% / 90.3% | 3.10% / 68.6% |
| 5 | 0.40% / 82.6% | 0.92% / 49.6% |
| 6 | 0.24% / 76.0% | 0.58% / 41.4% |

Uniformly drawn errors are much easier (chat, margin 5: 79.7% caught). Chat false alarms are 6–7× wiki
at the same margin, not 2–3×. Of 40 sampled chat alarms, about 3 were real typos; the rest were
technical and chat words the corpus lacks (vá→và, cài→cái, thử→thư, gộp→góp, phím→phim).

Conclusion: usable on edited text; on chat only with a personal dictionary, underline-and-suggest,
never auto-correct.

## 2026-10-15 · Off-the-shelf transformer

Question: does `peterhung/vietnamese-accent-marker-xlm-roberta` beat the trigram model?
Prediction: about 92% on chat, 97% on wiki.

Result: chat 83.3%, subs 84.3%, wiki 86.9%, against 87.4%, 97.0%, 97.6% for the trigram model. It
never produced `đã` from `da` or `điều` from `dieu` (probability 1.0 on "no change"). Whether its tag
file matches the published weights was not verified. Dropped.

## 2026-10-15 · Accuracy by run length and by personal data

Prediction: 1–2 word runs much worse, rising to about 5 words; personal gains flatten after ~10% of
the messages.

| Run length | Words right | Whole run right |
| --- | --- | --- |
| 1 | 92.7% | 92.7% |
| 2 | 85.7% | 76.8% |
| 3–4 | 84.8% | 63.8% |
| 5–8 | 87.4% | 52.0% |
| 9–15 | 87.5% | 31.6% |
| 16+ | 88.5% | 15.9% |

| Personal words used | Chat words right |
| --- | --- |
| 0 | 87.44% |
| ~1,900 | 88.17% |
| ~3,800 | 88.47% |
| ~9,500 | 89.23% |
| ~19,000 | 90.05% |
| ~38,000 | 90.86% |

Both predictions missed: single words are the easiest (common, unambiguous), and the personal curve
keeps rising, about 0.8 points per doubling, with no plateau in sight.

## 2026-10-15 · More corpora: web and forum text

Setup: FineWeb-2 `vie_Latn` (ODC-By). `web`: every 8th row group of file 0, 261M words. `forum`:
discussion-forum pages of files 1–4, 171M words (classified-ad and SEO hosts dropped). Tone placement
normalized before counting. All rows on the frozen chat set.

Prediction: tone normalization +0.2; web → about 89%; forum ≥ web with fewer words; all four ≈ 89.2%.

| Trained on | chat | wiki | subs | web | forum |
| --- | --- | --- | --- | --- | --- |
| Wikipedia + subtitles | 87.74% | 97.64% | 96.99% | 94.71% | – |
| … with tone normalization | 87.76% | 97.64% | 96.99% | 94.71% | – |
| … + web | 88.55% | 97.67% | 96.93% | 96.90% | 94.14% |
| … + forum | **89.13%** | 97.61% | 96.99% | 96.56% | 94.47% |
| … + web + forum | 89.04% | 97.57% | 96.85% | 97.16% | 94.83% |

- Tone normalization changes almost nothing (+0.02): scoring already treats both placements as one.
- Forum text helps chat more than web text with 35% fewer words; adding web on top of forum lowers
  chat slightly. Forum test pages may share quoted posts with training pages of the same thread, so
  the `forum` column may be optimistic; `chat` is unaffected.
- Peak memory: 14 GB (wiki + subs + forum), 27 GB (all four).

## 2026-10-15 · What an input method sees while typing

Question: how accurate is the model when a word must be fixed as it is typed, and how often could it
ask instead of guessing? Setup: `research.typing_sim`, wiki + subs + forum model, frozen chat set.
"Margin" is how far (log score) the chosen spelling must beat every other spelling to be applied
without asking.

Prediction: left context only about 86%; at a middle margin, about 85% of words applied with about
96% of them right, and the right spelling in the top three for about 95% of the rest.

| Margin | Applied | Right when applied | Right in top 3 when asked |
| --- | --- | --- | --- |
| 1 | 94.0% | 92.0% | 84.7% |
| 2 | 87.7% | 93.9% | 88.6% |
| 3 | 82.1% | 95.4% | 90.1% |
| 4 | 75.3% | 96.6% | 91.2% |
| 6 | 61.0% | 98.0% | 93.4% |

Whole run 89.13%; left context only 79.79%.

- Left context only missed the prediction by 6 points: the next word matters more than expected, so
  an input method should keep revising the last few words rather than fix each one as it is typed.
- Margin 3 matches the prediction (82% applied, 95% right); the top-3 share when asked is 90%, not 95%.

## 2026-10-15 · How much does more forum text pay?

Question: FineWeb-2 has about 26 more files of forum pages (roughly 1.1B words). Is fetching them
worth it? Setup: wiki + subs + forum files 1–2 only (about 85M forum words), frozen chat set.

Prediction: about 88.7% (forum gain per doubling about 0.4 points).

| Forum words | chat |
| --- | --- |
| 0 | 87.76% |
| ~85M (files 1–2) | 88.63% |
| 171M (files 1–4) | 89.13% |

The prediction held (88.63%). The last doubling gave 0.50 points. If that rate holds, all 30 files
(about 7.5× the forum text) would add 1–1.5 points, at several times the training memory (14 GB now).

## 2026-10-15 · Kneser-Ney smoothing

Question: does a properly smoothed model beat stupid backoff on the same text? Setup: KenLM `lmplz`
(commit 4cb443e) on wiki + subs + forum, vocabulary capped at the 65,000 most frequent syllables
(98.48% of tokens); 4-gram singletons pruned. `research.kn_model` reads the ARPA file and restores with
a beam of 64. Candidate spellings come from the stupid-backoff model, so both choose among the same
words.

Prediction: 3-gram about 89.6%, 4-gram about 90.0% on chat (stupid backoff: 89.13%).

| Model | chat | wiki | forum | File size |
| --- | --- | --- | --- | --- |
| Stupid backoff, 3-gram | 89.13% | 97.61% | 94.47% | 1.5 GB |
| Kneser-Ney, 3-gram | 89.39% | 97.63% | 94.96% | 1.1 GB |
| Kneser-Ney, 4-gram | 90.09% | 97.88% | 95.21% | 1.6 GB |

- Smoothing alone is worth 0.26 points, less than predicted (0.5); the fourth word is worth another
  0.70. Whole sentences right on chat: 38.2% → 39.3%.
- Both are far too large for an input method. Pruning cost needs measuring before choosing.

## 2026-10-15 · Stupid backoff with 4-grams

Question: the Kneser-Ney 4-gram gain looked like it came mostly from the fourth word. Does stupid backoff
get it too, so KenLM is not needed? Setup: `research.train --order 4`, same corpora, 4-grams seen once
dropped (35.5M kept), exact Viterbi over the last three candidates.

Prediction: about 89.8% on chat, 97.85% on wiki; peak memory about 28 GB.

| Model | chat | wiki | forum |
| --- | --- | --- | --- |
| Stupid backoff, 3-gram | 89.13% | 97.61% | 94.47% |
| Stupid backoff, 4-gram | 89.25% | 97.79% | 94.76% |
| Kneser-Ney, 4-gram | 90.09% | 97.88% | 95.21% |

- Missed by 0.55 points: the fourth word adds only 0.12 with stupid backoff. Splitting the Kneser-Ney gain
  into "smoothing 0.26 + order 0.70" was wrong; the two interact, and a longer context only pays with
  proper smoothing.
- Peak memory 22 GB, model file 2.2 GB. Scoring took 37 minutes for the three sets (exact Viterbi over
  up to 44⁴ states), against a few minutes for the 3-gram.
- Kneser-Ney is the better model at this size. Whether that holds at the 30–40 MB an input method can
  ship is unmeasured, so the shipped table stays a 3-gram stupid-backoff model for now
  ([`PLAN.md`](PLAN.md)); KenLM would only be needed when building the table.

## 2026-10-15 · Unmarked words in chat

Question: would keeping chat abbreviations (`a`, `e`, `ko`) as typed, or expanding them to the full
word, raise chat accuracy? Setup: wiki + subs + forum 3-gram model, frozen chat set, every word that
is unmarked in the reference.

Prediction: abbreviations are 3–5% of chat words; keeping them as typed gains about 0.8 points.

| Word | Typed unmarked | Wrongly marked | Truly marked with the same letters |
| --- | --- | --- | --- |
| a | 395 | 86 | 68 |
| ko | 273 | 4 | 0 |
| ok | 241 | 0 | 0 |
| b | 231 | 0 | 0 |
| j | 179 | 0 | 0 |
| e | 56 | 2 | 7 |

- Missed: these abbreviations are about 2% of chat words and the model already keeps them, because the
  forum text uses them (`ko` 150,000 times, `e` 136,000). Forcing `a` would gain 86 words and lose up
  to 68 (`ạ`, `à`); expanding to `anh` counts as wrong against the reference. Gain about zero.
- 37.6% of chat words are unmarked in the reference; the model wrongly marks 1.46% of all words. The
  largest groups are English and project words (`ui` → `ủi` 45, `kho` → `khó` 43, `sen` → `sến` 20,
  `not` → `nốt` 16, `doc`, `chat`, `ci`), which the personal dictionary is meant to fix, and words the
  writer left unmarked by habit (`dung` → `đúng` 16, `nay` → `này` 12, `de` → `để` 11), where the
  guess is arguably right and the metric is wrong. So 89.13% slightly understates the model.

## 2026-10-15 · Pruned table for shipping

Question: how much does pruning the wiki + subs + forum 3-gram table to a size an input method can ship
cost, alone and with the personal dictionary on top? Setup: `research.evaluate --min-tri N --min-bi N`
on the 1.5 GB model, and `research.personal ... 100 --min-tri N --min-bi N` (5-fold on chat, weight
100). Sizes count vocabulary, 2-gram and 3-gram entries at 12 bytes each; the real file format comes
later.

| 3-grams ≥ | 2-grams ≥ | 3-grams kept | 2-grams kept | Size |
| --- | --- | --- | --- | --- |
| 1 | 1 | 73.1M | 15.2M | 1,066 MB |
| 20 | 10 | 2.19M | 1.83M | 55 MB |
| 30 | 20 | 1.49M | 1.12M | 38 MB |
| 50 | 20 | 0.91M | 1.12M | 31 MB |
| 50 | 50 | 0.91M | 0.58M | 25 MB |

Prediction (chat / wiki / forum, then chat with personal dictionary):

| Size | chat | wiki | forum | chat + personal |
| --- | --- | --- | --- | --- |
| 1,066 MB | 89.13% | 97.61% | 94.47% | 92.1% |
| 55 MB | 88.6% | 97.2% | 93.9% | 91.9% |
| 38 MB | 88.4% | 97.0% | 93.6% | 91.8% |
| 31 MB | 88.2% | 96.8% | 93.4% | 91.7% |
| 25 MB | 87.9% | 96.6% | 93.1% | 91.5% |

The personal dictionary should win back part of the pruning loss, since the user's own 2- and
3-grams are the ones pruning drops first.

Result (5-fold personal dictionary, weight 100, on chat):

| Size | chat | wiki | forum | chat + personal |
| --- | --- | --- | --- | --- |
| 1,066 MB | 89.13% | 97.61% | 94.47% | 91.79% |
| 55 MB | 88.59% | 95.57% | 92.55% | 91.96% |
| 38 MB | 88.43% | 95.10% | 92.13% | 91.87% |
| 31 MB | 88.41% | 94.82% | 91.82% | 91.81% |
| 25 MB | 88.05% | 94.52% | 91.48% | 91.68% |

- Chat alone held the prediction (0.5–1.1 points lost). Wiki and forum missed badly: pruning costs
  2–3 points there, three times the prediction. The 3-grams pruning drops are mostly edited prose.
- With the personal dictionary the size stops mattering on chat: every pruned table is within 0.2
  points of the full one, and 55 MB beats it. The personal gain on the full table is 2.66 points
  (the earlier +3.4 was on an older chat set and model).
- `research.table` files restore exactly like the pruned model they came from (same scores on all
  three sets at 38 and 31 MB). The real files are larger than the estimate, 51.2 MB and 44.2 MB:
  about 20 MB is vocabulary (562,236 words, their unmarked forms and candidate lists), most of it
  unmarked words seen fewer than 20 times (407,371).

### Larger tables

Question: the editing-prose loss is large and a 100–200 MB file is acceptable on a desktop. How much
of it comes back between 55 MB and 1 GB? Sizes below are the real `.timsen` files, measured after
export.

Prediction:

| 3-grams ≥ | 2-grams ≥ | Estimated file | chat | wiki | forum | chat + personal |
| --- | --- | --- | --- | --- | --- | --- |
| 10 | 5 | 108 MB | 88.8% | 96.3% | 93.3% | 91.9% |
| 5 | 3 | 177 MB | 88.9% | 96.8% | 93.7% | 91.9% |
| 3 | 2 | 278 MB | 89.0% | 97.1% | 94.0% | 91.85% |

Result:

| 3-grams ≥ | 2-grams ≥ | File | chat | wiki | forum | chat + personal |
| --- | --- | --- | --- | --- | --- | --- |
| 1 | 1 | (npz, 1.5 GB) | 89.13% | 97.61% | 94.47% | 91.79% |
| 3 | 2 | 278 MB | 89.24% | 96.94% | 94.02% | 92.23% |
| 5 | 3 | 177 MB | 89.00% | 96.58% | 93.76% | 92.16% |
| 10 | 5 | 108 MB | 88.90% | 96.06% | 93.21% | 92.06% |
| 20 | 10 | 68 MB | 88.59% | 95.57% | 92.55% | 91.96% |
| 30 | 20 | 51 MB | 88.43% | 95.10% | 92.13% | 91.87% |
| 50 | 20 | 44 MB | 88.41% | 94.82% | 91.82% | 91.81% |
| 50 | 50 | 38 MB | 88.05% | 94.52% | 91.48% | 91.68% |

- Chat and forum held the prediction (within 0.25 points); wiki missed low by 0.2–0.25 points.
- With the personal dictionary every table from 108 MB up beats the unpruned model, and the 278 MB one
  beats it by 0.44 points; the prediction expected them level. Dropping 3-grams seen once or twice
  helps once the user's own counts are added; why is not measured.
- Each step from 38 MB to 278 MB adds about 0.5 points on wiki and forum and 0.1 on chat with the
  personal dictionary. Above 100 MB the gain is mostly on edited prose.

## 2026-10-15 · Trimming the table vocabulary

Question: about 20 MB of each shipped table is vocabulary, mostly unmarked words seen fewer than 20
times (English words, typos). A plain form whose only spelling is itself restores as typed whether or
not it is in the table, so dropping it only loses its n-grams as context. What does that cost?
Setup: `research.table --min-plain N` drops such forms seen fewer than N times; they become `<unk>`.
Scored with `research.evaluate` and `research.personal` (5-fold, weight 100) on the exported files.
`research.personal` maps the user's words to `<unk>` too, which the planned personal dictionary would
not (it learns words the table lacks), so the personal figures are a lower bound.

Prediction:

| Table | N | File | chat | wiki | forum | chat + personal |
| --- | --- | --- | --- | --- | --- | --- |
| 44 MB | 20 | 30 MB | 88.36% | 94.80% | 91.80% | 91.70% |
| 44 MB | 100 | 27 MB | 88.30% | 94.78% | 91.77% | 91.60% |
| 177 MB | 20 | 163 MB | 88.95% | 96.56% | 93.74% | 92.05% |
| 177 MB | 100 | 160 MB | 88.90% | 96.54% | 93.71% | 91.95% |

## 2026-10-15 · Kneser-Ney at the shipped sizes

Question: Kneser-Ney beat stupid backoff by 0.26 points at 1.1 GB (3-grams). Does it still win at the
two shipped sizes? Setup: `research.kn_export` (wiki + subs + forum, vocabulary capped at 65,000),
KenLM `lmplz -o 3 --prune 0 19 49` and `--prune 0 2 4` (the same count thresholds as the 44 MB and
177 MB tables; KenLM applies the 2-gram threshold to adjusted counts, so it keeps a different number of
2-grams, reported below), `research.kn_model eval` with the stupid-backoff candidates. No personal
dictionary: adding user counts to a Kneser-Ney model needs re-estimating it, which `research.personal`
does not do.

Prediction:

| Model | chat | wiki | forum |
| --- | --- | --- | --- |
| Stupid backoff, 44 MB | 88.41% | 94.82% | 91.82% |
| Kneser-Ney, same thresholds | 88.8% | 95.3% | 92.3% |
| Stupid backoff, 177 MB | 89.00% | 96.58% | 93.76% |
| Kneser-Ney, same thresholds | 89.3% | 96.9% | 94.2% |

Result (N = 0 is the untrimmed file; its personal figure differs from the earlier 91.81% by 0.01
because the table also maps the user's rare marked words to `<unk>`):

| Table | N | Vocabulary | File | chat | wiki | forum | chat + personal |
| --- | --- | --- | --- | --- | --- | --- | --- |
| 44 MB | 0 | 562,236 | 44.2 MB | 88.41% | 94.82% | 91.82% | 91.82% |
| 44 MB | 20 | 157,318 | 29.5 MB | 88.46% | 94.82% | 91.83% | 91.86% |
| 44 MB | 100 | 69,898 | 25.5 MB | 88.56% | 94.84% | 91.83% | 91.89% |
| 177 MB | 0 | 562,236 | 177.2 MB | 89.00% | 96.58% | 93.76% | 92.16% |
| 177 MB | 20 | 157,318 | 154.5 MB | 89.03% | 96.57% | 93.76% | 92.18% |
| 177 MB | 100 | 69,898 | 143.2 MB | 89.16% | 96.57% | 93.76% | 92.21% |

- The prediction expected a small loss; trimming gains instead, up to 0.15 points on chat, with wiki
  and forum unchanged. Likely reason, not measured: the dropped words now share the `<unk>` n-grams,
  which say more about the context of a rare word than each word's own few counts.
- Files shrink more than predicted: 44 → 25.5 MB and 177 → 143 MB at N = 100.

### Stronger trimming

Prediction: N = 300 and 1000 keep gaining on chat by about 0.05 points each, wiki and forum unchanged;
the small table reaches about 24 and 23 MB.

| Table | N | Vocabulary | File | chat | wiki | forum | chat + personal |
| --- | --- | --- | --- | --- | --- | --- | --- |
| 44 MB | 100 | 69,898 | 25.5 MB | 88.56% | 94.84% | 91.83% | 91.89% |
| 44 MB | 300 | 48,628 | 23.8 MB | 88.58% | 94.85% | 91.84% | 91.95% |
| 44 MB | 1000 | 39,682 | 22.6 MB | 88.58% | 94.84% | 91.82% | 92.05% |
| 177 MB | 100 | 69,898 | 143.2 MB | 89.16% | 96.57% | 93.76% | 92.21% |
| 177 MB | 300 | 48,628 | 137.0 MB | 89.20% | 96.57% | 93.76% | 92.26% |
| 177 MB | 1000 | 39,682 | 130.7 MB | 89.18% | 96.55% | 93.74% | 92.32% |

- Chat alone stops gaining after N = 100 (missed: predicted +0.05 per step); wiki and forum move by
  at most 0.03 points, less than 30 words. Sizes held the prediction (23.8 and 22.6 MB).
- With the personal dictionary chat keeps gaining, +0.16 points from N = 100 to 1000 on both tables.
  `research.personal` maps the user's own rare words to `<unk>` as well, so part of this may be the
  shared `<unk>` counts standing in for words the real personal dictionary would learn by name.
- N = 1000 for both shipped tables: 22.6 MB and 130.7 MB, no measured loss anywhere.

Result for "Kneser-Ney at the shipped sizes" (KenLM kept 1.08M 2-grams and 0.87M 3-grams for the
small thresholds, 3.79M and 7.98M for the large; stupid backoff keeps 1.12M/0.91M and 4.70M/8.41M):

| Model | chat | wiki | forum |
| --- | --- | --- | --- |
| Stupid backoff, small, untrimmed | 88.41% | 94.82% | 91.82% |
| Stupid backoff, small, trimmed (N = 1000) | 88.58% | 94.84% | 91.82% |
| Kneser-Ney, small thresholds | 88.59% | 95.18% | 92.28% |
| Stupid backoff, large, untrimmed | 89.00% | 96.58% | 93.76% |
| Stupid backoff, large, trimmed (N = 1000) | 89.18% | 96.55% | 93.74% |
| Kneser-Ney, large thresholds | 89.46% | 96.79% | 94.16% |

- Forum held the prediction; wiki missed low by 0.1 on both; chat missed low by 0.2 on the small
  table and beat it by 0.16 on the large one.
- Against the trimmed tables (whose vocabulary, 39,682 words, is close to the 65,000 cap here),
  Kneser-Ney gains 0.3–0.5 points on edited prose, and on chat nothing on the small table and 0.28 on
  the large one, with slightly fewer n-grams.
- The personal dictionary is worth 3.4 points on chat, ten times that, and stupid backoff takes it by
  adding counts. Kneser-Ney would need either re-estimation on the user's machine or a second model
  mixed in, neither measured. The shipped tables stay stupid backoff; Kneser-Ney is worth revisiting
  only together with a measured way to add personal counts.

The frozen chat set was deleted after these runs. Chat figures from a new set are not comparable
with the ones above; measure a new baseline first.

## 2026-10-15 · Rust restore against the Python model

Question: does the `timsen` crate restore exactly like `research.model` on the shipped tables?
Setup: `research.crosscheck` writes the unmarked runs of each test set and the Python restoration;
`cargo run --release --example restore` restores the same runs; the outputs are compared line by
line. Both tables (small and large, trimmed at N = 1000), test sets wiki, subs, web and forum. As a
check that the comparison can see a difference, the same run with 3-grams switched off in the crate.

Prediction: 0 differing runs on every set and table. With 3-grams off: more than 1,000 differing runs
on wiki with the small table. Floating-point logs could differ in the last bit between numpy and
Rust; if that shows, a handful of runs on near-ties.

Result:

| Table | wiki | subs | web | forum |
| --- | --- | --- | --- | --- |
| Small, differing runs | 0 of 11,765 | 0 of 5,460 | 0 of 10,082 | 0 of 10,179 |
| Large, differing runs | 0 of 11,765 | 0 of 5,460 | 0 of 10,082 | 0 of 10,179 |
| Small, 3-grams off in the crate | 1,260 of 11,765 | | | |

- The prediction held: the crate restores every run exactly like the Python model, and the
  comparison does see a difference when one is made (1,260 runs with 3-grams off).
- Whole-set restore took 10–34 s per set in one thread (about 0.26 ms per word on wiki with the small
  table, 0.32 with the large), on a machine running other jobs at the same time. Not tuned yet.

## 2026-10-15 · Restoring while typing

Question: when the input method asks for the best spelling after every syllable, how many syllables
must follow a word before its guess is as good as the whole-run restoration, how often does a shown
word change, and how long does each syllable take? Setup: `Typing` in the crate (the Viterbi lattice
grows by one step per syllable; an open run has no end-of-run score), `research.crosscheck ... TRUTH`
for the reference, `cargo run --release --example typing_eval TABLE RUNS TRUTH`. Both trimmed
tables; wiki, subs, web, forum. "Fixed after k": the word as shown once k more syllables were typed,
or the final restoration if the run ended first. The chat set is gone, so this has no chat figure.
Timing follows `.claude/skills/measure-latency`; the machine runs other jobs.

Prediction (small table): fixed after 0, 1, 2, 3, 4 on wiki 88.8%, 93.6%, 94.5%, 94.75%, 94.8%
(whole run 94.84%); on forum 86.0%, 90.6%, 91.5%, 91.7%, 91.8% (whole run 91.82%). About 6% of words
change after first shown. Per syllable p50 0.05 ms, p95 0.3 ms, p99 1 ms, max under 10 ms; the
large table about 1.3 times slower. First syllable after opening under 5 ms.

Result (load average 14–18 during the run):

| Table, set | Fixed after 0 | 1 | 2 | 3 | Whole run | Changed after shown |
| --- | --- | --- | --- | --- | --- | --- |
| Small, wiki | 87.35% | 94.12% | 94.80% | 94.84% | 94.84% | 10.80% |
| Small, subs | 87.92% | 94.44% | 95.09% | 95.10% | 95.11% | 10.72% |
| Small, web | 86.63% | 94.25% | 94.97% | 95.00% | 95.00% | 11.68% |
| Small, forum | 83.95% | 91.10% | 91.79% | 91.82% | 91.82% | 13.42% |
| Large, wiki | 89.04% | 95.65% | 96.49% | 96.53% | 96.55% | 10.24% |
| Large, subs | 89.18% | 95.46% | 96.24% | 96.34% | 96.34% | 10.20% |
| Large, web | 88.06% | 95.29% | 96.13% | 96.18% | 96.20% | 11.08% |
| Large, forum | 85.74% | 92.67% | 93.63% | 93.73% | 93.74% | 12.93% |

| Table | p50 | p95 | p99 | Max | Open | First syllable |
| --- | --- | --- | --- | --- | --- | --- |
| Small | 0.14–0.20 ms | 0.88–0.96 ms | 1.55–1.64 ms | 8.2 ms | 2.0–2.7 ms | 0.06–0.20 ms |
| Large | 0.17–0.24 ms | 1.02–1.10 ms | 1.76–1.88 ms | 10.4 ms | 1.9–2.4 ms | 0.08–0.18 ms |

- The whole-run column equals `research.evaluate` on the same tables (wiki 94.84% and 96.55%,
  forum 91.82% and 93.74%), so the harness scores like the Python one.
- Three following syllables give the whole-run accuracy to within 0.02 points on every set; two
  give all but 0.04–0.10. An input method can treat words three syllables back as final. Prediction
  for "after 0" was 1.5 points too high and for "after 1" 0.5 too low: the next word matters even
  more than expected, the ones after it less.
- 10–13% of words change at least once after they are first shown, almost twice the predicted 6%.
  Showing every guess as final would flicker; this is what the confidence of the next step is for.
- Per-syllable time missed the prediction (p50 0.14 ms against 0.05) but stays under 2 ms at p99.
  Each call spells the whole run, so long runs cost more; the 10.4 ms maximum is one such call.

## 2026-10-15 · Confidence and choices while typing

Question: can a per-word confidence tell an input method which guesses to show as settled and which
to offer as a choice, and do the top three choices hold the right word when it is unsure? Setup:
`Typing::choices` scores each spelling of a word by its best path through the run (max-marginals:
the forward scores already kept, met by a backward pass over the last few syllables); confidence is
the best spelling's share of the probability over all spellings. Same runs, tables and command as
"Restoring while typing". Scored at thresholds 0.5, 0.7, 0.9, 0.95 and 0.99, twice: for each word
when it is first shown (the last word of an open run), and for the finished run. "Changed words
flagged": of the words that change after first shown, the share that were below the threshold when
shown.

Prediction (small table, threshold 0.9): when first shown on wiki, 70% of words sure, 97% right when
sure, the truth in the top three for 95% of unsure words, 80% of later-changed words flagged. For
the finished run on wiki 88% sure, 98.5% right when sure, 97% in the top three when unsure; on forum
84% sure and 97.5% right when sure. Choices for the last three words p99 under 1 ms.

Result (load average 5–11 during the run). The accuracy and change columns of "Restoring while
typing" came out identical, so the added calls do not disturb the guesses.

Threshold 0.9, both views:

| Table, set | When shown: sure / right when sure / top 3 / flagged | Finished run: sure / right when sure / top 3 |
| --- | --- | --- |
| Small, wiki | 69.96% / 98.17% / 92.62% / 93.03% | 89.06% / 98.85% / 92.97% |
| Small, subs | 68.49% / 97.92% / 93.78% / 92.71% | 88.29% / 98.76% / 95.28% |
| Small, web | 68.09% / 97.80% / 92.23% / 92.45% | 89.05% / 98.81% / 93.22% |
| Small, forum | 63.16% / 96.87% / 92.14% / 92.36% | 83.41% / 97.90% / 92.79% |
| Large, wiki | 73.35% / 98.40% / 93.86% / 91.56% | 92.78% / 99.14% / 94.03% |
| Large, subs | 71.19% / 98.06% / 94.28% / 90.73% | 91.38% / 98.97% / 96.21% |
| Large, web | 71.15% / 98.01% / 92.61% / 90.97% | 92.03% / 99.02% / 94.36% |
| Large, forum | 67.27% / 97.03% / 92.36% / 90.70% | 88.07% / 98.22% / 93.12% |

Small table, wiki, by threshold:

| Threshold | When shown: sure / right when sure / flagged | Finished run: sure / right when sure |
| --- | --- | --- |
| 0.5 | 92.98% / 90.88% / 36.21% | 98.02% / 95.96% |
| 0.7 | 82.93% / 95.08% / 73.01% | 94.32% / 97.53% |
| 0.9 | 69.96% / 98.17% / 93.03% | 89.06% / 98.85% |
| 0.95 | 62.73% / 99.02% / 97.29% | 86.16% / 99.24% |
| 0.99 | 49.05% / 99.66% / 99.57% | 78.63% / 99.62% |

| Table | Choices for the last three words: p50 | p95 | p99 | Max |
| --- | --- | --- | --- | --- |
| Small | 0.29–0.40 ms | 1.66–1.77 ms | 2.90–2.98 ms | 11.7 ms |
| Large | 0.35–0.48 ms | 1.96–2.04 ms | 3.33–3.48 ms | 13.0 ms |

- Confidence sorts words as hoped. At 0.9 a word shown as sure is right 97–98.4% of the time when
  first shown and 97.9–99.1% in the finished run, against 84–89% and 92–97% for all words.
- It also predicts flicker: 91–93% of the words that later change were below 0.9 when first shown
  (predicted 80%). An input method can underline or grey a word below 0.9 and expect almost every
  later change to land on such a word.
- The share of sure words matched the prediction (wiki 69.96% when shown against 70%; finished
  89.06% against 88%, forum 83.41% against 84%); right-when-sure came out slightly better.
- The top three missed: they hold the truth for 92–96% of unsure words, not 97%, and raising the
  threshold barely helps. Not yet checked why; one guess is words whose right spelling is not among
  the table's candidates at all, which no ranking can fix.
- Choices take about twice a syllable's guess (p99 2.9–3.5 ms against the predicted 1 ms): the
  backward pass over two steps scores every triple of candidates, as a push does, and spells three
  candidates per word. Asking for both after each syllable stays near 5 ms at p99.

## 2026-10-15 · Marked words and two readings

Question: when the user types some words with marks, does keeping them as context help the words
that are guessed? And when the input method passes both readings of a word, as it interpreted the
keys (`tét`) and as the raw letters (`test`), how many words does choosing between them fix, and how
many does it break? Setup: `Typing::push` keeps a marked word as typed and looks it up in either
tone placement; `Typing::push_either` takes both readings. `cargo run --release --example
readings_eval TABLE RUNS TRUTH`, same runs as "Restoring while typing", both tables, all four sets.

- Mixed input: every other word keeps its marks, the rest are typed plain; only the plain words are
  scored, against guessing every word.
- Two readings: each word of the truth is typed in Telex through the Ngó Sen engine (`bamboo-core`
  from `ngosen/bamboo_core`, pinned in `Cargo.toml`). A marked word is typed as its keys, so its raw
  reading is the keys (`tieengs`); an unmarked word is typed as is, so the engine may change it
  (`test` → `tét`). After the run ends, a word takes its raw reading only when that ranks first with
  at least the threshold's confidence; when it ranks first below the threshold it is counted as a
  suggestion. "Fixed": the engine changed the word and the raw reading put it back. "Broken": the
  engine had it right and the raw reading replaced it.

A check on two made-up lines before this entry found that raw keys the table does not know
(`goox quys`) beat the real words (`gỗ quý`) at 0.99 confidence: unknown words share one pooled count
in the table. `push_either` now drops a raw reading the table does not know; a unit test covers it.

Prediction (small table): mixed input on wiki, plain words 94.8% when all are guessed and 96.5%
next to marked words; on forum 91.8% and 94.0%. The keys of a marked word give it back in all but
0.1% of words. The engine changes about 1% of the words on wiki and 1.5% on forum, 60% of those
known to the table. At threshold 0.9, half of the changed words that the table knows are fixed, and
broken words are fewer than a tenth of the fixed ones. The large table fixes more, since it knows
more unmarked words.

Result. The first run counted 594 marked wiki words whose keys did not give them back, against the
predicted 0.1%: the engine placed tones the old way (`hòa`) while the test sets use the new one. The
harness now sets the engine to the new placement; the counts below are from the second run. Fixed
and broken counts were the same in both runs.

Mixed input, plain words right:

| Table, set | Every word guessed | Next to marked words |
| --- | --- | --- |
| Small, wiki | 94.95% | 95.96% |
| Small, subs | 95.66% | 96.50% |
| Small, web | 95.34% | 96.28% |
| Small, forum | 92.13% | 93.53% |
| Large, wiki | 96.69% | 97.43% |
| Large, subs | 96.68% | 97.34% |
| Large, web | 96.47% | 97.18% |
| Large, forum | 94.07% | 95.17% |

Two readings (the engine and the readings do not depend on the table):

| Set | Words | Changed by the engine (known to the table) | With a known raw reading | Keys do not give back |
| --- | --- | --- | --- | --- |
| wiki | 73,604 | 357 (223) | 4,117 | 146 |
| subs | 31,845 | 80 (54) | 3,967 | 24 |
| web | 87,833 | 146 (98) | 5,321 | 86 |
| forum | 92,220 | 204 (141) | 6,005 | 125 |

Fixed / broken / suggestions right / suggestions wrong:

| Table, set | Threshold 0.5 | 0.9 | 0.99 | 0.999 |
| --- | --- | --- | --- | --- |
| Small, wiki | 161 / 7 / 0 / 0 | 157 / 1 / 4 / 6 | 138 / 0 / 23 / 7 | 101 / 0 / 60 / 7 |
| Small, subs | 26 / 2 / 0 / 0 | 25 / 0 / 1 / 2 | 21 / 0 / 5 / 2 | 18 / 0 / 8 / 2 |
| Small, web | 71 / 4 / 0 / 0 | 51 / 1 / 20 / 3 | 36 / 0 / 35 / 4 | 29 / 0 / 42 / 4 |
| Small, forum | 109 / 4 / 0 / 0 | 87 / 1 / 22 / 3 | 73 / 0 / 36 / 4 | 57 / 0 / 52 / 4 |
| Large, wiki | 175 / 6 / 0 / 0 | 169 / 2 / 6 / 4 | 153 / 0 / 22 / 6 | 118 / 0 / 57 / 6 |
| Large, subs | 35 / 3 / 0 / 0 | 29 / 0 / 6 / 3 | 27 / 0 / 8 / 3 | 24 / 0 / 11 / 3 |
| Large, web | 78 / 6 / 0 / 0 | 65 / 1 / 13 / 5 | 44 / 0 / 34 / 6 | 31 / 0 / 47 / 6 |
| Large, forum | 112 / 4 / 0 / 0 | 101 / 1 / 11 / 3 | 84 / 0 / 28 / 4 | 73 / 0 / 39 / 4 |

- Marked words help their neighbours by 0.66–1.40 points, less than the predicted 1.7–2.2.
- The engine changes far fewer words than predicted: 0.5% on wiki and 0.2% on forum, not 1% and
  1.5%. Most are English or French words (`of` → `ò`, `post` → `pót`, `boot` → `bôt`, `core` →
  `coẻ`, `test` → `tét`); 62–69% are known to the table, as predicted.
- At 0.9 the small table fixes 70% of the changed words the table knows on wiki and 62% on forum
  (predicted half), and breaks one word per set at most (`lé` → `les`, `bõ` → `box` on forum). At
  0.99 nothing breaks on any set and 68–93% of the 0.9 fixes remain; the rest become suggestions.
  Switching only at 0.99 and suggesting below it is the setting to try first.
- Words the engine changes that the table does not know stay changed: `messenger` → `mesenger`
  (a doubled `s` undoes a tone in Telex) is the most common on forum.
- The large table fixes 8–27% more words, as predicted, though both tables keep the same unmarked
  words; more 3-grams around them are the likely reason, not checked.
- 146 marked wiki words (0.2%) cannot be typed back, mostly foreign names with accents Telex does
  not have (`Suárez`, `château`); those are left out of the fixed and broken counts.

## 2026-10-15 · Personal dictionary in Rust

Question: does the crate's personal dictionary restore exactly like `research.personal` on the shipped
tables? Setup: `Personal` in the crate learns runs known to be right and adds them, weight 100, on
top of a table; words the table lacks get new ids. `python -m research.crosscheck --personal TABLE
TEXT RUNS LEARNED EXPECTED` learns the lines of TEXT whose words the table knows (a word the table
lacks is `<unk>` in Python but a new word in the crate, so such lines are left out) and restores
RUNS; `cargo run --release --example restore TABLE --learn LEARNED < RUNS` does the same in the
crate. The learned text is the subs test file (public subtitles, used here only as stand-in text);
the runs are the wiki and forum test sets. Both trimmed tables.

Before this check `research.personal` had a bug: on a table file it recomputed the total from the
words the file keeps, so learning anything dropped the counts of the words the table leaves out
(on the test table, 76 became 50 instead of 82). It now adds the learned counts to the table's
total. The chat figures with personal counts in "Trimming the table vocabulary" (92.05% and 92.32%)
were measured with the bug and are not rerun: the chat set is gone.

Prediction: the crate and Python agree on every run of both sets with both tables. Learning the subs
text changes about 3% of the wiki runs and 4% of the forum runs against the table alone, so the check
can see a difference.

Result (4,904 learned runs: the subs lines whose words both tables know):

| Table, set | Runs | Crate and Python differ | Changed by learning |
| --- | --- | --- | --- |
| Small, wiki | 11,765 | 0 | 27 |
| Small, forum | 10,179 | 0 | 55 |
| Large, wiki | 11,765 | 0 | 12 |
| Large, forum | 10,179 | 0 | 51 |

- The crate restores every run exactly like `research.personal`, with both tables.
- Learning changed far fewer runs than predicted (0.1–0.5%, not 3–4%): subtitles are general text
  the tables already hold, not one writer's habits. The changed runs are still enough to show the
  check compares learned counts, not the table alone.

## 2026-10-15 · Personal dictionary through the crate, on chat

Question: does the crate's personal dictionary give the gain `research.personal` measured on chat,
and what does it cost per syllable? Setup: the chat set is rebuilt the way it was first built: the
user's own messages typed into Claude Code on this machine, run through `research.chat_testset`,
kept in RAM and deleted after the run. It now holds the messages written since, so its figures are
not comparable with the earlier chat figures. Both trimmed tables. `research.personal TABLE CHAT 0
100` (weight 0 is the table alone; the total bug of "Personal dictionary in Rust" is fixed), and
`cargo run --release --example personal_eval TABLE LINES` on `research.crosscheck --lines CHAT`:
the same five contiguous folds, the crate learning the other four fifths, and every syllable of the
fold typed into `Typing` with the learned counts and timed.

Prediction: the table alone scores the same in Python and the crate (small 88.3%, large 88.9%).
Python with the personal dictionary: small 92.0%, large 92.3%. The crate learns the words the
tables lack, which Python maps to `<unk>`, so it scores about 0.3 points higher: small 92.3%, large
92.6%. Per syllable with the learned counts: p99 under 2.5 ms (1.6 ms without, wiki).

Result: the chat set has 3,881 sentences, 53,371 words.

| Table | Alone (Python = crate) | Python personal | Crate personal | Crate p99 per syllable |
| --- | --- | --- | --- | --- |
| small | 88.63% | 92.19% | 91.97% | 2.29 ms |
| large | 89.25% | 92.42% | 92.23% | 2.65 ms |

The table alone matched to the word, as predicted, though both figures sit 0.3 above the guess. The
personal dictionary missed in direction: the crate scores 0.2 points below Python, not 0.3 above.
p99 held on the small table and missed on the large one (2.65 ms against 2.5).

Why: comparing each word's guess on the small table, Python alone is right on 206 words, the crate
alone on 87, both wrong but different on 56. The losses cluster on English words that share a
Vietnamese syllable's letters (`the` → `thế`, `on` → `ơn`, `to` → `tổ`, `yet` → `yết`) and on
common syllables next to them (`dùng` → `dụng`, `cài` → `cái`). The likely cause, not yet tested:
Python folds every word the table
lacks into `<unk>`, so a learned context of code and English words pools into one slot that has
both the table's `<unk>` counts and many learned followers. The crate gives each such word its own
id with no table counts, so a context word seen once tells it little and the guess falls back to the
Vietnamese prior. Learning new words does help where it applies (`để` for `de`, `vẫn` for `van`),
but less than pooling helps here. Next: let a learned word the table lacks back off to the table's
`<unk>` counts as a context, and measure again.

## 2026-10-15 · New words as `<unk>` in context

Question: does reading a learned word the table lacks as `<unk>` when it is a context close the 0.2
points the crate lost to `research.personal` on chat ("Personal dictionary through the crate, on
chat")? Change: `Personal` also counts each learned n-gram with such words folded into `<unk>` in
context position (and as the last word of the n-grams that serve as a longer one's context), and
`logp` looks contexts up that way. The new word itself stays a candidate with its own counts.

Check 1, against Python: learn every line of the subs test file, including lines with words the
tables lack (which the earlier cross-check left out), and restore the wiki and forum runs with
`research.personal` and with `cargo run --release --example restore TABLE --learn`. With contexts
pooled the two models agree except where a new word adds a candidate, so: before the change (main)
at least 30 runs differ per set and table; after it, at most 10.

Check 2, chat, rebuilt as before and deleted after: the crate's personal dictionary rises to
Python's or above: small at least 92.2%, large at least 92.4% (Python 92.19% and 92.42%).

Result, check 1 (runs that differ from Python, of 11,765 wiki and 10,179 forum runs):

| Table, set | main | context as `<unk>` | and new words out of the total |
| --- | --- | --- | --- |
| small, wiki | 5 | 0 | 0 |
| small, forum | 3 | 1 | 0 |
| large, wiki | 2 | 0 | 0 |
| large, forum | 8 | 5 | 1 |

The "before" half missed: 2–8 runs, not 30 or more. Subtitles hold few words the tables lack, so the
pooled contexts rarely come into play on wiki and forum text. Pooling alone left 6 runs, 4 of them
with no new word in the crate's output. Their cause was the total: `research.personal` adds learned words
from `uni[3:]`, which leaves `<unk>` out, and the crate counted new words in it. The crate now
leaves them out too. The one run left has three French words from the subtitles, which the crate
offers as candidates and Python cannot: the intended difference.

Result, check 2 (chat, rebuilt: 3,885 sentences, 53,402 words; four more messages than the last
entry, so Python and main are rerun on it):

| Table | Python | crate, main | crate, this change |
| --- | --- | --- | --- |
| small | 92.20% | 91.98% | 92.11% |
| large | 92.43% | 92.24% | 92.37% |

Missed: the change recovers 0.13 of the 0.22 points, not all of them. Per word on the small table,
Python alone is right on 92 words (206 before), the crate alone on 47, both wrong on 29; the English
look-alikes are gone. 162 of the 168 sit within two words of a word the table lacks. The rest of the
gap is the new word as the predicted word: Python scores it as `<unk>` after its context (`gói`
followed by a package name), the crate by its own exact n-grams, which are mostly unseen.

The pooled lookups first cost about half again per syllable (p99 3.2 ms against 2.2 on the small
table); looking in the pooled maps only for keys that hold `<unk>` brings it to 2.3–2.5 ms against
2.2 on main, two runs each, with the same scores.

Next, predicted before the change: a new word whose unmarked form the table does not offer at all
(so it never competes with a table spelling) is scored as `<unk>` after its context, times its share
of the learned spellings of that form; a new word that competes with table spellings keeps its own
counts. Prediction: chat within 0.03 of Python (small at least 92.17%, large at least 92.40%); check
1 drops the last differing run (large forum 1 → 0).

Result: hit. Chat: small 92.20%, large 92.43%, equal to Python to the hundredth. Check 1: 0 runs
differ on all four (large forum 1 → 0). On chat the crate now restores like `research.personal`;
the new words it offers where a table spelling exists gain nothing measurable here.

Time per syllable, small table, three runs each against main on the same machine: p50 0.063–0.068
ms against 0.050–0.056, p99 2.41–2.86 ms against 2.18–2.47; large table p99 2.63 against 2.41.
Precomputing each new word's share when it is learned did not move this. The extra time is the
table's `<unk>` counts, now looked up wherever a new word stands, as `research.personal` does.

## 2026-10-16 · Test sentences that also occur in training text

Question: the fetch scripts hold out whole articles, pages or subtitle lines, but nothing checks the
held-out sentences against the rest of the training text. How many test sentences occur verbatim in
a training corpus, and how much do they raise the reported accuracy? Setup: `python -m
research.overlap OUT` compares each training line whole and split with the fetchers' own sentence
split (`[.!?\n]+`), whitespace collapsed; a test sentence counts if it equals one of these. It
writes `OUT/SET.found` and `OUT/SET.clean`, scored with `python -m research.evaluate TABLE
test/SET OUT/SET.found OUT/SET.clean`. A first version split training lines only at sentence ends
and so could not see subtitle lines, which keep their final punctuation: it found 80 of the subs
test lines instead of 1,295. The independent review that raised this found 1,286 subs test lines
equal to a whole training line, close to the 1,295 here. This is a lower bound: a test sentence
inside a longer training sentence is not counted (the review, counting such spans, found about
twice as many on wiki).

Test sentences found in their own corpus: wiki 469 of 4,000, subs 1,295 of 4,000, web 139, forum
92–195 per forum file. Across corpora: web test in wiki 93, forum-2 test in wiki 56, the rest under
70.

Prediction, small table, `research.evaluate`, each test set split into the sentences found in any
training corpus and the rest: the found ones score 2–4 points higher; leaving them out lowers the
reported word accuracy by about 0.3 on wiki, 1.5 on subs, under 0.3 on web and forum.

Result, small table (word accuracy; whole set, found sentences, the rest):

| Set | Whole | Found | Rest |
| --- | --- | --- | --- |
| wiki | 94.84% | 93.36% (518) | 95.03% |
| subs | 95.11% | 95.01% (1,297) | 95.14% |
| web | 95.00% | 94.04% (171) | 95.02% |
| forum | 91.82% | 96.02% (293) | 91.69% |

Missed: the found sentences are not easier, except on forum. Leaving them out moves the reported
figure by +0.19 (wiki), +0.03 (subs), +0.02 (web) and −0.13 (forum). Likely because the table only
keeps n-grams seen 50 or 20 times, so one copy of a sentence barely moves it. Why the found wiki
sentences are harder than the rest was not looked into.

Prediction for the large table (3-grams seen 5+ times, so a few copies can matter): the difference
stays under 0.5 points on every set.

Result, large table:

| Set | Whole | Found | Rest |
| --- | --- | --- | --- |
| wiki | 96.55% | 96.04% | 96.61% |
| subs | 96.34% | 96.97% | 96.12% |
| web | 96.20% | 95.84% | 96.20% |
| forum | 93.74% | 97.58% | 93.62% |

Hit: leaving the found sentences out moves the figure by +0.06, −0.22, 0.00 and −0.12. So the
reported accuracies are not inflated by more than about a quarter point by verbatim sentences.
Not measured: test sentences that occur only inside a longer training sentence, and near-duplicates
that differ by more than whitespace. The test sets are kept as they are, so earlier figures stay
comparable; a rebuilt, text-disjoint set would start a new series.

The same review raised points that change how results should be read, not the figures:

- The combined forum test set is the first 4,000 lines of forum-1, forum-2 and forum-3 (1,362, 865
  and 1,773); it has none of forum-4.
- The chat set has been used to choose table sizes and settings, so chat figures are validation
  figures, not an independent final estimate.
- "Kneser-Ney against stupid backoff" compares two whole configurations: the Kneser-Ney model drops
  candidate spellings outside its own vocabulary, so the difference is not smoothing alone.
- Word accuracy counts every syllable in a run, including ones with a single spelling (6.8% of wiki
  tokens on the small table); on the ambiguous ones alone wiki is 94.49% instead of 94.84%.
- The personal-dictionary folds split the chat set by position, so a message repeated in the set can
  land in both the learned and the scored part; not measured on chat.
- `research.evaluate` scored only the words a restore returned, so a shortened run would have
  looked right. It now raises instead; the measured runs returned every word, so no figure changes.

## 2026-10-17 · Next-word suggestions from the table

Question: the table already holds which words follow which. If the input method offered the K most
likely next words after each word, how often would the word typed next be among them? Setup:
`python -m research.next_word TABLE test/SET --k 3`. The context is the two words before, as typed
with marks; a run starts after punctuation, as in restore. Suggestions are ranked by the same
stupid-backoff score restore uses and never include sentence markers or `<unk>`. A word the table
does not know is always a miss. A pair counts when one of the three suggested pairs (each suggested
word followed by its best next word) equals the next two words. The corpora and tables were rebuilt
after the RAM disk was cleared, with the commands in the README and `--min-tri 50 --min-bi 20
--min-plain 1000` (small) and `--min-tri 5 --min-bi 3 --min-plain 1000` (large); the rebuild counts
only if the small table scores wiki at 94.84% again with `research.evaluate`.

Prediction, small table: top 1 between 15% and 27%, top 3 between 25% and 42% on wiki, subs and
forum, subs highest. Pair in top 3: 10–18%. Large table: top 3 two to four points higher.

Rebuild check: the rebuilt counts are close to the earlier ones, not identical (vocabulary 577,397
instead of 577,794; 15.29M bigrams and 73.48M trigrams instead of 15.21M and 73.09M; small table
22,650,896 bytes). `research.evaluate` on the small table gives wiki 94.85% (was 94.84%), subs
95.11% and forum 91.82% (unchanged). The figures below are a new series on the rebuilt tables.

Result (share of words; in-vocab is the ceiling, since an unknown word is never suggested):

| Set | In vocab | Top 1 | Top 3 | Pair in top 3 |
| --- | --- | --- | --- | --- |
| wiki, small | 96.81% | 22.32% | 33.94% | 7.92% |
| subs, small | 98.85% | 16.20% | 27.65% | 3.60% |
| forum, small | 98.86% | 17.37% | 27.08% | 4.08% |
| wiki, large | 96.81% | 23.99% | 36.50% | 8.77% |
| subs, large | 98.85% | 17.26% | 29.40% | 3.95% |
| forum, large | 98.86% | 18.93% | 29.65% | 4.77% |

Top 1 and top 3 hit the predicted ranges; subs is not the highest but among the lowest, with wiki
highest. Pairs missed: 3.6–8.8% instead of 10–18%. The large table adds 2.6 (wiki), 1.8 (subs) and
2.6 (forum) points to top 3, so subs missed the predicted two to four. About one word in three is
among three suggestions, and two words in a row rarely are.

The same on the chat set, now kept in the order typed with repeats (earlier chat sets dropped
repeated messages): learn from the first 80% of its sentences (`--learn`, weight 100) and score the
last 20%. The chat messages are written to a coding assistant, not to customers, so they repeat less
than a shop's replies would. `python -m research.repeats test/chat --prefix 2` also counts how often a
scored sentence repeats an earlier one, and how often the earlier sentence offered after its first
two words is the one typed.

Prediction, chat, small table: top 3 between 25% and 35% from the table alone, and 3 to 8 points
higher with the learned part. Under 5% of sentences repeat an earlier one; the offered whole sentence
is right for under 3%.

Result, chat (2,508 sentences from 2,417 messages; 2,006 learned, 502 scored, 5,364 words, 94.09%
in vocabulary):

| Table | Top 1 | Top 3 | Pair in top 3 |
| --- | --- | --- | --- |
| small | 7.77% | 14.45% | 0.97% |
| small + learned | 10.87% | 18.18% | 1.58% |
| large | 8.50% | 15.10% | 1.01% |
| large + learned | 11.39% | 18.59% | 1.68% |

Missed: the table alone puts the next chat word in its top 3 for 14–15% of words, half the 25–35%
predicted and half its rate on the corpora. The learned part adds 3.7 (small) and 3.5 (large) points,
inside the predicted 3–8. `research.personal` learns only words the table knows, while the crate
also learns new ones, so the learned rows may be low. Repeats: 3.78% of the scored sentences repeat
an earlier one; after the first two words an earlier sentence is offered for 44.22% of them and is
the one typed for 2.99% (after three words: 13.56% offered, 1.48% right). Both are under the
predicted 5% and 3%, the second barely.

So on this writing, word suggestions from the table are wrong more than five times in six, and
offering whole earlier sentences would mostly offer the wrong one. Not measured: messages to
customers, which likely repeat more.

## 2026-10-17 · Fixing syllables the table does not know

Question: a typo often makes a string that is no Vietnamese syllable (`khogn`, `phmi`). Can such
syllables be fixed automatically, and at what margin is that safe? Setup: `python -m research.typo
TABLE test/SET`, input typed without marks. Only a syllable whose unmarked form the table does not
know is a target; candidates are the known forms one edit away, ranked in context by the restore
score, and the fix is made when the best beats the runner-up (or keeping the word) by the margin.
The clean pass counts words that would be changed. The mistyped copy has one typo per sentence in a
known syllable of two or more letters: a neighbouring key 40%, two letters swapped 20%, a letter left
out 20%, an extra key 20% (assumed shares, not measured). Typos that land on another known form are
counted and left out; they are the harder case the context spell check covers.

Auto-fixing needs both: clean text changed for at most 0.05% of words, and at least 98% of fixes
right. Prediction, small table: 30–50% of typos land on a known form. At margin 0, 1–2% of clean
words change and 65–80% of scored typos are fixed right; at margin 5, about 0.3% of clean words
change and 95% of fixes are right. No margin meets both limits on chat; on wiki only at margin 6 or
more.

Result, small table (clean words changed / typos fixed right / share of fixes that are right; typos
that landed on a known form are left out of the last two):

| Set | Landed on known | Margin 0 | Margin 4 |
| --- | --- | --- | --- |
| wiki | 41.6% | 0.026% / 66.5% / 94.3% | 0.001% / 41.5% / 99.5% |
| subs | 49.5% | 0.025% / 69.6% / 92.4% | 0.009% / 46.4% / 99.6% |
| forum | 45.1% | 0.025% / 63.0% / 89.2% | 0.007% / 38.8% / 98.6% |
| chat | 47.1% | 0.209% / 44.0% / 86.1% | 0.018% / 19.4% / 98.8% |

Large table, margin 4: wiki 0.008% / 44.0% / 99.4%, subs 0.009% / 47.9% / 99.3%, forum 0.009% /
44.0% / 99.0%, chat 0.021% / 22.0% / 97.9% (margin 5: 0.014% / 17.6% / 99.2%).

The share landing on a known form hit the prediction; the rest missed. Clean text changes far less
than predicted (0.03–0.21% at margin 0, not 1–2%): most unknown words in clean text, such as names
and English words, have no known form one edit away. Fixes are also more often right than predicted.
So both limits are met earlier than predicted: on the small table margin 2 is enough on wiki, and
margin 4 on every set including chat, where it fixes 19.4% of the scored typos and is right 98.8% of
the time. Chat stays the hard case: half the fixes of the corpora at the same margin. Not measured:
real typing, where typos also hit the Telex mark keys, and the share of each kind of typo, which
here is assumed. A personal dictionary would also take the user's own new words out of the targets.
## 2026-10-17 · Fixing unknown syllables on real typos

Question: "Fixing syllables the table does not know" used typos drawn by an assumed model. What does
the fix do with real typos and with the real unknown words of one writer? Setup: the time-ordered
chat messages (2,431, typed with Telex), every syllable whose unmarked form the small table does not
know: 747 forms, 2,506 occurrences. Each form was labelled by hand: a typo of a Vietnamese syllable
with its intended unmarked form, a typo of a foreign word, a typo with no single intended word (two
words run together), unclear (left out), or a real word the table lacks (names, English, product
names, codes). `python -m research.typo TABLE --labels LABELS MESSAGES` scores each occurrence in its
own context; the labels and messages stay on the writer's machine.

The labelling list showed the fix and margin of each form in its first context, so this prediction
is not blind. Prediction, margin 4: under 0.2% of real-word occurrences changed (`sku` → `sau` is one
such case); 3 to 6 of the 15 Vietnamese typos with one intended word fixed right and none fixed wrong; no foreign-word typo
fixed, since their intended words are mostly unknown to the table.

Result (30,700 words in the messages; 2,430 real-word occurrences, 42 foreign-word typos, 17
Vietnamese typos including one with no single intended word, 17 unclear left out):

| Margin | Real words changed | Vietnamese typos fixed right |
| --- | --- | --- |
| 0 | 53 | 7 of 17 (1 wrong) |
| 2 | 8 | 5 |
| 4 | 2 | 3 |
| 6 | 0 | 1 |

Hit, at the low end: at margin 4 two real-word occurrences change (0.08% of them, 1 in 15,000 words
typed; one is `sku` → `sau`, the other was not identified before the messages were deleted), three
Vietnamese typos are fixed right (`nhwung`, `quarn`, `laj` → `nhung`, `quan`, `la`, then marked by
restore) and none wrong, and no foreign-word typo is touched at any margin. Typos that make a
syllable the table does not know are rare in this writing: 17 in 30,700 words, against 2,430 real
words the table lacks. So on this writer the fix is safe but saves little, about one typo per 10,000
words; most of what it would see is real words to leave alone. Several typos missed are Telex keys
left as letters (`aays`, `vieejt`, `ddne`), two edits away from the intended syllable; reading them
as Telex is the input method's job (Cứu chữ). One writer, one labeller.

## 2026-10-17 · A small LSTM for next-word suggestions

Question: the table puts the next word among three suggestions for 27–34% of words on the corpora
and 14–15% on chat. Does a small neural model, trained on this machine's CPU, do clearly better at a
size fit for an input method? Setup: `research.nn_lm`, one LSTM layer (embedding 128, hidden 256)
with an adaptive softmax over the small table's 39,629 words, 7.0M parameters (about 7 MB at one
byte each). It sees the whole line typed so far, not just two words. Training data: 239,664,610
tokens (the build stops when the shortest corpus runs out), lines taken in turn from wiki, subs and
the four forum files (test sentences were already removed by the fetch scripts), 4 hours on 8
threads, which saw 215,449,600 tokens (under one pass), sequences of 64, batch 64, Adam 2e-3.
`python -m research.nn_lm score` counts the same words as `research.next_word` (checked: 2,880 words
on the first 200 forum lines for both), with `<unk>` always a miss. Chat is the last 20% of the
time-ordered set, as before.

Prediction, top 3: wiki 38–42%, subs 32–36%, forum 31–35% (4 to 8 points over the small table),
chat 17–21% (3 to 6 points over the table alone). It counts as clearly better only with at least 5
points over the table alone on chat.

Result (`python -m research.nn_lm score` with the small table's vocabulary; training loss 4.45 at
the end, about 14,900 tokens a second):

| test, top 3 | small table | LSTM |
|---|---|---|
| wiki | 33.94% | 31.70% |
| subs | 27.65% | 26.28% |
| forum | 27.08% | 28.93% |
| chat | 14.62% | 15.66% |

Top 1: wiki 21.50%, subs 15.09%, forum 18.61%, chat 9.45% (table on chat 7.98%). The chat set was
rebuilt from newer messages (2,543 sentences, the last 509 scored, 5,473 words), so the table was
scored again on it: 14.62% instead of the earlier 14.45%. One step plus the top 3 over the vocabulary
takes 1.31 ms (p50) and 1.42 ms (p99) on one thread, measured over 340 steps.

The prediction missed on every set. The LSTM is below the table on wiki and subs, 1.9 points above it
on forum and 1.0 point above it on chat, far from the 5 points that would count as clearly better.
It is fast enough for an input method, so speed is not the limit. Likely causes, not tested: under
one pass over the data is too little for a model that has to learn word pairs the table simply
counts, and 7M parameters are few next to the table's 22.6 MB of counts. Not worth more CPU time in
this form; a larger model would need a GPU, and the gain on chat would have to be shown first.

## 2026-10-17 · Social media comments as a test set

Question: the test sets are edited prose, subtitles, forums and one writer's chat. How does restore
do on many writers' social media comments, abbreviations and all? Setup: `python -m
research.fetch_vilexnorm` writes `test/social` from ViLexNorm at a fixed revision: 9,780 comments
as typed, with at least three words and at least half of them marked. Scored with `python -m
research.evaluate TABLE test/social`; never trained on (CC BY-NC-SA, `docs/DATA_SOURCES.md`).

Prediction: small table 88–91% word accuracy, below forum (91.82%) and close to one writer's chat
without a personal dictionary; large table 1 to 1.5 points higher. Unmarked words changed (the
`plain-changed` column) higher than on forum (8.33%), since abbreviations such as `ko`, `k`, `t`
are common.

Result (`python -m research.evaluate`, forum on the same run for reference):

| table | social | forum |
|---|---|---|
| small | 81.18% | 91.82% |
| large | 83.02% | 93.74% |

Sentences right: 16.34% and 19.78% on social. Plain-changed: 10.95% (small) and 10.11% (large),
against 8.33% and 6.36% on forum.

The prediction missed by 7 to 10 points: social is 10.6 points below forum, not 1 to 4. The large
table adds 1.8 points, a little above the 1 to 1.5 predicted, and plain-changed is higher as
predicted. Where the misses are (small table, a script in the job directory, not committed): 82% are
known marked words given other marks, 14% plain words given marks, 4% typed forms outside the
vocabulary. A neighbour outside the vocabulary does not explain it: words whose neighbours are all
known are right 81.59% of the time (forum 91.82%), and only 4.5% of words have an unknown neighbour.
The most frequent misses are informal and southern forms the corpora rarely write (`lun` restored
as `lùn`, `dị` as `đi`, `tui` as `túi`, `gòi` as `gọi`, `hong` as `hồng`), the writers' own typos
counted as truth (`bới` for `bởi`, `gắp` for `gặp`), and `dc`/`đc`, which writers spell both ways.
So the training corpora do not cover this way of writing; a corpus of informal comments that may be
trained on would be the fix, and this set could then show whether it worked.

## 2026-10-17 · Where the remaining errors are

Question: before trying to raise accuracy, how many errors can no scoring change fix, and how many
words sit in short runs that lack context? Setup: `python -m research.coverage TABLE wiki subs
forum` counts the words whose right spelling is among the candidates restore can pick;
`python -m research.by_length TABLE FILE` splits accuracy by run length (words between two
punctuation marks or digits). Small and large tables (trimmed, N = 1000), the test files frozen
for this series as copies in `test/frozen`.

Prediction: coverage the same for both tables, since they share one vocabulary: wiki 99.0–99.6%,
subs 99.5–99.8%, forum 99.3–99.7%, so under a tenth of the errors are out of reach. Words in runs
of at most four words: wiki 10–20%, subs 25–40%, forum 15–25%, and those runs 3–6 points less
accurate than runs of nine or more. Check that the instrument sees a miss: the unit test scores a
spelling the model never offers as not covered; and accuracy must stay at or below coverage on
every set.

Result: coverage missed high. Both tables cover 99.98% on wiki, 99.97% on subs and 99.95% on forum
(73,604, 31,845 and 92,220 words), so about one error in a hundred is out of reach; the rest are
wrong choices among candidates the table already has. Accuracy stays below coverage on every set.
Short runs (small table, `research.by_length`):

| Set | Words in runs of ≤ 4 | Accuracy, runs ≤ 4 / runs ≥ 9 |
|---|---|---|
| wiki | 17.84% | 92.39% / 95.63% |
| subs | 19.31% | 93.33% / 95.74% |
| forum | 9.18% | 86.86% / 92.78% |

Wiki is inside the predicted share; subs (predicted 25–40%) and forum (15–25%) have fewer short
runs than predicted. The gap is 3.2 points on wiki and 5.9 on forum, as predicted, but 2.4 on subs,
under the predicted 3. Two-word runs on wiki are the worst bucket (89.32%). Keeping context across
commas and digits can reach at most the short runs, about a tenth to a fifth of the words.

## 2026-10-17 · Tuning the backoff weight

Question: stupid backoff multiplies by 0.4 at each step down to a shorter n-gram, the value from
web-scale models; is another value better for these pruned tables? Setup: `python -m
research.evaluate TABLE FILE --backoff X` for X in 0.2, 0.3, 0.4, 0.5, 0.6, 0.8 and 1.0, small
table, on the odd lines of each frozen test file to choose X and the even lines to confirm it.

Prediction: the best X is between 0.3 and 0.6 on every set and gains at most 0.2 points over 0.4
on the even lines; X = 1.0 (no penalty for backing off) is at least 0.5 points worse than 0.4 on
wiki, which shows the instrument sees the setting. If the best X gains under 0.05 on the even lines,
0.4 stays.

Result: missed. Accuracy rises steadily as X falls, and the best value on the odd lines is the
lowest one tried: 0.2 on wiki and forum, 0.3 on subs (95.21% against 95.18% at 0.2). Word accuracy
on the even lines:

| X | wiki / subs / forum |
|---|---|
| 0.2 | 94.99% / 95.14% / 92.03% |
| 0.3 | 94.98% / 95.13% / 91.91% |
| 0.4 | 94.92% / 95.09% / 91.78% |
| 0.6 | 94.74% / 94.90% / 91.45% |
| 1.0 | 94.28% / 94.38% / 90.65% |

X = 1.0 is 0.64 points below 0.4 on wiki, so the setting is seen. X = 0.2 gains 0.07, 0.05 and 0.25
points on the even lines. Since the best value sits at the edge of the range, the sweep goes on
below 0.2 before choosing.

Prediction for 0.05, 0.1 and 0.15, same files: accuracy peaks between 0.1 and 0.2 on the odd lines
and the peak gains at most 0.1 points over 0.2 on the even lines; at 0.05 wiki falls below 0.2.

Result: as predicted. On the odd lines the best X is 0.15 on wiki (94.98%) and subs (95.22%), and
0.1 on forum (92.16%, against 92.12% at 0.15). On the even lines 0.15 gives 94.99%, 95.14% and
92.09%: no change from 0.2 on wiki and subs, +0.06 on forum. At 0.05 wiki falls to 94.92%. Against
0.4, X = 0.15 gains 0.07, 0.05 and 0.31 points on the even lines, at or above the 0.05 threshold on
every set, so the default becomes 0.15, subject to the check on the weighted table below.

## 2026-10-17 · Keeping the n-grams that matter instead of the frequent ones

Question: the small table keeps 3-grams seen 50+ times and 2-grams seen 20+ times, and pruning costs
2.8 points on wiki against the full model (97.61% → 94.84%). Does choosing n-grams by how much they
change scores do better with the same number of n-grams? Setup: `python -m research.prune
wsf-canon.npz OUT --entries 1803455 --min-plain 1000` keeps 1,803,455 bigrams and trigrams in all,
as many as the small table, weighting each by its count times the gap between its own log score
and the backoff score restore would use without it (after Stolcke 1998); a bigram that is the
context of a kept trigram is always kept. Scored with `research.evaluate` on the frozen wiki, subs
and forum files. As a check that the weights matter, the same number of n-grams chosen at random
(`--random 1`).

Prediction, against the small table scored on the same frozen files: file size within 1% of its
22,650,896 bytes. Weighted: wiki +0.3 to +1.0 points, subs and forum +0.1 to +0.8. Random: at least
2 points below the small table on wiki. If the weighted table gains under 0.2 points on wiki, count pruning stays.

Result: as predicted. Both tables are 22,650,896 bytes. Weighted pruning keeps 614,105 bigrams and
1,189,350 trigrams, against 945,625 and 857,830: it trades a third of the bigrams for more trigrams.
Word accuracy on the full frozen files (backoff 0.4):

| Table | wiki / subs / forum |
|---|---|
| small (count pruning) | 94.85% / 95.11% / 91.82% |
| weighted | 95.44% / 95.30% / 92.41% |
| random, same size | 91.73% / 92.17% / 89.09% |

The weighted table gains 0.59, 0.19 and 0.59 points; the random one loses 3.12 on wiki, so the
weights carry the gain. Sentence accuracy on wiki rises from 63.10% to 65.92%.

Prediction for the backoff on the weighted table, odd and even lines as before, X in 0.1, 0.15,
0.2, 0.3 and 0.4: the best X on the odd lines is again between 0.1 and 0.2, and on the even lines
it gains 0.05 to 0.4 points over 0.4.

Result: missed. On the weighted table the curve is flat and the low values lose their edge:

| X | odd lines, wiki / subs / forum | even lines, wiki / subs / forum |
|---|---|---|
| 0.1 | 95.32% / 95.19% / 92.50% | 95.43% / 95.14% / 92.21% |
| 0.15 | 95.35% / 95.25% / 92.52% | 95.46% / 95.22% / 92.25% |
| 0.2 | 95.37% / 95.28% / 92.50% | 95.46% / 95.23% / 92.24% |
| 0.3 | 95.37% / 95.32% / 92.50% | 95.50% / 95.24% / 92.35% |
| 0.4 | 95.37% / 95.32% / 92.47% | 95.50% / 95.27% / 92.35% |

The odd lines pick 0.3 or 0.4 on wiki and subs and 0.15 on forum, where it leads 0.4 by 0.05; on
the even lines 0.4 is best or tied on every set. A low backoff helped the count-pruned table because
it lacked trigrams that the weighted table keeps. The backoff stays 0.4, in Python and in the crate.

Prediction for the personal weight on the weighted table, same chat halves rebuilt, weights 100,
300, 1000 and 3000: the peak is again 1000 on both halves.

Result: missed; the curve is flatter at the top. First half 91.39%, 91.76%, 92.15% and 92.42%;
second half 90.88%, 91.33%, 91.69% and 91.73%. The first half picks 3000, but on the second it gains
only 0.04 over 1000, under the 0.05 used for the backoff, so the weight stays 1000. With weight
1000 the weighted and the count-pruned tables are within 0.04 points of each other on chat.

## 2026-10-17 · Tuning the personal dictionary weight

Question: the personal dictionary adds the user's own counts times 100, a value never tuned; is
another weight better? Setup: the chat set rebuilt in RAM from the same source, split into its
first and second half in time order; `python -m research.personal TABLE HALF 0 10 30 100 300 1000`
(5-fold within each half) on the small table. The first half chooses the weight, the second
confirms it. The chat files are deleted after the run.

Prediction: the best weight is between 30 and 300 on the first half and gains at most 0.3 points
over 100 on the second; 1000 is below 100 on both halves, since the user's few counts then drown
the table. Weight 0 is at least 2 points below 100, which shows the instrument sees the setting.

Result: missed. The rebuilt chat set has 2,556 sentences (1,278 per half, 14,565 and 14,250 words),
fewer than the 3,881 of earlier entries, so its figures do not compare with theirs. Accuracy rises
with the weight all the way to the largest one tried:

| Weight | first half / second half (backoff 0.4) | same at backoff 0.2 |
|---|---|---|
| 0 | 89.63% / 88.95% | 90.05% / 89.17% |
| 100 | 91.43% / 91.08% | 91.69% / 91.08% |
| 1000 | 92.12% / 91.73% | 92.34% / 91.82% |

Weight 0 is 1.8 and 2.1 points below 100 (backoff 0.4). Backoff 0.2 helps here too, by 0.0 to 0.4
points. The chat set keeps repeated messages, so a test sentence can also sit in the training folds,
and a large weight may be rewarded for memorizing it.

Prediction for the follow-up: weights 3000 and 10000 gain under 0.3 points more over 1000; with each
half reduced to its distinct sentences, the best weight falls to 300 or lower and 1000 gains under
0.2 points over 100.

Result: the memorizing guess missed. Only 25 and 20 sentences repeat within a half (1,253 and 1,258
distinct), and the distinct halves give the same curve. Backoff 0.4, small table:

| Weight | all sentences, halves 1 / 2 | distinct sentences, halves 1 / 2 |
|---|---|---|
| 100 | 91.43% / 91.08% | 91.47% / 90.88% |
| 300 | 91.73% / 91.36% | 91.81% / 91.14% |
| 1000 | 92.12% / 91.73% | 92.18% / 91.54% |
| 3000 | 92.04% / 91.68% | 92.12% / 91.54% |
| 10000 | 91.74% / 91.33% | |

The peak is 1000 on both halves, 0.66 to 0.71 points over 100, and accuracy falls beyond it. The
weight becomes 1000. This is one user's text, about 2,500 sentences; a new user's dictionary starts
empty and grows, so the value stays provisional until daily use measures it.

## 2026-10-17 · Weighted pruning at the large table's size

Question: does weighted pruning also help the large table (3-grams ≥ 5, 2-grams ≥ 3, N = 1000,
3,127,619 bigrams and 7,677,041 trigrams)? Setup: `python -m research.prune wsf-canon.npz OUT
--entries 10804660 --min-plain 1000`, scored with `research.evaluate` on the full frozen files next
to the large table, backoff 0.4.

Prediction: the gain is smaller than at the small size, since less is pruned: wiki +0.1 to +0.4
points, subs and forum 0 to +0.3; the file is within 1% of 130,958,840 bytes.

Result: as predicted. The entry count was taken from an older log of the large table; the current
file holds 3,142,120 bigrams and 7,686,997 trigrams (10,829,117), so the weighted table is 24,457
n-grams smaller: 130,665,376 bytes, 0.22% under. It keeps 2,524,178 bigrams and 8,280,484 trigrams.

| Table | wiki / subs / forum |
|---|---|
| large (count pruning) | 96.55% / 96.34% / 93.74% |
| weighted, slightly smaller | 96.87% / 96.46% / 93.84% |

The gain is 0.32, 0.12 and 0.10 points, smaller than at 22 MB (0.59, 0.19 and 0.59).

## 2026-10-17 · The crate with weighted tables and weight 1000

Question: does the crate still restore exactly like Python on a weighted table, alone and with the
personal dictionary at the new weight 1000? Setup as in "Personal dictionary in Rust": `python -m
research.crosscheck` (and `--personal`, learning the frozen subs file) against `cargo run --release
--example restore TABLE [--learn LEARNED]` on the frozen wiki and forum files, small weighted table.
As a check that the comparison sees the weight, the crate's output at 1000 is also compared with
Python's at the old weight 100.

Prediction: 0 differing runs on both sets, alone and with learning; against Python at weight 100,
at least 10 runs differ on each set.

Result: as predicted. Wiki: 11,765 runs, 0 differ alone and 0 with learning (4,904 learned runs),
137 changed by learning, 112 differ from Python at weight 100. Forum: 10,179 runs, 0 and 0, 377
changed by learning, 332 differ from Python at weight 100.

## 2026-10-17 · Backoff that knows how much of a context was pruned

Question: a pruned table still holds each context's full count, so it knows what share of that count
its kept longer n-grams cover. When a context kept almost all its continuations, an unseen one is
truly rare; does charging more for backing off from such contexts help? Setup: `research.leftover`
adds gamma times the log of the unkept share at each step down (gamma 0 is plain stupid backoff);
`python -m research.evaluate TABLE FILES --leftover GAMMA` for gamma 0.1, 0.25, 0.5 and 1 on the
weighted small table, backoff 0.4, odd lines to choose and even lines to confirm. Unit tests check
that gamma 0 gives the plain scores exactly and that the share rises with pruning.

Prediction: the best gamma on the odd lines is 0.25 or 0.5, and on the even lines it gains 0.1 to
0.4 points over gamma 0 (95.50%, 95.27% and 92.35%) on wiki and forum, less on subs; gamma 1 is
below the best. If the gain on the even lines is under 0.05 on every set, the idea is dropped.

Result: as predicted. Word accuracy, weighted small table, backoff 0.4:

| gamma | odd lines, wiki / subs / forum | even lines, wiki / subs / forum |
|---|---|---|
| 0 | 95.37% / 95.32% / 92.47% | 95.50% / 95.27% / 92.35% |
| 0.1 | 95.42% / 95.43% / 92.57% | 95.59% / 95.29% / 92.46% |
| 0.25 | 95.52% / 95.44% / 92.69% | 95.66% / 95.37% / 92.50% |
| 0.5 | 95.63% / 95.52% / 92.76% | 95.68% / 95.25% / 92.61% |
| 1 | 95.50% / 95.36% / 92.40% | 95.48% / 95.00% / 92.34% |

The odd lines pick 0.5 on every set. On the even lines it gains 0.18 on wiki and 0.26 on forum, and
loses 0.02 on subs.

Prediction for three checks before the crate gets it. (1) At gamma 0.5, backoff 0.3, 0.5 and 0.6
stay within 0.05 points of 0.4 on the even lines. (2) The large weighted table gains 0.05 to 0.3 on
wiki and forum at gamma 0.5, full frozen files. (3) On the chat halves with the personal dictionary
at weight 1000, shares taken from the table alone (the user's counts left out, as the crate would
do), gamma 0.5 changes accuracy by -0.1 to +0.3 points.

Result: (1) missed narrowly. At gamma 0.5 on the even lines, backoff 0.3 gives 95.64%, 95.24% and
92.52%; 0.5 gives 95.70%, 95.31% and 92.65%; 0.6 gives 95.70%, 95.31% and 92.66%. Subs moves 0.06,
just past the 0.05 band. These are the confirmation lines, so choosing on them would not be fair;
the backoff stays 0.4. (2) As predicted: the large weighted table goes from 96.87%, 96.46% and
93.84% to 97.03%, 96.48% and 94.10%, +0.16 on wiki and +0.26 on forum. (3) Higher than predicted on
one half. The chat set has grown since the last entry (14,603 and 14,263 words per half). With
personal weight 1000, gamma 0.5 goes from 92.21% to 92.43% on the first half and from 91.50% to
91.83% on the second, +0.22 and +0.33; without the personal dictionary, +0.37 and +0.48.

The crate gets the same rule (gamma 0.5, `LEFTOVER` in `crates/timsen/src/lib.rs`), with the shares
read from the table at load. Prediction for the crosscheck, small weighted table, frozen wiki and
forum, alone and learning the frozen subs file: 0 runs differ between crate and Python; against
Python with gamma 0, at least 50 runs differ on each set, so the check sees the change.

Result: as predicted. Wiki: 11,765 runs, 0 differ alone, 0 with learning (136 changed by learning),
664 differ from Python at gamma 0. Forum: 10,179 runs, 0 and 0 (304 changed by learning), 1,293
differ from Python at gamma 0. The same figures hold after the speed change below.

Prediction for speed (`.claude/skills/measure-latency`, `typing_eval` on the frozen wiki runs, small
and large weighted tables, the crate on `main` against this branch, alternately twice each): each
syllable's p99 rises by at most 10% (one more lookup on the backoff path); opening a table takes
longer by the pass over its n-grams, under 50 ms for the small table and under 300 ms for the large.

Result: missed at first. Computing the context's share for every candidate triple made each
syllable about half again slower (p99 1.61–1.92 ms on `main` against 2.39–3.09 ms, small table).
The share depends only on the two previous words, so the search now computes it once per pair.
Measured again on the same runs, Xeon E5-2696 v4, load average 17–27, release build, 73,604
syllables per run, `main` and this branch alternately:

| Table | p99 per syllable, `main` / branch (two rounds) | Opening the table |
|---|---|---|
| small | 1.83 / 1.85 ms, 1.86 / 1.82 ms | 2.4–2.7 ms / 44–58 ms |
| large | 1.98 / 2.27 ms, 2.14 / 2.65 ms | 2.8–3.0 ms / 220–298 ms |

The small table shows no difference per syllable. The large one is 15–24% slower, beyond the 10%
predicted but under 3 ms. Opening takes the predicted pass over the n-grams; the small table missed
the 50 ms mark on one of the two rounds. The whole-run accuracy in the same runs (95.65% and 97.03%)
matches `research.evaluate`. On the full frozen files the small weighted table now scores 95.65%,
95.38% and 92.68% (wiki, subs, forum), against 94.85%, 95.11% and 91.82% for the count-pruned table
of the last release plan.

## 2026-10-17 · Keeping context across commas and digits

Question: every comma, digit or symbol starts a new run, so the word after it is guessed with no
context; runs of at most four words are 9–19% of words and 2.4–5.9 points less accurate ("Where
the remaining errors are"). Does keeping the run going, with the separator as one `<p>` word, help?
Only `.`, `!` and `?` still end a run. Setup: `python -m research.train --breaks wsfb.npz wiki subs
forum`, the same corpora as `wsf-canon.npz`; a weighted table at the small size (`research.prune
--entries 1803455 --min-plain 1000`); `research.evaluate --breaks` on the full frozen files, which
skips `<p>` when scoring, against the current small weighted table without `--breaks` (95.65%,
95.38% and 92.68%), both with the leftover backoff. Also the two unpruned models. The word counts
must be the same both ways (73,604, 31,845 and 92,220), and `<p>` must be among the most frequent
words of the new model, which shows the change was applied.

Prediction: at the small size, +0.1 to +0.4 points on each set; unpruned, a larger gain, +0.2 to
+0.6, since the `<p>` n-grams do not compete for the budget there. If the small table gains under
0.1 on every set, runs stay as they are.

Result: mostly missed. Training saw 474,954,566 tokens, and `<p>` is the second most frequent word
(37,153,562). Word counts match both ways. Word accuracy, full frozen files, leftover backoff:

| Model | wiki / subs / forum |
|---|---|
| small weighted, runs end at commas | 95.65% / 95.38% / 92.68% |
| small weighted, `--breaks` (22,650,928 bytes) | 95.68% / 95.51% / 92.69% |
| unpruned, runs end at commas | 97.54% / 96.89% / 94.26% |
| unpruned, `--breaks` | 97.70% / 97.12% / 94.41% |

At the small size only subs gains more than 0.1 (+0.13); wiki gains 0.03 and forum 0.01. Unpruned,
the gain is 0.16, 0.23 and 0.15, at the low end of or under the predicted range. The pruned table
spends its budget on `<p>` n-grams (it keeps 591,106 bigrams, against 614,105).

Prediction for the large size (`--entries 10804660`, against the large weighted table's 97.03%,
96.48% and 94.10%): +0.1 to +0.2 on each set.

Result: as predicted. The large `--breaks` table (2,367,864 bigrams and 8,436,796 trigrams) scores
97.17%, 96.61% and 94.28%, +0.14, +0.13 and +0.18.

A table trained with `--breaks` also needs the input method to send `<p>` where the user typed a
comma or digit. Scored on runs that end at commas instead, as an input method that does not would
give it, the small `--breaks` table falls to 95.11%, 95.39% and 92.39%, below the current table on
wiki (-0.54) and forum (-0.29).

Conclusion: the shipped tables keep runs that end at commas. At the small size the gain is 0.01 to
0.13 points, and it turns into a loss if the input method does not mark the separators. `--breaks`
stays in `research.train` and `research.evaluate`; worth taking up for the large table once the
input method passes what was typed before a comma (step 7).

## 2026-10-17 · A denser table file

Question: each bigram and trigram takes 12 bytes, a 64-bit key and a 32-bit count, although a table
holds under 65,536 words. Version 2 of the format groups bigrams by first word and trigrams by the
bigram of their first two words, and stores only the last word's id in 16 bits, with the counts
unchanged: 6 bytes per n-gram plus 4 per bigram for the start of its trigrams. How much more fits
in the same file, and what does it buy? Setup: `research.prune --entries 1803455` as before (the same
n-grams as the small weighted table) and `research.prune --bytes 22650896` and `--bytes 130958840`
(the sizes of the current small and large tables), scored with `research.evaluate` on the full
frozen files; `research.crosscheck` against the crate; `typing_eval` timing as before.

Prediction: the same n-grams take about 13.5 MB and restore exactly as before (95.65%, 95.38% and
92.68%), which shows the format loses nothing. At 22,650,896 bytes the table holds 60–70% more
n-grams and gains +0.2 to +0.4 on wiki and forum and +0.05 to +0.2 on subs; at the large size
+0.1 to +0.3 on wiki. The crate restores exactly like Python, and p99 per syllable stays within
10% of the version 1 file.

Result: the format loses nothing, and the gains beat the prediction at the small size. The same
1,803,455 n-grams take 14,445,128 bytes (36% less, more than the predicted 13.5 MB) and score
95.65%, 95.38% and 92.68%, exactly as the version 1 file.

| Table | n-grams (bigrams + trigrams) | wiki / subs / forum |
|---|---|---|
| small, version 1 | 614,105 + 1,189,350 | 95.65% / 95.38% / 92.68% |
| small, version 2, 22,650,864 bytes | 905,834 + 2,070,759 | 96.08% / 95.75% / 93.25% |
| large, version 1 | 2,524,178 + 8,280,484 | 97.03% / 96.48% / 94.10% |
| large, version 2, 130,958,816 bytes | 4,164,603 + 14,690,801 | 97.21% / 96.60% / 94.23% |

At the small size the table holds 65% more n-grams and gains 0.43, 0.37 and 0.57 points, above the
predicted ranges on every set. The large table gains 0.18, 0.12 and 0.13.

The crate restores the small version 2 table exactly like Python: 0 of 11,765 wiki runs and 0 of
10,179 forum runs differ, alone and after learning the subs file (103 and 290 runs changed by
learning). Speed, `typing_eval` on the frozen wiki runs, Xeon E5-2696 v4, load average about 3,
release build, 73,604 syllables, `main` with version 1 files and this branch with version 2 files,
alternately twice:

| Table | p99 per syllable, two rounds | Opening |
|---|---|---|
| small, version 1 | 1.51, 1.50 ms | 54–56 ms |
| same n-grams, version 2 | 0.56, 0.58 ms | 15–16 ms |
| small, version 2 | 0.63, 0.63 ms | 20–21 ms |
| large, version 1 | 1.77, 1.75 ms | 234 ms |
| large, version 2 | 0.93, 0.93 ms | 87–108 ms |

Restore got faster instead of staying level: a lookup now searches one word's or one context's
short list of 16-bit ids instead of the whole sorted key array.

## 2026-10-17 · The version 2 tables on chat

Question: what do the two version 2 tables give on chat, alone and with the personal dictionary, for
`docs/TABLES.md`? Setup: the chat set rebuilt in RAM and deleted after; `python -m research.personal
TABLE CHAT 0 1000` (5-fold over the whole set; weight 0 is the table alone), both tables. The set has
grown since "Personal dictionary in Rust", so its figures do not compare with the 3,881-sentence ones.

Prediction: the large table leads the small one by under 0.5 points with the personal dictionary and
by 0.3 to 1 point alone; the personal dictionary adds 2 to 3.5 points to each.

Result: missed; the small table is ahead on chat. The set has 2,583 sentences, 29,092 words. Alone:
small 89.96%, large 89.86%. With the personal dictionary: small 92.58%, large 92.21%. The personal
dictionary adds 2.62 and 2.35 points. Why is not measured; one guess is that the large table's
extra n-grams come from edited prose, which chat does not resemble.

## 2026-10-17 · A technology-forum slice

Question: the largest error groups on chat are English and project words inside Vietnamese text.
Does adding pages from Vietnamese technology forums and developer Q&A (tinhte.vn, voz.vn,
daynhauhoc.com, viblo.asia, kipalog.com) help? Setup: `python -m research.fetch_fineweb tech FILE`
for FineWeb-2 files 5 to 29, all those the forum corpus (files 1 to 4) does not use, keeping pages
with at least 50% marked words instead of 60%, since English words carry no marks; `research.train
MODEL wiki subs forum tech`; small tables at 22,650,896 bytes (`research.prune --bytes`) from this model and from
the current one, scored on the frozen wiki, subs and forum files, the social set and chat (rebuilt
in RAM, `research.personal` 5-fold, weights 0 and 1000, deleted after). As a check that the slice
holds what it is meant to, the share of words made of ASCII letters only, in the tech data against
the forum data.

Prediction: the tech data has at least twice the forum data's share of ASCII-only words. Chat alone
+0.3 to +1.0 points, chat with the personal dictionary +0.1 to +0.3; wiki, subs and forum within 0.1
of the current small table; social 0 to +0.5.

Result: the gains are as predicted or a little above; the check on the slice missed. Files 5 to 29
give 50,756 pages, 30,469,666 words, mostly tinhte.vn and voz.vn, then viblo.asia; the model now
sees 468,270,670 tokens and keeps 591,048 words. ASCII-only words are 21.10% of the tech data
against 16.16% of forum-1, 1.3 times, not the predicted 2: unmarked Vietnamese syllables (`anh`,
`em`, `ban`) count as ASCII too, so the measure is coarse. The small table (22,650,864 bytes, both)
keeps 40,736 words instead of 39,629.

| Set | small, current | small, with tech |
|---|---|---|
| wiki | 96.08% | 96.05% |
| subs | 95.75% | 95.73% |
| forum | 93.25% | 93.25% |
| social | 82.56% | 83.11% |
| chat alone | 89.92% | 90.53% |
| chat + personal (1000) | 92.59% | 92.90% |

The chat set has 2,595 sentences, 29,249 words, rebuilt in RAM and deleted after the run. Chat
gains 0.61 alone and 0.31 with the personal dictionary, social 0.55; edited prose moves by at most
0.03. The tables are built with the tech slice from now on.

Prediction for the large table with the tech slice (`--bytes 130958840`, against 97.21%, 96.60%,
94.23% and the large table's chat figures in the same run): wiki, subs and forum within 0.1; chat
alone +0.2 to +0.6.

Result: edited prose as predicted, chat above the range, so the prediction missed on the high side.
The large table with the tech slice is 130,958,808 bytes, 4,209,188 bigrams and 14,610,839 trigrams.

| Set | large, current | large, with tech |
|---|---|---|
| wiki | 97.21% | 97.15% |
| subs | 96.60% | 96.58% |
| forum | 94.23% | 94.31% |
| social | 83.42% | 84.20% |
| chat alone | 89.84% | 90.65% |
| chat + personal (1000) | 92.23% | 92.76% |

Same chat set as the small-table run. Chat gains 0.81 alone and 0.53 with the personal dictionary,
more than in the small table; why is not measured, one guess is that the small table has less room
for the tech n-grams.

## 2026-10-17 · Forum pages from every FineWeb-2 file

Question: the forum corpus reads FineWeb-2 files 1 to 4. Do forum pages from files 5 to 29 help
chat, and do they cost edited prose? Setup: technology hosts now leave the forum corpus
(`forum_host` drops `TECH_HOSTS`), so a page is counted once; `research.fetch_fineweb forum` for
files 1 to 29 and `tech` for files 1 to 4 (files 5 to 29 as before; file 0 stays out, it holds the
`web` test set); `research.train MODEL wiki subs forum tech`; small and large tables at the same
byte sizes, scored against the tables from "A technology-forum slice" on the frozen wiki, subs and
forum files, the social set and chat (rebuilt in RAM, `research.personal` 5-fold, weights 0 and
1000, deleted after). As a check that the change took, the forum word count and the model's token
count and vocabulary against that entry's.

Prediction: forum words at least 5 times the current, about 168 million; tokens and vocabulary
both up. Small table: chat alone and chat with the personal dictionary 0 to +0.3; forum +0.1 to +0.5; wiki
and subs -0.2 to 0; social 0 to +0.5. Large table: chat alone 0 to +0.4, forum +0.2 to +0.6, wiki
and subs -0.2 to 0.

Setup change before any table was scored: the model has 1,343,270,620 tokens and 783,052 words, and
its table vocabulary is 97,236 words, more than the 65,536 a table holds; 75,982 of them are marked
spellings, against 28,418 in the tech-slice model. Both thresholds are scaled with the token count
(2.87 times): `research.prune --min-candidate 15 --min-plain 3000` instead of the defaults 5 and
1000. The prediction above stands.

Result: missed. Forum words are about 1.04 billion, 6 times as before, and the check passed; the
scores did not move as predicted. Same run, chat set of 2,604 sentences:

| Set | small, tech slice → all forums | large, tech slice → all forums |
|---|---|---|
| wiki | 96.05% → 95.10% | 97.15% → 96.61% |
| subs | 95.73% → 95.41% | 96.58% → 96.32% |
| forum | 93.25% → 93.21% | 94.31% → 94.88% |
| social | 83.11% → 83.97% | 84.20% → 85.67% |
| chat alone | 90.56% → 90.19% | 90.67% → 90.78% |
| chat + personal (1000) | 92.90% → 92.49% | 92.74% → 92.73% |

Forum text is now three quarters of the tokens, and wiki loses up to 0.95 while chat does not gain:
chat resembles the technology slice more than general forums. The raised thresholds are a second
change in the same run and are not separated from the data. The extra forum files are not used.

Prediction for the tables rebuilt with the new filter (forum files 1 to 4 without the technology
hosts, tech files 1 to 29, default thresholds), against the tech-slice tables: every set within 0.1.

Result: as predicted; every set within 0.05. The model has 470,558,538 tokens and 592,158 words,
the tables keep 40,801 words. Same run as above:

| Set | small, tech slice → rebuilt | large, tech slice → rebuilt |
|---|---|---|
| wiki | 96.05% → 96.03% | 97.15% → 97.15% |
| subs | 95.73% → 95.73% | 96.58% → 96.59% |
| forum | 93.25% → 93.26% | 94.31% → 94.30% |
| social | 83.11% → 83.13% | 84.20% → 84.23% |
| chat alone | 90.56% → 90.61% | 90.67% → 90.65% |
| chat + personal (1000) | 92.90% → 92.91% | 92.74% → 92.78% |

These rebuilt tables are the ones `docs/TABLES.md` describes from now on.

## 2026-10-19 · A personal dictionary from years of messages

Question: the user's own Messenger messages are now available, about 2.2 million words from 2011 to
2026. How much does a personal dictionary learned from them help, and do old messages, written when
habits were different, still help or start to hurt? Setup: the user's own messages only, kept when
they have at least 3 words and at least 60% marked words (1.63 million words before the test year);
held in RAM and deleted after the run. The test is the last year of messages (4,918 messages,
33,973 words); the dictionary learns from the 1, 3 or 5 years before it (64,133, 366,370 and 766,954
words) or from everything before it (1,626,109 words). `research.personal TABLE TEST 0 100 300 1000
--learn FILE`, small table. As a check that the windows differ, the word counts above; weight 0 must
score the same for every window.

Prediction: weight 0 89 to 92%. One year at weight 1000: +2 to +4 points. Three years against one,
best weight for each: +0.3 to +1.0. Five against three: -0.2 to +0.3. Everything against five years:
-0.3 to +0.2, so old messages neither help nor hurt much. The best weight falls as the dictionary
grows: with everything, 100 or 300 beats 1000.

Second test, written before the first one's numbers were read: the user's own Facebook posts (on
their profile and on other pages; comments are not in the export), same filter, all years: 2,697
posts, 113,072 words. The dictionary learns from all messages before the message test year
(`--learn` with the everything window), at weights 0, 100, 300 and 1000. Posts are text written for
others to read, closer to web and social content than messages.

Prediction: weight 0 90 to 94%, above chat since posts are longer and more edited; the dictionary
learned from messages +1 to +3 points at its best weight, less than on messages, since posts are a
different register.

Result, messages: the base missed low and every gain missed high; old messages help. Weight 0 scores
83.90% for every window, as it must (33,387 words: the 33,973 above count whitespace-separated tokens, including numbers and symbols).

| Learned from | Weight 100 / 300 / 1000 |
|---|---|
| nothing | 83.90% |
| 1 year | 87.33% / 88.07% / 88.88% |
| 3 years | 90.11% / 90.85% / 91.20% |
| 5 years | 91.12% / 91.59% / 91.72% |
| everything | 91.98% / 92.22% / 92.14% |

One year adds 4.98 points (predicted 2 to 4); three against one +2.32 (predicted 0.3 to 1.0); five
against three +0.52 (predicted -0.2 to +0.3); everything against five +0.50 (predicted -0.3 to
+0.2). Messages ten years old still add to the dictionary instead of misleading it, so the
dictionary keeps all history. The base is 6.7 points below the chat set from Claude Code sessions
(90.61%): Messenger text is harder for the table. Weight 300 beats 1000 only with everything, by
0.08, as predicted.

Result, posts: weight 0 94.34% (105,157 words), a little above the predicted 90 to 94%. The
dictionary from messages adds 1.36 at weight 100 (95.70%), 1.16 at 300 and 0.78 at 1000, inside the
predicted +1 to +3. For posts the best weight is lower than for messages. Some posts may also have
been pasted into messages, which would inflate this gain; not checked.

The crate's weight stays 1000 for now. With a dictionary of years of text, 300 is as good on
messages and better on posts; a weight that falls as the dictionary grows is the next thing to
measure. The messages and posts were deleted from RAM after the run.

## 2026-10-19 · A personal weight that falls as the dictionary grows

Question: weight 1000 was chosen on a dictionary of about 12,000 words; with 1.6 million, 300 did
better on messages and 100 on posts. What weight is best at each size, and does one rule fit them
all? Setup: the same messages and posts, rebuilt in RAM from the export and deleted after the run;
small table (`v2u`, total 534,537,603 tokens); `research.personal TABLE TEST WEIGHTS --learn FILE`.
Message test, last year. Learned from: one year at 10%, 25% and 100% (`--fractions`), three years,
five years, everything, at weights 100, 200, 300, 500, 1000, 2000, 3000 and 10000. Posts, learned
from everything, at 30, 50, 100, 200 and 300. The rule to test: weight = min(1000, T / n), with T
the table's total and n the tokens learned, so that the dictionary never outweighs the table.

Prediction: best weight 1000 to 3000 for one year and its fractions; 1000 to 2000 for three years;
500 to 1000 for five; 200 to 500 for everything; 30 to 100 for posts. The rule scores within 0.1
points of the best weight tried on every message window; on posts it is 0.1 to 0.5 below the best,
since posts are a different register from what it learned.

Result: the falling weight held, the small end missed high. Message test, small table:

| Learned from (words) | Best weight tried | Its score / weight 1000 |
|---|---|---|
| 1 year at 10% (about 6,400) | 10000 | 86.05% / 85.40% |
| 1 year at 25% (about 16,000) | 10000 | 87.19% / 86.62% |
| 1 year (64,133) | 10000, 3000 within 0.01 | 89.37% / 88.88% |
| 3 years (366,370) | 1000 | 91.20% / 91.20% |
| 5 years (766,954) | 1000, 500 within 0.02 | 91.72% / 91.72% |
| everything (1,626,109) | 500, 300 within 0.02 | 92.24% / 92.14% |
| posts, from everything | 100, 30 and 50 within 0.03 | 95.70% / not run |

Three years, five years, everything and posts fall inside their predicted ranges; one year and its
fractions want 10000, not 1000 to 3000. From three years up, the best weight times the words learned
is 3.7 to 8.1 × 10^8, close to the table's total, so the T / n part of the rule fits. Its cap of
1000 does not: it costs 0.5 to 0.65 points on the one-year windows. The chat set from Claude Code
sessions disagrees at the small end ("Tuning the personal dictionary weight": 1000 best, 3000 -0.05
to -0.08, 10000 -0.4). The cap becomes 3000 as a compromise between the two, chosen after seeing
these numbers, so it needs the run below: `auto` in `research.personal` is min(3000, T / n).

Prediction for `auto`: on the message windows from three years up, within 0.1 of the best weight
tried; on one year and its fractions, within 0.05 of weight 3000, so 0.3 to 0.7 above 1000; posts
0.1 to 0.3 below 95.70%. On the chat set from Claude Code sessions (rebuilt in RAM, 5-fold, deleted
after), `auto` within 0.1 below weight 1000.

Speed prediction, written before timing: the weight is now one division per lookup instead of a
constant. `personal_eval` on the frozen wiki runs (`research.crosscheck --lines`), small table,
`main` against this branch, release builds, alternately twice: p99 per syllable with the personal
dictionary differs by less than 10%, within the run-to-run spread.

Result: as predicted on messages and posts; chat missed high. Small table:

| Test, learned from | weight 1000 | `auto` |
|---|---|---|
| messages, 1 year at 10% / 25% / 100% | 85.40% / 86.62% / 88.88% | 85.83% / 86.97% / 89.36% |
| messages, 3 / 5 years | 91.20% / 91.72% | 91.21% / 91.72% |
| messages, everything | 92.14% | 92.22% |
| posts, everything | 95.12% | 95.51% |
| chat, 5-fold (2,750 sentences) | 93.10% | 93.32% |

`auto` equals weight 3000 on the one-year windows (0.35 to 0.48 over 1000), is within 0.02 of the
best weight tried from three years up, and 0.19 below the best on posts. On chat it gains 0.22
instead of losing up to 0.1: the chat set has grown to 2,750 sentences and now agrees with the
messages at the small end. The crate gives the same: `personal_eval` on the chat set (one message
more, 30,834 words) scores 93.32%, as `research.personal ... auto` does on the same file.

Speed, as predicted. Frozen wiki runs, 73,604 syllables, small table, load average 6 to 11 (a
ceiling, not a typical value), p99 per syllable with the personal dictionary: `main` 2.05 and 1.78
ms, this branch 1.87 and 1.99 ms; the difference is inside the spread between rounds. On wiki the
dictionary learned from the other folds scores 96.06% at 1000 and 96.01% at `auto` (3000 there).
The messages, posts and chat set were deleted from RAM after the runs.

## 2026-11-02 · Two readings on mixed Vietnamese and English text

Question: chat in Vietnamese with English words is what makes an input method change `is` into `í`.
On text that dense in English, how many of those words does the small table take back, and how many
Vietnamese words does it break? The 0.99 threshold fixed 138 of 223, 21 of 54, 36 of 98 and 73 of 141
known words and broke none on ordinary text ("Marked words and two readings"), on an older table.

Setup: the small table rebuilt from the recipe in `TABLES.md`. Text: the two reference columns
`chat_lazy` and `synthetic_lazy` of Vikey (github.com/tonyminibot/Vikey, GPL-3), read as data from
outside this repository and not copied into it; none of its code is run. They are the sentences its
author tunes against, so they favour it. Their own output column is 99.81% and 99.92% by whitespace
words, self-published and not reproduced. `research.mixed_readings` types each word in Telex with a
tone at a random place through Ngó Sen's core at default settings (auto-restore on) and
`crates/timsen/examples/mixed_eval` lets the table choose between the core's reading and the raw keys.
Scored lower-cased, by words between punctuation, ignoring tone placement, so the scale is close to
but not the same as the whitespace-word figures 97.63% and 96.17% measured for the core on the same
sentences. A word that only lost a doubled letter (`issue` → `isue`) is the core's bug and is
counted apart; `--core-fixed` scores the text as if the core had fixed it. Personal dictionary off.

Checks: a threshold of 2 never switches, so it must score the core alone, within 0.2 points of the
figures above. The rebuilt table must score within 0.02 of 96.03% on wiki. `readings_eval` runs on
the same text and on wiki, for a figure comparable with the old ones.

Prediction, small table at 0.99. Other changes known to the table: 85 to 95% (common English words),
against 62 to 69% on ordinary text. Of those, 30 to 60% fixed on chat, 40 to 70% on synthetic.
Broken: unlike ordinary text not zero, since a Vietnamese word's keys are often an English word (`có`
as `cos`): 1 to 5 on chat, 5 to 30 on synthetic. Doubled letters: 50 to 80% known, 30 to 60% of those
fixed. Right: chat 98.2 to 98.8%, synthetic 97.2 to 98.2%, and +0.3 to +0.6 more with `--core-fixed`,
so not reaching 99.81% and 99.92%. At 0.9, 10 to 25% more fixes and up to 3 times the breaks.

Result: most held; doubled letters missed low and breaks at 0.9 missed high. Both checks passed: the
rebuilt table has the documented 40,801 words and scores 96.03% on wiki, and a threshold of 2 gives
97.61% and 96.19% against 97.63% and 96.17% by whitespace words. `--core-fixed` at that threshold
gives 98.43% and 96.87%.

| | chat (20,676 words) | synthetic (87,038 words) |
|---|---|---|
| Core alone | 97.61% | 96.19% |
| Doubled letter lost (known to the table) | 169 (103) | 589 (274) |
| Other change (known) | 323 (293) | 2,717 (2,517) |
| 0.5: other fixed / doubled fixed / broken / right | 259 / 14 / 12 / 98.87% | 2,311 / 28 / 18 / 98.86% |
| 0.9 | 216 / 11 / 9 / 98.67% | 1,910 / 13 / 13 / 98.39% |
| 0.99 | 182 / 7 / 1 / 98.52% | 1,633 / 7 / 5 / 98.07% |
| 0.999 | 145 / 4 / 0 / 98.33% | 1,378 / 4 / 3 / 97.78% |
| 0.99, doubled letters fixed in the core | 182 / - / 1 / 99.30% | 1,631 / - / 5 / 98.74% |
| 0.5, doubled letters fixed in the core | 259 / - / 12 / 99.62% | 2,310 / - / 18 / 99.50% |

Against the prediction, at 0.99: known other changes 91% and 93% (held). Fixed of those known, 62%
on chat (just above 30 to 60%) and 65% on synthetic (held). Broken 1 and 5 (held). Right 98.52% and
98.07% (held), and neither reaches the published 99.81% and 99.92%, on a slightly different scale.
Doubled letters: 61% known on chat (held), 47% on synthetic (below 50 to 80%), and only 7% and 3% of
those known fixed, far below 30 to 60%. One guess, not measured: the core's misspelling (`sory`)
scores as `<unk>`, whose pooled count is large, so the real word rarely wins with confidence. The
table is no substitute for fixing this in the core, which gains 0.78 and 0.67 points at 0.99, above
the predicted 0.3 to 0.6. At 0.9, fixes rise 19% and 17% (held); breaks 9 times on chat (missed, up
to 3 times) and 2.6 times on synthetic.

Broken at 0.99: `lát` → `last` once; `mã` → `max` twice, `bú` → `bus`, `lơ` → `low`, `sẽ` → `sex`
once each. Rare, but `sẽ` → `sex` would embarrass, so a stop list or suggestion-only for such words
needs thought before any switch ships. Most common still wrong: `is` → `í` (214 on synthetic, 7 on
chat), `this` → `thí`, `now` → `nơ`, `too` → `tô`, `there` → `thể`.

`readings_eval`, bare engine with no auto-restore, 0.99, comparable with the older entry: wiki fixes
151 of 225 known and breaks 0 on this table (138 of 223 on the older one); chat 242 of 508, broken
0; synthetic 1,719 of 3,189, broken 5. So dense English does not lower the share much at 0.99, but
synthetic is the first text where 0.99 breaks words.

Not measured: a real app, the personal dictionary, the time a switch takes, or how a change to an
already committed word looks to the user. The sentences favour Vikey; they are not typical chat.

## 2026-11-15 · Mixed text through the fixed core

Question: Ngó Sen's core now keeps the doubled letter of English words it knows (ngosen/ngosen#534),
so `issue` no longer comes out as `isue`. The entry above could only simulate that with
`--core-fixed`. With the real core, how right is mixed text, and what is still left for the table?

Setup: as above, with the same table, threshold and sentence files (Vikey commit 6b29780151, the
same byte sizes as on 2026-11-02). The core is ngosen/ngosen at 05e60eaf, which also carries about
250 other changes since the last run, built with its test fakes and the English word list they load.

Checks: the old core's driver, kept from the last run, must again give 97.61% and 96.19% at a
threshold of 2, so the setup is the same. The new driver must keep `issue`, `sorry` and `coffee`,
which the old one turns into `isue`, `sory` and `cofee` (seen before this prediction).

Prediction. Core alone (threshold 2): chat 98.2 to 98.6%, synthetic 96.6 to 97.0%, near the
simulated 98.43% and 96.87%; the core's own count, 493 to 339 wrong words on chat, points the same
way. Doubled letters still lost: at most 25 on chat and 40 on synthetic (the core counts 15 and 24).
Other changes: within 10% of 323 and 2,717. At 0.99: right 99.0 to 99.4% on chat and 98.5 to 98.9%
on synthetic, within 0.3 of the simulated 99.30% and 98.74%; broken at most 3 and 8, and `sẽ` →
`sex` still among them, since the table and the core's reading of `sẽ` did not change.

Result: every part held, and the real fix scores what the simulation did. Checks passed: the old
driver gives 97.61% and 96.19% at a threshold of 2 again, on the same 20,676 and 87,038 words, and
the table still scores 96.03% on wiki.

| | chat | synthetic |
|---|---|---|
| Core alone, old core / simulated fix / fixed core | 97.61 / 98.43 / 98.36% | 96.19 / 96.87 / 96.87% |
| Doubled letter still lost (known to the table) | 15 (14) | 24 (21) |
| Other change (known) | 322 (293) | 2,693 (2,515) |
| 0.5: other fixed / broken / right | 259 / 12 / 99.58% | 2,310 / 18 / 99.51% |
| 0.9 | 215 / 9 / 99.38% | 1,904 / 13 / 99.04% |
| 0.99 | 182 / 1 / 99.24% | 1,631 / 5 / 98.74% |
| 0.999 | 145 / 0 / 99.06% | 1,376 / 3 / 98.45% |

The core's other changes since the last run move nothing here: other changes fall by 1 and 24 and
the table fixes the same words. Breaks at 0.99 are the same six words as before, `sẽ` → `sex`
among them. What is left is mostly English words whose keys spell a Vietnamese word: `is` → `í`
(215 on synthetic), `this` → `thí`, `now` → `nơ`, `too` → `tô`, `there` → `thể`, `has` → `há`, and
`off` → `of`, which the core keeps on purpose. The doubled letters still lost are names and words
outside the core's list (`messi` → `mesi`).

## 2026-11-15 · Near certainty before switching to a crude word

Question: at 0.99 the table changed `sẽ` into `sex` once on synthetic. Such a break costs far more
than leaving an English word as the core read it. Can crude raw readings require near certainty,
and what does it cost?

Setup: as the entry above, fixed core. `Choices::takes_raw` switches to the raw reading when it ranks
first with the caller's threshold, or with `SENSITIVE_CONFIDENCE` (0.9999) for `ass`, `piss`, `sex`
and `tits`. These are the crude words, of about 60 checked, that the core at default settings turns
into a Vietnamese word (`sẽ`, `tít`) or a shorter one (`as`, `pis`); `lust` → `lút` is left out as
not crude. `mixed_eval` now decides through `takes_raw`.

Seen before this prediction, from a one-off probe of the readings: `sex` was the raw reading of 108
words on chat and 241 on synthetic. It ranked first 6 times on chat (confidence 0.667 once, 0.963
five times) and 5 on synthetic (0.963 four times, 0.9988 once), all of them meant as `sẽ`. The two
words meant as `sex`, both on synthetic, ranked `sẽ` first, so the table never fixed them.

Prediction: broken words fall by exactly those counts, 6 and 5 at 0.5, 5 and 5 at 0.9, 0 and 1 at 0.99, 0
and 0 at 0.999, unless `ass`, `piss` or `tits` also occur, which the sentences may not hold. Fixed
English words unchanged at every threshold, since no word meant as one of the four was fixed.

Result: held exactly. Broken words, before and after, chat then synthetic: 0.5, 12 to 6 and 18 to
13; 0.9, 9 to 4 and 13 to 8; 0.99, 1 to 1 and 5 to 4; 0.999, 0 to 0 and 3 to 3. Fixed English words
and doubled letters are the same at every threshold. Right at 0.99 stays 99.24% and 98.74%, one
word on 87,038 too few to move it; at 0.9 it rises to 99.40% and 99.05%. `ass`, `piss` and `tits`
broke nothing before, so these sentences test only `sex`. The floor is set from one break at 0.9988,
so a crude word that the table is surer of still switches; the two words meant as `sex` show it
costs nothing here, but they are too few to say what it costs elsewhere.

## 2026-11-15 · Reading the table into memory instead of mapping it

Question: Ngó Sen does not vendor `memmap2`, and a mapped table changes under the input method when
an update writes over the file in place; the new test
`an_open_table_ignores_its_file_being_rewritten_in_place` panics on the mapped version (an index out
of bounds in `table.rs`). `Table::open` now reads the whole file. What does that cost?

Setup: `cargo run --release --example open_cost TABLE RUNS` on the small table (22,650,872 bytes),
runs from `research.crosscheck` on the wiki test set (11,765 runs), built from `main` (mapped) and
from this branch (read), each run three times, alternating. The table sits in RAM (`/tmp`), so
opening never waits for a disk: a ceiling on what reading costs over mapping is the time to copy
the file, not to fetch it from an SSD, which is not measured here. The large table is not on this
machine. Intel Xeon E5-2696 v4, other jobs running (load average 1.6).

Prediction: opening takes longer when read, 5–30 ms against 1–10 ms mapped. Resident memory after
opening is at least the file size when read (≥ 22 MB) and lower when mapped, since only the checked
sections are touched; after typing every run the two end within a few MB of each other, because the
runs touch most of the table. Later keys: p50 and p99 the same within run-to-run spread. The first
key is no slower when read. The checksum (guessed words) is the same for both builds.

Result: opening missed both ranges, and memory ends the same. Three runs each, mapped then read:
- open: 28.3, 30.4, 26.8 ms mapped; 39.2, 43.8, 39.5 ms read, about 12 ms more;
- resident after opening: 23.0 MB mapped, 28.5–28.7 MB read; after typing every run 31.3–31.4
  against 31.3–31.5, the same;
- later keys (73,603): p50 0.063–0.064 ms and p99 0.635–0.654 ms in both, within the spread;
- first key 0.007–0.010 ms in both; checksum 469,427 guessed words in both.

The mapped table was never cheap to open: checking the sections at open already reads most of the
file, so 23 MB of it was resident before any key. Reading it costs about 12 ms once, off the key
path, and about 6 MB more until typing has touched the rest. Load average rose to 3.6 during the
runs, so the opening times are ceilings.

## 2026-11-15 · The crate inside Ngó Sen's Rust core

Question: can Ngó Sen's typing core (`bamboo-rs`) take the crate as a plain Rust dependency, built
the way Ngó Sen builds itself (vendored crates, `--offline --locked`, its release profile with
`panic = "abort"` and LTO), and call `Table::restore` when a word ends, without breaking its tests?

Setup: a copy of Ngó Sen at commit 05e60eaf in RAM, never pushed. The crate comes from this
repository at ebf8b12 as a git dependency of `bamboo-rs`, vendored with `cargo vendor` next to Ngó
Sen's own crates. The engine gets an optional shared `Table` and keeps the words of the run; every
commit passes through `commit_preedit_and_reset`, which calls `restore` on the run and keeps the
result without showing it, so typing does not change. A new core test types `toi go phim` with
spaces on the fixture table and reads the restored run. Built with
`cmake -DNGOSEN_CORE_ONLY=ON -DBUILD_TESTING=ON -DCMAKE_BUILD_TYPE=Release`, then `ctest` and
`cargo test --release --offline --locked` in `bamboo-rs`; local cargo 1.99 (Rust 1.88 is checked by
the crate's own CI job). Unchanged Ngó Sen, built the same way: 19 of 19 `ctest` tests and 124
cargo tests pass, static library 45,357,324 bytes.

Prediction: `cargo vendor` adds one directory, the crate, which has no dependencies, and changes no
other vendored crate. The build passes offline and locked with no duplicate symbols, since there is
one static library. 19 of 19 and 125 tests pass, the new one restoring `tôi gõ phím`. The static
library grows by less than 1 MB.

Result: held.
- `cargo vendor --no-delete` added `vendor/timsen` and nothing else (`diff -rq` against the vendor
  tree before). `Cargo.lock` gained the crate only. `.cargo/config.toml` needs one more stanza that
  replaces the git source with the vendored one.
- The CMake build passed offline and locked, and the C++ core tests linked against the library: no
  duplicate symbols. `nm` shows the crate's symbols in it.
- 19 of 19 `ctest` tests and 125 of 125 cargo tests pass, including the new one
  (`word_ends_restore_the_run_through_timsen`).
- The static library is 45,925,874 bytes, 568,550 more.

Found on the way:
- Every commit, at a space, a word-break symbol, a macro or a reset, goes through
  `commit_preedit_and_reset` (`src/engine/mod.rs:921`), so the crate is called from one place.
- `reset` is how a focus change or a cursor move reaches the engine; it commits nothing, which is
  where a run must end. This proof never ends a run; the word-end contract does.
- The vendored crate lacks `tests/fixtures/tiny.timsen` and `tiny.runs`; why was not checked (the
  table is tracked through a `.gitignore` exception, the runs file is not ignored at all). Ngó Sen
  does not run the crate's tests, so this costs nothing there; the proof copied the table next to
  its test.
- Source for Ngó Sen: this repository as a git dependency pinned to a commit, vendored with
  `cargo vendor`. Others can build it only once this repository is public.

## 2026-11-15 · Sharing the table, cost per key

Question: `Typing` and `Personal` can now share the table (and `Typing` the dictionary) through
`Arc`, so an input method can keep them in a field with no lifetime. Every lookup now passes
through one more match, borrowed or shared. Does a key get slower?

Setup: `open_cost` as in "Reading the table into memory instead of mapping it" (small table, the
same frozen wiki runs, 73,603 later keys), built from `main` and from this branch, three runs each,
alternating. Both builds borrow the table, the path every caller took before, so this measures the
cost the extra match adds to existing callers.

Prediction: p50 and p99 per key the same within the run-to-run spread of that entry (p99
0.635–0.654 ms); the checksum the same, 469,427.

Result: the same within today's spread, but not within the earlier one, since the machine was busier
(load average 4.7 against 1.6–3.6). Three runs each, `main` then this branch:
- p99: 0.681, 0.689, 0.629 ms against 0.703, 0.665, 0.671 ms;
- p50: 0.069, 0.069, 0.062 ms against 0.070, 0.066, 0.066 ms;
- checksum 469,427 in all six; the two binaries differ.

The ranges overlap (0.629–0.689 and 0.665–0.703), so no cost shows at this precision; a cost of a
few percent would not show either.

A review pointed out that both builds borrowed the table, so the shared path Ngó Sen will use was
not timed. Second run, on this branch only: `open_cost TABLE RUNS HOLD` with each run holding the
table borrowed, through an `Arc` (`Typing::shared`), or with an empty personal dictionary on top,
borrowed (`Typing::with_personal`) or shared (`Typing::with_shared_personal`); three rounds, the four
in turn.

Prediction: `shared` within the spread of `borrowed`, and `shared-personal` within the spread of
`personal`, since an `Arc` is read through one pointer as a borrow is. The personal paths are slower
than the table paths, since each lookup also checks the learned counts. The checksum is 469,427 for
the table paths; with an empty dictionary the guesses are the same, so the personal paths give it
too.

Result: held for the table, not clearly for the dictionary. Load average rose to 7.8. p99 in ms,
rounds 1–3:
- `borrowed` 0.668, 0.661, 0.689; `shared` 0.659, 0.683, 0.678: the same.
- `personal` 0.950, 0.942, 0.943; `shared-personal` 0.968, 1.045, 0.951. Slower in all three rounds,
  and p50 too (0.089–0.091 against 0.092–0.095), so a cost of about 2% may be real; the 1.045 round
  also had one key at 115.7 ms, a stall this run cannot tell from the busy machine.
- checksum 469,427 for all twelve; the personal paths are about 40% slower per key than the table
  alone even when empty.

So sharing costs nothing measurable on the table path and at most a few percent on the dictionary
path, well inside the 3 ms budget; a quiet machine is needed to settle the 2%.

## 2026-11-15 · Latency, memory and the run cap

Question: what does Đoán dấu cost an input method, each part on its own, and how long may a run get
before a key at word end passes the 3 ms budget? The answer sets the run cap.

Setup: `examples/latency.rs TABLE RUNS LEARNED DIR 50 200`, release build, Xeon E5-2696 v4.
- RUNS: the frozen wiki runs of "Reading the table into memory instead of mapping it" (73,604
  syllables, sha256 prefix 81114aca05af2a5e), joined into runs of exactly 50 and 200 syllables:
  73,600 keys each.
- LEARNED: the subs and forum-1..4 test sets, 10,747 lines and 193,263 words with marks (prefix
  292eb5930e969b65), learned into a personal dictionary kept in a file, saved and loaded again.
- A key is what Ngó Sen does when a word ends: `Run::push`, `Run::change(Reach::Run)` and
  `Run::apply`, on a run that reads the dictionary's snapshot.
- Small table (22,650,872 bytes) and large table (`research.prune --bytes 130958840 --min-plain
  1000` from the stored model).
- Memory from `/proc/self/status`: resident after opening and after typing; the peak while a second
  copy of the table is opened in place of the first, as on an update, with the peak reset first.

Prediction, written before any run:
- open: small 30–60 ms, large 150–400 ms;
- personal file 2–6 MB; save 50–300 ms, load 150–600 ms;
- p99 per key, small table: 0.8–2.0 ms at 50, 1.2–3.0 ms at 200; large table: 1.0–2.5 ms at 50,
  1.5–3.5 ms at 200, so the large table at 200 may pass the budget; the last tenth of each run is
  slower than the whole at 200, since each key spells and compares the whole run;
- resident after typing: small 30–60 MB, large 140–200 MB; the reload peak about one table file
  above that;
- the cap: the longest length tried whose last-tenth p99 stays under 3 ms on both tables, expected
  200.

Added after the first two rounds, before running it: since the key cost barely grew from 50 to
200, a third run on the large table at 1,000 and 2,000 syllables (73,000 and 72,000 keys) tells
whether the cap could be longer. Prediction: last-tenth p99 2.3–3.0 ms at 1,000 and 2.4–3.3 ms at
2,000, since each key spells, copies and compares the whole run.

Result: within the 3 ms budget everywhere, but the prediction missed in four places. Two rounds,
small then large in turn; load average 3.9–8.2 throughout, with a backup (`restic`, about 1.2 of the
44 hardware threads) running and, in round 1, this session's own builds; so these are ceilings.
An earlier round was thrown away: its checksum counted letters, which marks do not change, so runs
of 50 and of 200 gave the same number; it is now an FNV hash of the shown text, which differs
between lengths and repeats exactly across rounds. The reload peak in that round was also read
before the dictionary was reopened.

| | small | large |
|---|---|---|
| open | 42.6, 39.7 ms | 175.1, 149.4 ms |
| resident after opening | 25.7 MiB | 141.6–141.7 MiB |
| personal file (193,263 words) | 5.2 MB; save 191, 201 ms; load 728, 837 ms | 5.2 MB; save 195, 167 ms; load 711, 700 ms |
| p99 per key, runs of 50 | 2.008, 2.184 ms | 2.417, 2.246 ms |
| p99 per key, runs of 200 | 2.057, 2.048 ms | 2.488, 2.366 ms |
| last-tenth p99, runs of 200 | 2.010, 2.013 ms | 2.441, 2.279 ms |
| resident after typing | 59.3, 60.1 MiB | 175.7, 176.1 MiB |
| reopening; peak during it | 33.1, 28.0 ms; 91.3, 90.1 MiB | 167.3, 159.3 ms; 320.7, 322.8 MiB |

Against the prediction:
- open: as predicted for the small table; the large one opened in 149.4 ms once, just under the
  150–400 range;
- the personal file: size and save as predicted; loading took 700–837 ms against 150–600, a miss.
  It is off the key path, and Đoán dấu can run on the table alone until it is loaded;
- p99 per key: the small table at 50 came out at 2.0–2.2 ms against 0.8–2.0, a miss on the high
  side; the other three were in range, all under 3 ms;
- the last tenth of a run of 200 was slower than the whole at p50 (0.327–0.401 against 0.295–0.361
  ms) but not at p99, which it was predicted to be: the slow keys come from candidate lists and the
  dictionary, not from the run's length;
- resident after typing: the table gives MiB (the example read kB as KiB), while the prediction was
  in MB. In MB the small table took 62.2 and 63.0, over 30–60 in both rounds, a miss; the large one
  took 184.2 and 184.7, in range. The reload peak is one table and one dictionary above that (about
  30 MiB small, 145 MiB large), as predicted;
- the slowest key was 6.4–12.3 ms in every series: rare (p99 is under 2.5 ms), but over the budget.
  This run cannot tell such stalls from the busy machine.

Runs of 1,000 and 2,000 on the large table, load 7.7–9.3: last-tenth p99 2.494 and 2.698 ms, both in
the predicted ranges; p50 of the last tenth grows from 0.401 ms at 200 to 0.583 and 0.817 ms, about
0.2 ms per 1,000 syllables.

The cap: the rule in the prediction picks 200 from the lengths it named, and the later run shows the
budget would hold even at 2,000. `MAX_RUN` is 200 all the same: no run of the wiki test set is longer
than 61 syllables (p99 27, p99.9 40, `awk '{print NF}'` over the frozen runs), so the cap is almost
never reached, and at 200 the run's own length adds about 0.04 ms to a key, leaving the margin to a
slower machine.

Tests for the cap, predicted before running (`cargo test --no-fail-fast --lib --test run_props`,
one defect at a time): one syllable of context instead of two, 3 red; backspace reaching the
context, 2; the context not skipped in the guess, 4. The first run gave 1, 3 and 4: the two unit
tests could not tell one syllable of context from two on the fixture table, and the property test
asked for a second run even when the text was exactly 200 syllables long, which shrinking found.
With the unit tests checking the context itself and the text at least 201 syllables, the run gave
3, 2 and 4.

### Words read two ways

A review pointed out that every key above came from `Run::push`: a word pushed with two readings
(`Run::push_either`, `tét` or `test`) makes each later key in the run also ask `Typing::choices`,
a backward pass from that word to the end of the run, so its cost grows with the run. Setup as
above with LENGTH `50x` and `200x`: one word in 20 pushed with a second reading (the word plus `s`),
large table first. The example now gives memory in MB, as the prediction was written.

Prediction, before running: this path passes the budget. p99 per key 3–8 ms at 50 and 10–40 ms at
200, the last tenth of a run the slowest.

Result: a miss, far over the predicted range. On the large table, load 7.6–9.3, runs of 50 gave
p50 8.1, p95 23.3, p99 30.6 and max 50.3 ms over 73,600 keys; runs of 200 did not finish in ten
minutes and were stopped. The prediction took the backward pass to cost about as much as a key's
forward step; it costs ten times as much, and every key after the first word read two ways pays
for it back to that word. Most of the `+s` readings are not words the table knows, so this was the
pass alone, not a real choice.

### Words read two ways, decided in a window

The fix: a word read two ways is weighed on each key only while it is among the last four
syllables (`WINDOW` in `run.rs`); when the next word pushes it out, its reading is decided once
and kept, and backspace back into the window weighs it again. A key then pays for at most four
syllables of backward pass whatever the run's length.

The readings are now real: the word's two likeliest spellings alone (`Typing::choices` on the word
by itself, for instance `gõ` and `gỗ`), both words the table knows, so the context really decides.
Words with one spelling are pushed as usual. The example also counts, for each such word, whether
the run ends with the reading that weighing the whole run at its end gives (`Typing::choices` over
the whole run on a parallel `Typing`), at raw confidence 0.99 and 0.5.

Prediction, before running, for `50x` and `200x` on both tables:
- p99 per key 2.5–4.0 ms on the large table, 2.0–3.5 ms on the small one, and no higher at 200
  than at 50 (within 0.3 ms);
- agreement with the whole run at least 99% at 0.99 and 98% at 0.5; the raw reading kept at least
  once at 0.5, or the count shows nothing;
- the instrument: a build with `WINDOW` 1 agrees less, by at least half a point at 0.5 on the
  large table.

Result: in range everywhere except the last tenth of runs of 50, which went over the budget. Load
2.5–5.2, so these are ceilings again.

| | small | large |
|---|---|---|
| p99 per key, runs of 50 | 2.563 ms | 3.317 ms |
| p99 per key, runs of 200 | 2.660 ms | 3.149 ms |
| last-tenth p99, runs of 50 | 3.666 ms | 4.802 ms |
| last-tenth p99, runs of 200 | 2.447 ms | 2.919 ms |
| agree with the whole run, 0.99 (50; 200) | 4,104/4,105; 3,435/3,436 | 4,102/4,105; 3,433/3,436 |
| agree with the whole run, 0.5 (50; 200) | 4,105/4,105; 3,436/3,436 | 4,103/4,105; 3,435/3,436 |

- The cost no longer grows with the run: p99 at 200 is within 0.2 ms of p99 at 50 on both tables.
  The last tenth of a run of 50 is slower only because of where the words fall: two readings sit
  at every 20th syllable from the fourth, so three of a 50-run's last five keys weigh one in the
  window, against four of a 200-run's last twenty.
- The large table is over the 3 ms budget at p99 when words are read two ways (3.1–3.3 ms), against
  2.2–2.5 ms without them. One word in 20 with two real readings is more than typed Vietnamese
  usually holds, so this is a worst case.
- Agreement is 99.9% or more, and the raw reading was kept 524–982 times, so the count does see a
  choice. The instrument: a build with `WINDOW` 1 agrees on 3,942 of 4,105 at 0.5 (96.0%) and 4,001
  at 0.99 on the large table, runs of 50, against 4,103 and 4,102 at 4: four points lower, past the
  half point predicted. It is also cheaper (p99 2.255 ms): the window trades speed for agreement,
  and 4 keeps agreement while holding the key near 3 ms.

Tests for the window and the context, predicted before running (`cargo test --no-fail-fast --lib
--test run_props`, one defect at a time): the context guessed again (`push` in place of
`push_context`), 1 red; no window (every word weighed on every key), 1; a word never decided when it
leaves the window, 1.
The run gave 1, 1 and 1, each in the named test.

## 2026-11-15 · Integration proof: the final API inside Ngó Sen's core

Question: does the crate's final API fit Ngó Sen's typing core the way step 6 meant it to, through
its word-end and private-field paths, built the way Ngó Sen builds itself? Specifically: one
`Dictionary` shared by every field, a `Run` per field on its snapshot, `Run::push` or
`push_either` at each word end, a `Change` per word end, learning at a run's end, the cap, and a
private field that never reaches the crate.

Setup: the copy of Ngó Sen at 05e60eaf from "The crate inside Ngó Sen's Rust core", in RAM, never
pushed. The crate comes from this repository at 8196fc7 (main after #60) as a git dependency of
`bamboo-rs`, vendored with `cargo vendor --no-delete`. In `bamboo-rs/src/engine/mod.rs` the proof
replaces the earlier `Table::restore` call:
- the engine holds an optional `Diacritics`: the `Arc<Mutex<Dictionary>>` all fields share, this
  field's `Run`, the words as committed, and the changes for the front end to apply. The lock is
  held only to take a typing or to learn, never while restoring;
- every commit goes through `commit_preedit_and_reset`. Each word in it is pushed, with two
  readings when the keys differ from the text and are plain letters (`tét`, `test`). A commit that
  holds anything but letters and spaces, or none at all (a reset: focus change or cursor move),
  ends the run with `change(true)`; otherwise `change(false, Reach::Run)`. Each change is applied
  and queued;
- at a run's end, or at the cap before the next word, the words typed with marks are learned and
  the rest passed as `None`; a full run goes on with `Run::next(dictionary.typing())`;
- `set_private(true)` ends the run without learning, and while private nothing reaches the crate.
Five core tests replace the earlier one, on the fixture table: a run's changes bring the field to
`tôi gõ phím`; punctuation ends a run and learns its marked words; a private field sends nothing
and drops what waited to be learned; two engines share one dictionary, so what one field learns
the next run in another restores; 201 words go on past the cap. Built with Ngó Sen's CMake path as
before (`-DNGOSEN_CORE_ONLY=ON -DBUILD_TESTING=ON -DCMAKE_BUILD_TYPE=Release`, vendored,
`--offline --locked`, release profile with `panic = "abort"`), then `ctest` and
`cargo test --release --offline --locked` in `bamboo-rs`. Saving the personal file is left out:
it runs from the owner off the key path and has its own tests here.

Prediction, before building:
- `cargo vendor` changes only `vendor/timsen`; `Cargo.lock` changes only the crate's revision; the
  crate still has no dependencies;
- the build passes offline and locked, with no duplicate symbols;
- 19 of 19 `ctest` tests and 129 of 129 cargo tests (124 of Ngó Sen's, five new) pass;
- the static library grows by less than 1.5 MB over unchanged Ngó Sen (45,357,324 bytes);
- the tests see the paths: ignoring the private flag turns 1 test red (the private one); not
  ending a run at punctuation turns 2 red (learning at punctuation, two fields sharing).

Result: held, after one fix the prediction did not foresee.
- `cargo vendor` changed only `vendor/timsen` (`diff -rq` against the tree before), and
  `Cargo.lock` only the crate's revision.
- The CMake build passed with vendored sources and `--offline`, release profile with
  `panic = "abort"`, and the C++ core tests linked against the library: no duplicate symbols.
- 19 of 19 `ctest` tests and 129 of 129 cargo tests pass (4 of Ngó Sen's ignored, as before).
- The static library is 46,234,810 bytes: 877,486 more than unchanged Ngó Sen, 308,936 more
  than with the earlier link proof.
- The tests see the paths: ignoring the private flag turned exactly the private test red; not
  ending a run at punctuation turned exactly the two predicted tests red.

Found on the way:
- A `Change` counts syllables from the start of its run, but a field knows only where the cursor
  is, and a run may begin anywhere before it. The first run of the tests applied changes at the
  wrong place. The engine now hands the front end each change with the number of words between it
  and the cursor (`Run::len` minus the change's end); the crate's API had what was needed.
- The keys of a word, as the engine holds them at the commit, end with the key that ended it
  (`test ` with its space), so no word ever took the two-readings path until they were trimmed.
  A probe (a print in the copy, removed afterwards) showed `tét`/`test`, `mở`/`mowr`, `là`/`laf`
  and `có`/`cos` pushed with two readings once trimmed, and none before. None of the five tests
  can see this: on the fixture table no raw reading wins at confidence 0.99. A test that does
  belongs with step 7, on the real table.
- Every word typed with Telex marks has keys that differ from its text, so every such word reaches
  the crate with two readings, not only English words the engine kept as typed. The confidence
  threshold and the crude-word list are what keep `có` from turning into `cos`.
- Nothing calls the new engine functions yet (the C API comes in step 7), so the library build
  warns of dead code three times. Ngó Sen's own CI, which denies warnings, would need the calls
  first.
- The patch against unchanged Ngó Sen is kept in RAM (`/tmp/ngosen-diac/linkproof/integration.patch`,
  261 changed lines), not in this repository: Ngó Sen's code goes into Ngó Sen in step 7.

Review of the proof (Codex), every finding checked against the copy and fixed there:
- a word half typed when the field turned private reached the crate at its commit and was learned;
- a reset (a cursor move) ended the run with a change counted from a cursor that had moved;
- Enter, Tab, and a symbol after a space are forwarded without a commit, so the run went on across
  them unlearned;
- a commit of several words across the cap left the full run's last word unrestored;
- a change pulled after a later commit was counted from the later cursor;
- a word typed with marks whose raw reading replaced it was learned in its interpreted form;
- a digit stayed inside a word (`toi1`) instead of splitting it and ending the run;
- the lock was held while `Run::next` scored its context.
Six tests were added, eleven in all; the copy now passes 135 of 135 cargo tests (124 + 11).

Prediction, before running, one defect at a time (`cargo test --offline --locked --no-fail-fast`):
the half-typed word not skipped, 1 red; a reset that ends with a change, 1; no end at a forwarded
key, 1; no change before the cap moves on, 1; digits kept inside words, 1; the raw reading learned
anyway, 0, since no raw reading wins on the fixture table at 0.99.

Result: as predicted, 1, 1, 1, 1, 1 and 0, each in the test named for it. The last defect is not
seen by any test, as said; it waits for a test on the real table in step 7. The full build again,
after the fixes: 19 of 19 `ctest` tests and 135 of 135 cargo tests, static library 46,232,080 bytes
(874,756 more than unchanged Ngó Sen), the same three dead-code warnings. The patch kept in RAM is
now 400 changed lines. What step 7 takes from the review: the front end applies the changes before
it forwards the key that made them, and a cursor move drops any change not yet applied.

A second review found two more, both fixed in the copy with a test that failed before the fix: a
commit holding a separator inside it (a macro `ban thich go. phim`) was scored as one run, and the
privacy skip outlived a half-typed word that `rebuild_from_text` replaced, swallowing the next
public word. Prediction, before running, one defect at a time: no end at a separator inside a
commit, 5 red (punctuation, two sentences, digits, two fields, reset); the skip not cleared on
rebuild, 1; digits kept inside a word, 1.

Result: 4, 1 and 0, two misses. The digits test did not turn red under either defect: Telex
forwards a digit typed after a word (`toi1`) instead of committing it, so that test goes through
the forwarded-key path and never reaches the splitting. A test that commits a digit inside the
text directly (`ban thich go1`, as a macro can) was added. Prediction for it: red under the digit
defect (1), and red under the separator defect too (5).

Result: 5 and 1, as predicted. The full build after both reviews: 19 of 19 `ctest` tests and 138
of 138 cargo tests (124 of Ngó Sen's, 14 new), static library 46,238,432 bytes (881,108 more than
unchanged Ngó Sen), the same three dead-code warnings; the patch kept in RAM is 453 changed lines.

A narrow review of the privacy fix found it leaked still: the skip was spent at the first commit,
so a private word reopened after it (Backspace, or the front end rebuilding it) reached the crate
and was learned, and the internal Backspace rebuild cleared the skip. Clearing it only on an empty
rebuild closed one path and left the others, so the rule changed instead: a field that has been
private stays off for good; Ngó Sen keeps one engine per field, so this lasts until the field goes
away. The cost is Đoán dấu in a field that shows a password and then turns back, which should not
learn anyway. The test for a public word after a replaced private one went, and one for a word
reopened after its commit came in.

Prediction, before running: turning back on when the field turns public, 4 red (the four privacy
tests); the private flag not checked at a commit, 4.

Result: 4 and 4, as predicted. The full build after every review: 19 of 19 `ctest` tests and 139
of 139 cargo tests (124 of Ngó Sen's, 15 new), static library 46,238,344 bytes (881,020 more than
unchanged Ngó Sen), the same three dead-code warnings; the patch kept in RAM is 464 changed lines.
The figures above for 135 and 138 tests are superseded.

## 2026-11-15 · Fixing unknown syllables in the crate, decided when a word ends

Question: "Fixing syllables the table does not know" scored a fix with the whole sentence around
the syllable. An input method decides when the word ends, with only the words before it. Is the fix
still safe and useful decided that way, at margin 4? And does the crate decide exactly as
`research.typo` does, without passing the 3 ms budget per key?

Setup:
- `research.typo --typing` scores each syllable on the run up to it, not over: no right context
  and no end of run (`Model.restore` and `local_score` take `ended=False`). Without the flag it is
  the whole-run fix of the earlier entry, unchanged.
- Small table, test sets `wiki` and `subs` as in the earlier entry, and `forum-1..4` (forum-1 to
  forum-4 joined: 6,747 lines, 160,836 words, sha256 prefix 83a922cc46cae3a0), which is not the
  earlier `forum` set, so its whole-run figures are new too. Same typo model and seed as before.
- The crate: `Typing::fix(i, ended)` mirrors `best_fix`; `Run::push` fixes the word that just
  ended when the fix wins by the margin set with `Run::fixing` (off by default, as the plan
  promises; `FIX_MARGIN` is 4), and `Run::undo_fix` takes the latest fix back for good. A word the
  personal dictionary knows is never a target.
- Crosscheck: `research.typo --write-fixes` writes every decision, both ways, on the clean runs
  and the mistyped copies of `wiki` and `subs`; `examples/fix_check.rs` recomputes each with the
  crate, on the small and the large table.
- Latency: `examples/latency.rs` as in "Latency, memory and the run cap", runs of 50 and 200, both
  tables; every push may now fix.

Prediction, written before any run:
- whole run, small table, margin 4: `wiki` and `subs` repeat the earlier figures exactly
  (0.001% / 41.5% / 99.5% and 0.009% / 46.4% / 99.6%), since only a default argument changed;
- decided when the word ends, margin 4: fewer typos fixed, for lack of the words after: 30–38% on
  `wiki`, 35–42% on `subs`, 28–36% on `forum-1..4`; at least 97.5% of fixes right; clean words
  changed no more than with the whole run (≤ 0.02%). Margin 4 still meets both limits (≤ 0.05%
  clean, ≥ 98% right) on `wiki` and `subs`; `forum-1..4` may fall just under 98% right;
- crosscheck: every decision the same fix, none on the other side of the margin, margins within
  1e-9, on both tables;
- latency: p99 per key grows by less than 0.3 ms over the earlier 2.0–2.5 ms and stays under 3 ms.
- the crosscheck sees a defect: built once with `local` never adding the end of run, the fixture
  test fails and `fix_check` on the small table still agrees on every `typing` decision but shows a
  margin difference above 0.01 on `ended` ones; built once with no deletions among the candidates,
  the fixture test fails on the fixes that drop a letter (`quyy`, `Tooi`, `noii`) and `fix_check`
  reports decisions that differ in both modes.

Result, small table, margin 4 (clean words changed / typos fixed right / share of fixes that are
right), load average 5.8–7.1:

| Set | Whole run | Decided when the word ends |
| --- | --- | --- |
| wiki | 0.005% / 45.1% / 99.4% | 0.005% / 23.9% / 99.5% |
| subs | 0.009% / 49.9% / 99.4% | 0.006% / 24.8% / 98.7% |
| forum-1..4 | 0.015% / 45.1% / 98.6% | 0.009% / 23.2% / 98.0% |

Against the prediction:
- whole run: missed. `wiki` and `subs` do not repeat the 2026-10-17 figures (`wiki` 45.1% fixed
  right against 41.5%; 42.4% of typos landing on a known form against 41.6%). The code is not the
  cause: `research.typo` from `main` prints the same figures, line for line, on today's files. The
  test files or the small table were rebuilt since that entry, which recorded neither checksum, so
  its figures cannot be reproduced; these are the reference now.
- decided when the word ends: safety as predicted, usefulness missed. Clean words changed fell
  (0.005–0.009%) and fixes stay right 98.0–99.5% of the time, so margin 4 meets both limits on all
  three sets, `forum-1..4` exactly at 98.0%. But only 23–25% of typos are fixed right, not 30–42%:
  without the words after it, half of the fixes the whole run makes no longer win by 4. A lower
  margin does not buy them back safely: at margin 3, `subs` falls to 96.9% right.
- crosscheck: as predicted. 28,368 decisions on `wiki` and `subs` (each unknown syllable of the
  clean runs and the mistyped copies, both ways): every one the same fix, none on the other side of
  the margin, largest margin difference 0, on both tables. Made at the margin: small table 2,209
  while typing and 4,193 with the whole run, large table 2,235 and 4,148.
- the crosscheck sees a defect: as predicted. With `local` never adding the end of run, the fixture
  test fails and `fix_check` differs on 369 decisions, all with the whole run and none while typing
  (216 on the other side of the margin, margin off by up to 7.08). With no deletions among the
  candidates, the fixture test fails and the fixture's decisions differ on exactly `quyy`, `Tooi`
  and `noii`, both ways; not predicted, one fix that stays the same moves its margin by 3.18, since
  its runner-up was a deletion, and that is where the test failed first. Rebuilt without a defect,
  all 28,368 agree again.
- latency: two rounds, `main` (no fixing) then this branch (fixing on) in turn, small then large;
  the shown text hashes differ between the two, so fixes were made. Added after round 2, before
  running it: in round 2 the branch on the large table at 200 had p99 2.873 ms against 2.270 ms,
  with p50 up 26% as well, which looks like load rather than fixing; two more rounds on the large
  table alone decide it. Prediction: in both, the branch's p99 within 0.3 ms of `main`'s.

  p99 per key, ms (`main` / branch), load average 1.7–7.0:

  | Round | small, 50 | small, 200 | large, 50 | large, 200 |
  | --- | --- | --- | --- | --- |
  | 1 | 2.052 / 1.914 | 2.001 / 2.003 | 2.197 / 2.149 | 2.208 / 2.204 |
  | 2 | 2.012 / 1.911 | 2.040 / 1.973 | 2.195 / 2.423 | 2.270 / 2.873 |
  | 3 | | | 2.336 / 2.226 | 2.279 / 2.229 |
  | 4 | | | 2.246 / 2.448 | 2.330 / 2.340 |

  As predicted: in rounds 3 and 4 the branch is within 0.3 ms of `main` (−0.11 to +0.20), so round
  2 was load; every p99 stays under 3 ms, the highest 2.873 ms in that round. Fixing costs nothing
  measurable here, but these runs are clean text: only the 3% of syllables the table does not know
  are scored for a fix at all, so a writer with many typos pays it on more keys than this shows.

Conclusion: the crate fixes exactly what `research.typo` fixes and stays within the key budget.
Decided when the word ends, margin 4 is safe on all three sets but fixes about a quarter of the
typos it can see, half of what the whole run fixes; the words after a typo carry the other half.
Fixing stays off by default, as planned; step 7 decides whether it is offered on.

## 2026-11-15 · The integration proof again, with fixing

Question: step 5 changes what a word end does, so the integration proof of "The crate's final API
inside Ngó Sen's core" runs again on it. Do its tests still pass on the new crate, with fixing off
(the default) and with it on, and does a typo reach the field fixed through Ngó Sen's own key path?

Setup: the same copy of Ngó Sen in RAM, never pushed, with the glue of that entry. The crate's
revision moves from 8196fc7 to c5e2c8d (main after #62), vendored again with `cargo vendor
--no-delete`; built and tested exactly as there (CMake core build, `ctest`, `cargo test --release
--offline --locked` in `bamboo-rs`). Then a second build with the glue's `Run::new` followed by
`.fixing(Some(FIX_MARGIN))` and one more test: typing `toi go phmi` and a space each, through
Telex, brings the field to `tôi gõ phím`.

Prediction, before building:
- `cargo vendor` changes only `vendor/timsen`; `Cargo.lock` only the crate's revision;
- fixing off: the build passes offline and locked, 19 of 19 `ctest` tests and 139 of 139 cargo
  tests pass, and the static library grows by less than 100 KB over 46,238,344 bytes;
- fixing on: 19 of 19 and 140 of 140, no test of the earlier proof changes, since none of them
  types a syllable the fixture table does not know; the new test passes;
- the new test sees fixing: with `.fixing(None)` in the glue it is the one test that fails.

Result: held, but for one test the prediction did not foresee.
- `cargo vendor` changed only `vendor/timsen` (13 files, `diff -rq` against the tree before), and
  `Cargo.lock` only the crate's revision.
- Fixing off: the CMake build passed vendored, offline and locked; 19 of 19 `ctest` tests and 139
  of 139 cargo tests pass, with the same three dead-code warnings. The static library is
  46,357,146 bytes, 118,802 more than before: over the 100 KB predicted, since the fixing code is
  compiled in whether a run uses it or not.
- Fixing on: 19 of 19 `ctest` tests, but 139 of 140 cargo tests, not 140. The test that two
  fields share one dictionary failed at its first step: the fixture table lacks `ngo`, which is one
  edit from `go`, so `ngo sen` was fixed to `gõ sen` before anything was learned. That is the risk
  measured above as clean words changed (0.005–0.009%), met here because the test types a name the
  table does not know. Its second step holds with fixing on: once the other field has learned
  `ngó`, the word is a dictionary word, no longer a target, and comes back `ngó sen`. The test now
  says so (`gõ sen` first, then `ngó sen`); with that, 140 of 140 pass. The library is 46,357,330
  bytes.
- The new test sees fixing: with `.fixing(None)` in the glue it is the one test that fails, as
  predicted. That ran before the shared-dictionary test was changed; on the final tests, fixing
  off turns two red, that test and the new one (predicted 2 before running, and 2).

The copy keeps fixing on; whether Ngó Sen offers it on by default is step 7's question, and this
proof is one input to it: a name the table lacks is fixed until the dictionary learns it. The glue
does not call `Run::undo_fix` yet, and the run that made a fix is gone once a punctuation mark
ends it, so a key to undo a fix, and how long it stays available, are step 7's work too. The patch kept in RAM is now 539 lines (531 before).

## 2026-11-15 · Undoing a fix, prepared in the copy of Ngó Sen

Question: step 7 needs a key that undoes a fix, and a switch for fixing. Can the glue in the copy
of Ngó Sen do all of it but bind the key, with the crate's `Run::last_fix`, `Run::undo_fix` and
`Run::push_as_typed`? Ngó Sen itself is not changed.

Setup: the copy and glue of "The integration proof again, with fixing", built and tested as
there; the crate from this branch. `BambooEngine::set_fixing` (and `EngineSetFixing` for the C++
front end) switches fixing for runs started afterwards, the run after the cap included.

First design: `undo_fix` replaced the fixed word in place with what was typed, any time until the
next word, also after the punctuation that ended its run (kept, learned, until the next word); the
undone word was learned as typed. Five tests. Prediction, one defect at a time (`cargo test
--release --offline --locked --no-fail-fast`): undo not limited to the last word, 1 red; the undone
word not learned in an open run, 1; the ended run not kept, 1; the word undone after its run ended
not learned, 1. Result: 1, 1, 1 and 1, each in the test named for it. Review (Codex) found that a
key forwarded in between, such as Home, left the undo possible with the cursor elsewhere, and that
the run after the cap kept the old fixing setting.

Second design, after the owner chose Backspace, as Ngó Sen already does it: Backspace right after
Space split or shortened a word reopens the word as typed (`restoreDroppedWord`). So undo is now
for the next key only (`fix_undoable`, as `drop_kept_tail`): `BambooEngine::undo_fix` (and
`EngineUndoFix`) takes the fixed word out of the run, reopens it in the preedit as typed, and
returns it as the field shows it, for the front end to delete with the key that ended it. Committed
again unchanged, it is pushed with `push_as_typed` and learned as typed; changed, it is guessed
afresh. After the punctuation that ended the run, the run goes on without learning its words
twice. Binding Backspace to `EngineUndoFix` in the front end (`ngosen-state.cpp`, before
`restoreDroppedWord`) is step 7's. Seven tests replace the five: reopen after a space, committed
again as typed and learned; the same after punctuation, the run going on; a reopened word changed
is guessed afresh; no undo with nothing typed, nothing fixed, a word or another key after the fix,
after a reset, or twice; none in a private field; the switch from the next run, and past the cap.

Prediction, before running, one defect at a time: undo not limited to the next key, 1 red (the
test for when undo applies); the reopened word committed again guessed as usual, 2 (both reopen
tests); the reopened word not learned, 2 (the same); the run after the cap ignoring the switch, 1;
words learned again after a reopen past punctuation, 0, since no test counts what is learned.

Result: 1, 2, 2, 0 and 0. The miss was the switch past the cap: its test put `toi go` before the
cap and `phmi` after it, where nothing is fixed with the switch on either, so it could not fail.
Rewritten to type `toi go phmi` after a full run, once with fixing on (fixed) and once off (kept),
it fails with that defect: 1, 2, 2, 1 and 0 on the rerun, each in the tests named above. The
copy builds with the CMake core build (`NGOSEN_CORE_ONLY=ON`, Release): 19 of 19 `ctest`, 147 of
147 `cargo test --release`, the same four dead-code warnings as before, for glue the front end
does not call yet.

Review (Codex) of the second design found four problems, each checked in the code. Undo was
armed by any key that committed text while the run still ended in the fixed word, so a second
Space, or Home pressed with the word still being typed (committed, fixed, and the key passed on
to move the cursor), left it possible. A change not pulled yet was dropped whole by an undo,
the fixes of the words before included. The text to delete was assumed to be the word and one
key, which a Tab macro (nothing after the word) and a macro ending in punctuation (`phím. `)
break. And the crate's `Run::apply` let a change taken earlier overwrite a word kept as typed;
fixed in the crate (`apply` refuses a change that alters a kept word) and vendored. Third
design: undo is armed only by a key the engine used whose commit ends in the fixed word; it is
refused while changes wait to be applied; it returns the text from the fixed word to the cursor
(`phím `, `phím.`, `phím` after a Tab macro), which the front end checks before the cursor and
deletes, as `restoreDroppedWord` does. Tests: the second Space and Home while typing in the test
for when undo applies; the text to delete after a space, punctuation and a Tab macro; no undo
while the fix waits, and the fix still applied after.

Prediction, before running, one defect at a time: undo armed by a key passed on to the app, 1
red (the test for when undo applies); a commit without a word leaving the last tail, 1 (the
same); the tail left out of the returned text, 1 (the text-to-delete test); undo allowed while
changes wait, 1 (that test); a key that ends the run not clearing the tail, 0, since such keys
are passed on and already refused. The five defects of the second design again: 1, 2, 2, 1, 0.

Result: 0, 2, 2, 1, 0 for the five, and 0, 0, 1, 1, 0 for the new ones: three misses, the undo
limited to the next key, a key passed on, and a commit without a word. Each check is backed by
another in the cases tested: Home and a second Space with macros off are passed on, which ends
the run and clears the tail. Cases only one check covers, added to the test for when undo
applies: a letter typed after the fix (only the next-key flag), Tab without a macro, which the
engine passes on without ending the run (only the key passed on), and a second Space with macros
on, which the engine commits (only the tail cleared). Prediction for the rerun: 1, 2, 2, 1, 0
and 1, 1, 1, 1, 0.

Result: 1, 2, 2, 1, 0 and 0, 1, 1, 1, 0: the key passed on missed again. Every key the engine
passes on after a commit, Tab without a macro included, goes through the branch that ends the
run and clears the tail, so that check could never act; it is removed, and clearing the tail
there is the one check left for such keys. Prediction for the rerun without it: 1, 2, 2, 1, 0,
then for the tail 1 (a commit without a word), 1 (left out), 1 (changes waiting) and 1 (a key
that ends the run), each in the tests named above.

Result: as predicted, 1, 2, 2, 1, 0 and 1, 1, 1, 1, each in the test named for it. With the crate
fix vendored, the copy builds as before: 19 of 19 `ctest`, 149 of 149 `cargo test --release`, the
same four warnings.

A second review (Codex) found four more, each checked in the code; the first is the undo's, the
others are older gaps in the glue that the undo made easier to reach. The returned text was in
Unicode while the field may use another charset (VIQR shows `phi'm`). Backspace with nothing
being typed goes to the app, which deletes the end of the run, but the run went on as if the
field still held it. `EngineRebuildFromText`, which the front end calls whenever it takes a word
back from the field (retyping, a new tone, Backspace into a word, the reopen after Space), left
the run going and an undo armed. And rebuilding a kept word types keys again inside the engine,
whose commits Đoán dấu took for typing. Fourth design: the text is encoded as committed text is;
that Backspace and a word taken back end the run without changing anything, as a reset does;
the engine's own rebuilds (the undo, Backspace within a kept word) keep the run, and Đoán dấu
does not see the keys they type again.

Prediction, before running, one defect at a time, each 1 red in its new test: the word taken
back not ending the run; Backspace to the app not ending it; the text left in Unicode; the keys
of a rebuild seen by Đoán dấu. The nine before: 1, 2, 2, 1, 0, 1, 1, 1, 1.

Result: 1, 0, 1, 0, then 1, 2, 2, 1, 0, 1, 1, 2, 1, 1; three misses. With macros off, Backspace with
nothing typed goes the way of any key passed on, which already ends the run, so its test did not
reach the gap; with macros on the engine handles Backspace itself, and the test now turns them on.
Leaving the tail out also fails the new charset test, which compares the whole text: 2, not 1. A
probe showed that rebuilding `hòa2` or `tôid2` does commit inside the engine, but the text ends in a
digit, which ends that run at once; it is dropped at the next word with nothing learned or changed,
so no test sees it. The check stays, since Đoán dấu should see only text the field gets, without a
test that shows it acting. Prediction for the rerun of the Backspace defect: 1. Result: 1. The test
for the rebuild, which could not fail, is dropped. The copy builds: 19 of 19 `ctest`, 152 of 152
`cargo test --release`, the same four warnings; it differs from Ngó Sen only in the glue's lines.

A third review (Codex) found two more. In Sen mode the front end resets the engine after every
word it commits (`commitWord`, after `EnginePullCommit`), which ends the run and drops its
changes before they are pulled: the binding in step 7 must pull and apply the changes first and
must not end the run there, or Đoán dấu does nothing in Sen mode. That is the front end's, so it
goes to the plan. And the front end also rebuilds the word being typed (Backspace that removes a
tone, and the fallback for keys shown as typed), where ending the run loses the words before
it; a rebuild now ends the run only when nothing is being typed, so the text came from the field.
Prediction, before running: ending the run on every rebuild, 1 red (the new test: a tone removed
from the word being typed keeps the run); the defects before unchanged: the word taken back 1,
Backspace to the app 1, the text in Unicode 1; the next-key flag 1, the reopened word guessed
2, not learned 2, the cap 1, the learned prefix 0, a commit without a word 1, the tail left out
2, changes waiting 1, a key ending the run 1.

Result: as predicted, each in the test named for it: 1; then 1, 1, 1; then 1, 2, 2, 1, 0, 1, 2,
1, 1.

The copy had no C call for the changes: `pull_changes` was Rust only, which the dead-code
warnings showed. `EnginePullChanges` (`BambooEngine::pull_changes_text`) now returns them, one
per line, `after`, the old words and the new ones separated by tabs, the words by spaces, in the
field's charset; a run holds letters only, so neither separator can occur in a word. Prediction,
before running: one test, which compares the text with `pull_changes` of a twin engine fed the
same keys, in VIQR; the text left in Unicode, 1 red; `after` left out, 1 (the same test).

Result: 1 and 1, after two runs that showed nothing because the defects were wrong, not the code.
The first left only the old words in Unicode, which are plain letters and the same in any charset;
the second did not apply once `cargo fmt` had split the line (the script reports whether the file
changed). Fixed, each defect fails the test. The copy builds: 19 of 19 `ctest`, 154 of 154 `cargo
test --release`. Two dead-code warnings are left, for the calls the C++ side still lacks: attaching
Đoán dấu to an engine with the table and personal dictionary every field shares (`set_diacritics`),
and marking a field private (`set_private`). Where Ngó Sen keeps those files and settings is the
front end's choice, so they wait for the binding in step 7.

## 2026-11-24 · VietTelex's 2 MB model on the same test files

Question: VietTelex (github.com/ptrinh/viettelex, MIT) ships Thêm dấu from a syllable model of
1,991,768 bytes, `vnlm.bin`, built from much the same corpora (Wikimedia, OpenSubtitles, FineWeb-2
forum pages, Tatoeba), against 22,650,872 bytes for the small table. Its own figures are on its
own test sets, so they say nothing here. How far behind is it on the frozen `wiki`, `subs` and
`forum` files?

Setup: VietTelex at commit `a150d25`, its `vnlm.bin` (sha256 `b4bd837f…2ae1`), `vnlexicon.bin` and
`enlexicon.bin` from `iOS/Keyboard/Resources`, restored by its own C++ port
(`windows/engine/src/add_tones.cpp`, default `Params`: second-order Viterbi and the curated pairs
on, no personal model), driven by `scripts/viettelex_restore.cpp`. The model is used to measure
only; nothing of it enters a table. `research.external strip` writes each test sentence lowercased
without marks, punctuation and spacing kept; `research.external score` counts the same words as
`research.evaluate` (every word token, `hoà`/`hòa` one spelling). Two inputs: whole sentences,
which is how Thêm dấu is used and lets it see across commas, and one run per line (`--runs`), the
context `research.evaluate` gives a table. The test files were lost with `/tmp` and rebuilt with
`research.fetch_wiki`, `research.fetch_subs` and `research.fetch_fineweb forum 1`, `2`, `3` (the
forum file is the first 4,000 lines of the three). Not measured: `chat`, whose source file is not
on this machine, and the personal dictionary, which VietTelex's static restore does not have.

Checks that the instruments see what they should, before the measurement:

- The driver restores VietTelex's own fixture (`iOS/KeyboardTests/Fixtures/add-tones.txt`) exactly:
  69 of 69 lines, all 69 changed from their input.
- The rebuilt files are the frozen ones only if the small table (release `table-small-v1`) scores
  what `docs/TABLES.md` records. Prediction: `wiki` 4,000 sentences, 73,604 words, 96.03%; `subs`
  4,000, 31,845, 95.73%; `forum` 4,000, 92,220, 93.26%. If a count or a figure differs, the files
  are not the frozen ones and the comparison below is on new files, to be said so.
- `research.external score` on the stripped input itself must give the share of words that carry
  no mark, and on the test file itself 100%.

Prediction, before running. VietTelex reports 93.36% on its Wikimedia dev set, 94.63% on its
OpenSubtitles test set and 93.32% on its FineWeb test set, but counts only syllables of its own
lexicon in filtered sentences; here every word counts, names and English included. So lower than
its own figures: whole sentences `wiki` 91.5%, `subs` 93.5%, `forum` 91.5%, each within 1.5 points;
behind the small table by about 4.5, 2.2 and 1.8 points. One run per line: within 0.3 points of
whole sentences, below it.

Result. The checks held: the small table scored 96.03%, 95.73% and 93.26% on 73,604, 31,845 and
92,220 words, so the rebuilt files are the frozen ones; the stripped input scored 20.03%, 15.94%
and 16.46%, and each test file against itself 100%. One line of `subs` holds a stray combining
mark after a word; stripped, it joined that word into a marked one and the sentence lost a token,
so `strip` now writes a space for such a mark and `score` aligns words only (a test covers it).
The figures below are from the run after that fix; `wiki` and `forum` did not move.

| | `wiki` | `subs` | `forum` |
| --- | --- | --- | --- |
| Small table, 22.65 MB | 96.03% | 95.73% | 93.26% |
| VietTelex, 1.99 MB, whole sentences | 92.94% | 94.30% | 89.54% |
| VietTelex, one run per line | 92.98% | 94.39% | 89.61% |
| Behind the small table (whole sentences) | 3.09 | 1.43 | 3.72 |
| Sentences all right: small table / VietTelex | 68.12% / 50.70% | 76.55% / 70.80% | 46.67% / 31.72% |
| Unmarked words changed: small table / VietTelex (runs) | 3.18% / 5.85% | 3.37% / 4.53% | 6.92% / 11.88% |

Against the prediction: `wiki` (91.5%) and `subs` (93.5%) hit, both higher than predicted, by 1.4
and 0.8; `forum` (91.5%) missed, 2.0 lower. The order of the gaps was wrong: predicted largest on
`wiki` and smallest on `forum`, it is largest on `forum` and smallest on `subs`. One run per line
is within 0.3 points as predicted, but above whole sentences, not below.

Conclusion: at a twelfth of the size VietTelex is 1.4 points behind on subtitles and 3 to 4 behind
on Wikipedia and forum text, where it leaves one sentence in two (`wiki`) and two in three
(`forum`) with a wrong word. Half of its loss on `forum` is unmarked words it adds marks to (11.88%
of them, against 6.92%): its lexicon holds Vietnamese syllables only, and forum text is full of
English and abbreviations. This compares two whole systems (model, lexicon, decoder and curated
pairs), not two table sizes: it does not say what the small table would score pruned to 2 MB,
which needs the trained model, not rebuilt here. Seeing context across commas did not help it.

## 2026-11-24 · How small can the table go?

Question: the small table is 22.65 MB because that size was chosen from count-pruned version 1
files; weighted pruning and the version 2 format came later and nobody looked below it again.
VietTelex's whole model is 1.99 MB ("VietTelex's 2 MB model on the same test files"). What does
the table lose at each size down to that, and is there a size well under 22.65 MB that loses
little?

Setup: the stored model (`data-store/model.npz`, trained as in `docs/TABLES.md`; the first draft
of this entry said it would be trained again, which was not needed), then `research.prune MODEL.npz OUT
--bytes N --min-plain 1000` for N = 22650896, 16, 11, 8, 6, 4, 3 MB (N × 1,000,000) and 1991768,
VietTelex's size. Scored with `research.evaluate` on the frozen `wiki`, `subs` and `forum` files,
the same copies as in the VietTelex entry. Format and scoring unchanged, so this moves one thing:
how many n-grams are kept. Not measured: `chat` and the personal dictionary (the chat file is not
on this machine); the sizes that hold up here still need that run before one is shipped.

Check that the stored model is the one the tables were built from: the table pruned to
22,650,896 bytes is byte for byte the released one (sha256 `295e88c0…1ba9`). If it is not, it
must at least score 96.03%, 95.73% and 93.26%; anything else and the sweep is on a different
model, to be said so.

Prediction, before running. From 14.4 MB to 22.65 MB the version 2 table gained 0.43, 0.37 and
0.57 points ("A denser table file"), about 0.65, 0.55 and 0.85 per doubling, and each halving
should cost more than the one before. Each figure within 0.5 points:

| Size | `wiki` | `subs` | `forum` |
| --- | --- | --- | --- |
| 22.65 MB | 96.03% | 95.73% | 93.26% |
| 16 MB | 95.75% | 95.50% | 92.85% |
| 11 MB | 95.30% | 95.15% | 92.30% |
| 8 MB | 94.85% | 94.80% | 91.80% |
| 6 MB | 94.40% | 94.45% | 91.30% |
| 4 MB | 93.60% | 93.90% | 90.50% |
| 3 MB | 93.00% | 93.40% | 89.80% |
| 1.99 MB | 92.00% | 92.70% | 88.80% |

So at VietTelex's size the table is expected to lose to VietTelex (92.94%, 94.30%, 89.54%) on
all three sets: it spends 6 bytes on an n-gram and 4 more on a bigram, where VietTelex's
quantized scores take a little over 2. If that holds, going far below 22.65 MB is a question of
the file format before it is one of pruning.

Result. The table pruned to 22,650,896 bytes is byte for byte the released one, so the model is the
one the tables were built from.

| Size | n-grams (bigrams + trigrams) | `wiki` | `subs` | `forum` |
| --- | --- | --- | --- | --- |
| 22.65 MB | 912,919 + 2,052,941 | 96.03% | 95.73% | 93.26% |
| 16 MB | 676,165 + 1,339,049 | 95.66% | 95.41% | 92.83% |
| 11 MB | 482,970 + 827,707 | 95.26% | 95.09% | 92.34% |
| 8 MB | 357,780 + 536,357 | 94.76% | 94.82% | 91.88% |
| 6 MB | 268,362 + 352,053 | 94.19% | 94.50% | 91.27% |
| 4 MB | 171,310 + 180,473 | 93.49% | 93.91% | 90.45% |
| 3 MB | 117,962 + 102,720 | 92.80% | 93.33% | 89.81% |
| 1.99 MB | 57,933 + 34,730 | 91.32% | 92.04% | 88.13% |

Against the prediction: every size from 16 MB to 3 MB is within 0.21 points, inside the 0.5
allowed. At 1.99 MB all three miss by 0.66 to 0.68, lower than predicted: the words, their counts
and the candidate lists take about 1.2 MB whatever the size, so only 92,663 n-grams are left. As
predicted, the table then loses to VietTelex on every set (92.94%, 94.30%, 89.54%), by 1.6, 2.3
and 1.4 points; VietTelex keeps 862,285 n-grams in the same bytes. Each halving costs more than
the one before: 0.4 to 0.5 points from 22.65 to 11 MB, about 1.1 from 6 to 3 MB.

Conclusion: no size below 22.65 MB is free in this format, and far below it the format is the
limit, not the pruning.

## 2026-11-24 · Counts in one byte

Question: a version 2 file spends 6 bytes on a trigram (a 16-bit id, a 32-bit count) and 10 on a
bigram (the same, and a 32-bit offset to its trigrams); zstd shrinks the small table from 22.65 MB
to 8.06 MB, so most of that is slack. VietTelex stores a score in 4 to 6 bits. If each count were a
one-byte code, and the trigram offsets one byte per bigram with a full offset every 32 bigrams,
the same n-grams would take about half the file. Does restore still pick the same words?

Setup: `research.quant TABLE BITS TESTS`, on the released small table: counts of bigrams and
trigrams rounded in the log domain to 2^BITS levels between 1 and the largest count, word counts
left exact, scored with `research.evaluate` on the frozen files. The leftover of a context is one
minus the share of its count that its kept trigrams cover, so rounded counts can push an almost
covered context to the floor or away from it; `--keep-leftover` keeps the leftover the exact counts
gave, rounded to 256 levels, as a file with one more byte per bigram would. `dense_bytes` sizes the
layout above from the table's own numbers of bigrams and trigrams. No file is written yet: this
only says whether the rounding is safe and what it would save.

Check: BITS 0 leaves the counts exact and must score 96.03%, 95.73% and 93.26%.

Prediction, before running. Size of the small table's n-grams in the dense layout: about 11 MB,
half of 22.65 MB. A step at 8 bits is about 0.07 in log score, small next to the backoff (0.92), so
8 bits with the leftover kept: within 0.05 points of exact on every set. 8 bits with the leftover
from rounded counts: 0.1 to 0.5 points lower. 6 bits (step 0.29), leftover kept: 0.05 to 0.3 lower.
4 bits (step 1.2): 0.5 to 2 lower.

Result. BITS 0 scored 96.03%, 95.73% and 93.26%, as it must.

| Counts | Leftover | `wiki` | `subs` | `forum` |
| --- | --- | --- | --- | --- |
| exact | from the counts | 96.03% | 95.73% | 93.26% |
| 8 bits | kept | 96.02% | 95.72% | 93.25% |
| 8 bits | from the rounded counts | 96.04% | 95.72% | 93.24% |
| 6 bits | kept | 96.01% | 95.73% | 93.25% |
| 4 bits | kept | 95.90% | 95.56% | 93.15% |

Against the prediction: 8 bits with the leftover kept hit (within 0.01). 8 bits with the leftover
from the rounded counts missed, the right way: no loss, not 0.1 to 0.5, so the leftover needs no
byte of its own. 6 bits missed the same way: within 0.02, below the predicted 0.05 to 0.3. 4 bits
missed: 0.10 to 0.17 lower, not 0.5 to 2. The dense layout holds the small table's n-grams in
11.13 MB, as predicted (about 11 MB).

Conclusion: restore needs the order of the counts, not their value; one byte per count is free.
Not tried: 6 or 4 bits with the leftover from the rounded counts, and bit-packed codes or ids, which
would save under a fifth more and cost a slower lookup.

## 2026-11-24 · Where accuracy stops rising, and what fits under 50 MB

Question: the owner's target changed from the smallest file to the most accurate one that can be
brought under 50 MB. How large must a table be before more n-grams stop helping, and how close to
that does a 30 MB or a 50 MB file come once counts take one byte ("Counts in one byte")?

Setup: `research.prune --bytes` at 130958840 (the large table), 260 MB and 520 MB, and the
unpruned model with `research.evaluate MODEL.npz`, all on the frozen `wiki`, `subs` and `forum`
files. For the dense layout, version 2 tables of 56, 62 and 68 MB (about 30 MB dense) and of 100,
110 and 120 MB (about 50 MB dense), each scored exact (`research.quant TABLE 0`) and with counts
rounded to 8 bits and the leftover kept (`research.quant TABLE 8 --keep-leftover`), which prints
the dense size. The model is the stored one (`data-store/model.npz`), not retrained: the entry
"How small can the table go?" says the corpora were fetched again, which was started and stopped
once the stored model was found. The stored test files are byte for byte the rebuilt ones.

Prediction, before reading any of these runs. Larger tables: 130.96 MB scores 97.15%, 96.59% and
94.30% as recorded; 260 MB adds 0.2 to 0.4 points on `wiki` and `forum`; 520 MB adds under 0.2
more; the unpruned model is within 0.2 of 520 MB, and may be lower on `subs` or `forum`, as the
unpruned count model was on chat. So accuracy stops rising between 260 MB and 520 MB. Dense: a
30 MB file holds the n-grams of a 60 MB version 2 table and scores about 96.65% on `wiki`, 96.2% on
`subs` and 93.85% on `forum`; a 50 MB file those of about 110 MB and scores about 97.05%, 96.5% and
94.2%, within 0.15 of the large table, each within 0.2 points.

Result. Version 2 tables and the unpruned model:

| File | n-grams (bigrams + trigrams) | `wiki` | `subs` | `forum` |
| --- | --- | --- | --- | --- |
| 130.96 MB | 4,210,961 + 14,607,528 | 97.15% | 96.59% | 94.30% |
| 260 MB | 6,482,066 + 32,329,213 | 97.34% | 96.77% | 94.31% |
| 444.5 MB (every n-gram of the table's words) | 7,764,801 + 60,948,861 | 97.40% | 96.75% | 94.12% |
| unpruned model, 592,161 words | 16,110,696 + 78,578,293 | 97.52% | 96.83% | 94.27% |

`--bytes 520000000` asked for more than there is: with the 40,801 words `--min-plain 1000` keeps,
every n-gram fits in 444.5 MB. Dense layout, counts rounded to 8 bits with the leftover from the
rounded counts scored on the small table only; here exact counts and 8 bits with the leftover kept
were scored and differ by at most 0.02 points, so one figure is given:

| Dense file | Same n-grams in version 2 | `wiki` | `subs` | `forum` |
| --- | --- | --- | --- | --- |
| 26.90 MB | 56 MB | 96.77% | 96.29% | 94.03% |
| 29.75 MB | 62 MB | 96.82% | 96.29% | 94.05% |
| 32.60 MB | 68 MB | 96.88% | 96.36% | 94.07% |
| 47.72 MB | 100 MB | 97.07% | 96.55% | 94.27% |
| 52.45 MB | 110 MB | 97.07% | 96.61% | 94.26% |
| 57.18 MB | 120 MB | 97.10% | 96.59% | 94.28% |

Against the prediction: 130.96 MB as recorded. 260 MB adds 0.19 on `wiki`, just under the
predicted 0.2 to 0.4, and 0.01 on `forum`: missed. The largest table adds 0.06 on `wiki` and loses
0.19 on `forum`; the unpruned model is within 0.2 of it and not lower. "Stops rising between 260
and 520 MB" was wrong in shape: `forum` stops at 131 MB and is lower with every n-gram kept, `wiki`
creeps up to the unpruned model. The dense figures hit: 29.75 MB gives 96.82%, 96.29% and 94.05%
(predicted 96.65%, 96.2%, 93.85%) and 47.72 MB gives 97.07%, 96.55% and 94.27% (predicted 97.05%,
96.5%, 94.2%).

Conclusion: the ceiling is about 97.5%, 96.8% and 94.3%. A dense file of 47.72 MB is 0.45, 0.28
and 0.00 points under it and 1.04, 0.82 and 1.01 above the small table; one of 29.75 MB takes
three quarters of that gain. Past 48 MB ten more megabytes buy a few hundredths. These are sizes
computed for a layout no file uses yet: the next step is version 3 of the format in
`research.table` and the crate, checked against these figures. Not measured: `chat`, where the
small and large tables were level with the personal dictionary, so the gain may be on edited text
only.

## 2026-11-25 · Format version 3: one byte per count, under 50 MB

Question: "Where accuracy stops rising" sized a dense layout without writing it. Does a real file
in that layout, read by `research.table` and by the crate, score what was computed, and what does
the largest table under 50 MB (50,000,000 bytes) score?

Setup: format version 3 (layout in `research/table.py`): per bigram a 16-bit id, a count code and a
leftover code; per trigram a 16-bit id and a count code; the trigrams of a bigram are found from
one length byte per bigram and a full offset every 32 bigrams. A count is the nearest of 256 levels
spaced evenly in log between 1 and the largest count. The leftover of each context is taken from
the exact counts when the file is written, and stored: a byte per bigram and a float per word.
Tables from the stored model with `research.prune --min-plain 1000`, scored with
`research.evaluate` on the frozen `wiki`, `subs` and `forum` files. The crate is compared with
`research.table` on every run of the three files (`research.crosscheck`, then the `restore`
example), and timed with the `latency` example in runs of 50 and 200 against `main` reading a
version 2 table of the same n-grams, alternately, twice each; the learned text is the first 500
lines of the frozen `subs` file.

Check that the format is what changed: `--entries 2965860` keeps the n-grams of the released small
table (912,919 bigrams and 2,052,941 trigrams), which scored 96.03%, 95.73% and 93.26% in version 2.

Prediction, before writing any real table:

- the small table's n-grams: 912,919 + 2,052,941 again, a file of 12.2 to 12.6 MB (11.13 MB
  computed, plus a leftover byte per bigram and the per-word floats), each set within 0.03 points
  of version 2;
- `--bytes 50000000`: a file between 49.5 and 50.0 MB, about 3.2 million bigrams and 10.6 million
  trigrams, scoring 97.05%, 96.55% and 94.25%, each within 0.1;
- `--bytes 30000000`: 96.80%, 96.30% and 94.05%, each within 0.1;
- the crate restores every run of the three files like `research.table`, on both tables;
- timing on the 50 MB table: p50 per key up to 30% above version 2 with the same n-grams, since a
  trigram lookup now adds up to 31 lengths; p99 per key under 3 ms in runs of 50 and of 200;
  opening takes under half the time, since version 2 summed every trigram count on opening.

Result. Tables, scored by `research.evaluate`:

| Table | File | n-grams (bigrams + trigrams) | `wiki` | `subs` | `forum` |
| --- | --- | --- | --- | --- | --- |
| `--entries 2965860` | 12,374,504 bytes | 912,919 + 2,052,941 | 96.03% | 95.75% | 93.26% |
| `--bytes 30000000` | 29,821,584 bytes | 1,982,506 + 6,038,540 | 96.75% | 96.32% | 94.07% |
| `--bytes 50000000` | 49,687,280 bytes | 3,184,296 + 10,604,400 | 97.04% | 96.55% | 94.26% |

The crate against `research.table`, on the 11,765 runs of `wiki`, the 5,460 of `subs` and the
10,179 of `forum`: no run differs, on any of the three tables. That the comparison can see a
difference: the 50 MB and the 30 MB table restore 494 `wiki` runs differently.

Timing, `latency` example, release build, Xeon E5-2696 v4, load average 5.3 at the start and 2.4 at
the end (other jobs ran); 197,650 keys in runs of 50 and 197,600 in runs of 200, from the runs of
the three files. `main` read a version 2 table of the same 3,184,296 + 10,604,400 n-grams
(96.67 MB), the branch the 49.69 MB table; rounds 1 and 2:

| | `main`, version 2 | branch, version 3 |
| --- | --- | --- |
| open | 133.0, 135.8 ms | 43.9, 44.5 ms |
| resident after typing | 117.0, 116.8 MB | 56.4, 56.4 MB |
| p50 per key, runs of 50 | 0.287, 0.285 ms | 0.291, 0.277 ms |
| p99 per key, runs of 50 | 1.950, 1.931 ms | 1.987, 1.903 ms |
| p50 per key, runs of 200 | 0.311, 0.294 ms | 0.320, 0.299 ms |
| p99 per key, runs of 200 | 1.952, 1.869 ms | 2.021, 1.909 ms |
| largest key | 12.2 ms | 12.4 ms |

The two versions do not type the same text (the hashes of what was shown differ), as rounded
counts allow; each is the same in both of its rounds. The 12.37 MB table opens in 16.7 ms, holds
18.6 MB after typing and has p99 1.646 ms per key in runs of 50 (one round).

Against the prediction: the small table's n-grams are the same and the file is 12.37 MB, as
predicted; `wiki` and `forum` are equal to version 2 and `subs` is 0.02 higher. The 50 MB file is
49.69 MB with 3.18 million bigrams and 10.60 million trigrams and scores within 0.01 of the
prediction on every set. The 30 MB file is within 0.05. The crate restores every run alike. Timing
missed the right way on p50: no slowdown outside the spread between rounds, not up to 30%; p99
stays near 2 ms, under 3 ms; opening takes a third of the time, as predicted (under half).

Conclusion: version 3 holds the same n-grams in about half the file with no loss in accuracy or
speed, and a table under 50 MB scores 97.04%, 96.55% and 94.26%: 1.01, 0.82 and 1.00 points above
the released small table, and 0.11, 0.04 and 0.04 under the 130.96 MB table of version 2. Not
measured: `chat` with and without the personal dictionary on either version 3 table; the first key
after opening; and a download compressed with zstd, which took the version 2 small table from
22.65 MB to 8.06 MB.

## 2026-11-25 · The two version 3 tables on Messenger chat

Question: the 49.69 MB table is about one point above the 12.37 MB one on edited prose. Is it also
ahead on chat, alone and with the personal dictionary? That decides which one is the default.

Setup: a new chat set, not comparable with the earlier ones (those were prompts typed to a coding
assistant): the maintainer's own messages from a Messenger export, other senders left out, links
and repeated messages removed, the latest 20,000 kept; `research.chat_testset` makes 18,553
sentences and 126,027 words of them. Kept in RAM and deleted after the run. Both tables from
"Format version 3: one byte per count, under 50 MB", scored with
`research.personal TABLE CHAT 0 auto`: weight 0 is the table alone, `auto` the personal dictionary
learned from the other four fifths, 5-fold.

Check that the personal counts are applied: `auto` must differ from weight 0 on both tables.

Prediction, before any run on this set. Messages to people are less technical and more colloquial
than the prompts, with more words the table lacks, so the table alone scores lower than the 90.6%
of the earlier chat set: small 86% to 90%. The large table is 0.1 to 0.5 points above the small one
alone. The personal dictionary adds 2 to 4 points to each, and with it the two tables are within
0.3 points of each other, as on the earlier chat set (92.91% and 92.78%).

Result, 123,071 words scored:

| | Small, 12.37 MB | Large, 49.69 MB |
| --- | --- | --- |
| table alone (weight 0) | 82.94% | 83.95% |
| with the personal dictionary (`auto`) | 89.24% | 88.49% |

The check passed: `auto` differs from weight 0 by 6.30 and 4.54 points.

Against the prediction: missed on every count. The table alone is 3 points under the predicted
range (82.94%, not 86% to 90%). The large table is 1.01 above the small one alone, not 0.1 to 0.5.
The personal dictionary adds 6.30 and 4.54 points, not 2 to 4. With it the small table is ahead by
0.75, outside the 0.3 predicted.

Conclusion: on chat the default stays the small table. The large one is better only for a user
with no personal dictionary yet; once the dictionary has learned, the small table gets more words
right in a quarter of the file. The personal dictionary matters more here than table size: 6
points against 1. Not tried: why the large table gains less (a fixed weight instead of `auto`, or a
weight scaled to the number of n-grams kept), how many messages it takes for the small table to
pass the large one (`--fractions`), and other writers.

## 2026-11-25 · The same table file on every machine

Question: CI rebuilt the test table and got a file that differs from the committed one in one byte
of a count level. The levels come from `exp`, whose last bit depends on the CPU. With every stored
float rounded to single precision, do the two tables of "Format version 3" still score the same?

Setup: `research.table` rounds the count levels, the leftover levels and the per-word leftovers to
single precision before writing. The two tables rebuilt with the same commands and scored with
`research.evaluate` on the frozen files.

No prediction was written before this run, so it proves little beyond the figures themselves. The
expectation was the same n-grams and file sizes, and scores that move only where a word was a near
tie.

Result: the same n-grams and sizes (12,374,504 and 49,687,280 bytes).

| Table | `wiki` | `subs` | `forum` |
| --- | --- | --- | --- |
| 12.37 MB, before → after | 96.03% → 96.03% | 95.75% → 95.74% | 93.26% → 93.27% |
| 49.69 MB, before → after | 97.04% → 97.04% | 96.55% → 96.55% | 94.26% → 94.26% |

Two figures of the small table move by 0.01. The tables in the docs are the rebuilt ones from here on. Not checked: that a
machine with another CPU writes the same real tables byte for byte; CI checks it for the two test
tables only.

The chat set was built again from the same export and the rebuilt tables scored on it, with the
same commands: alone 82.92% and 83.93%, with the personal dictionary 89.24% and 88.49%. The docs
give these.

## 2026-11-26 · Typos the corpus has, taken out of the table

Question: both version 3 tables restore `khogn` as `khôgn`. The corpus has that Telex typo 100
times, so the table knows `khogn` and the syllable fix never sees it: the example the docs give for
the fix does not work on the released tables. Does leaving out rare spellings that are typos of a
common syllable let the fix reach them, without costing accuracy on clean text?

Setup: `table.drop_typos` with `--drop-typos 1000` leaves out a spelling seen fewer than 1,000 times
that is no syllable (`text.is_syllable`: an onset, one to three vowels and a coda) and whose plain
form is one edit from a plain form whose best spelling is a syllable seen at least 10,000 times. A
plain form left with no spelling then restores as typed and is a fix target. A filter on the
syllable shape alone was looked at first and set aside: on the small table it drops 16,075 spellings,
among them loanwords people write (`sôcôla`, `milivôn`). The one-edit condition narrows that to 4,301
on the small table (`arất`, `bcủa`, `nămm`, `đamg`, `phònng`, but also `kơho` and `carô`).
Tables from the stored model with the commands of "Format version 3: one byte per count, under
50 MB" plus `--drop-typos 1000`: `research.prune MODEL --entries 2965860 --min-plain 1000` and
`--bytes 50000000 --min-plain 1000`. Scored with `research.evaluate` and `research.typo` (margin 4,
the crate's `FIX_MARGIN`) on the frozen `wiki`, `subs` and `forum` files, against the released
version 3 tables, which are scored with `research.typo` here for the first time.

Check that the filter is applied: `prune` reports the spellings dropped, and `khogn` is missing from
the new tables' plain forms while `không` is still there.

Prediction, before building either table:

- 4,000 to 12,000 spellings dropped from the model (the model keeps spellings seen 5 times or more,
  more than either table);
- the small table's file within 0.1 MB of 12.37 MB with the same number of n-grams;
- `research.evaluate` within 0.02 points of the released tables on each set, on both tables;
- `research.typo`, margin 4: the share of typos landing on a known form falls by 0.5 to 2 points on
  each set, typos fixed right rise by 0.3 to 1.5 points, fixes stay at least 98.5% right, and
  clean words changed stay at or under 0.01%;
- the crate fixes `toi khogn biet` to `tôi không biết` at the end of the run on the new small table.

The check passed: `prune` dropped 4,301 spellings for each table, `khogn` is no longer a plain
form of either new table, and `khong` keeps its spellings. The released tables, scored again here,
give the documented `research.evaluate` figures, so the numbers below compare like with like.

Result. `research.evaluate`:

| Table | File | n-grams | `wiki` | `subs` | `forum` |
| --- | --- | --- | --- | --- | --- |
| small, released | 12,374,504 bytes | 912,919 + 2,052,941 | 96.03% | 95.74% | 93.27% |
| small, `--drop-typos 1000` | 12,161,520 bytes | 908,736 + 2,057,124 | 96.03% | 95.75% | 93.26% |
| large, released | 49,687,280 bytes | 3,184,296 + 10,604,400 | 97.04% | 96.55% | 94.26% |
| large, `--drop-typos 1000` | 49,684,536 bytes | 3,168,771 + 10,697,980 | 97.04% | 96.55% | 94.26% |

`research.typo` at margin 4, the same typos on both tables of a size (11,248 on `wiki`, 5,364 on
`subs`, 9,891 on `forum`). Fixed right is given as a share of all typos, since the typos that land
on a known form, which are left out of the scored ones, are what the filter changes:

| Table, set | Landed on a known form | Fixed right, of all typos | Right, of fixes | Clean words changed |
| --- | --- | --- | --- | --- |
| small, `wiki` | 42.41% → 33.99% | 25.97% → 29.38% | 99.4% → 99.2% | 0.005% → 0.007% |
| small, `subs` | 49.96% → 40.14% | 24.87% → 29.93% | 99.3% → 99.1% | 0.009% → 0.009% |
| small, `forum` | 45.46% → 36.70% | 23.78% → 27.91% | 98.7% → 98.3% | 0.011% → 0.012% |
| large, `wiki` | 42.41% → 33.99% | 25.92% → 29.44% | 99.5% → 99.4% | 0.011% → 0.012% |
| large, `subs` | 49.96% → 40.14% | 25.17% → 30.29% | 99.0% → 99.0% | 0.009% → 0.009% |
| large, `forum` | 45.46% → 36.70% | 24.82% → 29.18% | 98.4% → 98.5% | 0.014% → 0.017% |

The crate (`Typing::fix` on the new small table) fixes `khogn` in `toi khogn biet` to `khong`, then
marked `không`, by a margin of 14.8; on the released table it restores `khôgn`. `khogn` typed alone
is not fixed (margin −0.9): with no context the fix is not sure enough.

Against the prediction: 4,301 spellings dropped, at the low end of 4,000 to 12,000: the model keeps
no typo of this kind that the tables leave out. The small file is 0.21 MB smaller, outside the
0.1 MB predicted: 5,728 fewer words, and the n-grams through them. Accuracy on clean text moved by at
most 0.01 points, as predicted. The typo figures missed by far, the right way: typos landing on a
known form fell by 8.4 to 9.8 points (0.5 to 2 predicted), and typos fixed right rose by 3.4 to 5.1
points of all typos (0.3 to 1.5 predicted). Corpus typos are the very typos people make, so the few
thousand left out took a fifth of the typos that landed on a known form. Fixes right missed on `forum` with the
small table: 98.3%, under the 98.5% predicted, still above the 98% that "Fixing syllables the table
does not know" asked of auto-fixing. Clean words changed stayed at or under 0.012%, against 0.01%
predicted: missed on `forum` by 0.002 on the small table and 0.007 on the large one, at one to
three words in 92,220.

Conclusion: leaving out these spellings costs nothing measurable on clean text and lets the fix
put right about 4 more typos in 100. Not measured: the chat set (with and
without the personal dictionary) and the hand-labelled real typos of "Fixing unknown syllables on
real typos", both of which need the writer's messages; the released tables stay as they are until
chat is measured.

## 2026-11-26 · Lower fix margins, decided when the word ends

Question: Ngó Sen may offer the syllable fix at three levels, each a margin passed to
`Run::fixing`, and will ship only levels with a measured precision. On the released small table, how
do the share of fixes that are right and the typos fixed change at margins 3, 2 and 1, decided when
the word ends as the crate does?

Setup: `research.typo --typing` on the released 12.37 MB table, frozen `wiki`, `subs` and `forum`
files, the typo model and seed of the earlier entries; the script prints every margin of
`MARGINS`. "Fixing unknown syllables in the crate, decided when a word ends" showed the crate makes
the same decisions as `research.typo --typing`. Fixed right is also given as a share of all typos.

Check that the margins are applied: the figures must change from one margin to the next, and margin
4 must be near that entry's figures (23.2–24.8% of scored typos fixed right, 98.0–99.5% right).

Prediction, before the run:

- margin 4: 22–26% of scored typos fixed right, 98.0–99.5% of fixes right on each set;
- margin 3: 96.5–98.5% right, 2–4 points more typos fixed;
- margin 2: 94–97% right; margin 1: 90–95% right;
- clean words changed at most 0.03% at margin 1 on every set.

Result, released small table, decided when the word ends (fixes right / typos fixed right, of the
scored typos and of all typos / clean words changed). The forum file has sha256 prefix
f3340b657361c8d7.

| Margin | `wiki` | `subs` | `forum` |
| --- | --- | --- | --- |
| 4 | 99.5% / 24.0%, 13.8% / 0.005% | 98.7% / 24.7%, 12.4% / 0.006% | 98.0% / 21.5%, 11.7% / 0.004% |
| 3 | 98.9% / 28.5%, 16.4% / 0.007% | 97.0% / 31.2%, 15.6% / 0.009% | 96.7% / 27.0%, 14.7% / 0.007% |
| 2 | 97.4% / 33.0%, 19.0% / 0.012% | 95.1% / 37.6%, 18.8% / 0.009% | 94.8% / 31.9%, 17.4% / 0.009% |
| 1 | 95.0% / 37.1%, 21.4% / 0.016% | 92.1% / 43.7%, 21.9% / 0.013% | 90.4% / 38.1%, 20.8% / 0.013% |

The check passed: every figure moves from one margin to the next, and margin 4 is within the
earlier entry's range (24.0%, 24.7% and 21.5% fixed right; 98.0% to 99.5% right).

Against the prediction: margin 4 hit on both counts. Margin 3 is right 96.7% to 98.9% of the time:
`subs` and `forum` in the predicted 96.5% to 98.5%, `wiki` above it; it fixes 4.5 to 6.5 points
more of the scored typos, not 2 to 4. Margin 2 is right 94.8% to 97.4%: `wiki` above the predicted
94% to 97%. Margin 1 hit (90.4% to 95.0%), as did clean words changed (at most 0.016%).

Conclusion: each step down from 4 buys about 3 more typos fixed in 100, and costs 1 to 2 points
of the fixes being right at margin 3, 3 to 4 at margin 2 and 5 to 8 at margin 1, where one fix in
ten is wrong on `forum`. A setting with three levels can stand on margins 4, 3 and 2: at worst
98.0%, 96.7% and 94.8% right. These are synthetic typos, and decided only by the words before; the
writer's chat and real typos are not measured, and on real typos at margin 4 ("Fixing unknown
syllables on real typos") fixes were too few to give a share.

## 2026-11-27 · Fixing a word by the keys it was typed with

Question: the syllable fix only reaches a word shown as unmarked letters the table lacks, one
plain-letter edit from a known form. A slip while typing Telex marks is further than that: `nguoiwff`
(the tone key twice) and `nguwowpif` (an extra `p` beside `o`) come back from Ngó Sen's core as the
raw keys, three letters from `nguoi`; `mguoifw` and `bguoiwd` have a neighbouring key in place of a
letter or of the tone key; `nguooif` (`oo` for `ow`) comes out as `nguồi`, which the table has seen
67 times against 3,186,700 for `người`. If the candidates are instead the words that keys one or two
slips away would have typed, how many more slips are put right, and how many words typed right are
changed?

Setup: `research.telex_typo` on the released 12.37 MB table (sha256 prefix 318ec5e0), frozen `wiki`,
`subs` and `forum` files (sha256 prefixes 5ba7b049, b0f7d4eb, f3340b65), 4,000 lines each. Each word
is typed as Telex keys (`research.mixed_readings.telex_keys`, the tone key at the end, after its
vowel or after the last vowel) and read back through Ngó Sen's core at its default settings:
`scripts/ngosen_near.rs`, built against `bamboo-rs` of ngosen/ngosen at dc730ec2, with its
dictionary, English list and keep list. For a target the driver types every key string one slip
away, and two slips away when neither is a far key, an unrelated extra key or an unrelated missing
key, and gives the words the core shows for them. A candidate must have been seen 1,000 times. It is
scored by the trigram that ends at it, less a cost per slip: 1 unit for a neighbouring key, `oo` for
`ow`, two keys swapped, a key hit twice, an extra key beside its neighbour and one key of a doubled
pair left out; 2 for any other extra or missing key; 2.5 for any other key. The scale turns units
into the score's unit; scales 0, 2, 4 and 6 and margins 0 to 12 are all printed. The fix is decided
when the word ends, so only the words before it are context, and those are taken as typed right.
`--plain` types every word without marks instead; the words before are then what restore guesses.
`--rare 1000` also makes a target of a shown word the table has seen fewer than 1,000 times, kept at
its own score instead of the unknown word's.

One word per run gets a slip, in any word of two keys or more, known to the table or not. The share
of each kind is assumed, not measured: a neighbouring key 35%, two keys swapped 15%, an extra key
beside the one before or after 15%, a key left out 15%, a key hit twice 10%, a far key 5%, `oo` for
`ow` or back 5%; one mistyped word in ten gets a second slip onto a neighbouring key ("two"). The
candidates are drawn from the same kinds of slip, so the typos suit the fix, as in "Fixing syllables
the table does not know". A slip the core reads as the intended word anyway (`nguoifw`) is counted
and left out. "today" is the crate's fix on the same words, scored the same way.

Seen before this prediction: the driver's output for the five key strings above (after one slip or
two, `người` is among the words nearby for each; `mguoifw` also gives `mười` and `bguoiwd` gives
`bưởi`); the table's counts for the spellings of `nguoi`; one run on six made-up sentences, to see
that the script works; the driver takes 52 ms a word on one core (2,000 known forms, 6.1 keys on
average), about 3,400 key strings typed per word. No figure on the test files.

Checks. `--keys` after `mọi`: `mguoifw`, `bguoiwd`, `nguoiwff` and `nguwowpif` must each give
`người` at scales 0 and 2 with a margin of 4 or more; `nguooif` must give nothing without `--rare`
and `người` with `--rare 1000`. After `tháng`, `mguoifw` must give `mười` at scales 0 and 2: the
words before decide between two candidates. In `--plain`, "today" at margin 4 must be right 97% to
99.6% of the time, near the 98.0% to 99.5% of "Lower fix margins, decided when the word ends"; the
slips differ, so the share fixed is not comparable.

Prediction, before the run, the same on each set unless said.

- Slips the core reads as intended: 8% to 15% with marks typed.
- "today", marks typed, margin 4: 3% to 7% of the mistyped words fixed right; clean words changed at
  most 0.01%. With `--plain`: 9% to 14% fixed right.
- Nearby keys, marks typed, scale 0, margin 4: 30% to 45% fixed right, 96% to 99% of fixes right,
  clean words changed at most 0.02%. Scale 2, margin 4: 25% to 40% fixed right, 98% to 99.5% of
  fixes right, clean words changed at most 0.01%.
- By kind, scale 2, margin 4: a key hit twice, `oo` for `ow`, a neighbouring key, an extra key
  beside and two keys swapped each 35% to 50% fixed right; a key left out, a far key and two slips
  each 10% to 25%.
- `--plain`, scale 0, margin 4: 14% to 22% fixed right, more than "today" because a slip onto a mark
  key shows a marked word that "today" does not look at.
- `--rare 1000`, marks typed: 1 to 3 points more fixed right at the same scale and margin, and clean
  words changed 0.02% to 0.08% at scale 0, margin 4; it needs scale 4 or margin 8 to come under
  0.012%.

The fix is worth building if, with marks typed, some scale and margin on all three sets changes at
most 0.012% of the words typed right (the most the fix changes today, at margin 2), is right at
least 98% of the time and fixes right at least twice as many mistyped words as "today".

Result. The checks passed: after `mọi`, `mguoifw`, `bguoiwd`, `nguoiwff` and `nguwowpif` give
`người` by 9.4 at scale 0 and by 5.4 to 7.4 at scale 2; `nguooif` gives nothing without `--rare`
and `người` by 8.2 with `--rare 1000`; after `tháng`, `mguoifw` gives `mười` (6.4 and 2.4). "today"
in `--plain` at margin 4 is right 98.0% to 98.6% of the time.

Where the mistyped words went, marks typed (share of the scored ones). The script printed these
three counts only from a second run on; that run gave the same figures as the first in every other
line.

| | `wiki` | `subs` | `forum` |
| --- | --- | --- | --- |
| Read as the intended word, left out | 577 | 294 | 533 |
| Scored | 11,026 | 5,153 | 9,514 |
| Shows a word the table knows, so no target | 2,802 (25.4%) | 1,609 (31.2%) | 2,644 (27.8%) |
| Intended word among the candidates | 7,412 (67.2%) | 3,364 (65.3%) | 6,533 (68.7%) |
| Neither | 812 (7.4%) | 180 (3.5%) | 337 (3.5%) |

Marks typed, without `--rare` (mistyped words fixed right / fixes right / words typed right that
were changed, of 73,104, 31,746 and 91,991):

| | `wiki` | `subs` | `forum` |
| --- | --- | --- | --- |
| today, margin 4 | 5.3% / 98.5% / 0.007% | 5.2% / 96.0% / 0.006% | 4.3% / 95.6% / 0.004% |
| today, margin 2 | 6.6% / 94.8% / 0.015% | 7.3% / 92.1% / 0.009% | 6.3% / 92.7% / 0.007% |
| scale 0, margin 0 | 40.5% / 88.8% / 0.090% | 40.3% / 83.3% / 0.079% | 39.2% / 83.1% / 0.077% |
| scale 0, margin 4 | 21.4% / 98.9% / 0.007% | 20.5% / 98.9% / 0.013% | 20.3% / 98.3% / 0.005% |
| scale 2, margin 4 | 15.8% / 99.8% / 0.000% | 13.0% / 99.7% / 0.003% | 13.6% / 99.5% / 0.001% |
| scale 2, margin 2 | 22.5% / 99.4% / 0.004% | 23.7% / 98.9% / 0.009% | 22.1% / 98.8% / 0.002% |
| scale 4, margin 0 | 21.4% / 99.3% / 0.000% | 22.6% / 99.1% / 0.009% | 21.3% / 98.7% / 0.003% |

Fixed right by kind of slip, scale 2, margin 4:

| Kind | `wiki` | `subs` | `forum` |
| --- | --- | --- | --- |
| a key hit twice | 21.9% | 17.9% | 21.3% |
| an extra key beside | 20.0% | 21.5% | 17.3% |
| two keys swapped | 19.8% | 14.9% | 15.1% |
| a neighbouring key | 17.6% | 15.0% | 15.2% |
| `oo` for `ow` or back | 14.6% | 10.2% | 13.7% |
| two slips | 12.1% | 9.0% | 11.1% |
| a far key | 10.1% | 3.0% | 7.3% |
| a key left out | 5.5% | 2.4% | 3.3% |

`--plain` (11,304, 5,259 and 9,778 mistyped words scored; 42.0%, 51.1% and 45.6% of them show a word
the table knows, and 51.1%, 46.2% and 51.1% have the intended word among the candidates):

| | `wiki` | `subs` | `forum` |
| --- | --- | --- | --- |
| today, margin 4 | 11.5% / 98.6% / 0.007% | 11.1% / 98.0% / 0.006% | 11.8% / 98.2% / 0.003% |
| scale 0, margin 4 | 11.2% / 97.2% / 0.008% | 9.1% / 96.0% / 0.013% | 10.5% / 96.0% / 0.004% |
| scale 2, margin 2 | 13.3% / 98.1% / 0.007% | 13.1% / 97.3% / 0.009% | 13.6% / 97.6% / 0.001% |
| scale 2, margin 4 | 8.9% / 99.6% / 0.000% | 6.8% / 99.7% / 0.003% | 7.9% / 99.4% / 0.000% |

`--rare 1000`, marks typed (the intended word is then among the candidates for 8,385, 3,938 and
7,415 of the mistyped words):

| | `wiki` | `subs` | `forum` |
| --- | --- | --- | --- |
| scale 0, margin 4 | 24.3% / 98.7% / 0.015% | 23.9% / 98.5% / 0.038% | 22.9% / 98.2% / 0.025% |
| scale 2, margin 2 | 28.3% / 98.1% / 0.030% | 30.4% / 97.6% / 0.038% | 27.2% / 97.0% / 0.051% |
| scale 2, margin 4 | 20.0% / 99.7% / 0.010% | 17.9% / 98.8% / 0.016% | 17.0% / 98.8% / 0.018% |
| scale 2, margin 6 | 11.0% / 99.8% / 0.001% | 8.2% / 99.8% / 0.009% | 8.6% / 99.8% / 0.008% |
| scale 4, margin 4 | 12.9% / 99.1% / 0.008% | 10.8% / 98.9% / 0.009% | 10.4% / 98.3% / 0.017% |

Each run of the three files took 94 to 100 seconds on 44 copies of the driver.

Against the prediction: most of it missed, on the high side.

- Slips the core reads as intended: 5.0%, 5.4% and 5.3%, not 8% to 15%.
- "today" hit: 4.3% to 5.3% fixed right with marks typed, 11.1% to 11.8% with `--plain`, clean
  words changed at most 0.007%.
- Nearby keys, scale 0, margin 4: 20.3% to 21.4% fixed right, not 30% to 45%. Fixes right (98.3%
  to 98.9%) and clean words changed (at most 0.013%) hit. Scale 2, margin 4: 13.0% to 15.8%, not
  25% to 40%; fixes are right 99.5% to 99.8% of the time, at or above the predicted 98% to 99.5%.
- By kind: none of the five kinds predicted at 35% to 50% passes 22%. A key left out is at 2.4% to
  5.5%, not 10% to 25%; a far key and two slips reach 10% only on `wiki` and, for two slips, on
  `forum`.
- `--plain`, scale 0, margin 4: 9.1% to 11.2%, not 14% to 22%, and below "today" on every set. The
  reason given for expecting more was wrong: with no marks typed, about half of the slips land on a
  word the table knows, which neither fix touches.
- `--rare 1000`: 2.6 to 3.4 points more fixed right at scale 0, margin 4 (predicted 1 to 3) and 3.4
  to 4.9 more at scale 2. Clean words changed are 0.015% to 0.038% at scale 0, margin 4 (`wiki`
  below the predicted 0.02% to 0.08%). Scale 4 at margin 4 does not bring `forum` under 0.012%;
  scale 2 at margin 6 does, on every set.

Conclusion: with marks typed the fix meets the bar set before the run. At scale 2, margin 2 it puts
right 22.1% to 23.7% of the mistyped words, 4.2 to 5.1 times what the fix does today at margin 4;
its fixes are right 98.8% to 99.4% of the time and it changes at most 0.009% of the words typed
right. Scale 4, margin 0 does the same within a point. Both were picked after seeing these files,
and 0.009% on `subs` is 3 words where the bar is 4, so the pick wants a run on lines it has not
seen before anything is built on it.

What holds it back is the context, not the search: the intended word is among the candidates for
two mistyped words in three, and with no margin and no cost the words before pick it for only 40%
of the mistyped words. A quarter to a third of the slips show a word the table already knows and are
never looked at.
`--rare 1000` looks at some of those, but every rare word typed right then becomes a target too: at
a like share of clean words changed (scale 2, margin 6) it fixes 8.2% to 11.0%, less than half of
what scale 2, margin 2 does without it. A slip that lands on a real word (`nguooif` as `nguồi`)
needs a narrower rule than "rare", not measured here.

Typing without marks gains nothing: no scale and margin is right 98% of the time on `subs` while
fixing more than "today".

Limits. The slips are synthetic, drawn from the same seven kinds the candidates are made of, in
shares that were assumed; a writer's real slips are not measured. Only the words before are
context. Telex only. One word in `subs` is 0.003% of its clean words, so the shares of clean words
changed stand on a handful of words. The driver types about 3,400 key strings for each word, 52 ms
on one core: a fix in the input method needs another way to find the candidates.

## 2026-11-27 · The typed-keys fix on lines it was not picked on

Question: "Fixing a word by the keys it was typed with" picked scale 2 with margin 2, and scale 4
with margin 0, after seeing the frozen files, and its share of clean words changed stood on 3 words
in `subs`. Do the two settings still meet that entry's bar on held-out text they were not picked on?

Setup: the same script, table, driver and seed, marks typed, no `--rare`. Three files, none of them
read in that entry:

- `wiki-unseen`: the held-out Wikipedia sentences after the 4,000 of the test set, written by
  `research.wiki_rest`, which stops unless the first 4,000 it finds are `test/wiki` line for line;
  less the lines the frozen file also has. 9,170 lines, 167,878 words by `wc -w`, sha256 prefix
  df836b36f36f0f30.
- `forum-unseen`: lines 1,774 on of `forum-3` and all of `forum-4`, less 5 lines the frozen file
  also has. 2,742 lines, 67,483 words, sha256 prefix 250dbd7b904d002f.
- `social`: the 9,780 ViLexNorm comments as typed, 123,509 words, sha256 prefix 44fa1104f5ecadbe.
  Slang, abbreviations and the writers' own typos are words typed right here, so a change to one of
  them counts as a clean word changed even where it corrects a real typo.

There are no more subtitles to use: by the rule of `fetch_subs` on the same OPUS file (its first
4,000 usable held-out lines are `test/subs` line for line), 116 lines are left.

Seen before this prediction: the line and word counts above. The count of shared lines was checked
with the frozen forum file against itself (3,911 of 3,911 distinct lines found). Nothing from the
script on these files.

Prediction, before the run.

- `wiki-unseen`. "today", margin 4: 4.8% to 5.8% of the mistyped words fixed right, 97.5% to 99.2%
  of fixes right. Scale 2, margin 2: 21% to 24% fixed right, 99.0% to 99.7% of fixes right, at most
  0.008% of the words typed right changed. Scale 4, margin 0: 20% to 23%, 98.8% to 99.6%, at most
  0.005%.
- `forum-unseen`. "today", margin 4: 3.8% to 5.0% fixed right, 94.5% to 98.0% of fixes right. Scale
  2, margin 2: 20% to 24%, 98.2% to 99.3%, at most 0.008%. Scale 4, margin 0: 19.5% to 23%, 98.0%
  to 99.2%, at most 0.008%.
- `social`. Slips the core reads as intended: 4.5% to 6%. "today", margin 4: 2% to 4% fixed right,
  0.02% to 0.08% of the words as typed changed. Scale 2, margin 2: 12% to 18% fixed right, 96% to
  98.5% of fixes right, 0.03% to 0.15% of the words as typed changed.

The pick is confirmed if scale 2 with margin 2 meets the bar on `wiki-unseen` and on `forum-unseen`:
at most 0.012% of the words typed right changed, 98% of fixes right, twice what "today" fixes right
at margin 4. `social` has no bar: it shows what the fix costs on writing full of words the table
lacks.

Result (mistyped words fixed right / fixes right / words typed right that were changed, of 160,078,
66,249 and 118,316; 21,112, 6,955 and 14,043 mistyped words scored). The run took 159 seconds.

| | `wiki-unseen` | `forum-unseen` | `social` |
| --- | --- | --- | --- |
| today, margin 4 | 6.0% / 99.0% / 0.005% | 4.6% / 95.5% / 0.012% | 2.2% / 93.4% / 0.043% |
| scale 2, margin 2 | 26.0% / 99.6% / 0.002% | 24.0% / 98.5% / 0.018% | 10.8% / 96.6% / 0.056% |
| scale 2, margin 4 | 19.1% / 99.8% / 0.000% | 15.2% / 99.5% / 0.005% | 5.2% / 99.1% / 0.010% |
| scale 4, margin 0 | 25.0% / 99.5% / 0.002% | 23.2% / 98.7% / 0.021% | 10.3% / 98.1% / 0.037% |

The core read 4.9%, 5.4% and 5.1% of the slips as the intended word. Of the others, 64.7%, 68.4%
and 62.0% have the intended word among the candidates.

Against the prediction.

- `wiki-unseen`: more is fixed right than predicted, by "today" (6.0%, not 4.8% to 5.8%) and by both
  settings (26.0% and 25.0%, not 21% to 24% and 20% to 23%). Fixes right and clean words changed hit.
- `forum-unseen`: "today" hit; scale 2 with margin 2 hit on fixed right (24.0%) and fixes right
  (98.5%); scale 4 with margin 0 fixes 23.2%, a little over the predicted 23%. Clean words changed
  missed for both: 0.018% and 0.021%, not at most 0.008%.
- `social`: hit, except scale 2 with margin 2 fixed right, 10.8% and not 12% to 18%.

The pick is not confirmed. Scale 2 with margin 2 meets the bar on `wiki-unseen` and misses it on
`forum-unseen`, where it changes 12 of the words typed right (0.018%) against a bar of 0.012%, which
is what "today" changes there at margin 4 (8 words).

After the result, the words behind those shares were listed with `--changed`, added for this, on the
three frozen files and the two unseen ones (423,168 words typed right; the counts agree with the
tables). One reader sorted them, with the line in view for `forum-unseen` and from the word alone
elsewhere, counting a word as real when unsure.

| | Changed | The text had a typo, put right | A real word changed |
| --- | --- | --- | --- |
| today, margin 4 | 27 | 8 | 19 |
| scale 2, margin 2 | 24 | 10 | 14 |
| scale 2, margin 4 | 5 | 4 | 1 |

On `forum-unseen`, 8 of the 12 are typos the forum text has (`khsch`, `khhoong`, `tranhh`, `dwuaj`)
fixed to the word meant; the other 4 are `oki` once and `quad` three times. Every real word changed,
by either fix, is a foreign word or a name (`stones`, `argentine`, `olaf`, `jw`, `planets`, `voip`).

Conclusion: by the measure set before the run, margin 2 at scale 2 does not hold on unseen forum
text, so it is not the setting to ship as the default. Scale 2 with margin 4 meets the bar on all
five files, frozen and unseen: at most 0.005% of the words typed right changed, 99.5% to 99.8% of
fixes right, and 13.0% to 19.1% of the mistyped words fixed right against 4.3% to 6.0% for "today".
It was not the setting named beforehand, so this is a second pick, made on files that include the
unseen ones.

The measure itself overstates the harm on forum text: test lines carry their writers' typos, and a
fix that puts one right is counted as a clean word changed. Read by hand, the typed-keys fix at
margin 2 changes fewer real words than the fix does today at margin 4 (14 against 19 in 423,168),
all of them foreign words or names, which an input method can keep out of the fix by other means
(its own English list); that was not measured. On `social`, at the same share of words changed
(0.010%), it fixes 5.2% of the slips and "today" 1.1% (margin 6).

Limits as in the entry before: synthetic slips in assumed shares, the words before as the only
context, Telex only. The hand sorting is one reader's, after the result.

## 2026-11-27 · A search for the typed-keys fix that an input method can afford

Question: the two entries before found the candidates by typing every key string one or two slips
away through the core, too many to type when a word ends. How much of the fix is left when the
search stops at one slip, and when it also leaves out the two kinds of slip that need a key string
for every other letter?

Setup: `scripts/ngosen_near.rs` with `NGOSEN_NEAR_WAYS` and `NGOSEN_NEAR_COUNT`, on the 2,000 known
forms of the speed test (6.1 keys on average), one core:

| Search | Key strings typed per word | Time per word |
| --- | --- | --- |
| all: one slip, or two that are neither `f`, `e` nor `i` | 969 | 52.9 ms |
| `one`: one slip of any kind | 342 | 16.5 ms |
| `narrow`: one slip, neither `f` (a far key instead) nor `i` (a key left out, not of a doubled pair) | 42 | 2.2 ms |

Each string is counted once; the 3,400 of the first entry counted them as generated, repeats
included. `research.telex_typo --ways one|narrow` keeps, of the candidates the full search finds,
those such a search would find. Checked on the 2,000 forms: the driver's own narrowed search lists
the same words with the same kinds as the script's filter, 2,000 lines of 2,000, for `one` and for
`narrow`. Same table, driver, seed and files as before: the frozen `wiki`, `subs` and `forum` and
the two unseen files, marks typed, no `--rare`. The setting is scale 2 with margin 4, which met the
bar on all five; margin 2 is printed too.

Seen before this prediction: the table above; that `mguoifw` and `nguwowpif` still give `người` in
the narrow search (the extra `p` counts as `e`, 2 units, since `o` is two keys before it), that
`mguoiwff` (two slips) gives nothing in `one`, and that `zguoifw` (a far key) gives nothing in
`narrow`. No figure on the test files with `--ways`.

Prediction, before the run, scale 2, margin 4, on each of the five files. With all ways 15.8%,
13.0%, 13.6%, 19.1% and 15.2% of the mistyped words are fixed right.

- `one`: 1.0 to 1.6 points fewer fixed right: what two slips gave. Fixes right within 0.3 points
  of all ways; no more than one more clean word changed on any file.
- `narrow`: 1.8 to 3.0 points fewer than all ways. Fixes right within 0.3 points; no more than one
  more clean word changed on any file. It stays at twice what "today" fixes right on four files
  and may fall just short on `subs` (10.0% to 11.2% against 10.4%).
- At margin 2, `narrow` fixes right 2.5 to 4.5 points fewer than all ways.

The narrow search is the one to build if, at scale 2 with margin 4 on every file, it keeps at least
85% of what all ways fix right and changes at most one clean word more.

Result. `--ways all` printed the figures of the two entries before again, line for line on the
frozen files. Scale 2, margin 4 (mistyped words fixed right / fixes right / words typed right that
were changed):

| | all ways | `one` | `narrow` |
| --- | --- | --- | --- |
| `wiki` | 15.8% / 99.8% / 0.000% | 15.1% / 99.9% / 0.000% | 14.2% / 99.8% / 0.000% |
| `subs` | 13.0% / 99.7% / 0.003% | 12.8% / 99.7% / 0.003% | 12.6% / 99.5% / 0.003% |
| `forum` | 13.6% / 99.5% / 0.001% | 13.1% / 99.5% / 0.001% | 12.6% / 99.5% / 0.001% |
| `wiki-unseen` | 19.1% / 99.8% / 0.000% | 18.0% / 99.9% / 0.000% | 17.1% / 99.9% / 0.000% |
| `forum-unseen` | 15.2% / 99.5% / 0.005% | 14.8% / 99.7% / 0.006% | 14.4% / 99.7% / 0.006% |

At margin 2 the narrow search fixes right 19.8%, 21.7%, 20.0%, 22.9% and 22.0%, against 22.5%,
23.7%, 22.1%, 26.0% and 24.0% with all ways. The intended word is among the candidates of the
narrow search for 55.1%, 54.3%, 57.0%, 53.4% and 57.1% of the mistyped words, against 67.2%, 65.3%,
68.7%, 64.7% and 68.4%.

Against the prediction: the loss is smaller than predicted on four files of five.

- `one`: 0.7, 0.2, 0.5, 1.1 and 0.4 points fewer fixed right, where 1.0 to 1.6 were predicted;
  only `wiki-unseen` is in the range. Fixes right and clean words changed hit (one more word on
  `forum-unseen`).
- `narrow`: 1.6, 0.4, 1.0, 2.0 and 0.8 points fewer, where 1.8 to 3.0 were predicted; again only
  `wiki-unseen` is in the range. Fixes right within 0.2 points; one more clean word changed on
  `forum-unseen`, none elsewhere. It stays above twice "today" on every file, `subs` included
  (12.6% against 10.4%), which the prediction doubted.
- Margin 2, `narrow`: 2.7, 2.0, 2.1, 3.1 and 2.0 points fewer, where 2.5 to 4.5 were predicted.

Conclusion: the narrow search is the one to build. For 42 key strings a word in place of 969 it
keeps 89.5% to 96.9% of what all ways fix right at scale 2 with margin 4 and changes one clean word
more on one file. Two slips and the two wide kinds find the intended word for another 11 to 12
mistyped words in 100, but at 2 units or more each they seldom win by the margin. The time is the
driver's, 2.2 ms a word on one core; the input method's own search has yet to be timed. Limits as
in the two entries before.

## 2026-11-27 · The typed-keys fix in the crate

Question: does `Typing::fix_nearby` decide as `research.telex_typo` does at scale 2? Setup:
`research.telex_typo TABLE FILES --ways narrow --write-fixes OUT` on the released small table and
the five files of the entry before writes, for each distinct word shown with the words before it
that has nearby words, the fix and its margin: 36,718 decisions, 2,269 of them with no nearby word
common enough. `cargo run --release --example nearby_check TABLE OUT` pushes the words before as
typed, then the word, and asks the crate.

One thing changed in the script first, and `--ways all` printed the tables of the entry before
again with no line different: a candidate must now be a share of the table's words (1.87e-6, which
is 1,000 occurrences in this table), so the rule also means something on a small fixture table.

No prediction was written before this run; the aim of the port was the same decision on every line.
For the control the expectation was stated first: with the crate's scale set to 1, over 100
decisions on the other side of the margin and a largest difference of at least 1.0.

Result: 36,718 decisions, 36,718 the same fix, none on the other side of `FIX_MARGIN`, largest
margin difference 0; 7,910 fixes are made at the margin. The control: 36,292 the same fix, 1,762 on
the other side, largest difference 2.0. The fixture `tiny.nearby` holds eight decisions for
`cargo test`; with the scale at 1, or with two candidates of one spelling left to compete, that
test and one unit test fail and no other.

Conclusion: the crate makes the fix that was measured. What it does in an input method depends on
the nearby words that input method finds, which is not part of the crate.

## 2026-11-27 · A second decision for the typed-keys fix, once the next word is typed

Question: the typed-keys fix decides a word when it ends, with the words before it as its only
context, and at margin 4 it fixes 12.6% to 17.1% of the mistyped words. How many more does it fix
when a word that misses the margin is decided once more after the next word, with that word as
context too, and how many more of the words typed right does it change?

Setup: `research.telex_typo --then MARGIN`. A word that reaches MARGIN at its end is fixed there as
before. One that does not is rated again when the word after it ends, by every trigram that holds
it, and fixed when it then beats the runner-up and keeping by the margin of the table row; the last
word of a run gets no second decision. The word after is taken as typed right. Same table, driver,
seed and narrow search as the entry before last, scale 2, `--then 4`.

Seen before this prediction, all on the frozen `wiki`, `subs` and `forum`. A one-off script split
their 25,693 mistyped words (those the core does not read as intended): 27.5% show a word the table
has, so they are no target; 8.8% have no nearby word common enough; 8.0% have nearby words, the
intended one not among them; 55.7% have it. At the word's end the intended word is the best
candidate for 52.4%, 13.3% are fixed right at margin 4, and 38.8% have the intended word in front
but short of the margin over keeping. Of the words with the intended word nearby, 71.1% have a word
after them. Then `--then 4` on the same files (mistyped words fixed right / fixes right / words typed
right that were changed):

| | `wiki` | `subs` | `forum` |
| --- | --- | --- | --- |
| at the word's end, margin 4 | 14.2% / 99.8% / 0.000% | 12.6% / 99.5% / 0.003% | 12.6% / 99.5% / 0.001% |
| and again at margin 6 | 23.1% / 99.8% / 0.000% | 21.9% / 99.7% / 0.003% | 22.1% / 99.6% / 0.003% |
| and again at margin 4 | 27.3% / 99.8% / 0.001% | 27.5% / 99.7% / 0.003% | 27.0% / 99.4% / 0.005% |
| and again at margin 2 | 31.5% / 99.4% / 0.004% | 33.3% / 99.5% / 0.003% | 32.5% / 99.1% / 0.007% |

The one-off script also tried two words after: no better than one (26.2% against 27.3% over the
three files at margin 4). Nothing with `--then` was run on the unseen files.

Prediction, before the run, on the files of "The typed-keys fix on lines it was not picked on",
second decision at margin 4.

- `wiki-unseen` (17.1% / 99.9% / 0.000% at the word's end): 30.5% to 34.5% fixed right, 99.5% to
  99.9% of fixes right, at most 0.004% of the words typed right changed. At margin 2: 34.5% to 39%,
  99.0% to 99.6%, at most 0.008%.
- `forum-unseen` (14.4% / 99.7% / 0.006%): 28.5% to 32.5% fixed right, 99.0% to 99.6% of fixes
  right, 0.008% to 0.018% of the words typed right changed, most of them typos of the forum text.
  At margin 2: 33% to 38%, 98.6% to 99.3%, 0.012% to 0.025%.
- `social`, whose narrow search was not run before. At the word's end: 4.5% to 5.2% fixed right,
  98.8% to 99.4% of fixes right, 0.008% to 0.012% of the words as typed changed. With the second
  decision at margin 4: 9% to 12%, 98.0% to 99.2%, 0.02% to 0.05%.

The second decision is worth building if, at margin 4 on `wiki-unseen` and on `forum-unseen`, it
fixes right at least 1.7 times what the decision at the word's end does, at least 99% of its fixes
are right, and it changes at most 0.012% of the words typed right. The prediction for `forum-unseen`
says the last may fail by that count.

Result (mistyped words fixed right / fixes right / words typed right that were changed, of 160,078,
66,249 and 118,316; 21,112, 6,955 and 14,043 mistyped words scored). The run took 139 seconds.

| | `wiki-unseen` | `forum-unseen` | `social` |
| --- | --- | --- | --- |
| at the word's end, margin 4 | 17.1% / 99.9% / 0.000% | 14.4% / 99.7% / 0.006% | 5.0% / 99.6% / 0.006% |
| and again at margin 6 | 26.7% / 99.8% / 0.001% | 24.9% / 99.7% / 0.011% | 9.0% / 99.4% / 0.014% |
| and again at margin 4 | 30.6% / 99.8% / 0.001% | 30.1% / 99.6% / 0.017% | 12.2% / 99.1% / 0.024% |
| and again at margin 2 | 34.4% / 99.6% / 0.001% | 36.0% / 99.1% / 0.026% | 17.2% / 98.3% / 0.064% |

Against the prediction, margin 4 first.

- `wiki-unseen`: hit on all three, fixed right at the low end of the range (30.6% in 30.5% to
  34.5%). At margin 2 it fixes 34.4%, just under the predicted 34.5% to 39%.
- `forum-unseen`: hit on all three, the share of words typed right changed where predicted (0.017%
  in 0.008% to 0.018%). At margin 2 that share is 0.026%, just over the predicted 0.025%.
- `social`: at the word's end fixed right hit (5.0%), and it is safer than predicted: 99.6% of
  fixes right, not 98.8% to 99.4%, and 0.006% changed, not 0.008% to 0.012%. With the second
  decision it fixes 12.2%, just over the predicted 9% to 12%; the other two hit.

By the measure set before the run the second decision is not confirmed: it fixes right 1.8 and 2.1
times what the decision at the word's end does, with 99.8% and 99.6% of its fixes right, but on
`forum-unseen` it changes 11 of the words typed right (0.017%) against a bar of 0.012%, as the
prediction said it might.

After the result, `--changed 2 4` listed the words behind that share on the three frozen files and
the two unseen ones (423,168 words typed right), with and without `--then 4`. One reader sorted them
from the word alone, counting a word as real when unsure.

| | Changed | The text had a typo, put right | A real word changed |
| --- | --- | --- | --- |
| at the word's end, margin 4 | 6 | 3 | 3 |
| and again at margin 4 | 19 | 12 | 7 |

On `forum-unseen` 9 of the 11 are typos of the forum text fixed to the word meant (`khsch`, `khsc`,
`dwuaj`, `cihsnh`, `khhufng`, `khhoong`, `khhi`, `cuocj`, `tranhh`); the other two, `oki` and
`quant`, are changed at the word's end already. The four real words the second decision adds over
the five files are `deutscher`, `caribbe`, `empore` and `hnay` (short for `hôm nay`), next to
`stones`, `oki` and `quant`. "Today's" fix at margin 4 changes 19 real words in the same text.

Conclusion: the second decision is the largest gain measured for this fix so far. At the same margin
it about doubles the mistyped words fixed right, to 30% on unseen Wikipedia and forum text and 12% on
social-media comments, and its fixes are as often right. By the count set beforehand it fails on
unseen forum text; read by hand, what it adds there is forum typos put right, and over five files
it changes 4 more real words in 423,168, all foreign words or slang. It is built on that reading,
which was made after the result. What it costs the person typing was not measured: the word changes
after the next one is on the screen, one word behind the cursor.

Limits as before: synthetic slips in assumed shares, Telex only, and the word after is taken as
typed right. Of the mistyped words 27.5% still show a word the table has and are never looked at.

## 2026-11-27 · The second decision in the crate

Question: does a run with `Run::fixing_again` make the second decision as `research.telex_typo
--then` does? Setup: `--write-fixes OUT --then 4 --ways narrow` on the released small table and the
five files writes, for each distinct word with nearby words that has a word after it, the fix and
its margin with that word as context: 26,636 decisions. `nearby_check` pushes the words before as
typed, the word, the word after as typed, and asks `Typing::fix_nearby` about the word, which is
what the run asks when the next word ends.

Stated before the run: every decision the same, none on the other side of `FIX_MARGIN`; and for the
control, the crate's scale set to 1, over 100 decisions on the other side and a largest difference
of at least 1.0.

Result: 26,636 decisions, 26,636 the same fix, none on the other side of the margin, largest margin
difference 0; 12,943 fixes are made at the margin. The control: 26,440 the same fix, 1,404 on the
other side, largest difference 2.0. The fixture `tiny.nearby-after` holds six such decisions for
`cargo test`. In the run itself, with the second decision never made when a word is pushed, three
unit tests fail and no other; made whether or not `fixing_again` is set, one fails.

Conclusion: the crate makes the second decision that was measured. A run asks it only for the word
right before the one that just ended, once; a word taken back and typed again does not ask again.

## 2026-11-27 · Slips that land on a word the table has

Question: 27.5% of the mistyped words show a word the table has seen (`lafn` for `lafm` shows
`làn`), so the typed-keys fix never looks at them. How many does it fix when such a word is a target
too, and how many of the words typed right does it then change? Every word typed right becomes a
target, so the second number is the one that decides.

Setup: `research.telex_typo --rare N`, which makes a target of a shown word the table has seen fewer
than N times, with `--ways narrow`, scale 2 and `--then M`; the row of margin M is then the fix with
both decisions at M. Keeping the word is rated as the word itself, not as `<unk>`. N is 1,000,
100,000 and 10^12 (every word). The targets `--rare` adds are other cases than the ones without it,
whose decisions do not change, so a setting "unknown words at margin 4, known words at margin M" is
the row without `--rare` at `--then 4` plus the difference, at `--then M`, between the rows with and
without `--rare`. Same table, driver and seed as the entry before.

Prediction, before any run, on the frozen `wiki` and `forum` (27.3% / 99.8% / 0.001% and 27.0% /
99.4% / 0.005% without `--rare`: mistyped words fixed right / fixes right / words typed right that
were changed):

- Every word a target, margin 4: 33% to 40% fixed right, 95% to 98.5% of fixes right, 0.05% to 0.3%
  of the words typed right changed.
- Every word a target, the known ones at margin 8: 1 to 3 points more fixed right than without
  `--rare`, and at most 0.02% more of the words typed right changed.
- `--rare 1000`, margin 4: 1.5 to 3.5 points more fixed right, 0.005% to 0.02% of the words typed
  right changed.

Worth building if some setting, on `wiki-unseen` and on `forum-unseen`, fixes right at least 4
points more of the mistyped words than the fix does now, with at least 99% of all fixes right and
at most 0.012% of the words typed right changed. The prediction is that none does: the settings that
stay under 0.012% add 1 to 3 points.

Result on the frozen files (mistyped words fixed right / fixes right / words typed right that were
changed, of 73,104, 31,746 and 91,991; 11,026, 5,153 and 9,514 mistyped words scored). "At M" is the
setting described above: unknown words at margin 4, the known words `--rare` adds at margin M. After
the first twelve runs `--rare 10000` and `--then 10` were added, and the table of
`research.telex_typo` got its three counts: shares put together from percentages with one decimal
were up to 0.3 points off on fixes right.

| Known words that are targets | `wiki` | `subs` | `forum` |
| --- | --- | --- | --- |
| none, the fix as it is | 27.3% / 99.8% / 0.001% | 27.5% / 99.7% / 0.003% | 27.0% / 99.4% / 0.005% |
| every word, at 4 | 39.3% / 96.6% / 0.398% | 44.0% / 95.7% / 0.410% | 39.3% / 94.8% / 0.700% |
| every word, at 8 | 35.6% / 99.3% / 0.029% | 38.5% / 99.3% / 0.076% | 35.2% / 98.6% / 0.073% |
| seen under 100,000 times, at 8 | 34.7% / 99.4% / 0.018% | 37.6% / 99.3% / 0.050% | 34.3% / 98.7% / 0.057% |
| seen under 100,000 times, at 10 | 32.9% / 99.6% / 0.012% | 34.9% / 99.7% / 0.022% | 32.5% / 99.3% / 0.034% |
| seen under 10,000 times, at 8 | 33.1% / 99.4% / 0.005% | 36.0% / 99.5% / 0.032% | 32.9% / 98.7% / 0.029% |
| seen under 10,000 times, at 10 | 31.9% / 99.6% / 0.004% | 33.8% / 99.7% / 0.016% | 31.5% / 99.3% / 0.017% |
| seen under 1,000 times, at 4 | 33.0% / 97.9% / 0.023% | 35.2% / 97.8% / 0.016% | 32.8% / 97.8% / 0.040% |
| seen under 1,000 times, at 6 | 32.2% / 99.0% / 0.012% | 34.4% / 98.7% / 0.016% | 31.9% / 98.6% / 0.024% |
| seen under 1,000 times, at 8 | 31.4% / 99.4% / 0.003% | 33.3% / 99.5% / 0.009% | 31.0% / 99.1% / 0.016% |
| seen under 1,000 times, at 10 | 30.6% / 99.6% / 0.003% | 32.0% / 99.6% / 0.009% | 30.1% / 99.3% / 0.012% |

Against the prediction, on `wiki` and `forum`: all three missed, the same way.

- Every word a target, margin 4: fixed right hit (39.3% on both). Fixes right hit on `wiki` (96.6%)
  and fell just under on `forum` (94.8%). The words typed right changed missed: 0.398% and 0.700%,
  not 0.05% to 0.3%.
- Every word, the known ones at margin 8: 8.3 and 8.2 points more fixed right, not 1 to 3, and
  0.028% and 0.068% more of the words typed right changed, not 0.02% at most.
- `--rare 1000`, margin 4: 5.7 points more on both, not 1.5 to 3.5, and 0.023% and 0.040% of the
  words typed right changed, not 0.005% to 0.02%.

A slip onto a known word is fixed far more often than predicted, at a high margin too, and a word
typed right is changed far more often. No setting meets the bar on `forum`; "seen under 1,000 times,
at 8" and "seen under 10,000 times, at 10" meet it on `wiki` and miss on `forum` by 4 and 5 words.

After the result, `--changed 2 8 --rare 1000 --then 8` listed the 14 words typed right that the
known words at margin 8 change on the three files, and one reader sorted them with the line in view.
Eight are typos of the text put right (`hướng đẫn`, `có lé rằng`, `lịnh vực`, `xụp đổ`,
`dức hạnh`, `bõ rơi`, `đia vị`, `trằn Anh` for `Trần Anh`), one is a typo changed to another
wrong word (`dnah dự` to `đánh`), and five are real words: the brand `A'pieu` four times, changed
to `liệu`, and `empore`, which the fix as it is changes at this margin too.

Before the unseen files. The bar above cannot be met on `forum-unseen`: the fix as it is changes
0.017% of the words typed right there (11 words, 9 of them typos of the text), which was not looked
up when the bar was written. It stays as written, so by it the answer is already no. A second
reading is set here, before any run on the unseen files, of what a setting adds to the fix as it
is: at least 4 points more of the mistyped words fixed right on `wiki-unseen` and on
`forum-unseen`, at least 99% of all fixes right, and among the words typed right that it changes
and the fix as it is does not, read with the line in view and counted as real when unsure, real
words that are at most 0.006% of the words typed right (9 of 160,078 and 3 of 66,249).

The settings run are "seen under 1,000 times" and "seen under 10,000 times", each at 8 and at 10,
and "seen under 100,000 times" at 10. Prediction (30.6% / 99.8% / 0.001%, 30.1% / 99.6% / 0.017% and
12.2% / 99.1% / 0.024% as the fix is, on `wiki-unseen`, `forum-unseen` and `social`):

- Seen under 1,000 times, at 8. `wiki-unseen`: 3.5 to 5.0 points more fixed right, 99.2% to 99.7%
  of fixes right, 0.002% to 0.006% of the words typed right changed. `forum-unseen`: 3.2 to 4.8
  points more, 98.9% to 99.5%, 0.024% to 0.036%. `social`: 1.0 to 2.5 points more, 98.2% to 99.0%,
  0.030% to 0.050%.
- Seen under 10,000 times, at 10. `wiki-unseen`: 3.8 to 5.5 points more, 99.3% to 99.8%, 0.002% to
  0.008%. `forum-unseen`: 3.6 to 5.4 points more, 99.0% to 99.5%, 0.024% to 0.040%. `social`: 1.2
  to 3.0 points more, 98.2% to 99.0%, 0.030% to 0.055%.
- By the second reading "seen under 10,000 times, at 10" passes on both files, and "seen under
  1,000 times, at 8" falls short of 4 points on one of them. On `forum-unseen` 1 to 3 of the words
  either adds are real words.

Result on the unseen files (of 160,078, 66,249 and 118,316 words typed right; 21,112, 6,955 and
14,043 mistyped words scored). The row of the fix as it is repeats the entry on the second decision
to the digit. The thirteen runs, side by side, took 14 minutes.

| Known words that are targets | `wiki-unseen` | `forum-unseen` | `social` |
| --- | --- | --- | --- |
| none, the fix as it is | 30.6% / 99.8% / 0.001% | 30.1% / 99.6% / 0.017% | 12.2% / 99.1% / 0.024% |
| seen under 1,000 times, at 8 | 34.9% / 99.4% / 0.004% | 34.2% / 99.3% / 0.044% | 15.0% / 98.3% / 0.138% |
| seen under 1,000 times, at 10 | 34.1% / 99.6% / 0.001% | 33.2% / 99.4% / 0.026% | 14.1% / 98.9% / 0.086% |
| seen under 10,000 times, at 8 | 37.1% / 99.4% / 0.006% | 36.5% / 99.2% / 0.085% | 16.2% / 97.7% / 0.255% |
| seen under 10,000 times, at 10 | 35.9% / 99.6% / 0.002% | 35.0% / 99.4% / 0.038% | 14.7% / 98.8% / 0.127% |
| seen under 100,000 times, at 10 | 37.2% / 99.6% / 0.005% | 35.9% / 99.4% / 0.048% | 15.2% / 98.7% / 0.145% |

Against the prediction.

- Seen under 1,000 times, at 8. `wiki-unseen`: hit on all three (4.3 points more, 99.4%, 0.004%).
  `forum-unseen`: 4.1 points more and 99.3% hit; the words typed right changed missed, 0.044% where
  0.024% to 0.036% was predicted. `social`: 2.8 points more, just over the 1.0 to 2.5 predicted;
  98.3% hit; the words typed right changed missed by far, 0.138% where 0.030% to 0.050% was
  predicted, 163 words where the fix as it is changes 28.
- Seen under 10,000 times, at 10. `wiki-unseen` and `forum-unseen`: hit on all three (5.4 and 4.9
  points more, 99.6% and 99.4%, 0.002% and 0.038%). `social`: 2.5 points more and 98.8% hit; the
  words typed right changed missed by far, 0.127% where 0.030% to 0.055% was predicted.
- The second reading: missed for both settings, and not as predicted. Both add 4 points on both
  files with 99% of fixes right. Read with the line in view, the words typed right that only the
  setting changes are, for "seen under 1,000 times, at 8", 5 on `wiki-unseen` (1 real: the name
  `chol`) and 18 on `forum-unseen`, 4 of them real (`FDI`, `lênh đênh`, `sới bạc` and `pim`, slang
  for `phim`) against 3 allowed; the other 14 are typos of the text put right (`ban hảnh`,
  `đòng phục`, `tìm hiều`, `phầm mềm`). For "seen under 10,000 times, at 10" they are 2 on
  `wiki-unseen` (1 real: `zu`) and 14 on `forum-unseen`, at least 5 of them real (`ck`, short for
  `chồng`, three times and `nầy` twice), where 1 to 3 were predicted; for two more, `bô` and
  `gậy`, the file has a typo and a real use and the list does not say which was changed.

On `social`, which the second reading leaves out, the 20 changes made most often by "seen under
1,000 times, at 8" are 68 of its 143 at margin 8, and most are spellings the writer chose:
`ròi` (11 times), `đii`, `pà`, `nhưg`, `cviec`, `bnhieu`, `bme`, `bgio`, `khum`, `iem`, `bâyh`.
Several go to a word that was not meant: `cviec` to `việc`, `bme` to `mẹ`, `khum` to `khu`, `nhưg`
to `như`.

Conclusion: not worth building, by the bar as written and by the second reading. A slip that lands
on a rare known word can be fixed, 4 to 5 points more of the mistyped words on edited text with
99.4% of fixes right. But how often the table has seen a word does not tell a slip from a name, an
abbreviation or a chat spelling. On forum text most of what the setting changes is a typo put
right and a few real words go with them; on chat text it changes five to six times the words typed
right that the fix changes now, for 2.5 to 2.8 points more fixed. With one mistyped word in fifty,
that is one word typed right changed in about 900 against one more slip fixed in about 1,800. The
fix stays on words the table does not have.

What is left of the mistyped words, on `wiki-unseen` and `forum-unseen` with the narrow search at
margin 4: 26% and 28% show a known word (this entry); 21% and 15% have no intended word within the
narrow search (the entry on the search: all ways add 0.4 to 2.0 points at 23 times the candidates);
23% and 27% have it nearby and are not fixed, mostly short of the margin, which the strength setting
already trades against words typed right.

## 2026-11-28 · A mark key left out

Question: a Telex word with one mark key left out (`nguoif` for `nguowif`, `dduowc` for `dduowcj`)
mostly shows a word the table has seen, often a typo of its corpus (`đươc`, `ngươi`, the keys
`nguoif` themselves), so the typed-keys fix never looks at it, and the narrow search does not try a
mark key left out. How many of these does the fix put right when (a) the search tries a mark key
left out, and (b) a word the table saw rarely is a target too, but only for words that differ from
it in marks? The entry before shows that a rare known word as a target for any nearby word changes
chat spellings (`cviec` to `việc`, `khum` to `khu`); (b) cannot change letters, except where the
core shows the keys, so most of those are out of its reach. `ròi` to `rồi` is not.

Setup: `research.telex_typo` at scale 2, with `--ways marks` (the narrow search and a mark key `s f r
x j w` left out, one unit like the other near slips) and `--marks N` for (b), N 1,000, 10,000,
100,000 and 10^12. Each setting is run with `--slip mixed` (the slips of the entries before) and
`--slip mark` (each run's mistyped word has one key left out that changes only marks: a mark key
after a vowel, or the second of aa, ee, oo, dd); both have the same words typed right. As in the
entry before, "at M" means unknown words at margin 4 with the marks search, and the targets
`--marks` adds at margin M: the row of `--ways marks --then 4` plus the difference, at `--then M`,
between the rows with and without `--marks`. Same table, driver and seed as the entry before.

What this does not model: Ngó Sen marks a word typed with no mark key at all from the words around
it, so `khong` and `nguoi` are put right there before this fix; here they count as mistyped words
the fix did not fix.

Prediction, before any run, on the frozen `wiki` and `forum` (mistyped words fixed right / fixes
right / words typed right that were changed):

- `--slip mark`, the fix as it is (`--ways narrow --then 4`): 10% to 22% fixed right; a doubled
  vowel left out often shows a word the table lacks, a mark key left out rarely.
- `--slip mark`, `--ways marks`, unknown words only, at 4: 3 to 8 points more than the fix as it is.
- `--slip mark`, seen under 1,000 times, at 8: 8 to 18 points more than the fix as it is; seen
  under 10,000 times, at 10: 10 to 22 points more.
- `--slip mixed`: the marks search adds 0.3 to 1.5 points; seen under 1,000 times at 8 adds 1 to 3
  points in all, with 99% or more of fixes right.
- Words typed right changed: the marks search adds at most 0.002%. Seen under 1,000 times at 8:
  0.002% to 0.010% on `wiki`, 0.005% to 0.025% on `forum`; every word at 8: 0.02% to 0.08%.

Worth an experimental setting, off by default, if some setting, on `wiki-unseen` and on
`forum-unseen`, puts right at least 10 points more of the `--slip mark` words than the fix as it is,
keeps 99% of all fixes right with `--slip mixed`, and among the words typed right that it changes
and the fix as it is does not, read with the line in view and counted as real when unsure, has real
words at most 0.006% of the words typed right (the second reading of the entry before), with at most
0.060% of the words typed right on `social` changed in all (0.024% as the fix is; "seen under 1,000
times, at 8" of the entry before changed 0.138%).

Result on the frozen files (mistyped words fixed right / fixes right / words typed right that were
changed; the same 73,104, 31,746 and 91,991 words typed right as the entry before, and 11,026, 5,153
and 9,514 mistyped words with `--slip mixed`). The rows of the fix as it is with `--slip mixed`
repeat the entry before to the digit.

| `--slip mark` | `wiki` | `subs` | `forum` |
| --- | --- | --- | --- |
| the fix as it is | 3.8% / 99.5% / 0.001% | 4.2% / 99.5% / 0.003% | 3.5% / 99.7% / 0.005% |
| marks search, unknown words at 4 | 4.3% / 100.0% / 0.001% | 4.3% / 99.5% / 0.003% | 3.8% / 99.7% / 0.005% |
| seen under 1,000 times, at 8 | 9.4% / 99.9% / 0.005% | 9.0% / 99.3% / 0.016% | 8.8% / 99.5% / 0.014% |
| seen under 10,000 times, at 8 | 14.2% / 99.9% / 0.007% | 14.7% / 99.3% / 0.032% | 14.1% / 99.5% / 0.029% |
| seen under 10,000 times, at 10 | 12.1% / 99.9% / 0.004% | 12.2% / 99.5% / 0.019% | 11.6% / 99.6% / 0.017% |
| seen under 100,000 times, at 8 | 20.5% / 99.9% / 0.018% | 20.8% / 99.4% / 0.047% | 21.0% / 99.6% / 0.060% |
| seen under 100,000 times, at 10 | 16.8% / 99.9% / 0.011% | 16.3% / 99.5% / 0.028% | 16.4% / 99.7% / 0.042% |
| every word, at 8 | 45.1% / 99.9% / 0.027% | 48.3% / 99.8% / 0.072% | 45.2% / 99.7% / 0.089% |
| every word, at 10 | 34.3% / 100.0% / 0.016% | 34.8% / 99.8% / 0.038% | 32.8% / 99.8% / 0.052% |

| `--slip mixed` | `wiki` | `subs` | `forum` |
| --- | --- | --- | --- |
| the fix as it is | 27.3% / 99.8% / 0.001% | 27.5% / 99.7% / 0.003% | 27.0% / 99.4% / 0.005% |
| marks search, unknown words at 4 | 27.4% / 99.8% / 0.001% | 27.6% / 99.7% / 0.003% | 27.0% / 99.4% / 0.005% |
| seen under 1,000 times, at 8 | 28.7% / 99.3% / 0.005% | 29.3% / 98.8% / 0.016% | 28.7% / 98.9% / 0.014% |
| seen under 10,000 times, at 8 | 29.5% / 99.1% / 0.007% | 30.3% / 98.6% / 0.032% | 29.5% / 98.9% / 0.029% |
| seen under 10,000 times, at 10 | 29.1% / 99.5% / 0.004% | 29.7% / 99.3% / 0.019% | 29.0% / 99.2% / 0.017% |
| seen under 100,000 times, at 8 | 30.3% / 99.2% / 0.018% | 31.2% / 98.6% / 0.047% | 30.3% / 98.8% / 0.060% |
| seen under 100,000 times, at 10 | 29.7% / 99.5% / 0.011% | 30.3% / 99.3% / 0.028% | 29.6% / 99.2% / 0.042% |
| every word, at 8 | 31.3% / 99.1% / 0.027% | 32.7% / 98.5% / 0.072% | 31.3% / 98.9% / 0.089% |
| every word, at 10 | 30.4% / 99.5% / 0.016% | 31.4% / 99.3% / 0.038% | 30.3% / 99.2% / 0.052% |

Against the prediction, on `wiki` and `forum`:

- `--slip mark`, the fix as it is: missed, 3.8% and 3.5%, not 10% to 22%.
- The marks search, unknown words only: missed, 0.5 and 0.3 points, not 3 to 8.
- Seen under 1,000 times at 8: missed, 5.6 and 5.3 points, not 8 to 18. Seen under 10,000 times
  at 10: missed, 8.3 and 8.1 points, not 10 to 22.
- `--slip mixed`: the marks search adds 0.1 and 0.0 points, under 0.3 to 1.5; seen under 1,000
  times at 8 adds 1.4 and 1.7 points (hit), with 99.3% and 98.9% of fixes right, a miss on `forum`.
- Words typed right changed: the marks search adds nothing (hit); seen under 1,000 times at 8,
  0.005% and 0.014% (hit); every word at 8, 0.027% (hit) and 0.089% (missed, over 0.08%).

A mark key left out almost never shows a word the table lacks, and mostly shows a word it has seen
often: `nhưng` for `những`, `la` for `là`, `co` for `có`. Every word as a target puts right 45% of
these slips, ten times the fix as it is; the targets seen under 100,000 times, a fifth of that. So
the threshold that keeps words typed right safe also keeps most of these slips out of reach.

Before the unseen files. The bar stays as written. The settings it is read on are "seen under
10,000 times, at 8", "seen under 100,000 times, at 10" and "seen under 100,000 times, at 8"; the
others are run for the record. `--changed` lists, for each of the three, the words typed right it
changes, which are read with the line in view as in the entry before.

Prediction (30.6% / 99.8% / 0.001%, 30.1% / 99.6% / 0.017% and 12.2% / 99.1% / 0.024% with
`--slip mixed` as the fix is, on `wiki-unseen`, `forum-unseen` and `social`):

- Seen under 10,000 times, at 8: 9 to 12 points more of the `--slip mark` words put right on
  `wiki-unseen` and `forum-unseen`; with `--slip mixed` 99.0% to 99.4% of fixes right on
  `wiki-unseen` and 98.6% to 99.2% on `forum-unseen`; words typed right changed 0.004% to 0.010%,
  0.030% to 0.060% and, on `social`, 0.06% to 0.15%.
- Seen under 100,000 times, at 10: 11 to 15 points more; 99.3% to 99.6% and 99.0% to 99.4% of fixes
  right; 0.008% to 0.016%, 0.040% to 0.080% and 0.08% to 0.20%.
- Seen under 100,000 times, at 8: 15 to 19 points more; 99.0% to 99.4% and 98.6% to 99.2%; 0.015%
  to 0.025%, 0.06% to 0.10% and 0.12% to 0.30%.
- Real words among what each changes and the fix as it is does not, on `forum-unseen`: 3 to 10,
  over the 3 allowed, and `social` over 0.060% for all three. So none passes the bar.

Result on the unseen files (of 160,078, 66,249 and 118,316 words typed right; 21,112, 6,955 and
14,043 mistyped words with `--slip mixed`). The rows of the fix as it is with `--slip mixed` repeat
the entry before to the digit.

| `--slip mark` | `wiki-unseen` | `forum-unseen` | `social` |
| --- | --- | --- | --- |
| the fix as it is | 4.7% / 99.9% / 0.001% | 4.2% / 99.3% / 0.017% | 1.4% / 100.0% / 0.024% |
| marks search, unknown words at 4 | 5.3% / 99.9% / 0.001% | 4.5% / 99.7% / 0.017% | 1.6% / 100.0% / 0.024% |
| seen under 1,000 times, at 8 | 10.6% / 99.9% / 0.002% | 9.4% / 99.5% / 0.033% | 4.2% / 98.5% / 0.073% |
| seen under 10,000 times, at 8 | 16.0% / 99.9% / 0.006% | 14.8% / 99.7% / 0.059% | 6.9% / 98.5% / 0.116% |
| seen under 10,000 times, at 10 | 14.1% / 99.9% / 0.003% | 12.1% / 99.7% / 0.039% | 4.9% / 99.7% / 0.062% |
| seen under 100,000 times, at 8 | 23.3% / 99.9% / 0.016% | 21.8% / 99.8% / 0.091% | 10.2% / 98.8% / 0.151% |
| seen under 100,000 times, at 10 | 19.6% / 99.9% / 0.007% | 17.0% / 99.8% / 0.054% | 6.7% / 99.7% / 0.077% |
| every word, at 8 | 52.4% / 99.9% / 0.032% | 48.5% / 99.8% / 0.130% | 22.0% / 99.3% / 0.232% |
| every word, at 10 | 41.9% / 99.9% / 0.017% | 35.1% / 99.8% / 0.075% | 13.0% / 99.7% / 0.111% |

| `--slip mixed` | `wiki-unseen` | `forum-unseen` | `social` |
| --- | --- | --- | --- |
| the fix as it is | 30.6% / 99.8% / 0.001% | 30.1% / 99.6% / 0.017% | 12.2% / 99.1% / 0.024% |
| seen under 10,000 times, at 8 | 32.9% / 99.0% / 0.006% | 32.8% / 98.7% / 0.059% | 13.6% / 97.0% / 0.116% |
| seen under 100,000 times, at 8 | 33.7% / 99.0% / 0.016% | 33.5% / 98.7% / 0.091% | 14.0% / 96.8% / 0.151% |
| seen under 100,000 times, at 10 | 33.2% / 99.5% / 0.007% | 32.7% / 99.5% / 0.054% | 13.3% / 98.2% / 0.077% |

Against the prediction.

- Seen under 10,000 times, at 8: 11.3 and 10.6 points more (hit); 99.0% and 98.7% of fixes right
  (hit); words typed right changed 0.006% and 0.059% (hit), `social` 0.116% (hit).
- Seen under 100,000 times, at 10: 14.9 and 12.8 points more (hit); 99.5% and 99.5% of fixes
  right (hit on `wiki-unseen`; missed on `forum-unseen`, over 99.0% to 99.4%); words typed right
  changed 0.007% (missed, under 0.008%), 0.054% (hit), `social` 0.077% (missed, under 0.08%).
- Seen under 100,000 times, at 8: 18.6 and 17.6 points more (hit); 99.0% and 98.7% (hit); 0.016%
  (hit), 0.091% (hit), `social` 0.151% (hit).
- Real words among what each changes and the fix as it is does not, on `forum-unseen`, read with
  the line in view and counted as real when unsure. Seen under 10,000 times, at 8: 28 changes, 11
  real (`nầy` five times, `gậy`, `hàu`, `nhá`, `trọ`, `vùi`, `ơ`). Seen under 100,000 times, at 10:
  25 changes, 15 real (`nầy` twice, `hưu` to `hữu`, `kí` to `kĩ`, `ảo` to `áo`, `nghỉ` to `nghĩ`,
  `đam` to `đảm`, `gõ`, `gậy`, `lỗ`, `thề`, `trọ`, `xông`, `đói`, `ơ`). The other ten of these are
  typos of the text put right (`cùa`, `lơn` twice, `lằm`, `mưng`, `nết`, `rỏ`, `xuoi`, `đòng`,
  `hảnh`). Seen under 100,000 times, at 8: 49 changes, not read one by one. Over the 3 allowed for
  the two read: hit.

By the bar: no setting passes. The one closest, "seen under 100,000 times, at 10", puts right 13 to
15 points more of the words with a mark key left out, keeps 99.5% of fixes right, and on
`wiki-unseen` its real words are 6 of 160,078, under the 9 allowed; it fails on the real words of
`forum-unseen` (15 against 3) and on `social` (0.077% against 0.060%).

One flaw found in reading the lists: a candidate reached by a mark key left out is let through even
when the letters change, because `r`, `s` and `x` are letters too: `tước` to `trước` on
`wiki-unseen` (a real word, among its 6) is `r` read as the consonant of `tr`. The rule was meant
for keys the core shows as they are; it changes 1 of the 11 changes on `wiki-unseen` and none on
`forum-unseen`, so the result stands.

Conclusion: a word with a mark key left out mostly shows a real word, and a real word is often
what was typed: `nầy`, `hưu`, `kí`, `ảo`, `nghỉ` are written right far more often than they are a
slip. How rarely the table has seen a word does not tell them apart, as it did not for slips onto
other letters in the entry before. Marks-only targets do not remove the chat spellings either:
on `social` the changes made most often are `ròi` and `ồi` to `rồi`, `cọ` to `có`, `ẻm` to `em`.
What fixes these slips needs to know the word after: a later entry may try deciding the rare
known words only on the second decision, with that word as context.

## 2026-11-28 · A mark key left out, decided only once the next word ends

Question: the entry before decides a rare known word at its end, from the two words before it, and
again after the next word only when the first decision misses the margin. A guess, not checked: most
of the real words it changes (`hưu` to `hữu`, `ảo` to `áo`, `nghỉ` to `nghĩ`) are changed by that
first decision, from too little context. If a word typed with marks is decided only once the next
word ends, with that word as context too, and at a higher margin, how many of the slips are still
put right, and how many words typed right are changed?

Setup: as the entry before, with `--marks-after`, which leaves out the first decision for the
targets `--marks` adds (the words the table lacks are decided as before). `--changed` now prints the
words around each change. N is 10,000, 100,000 and 10^12, the margin 10 and 12.

How the changes are read changes too. A user of the input method, reading the lists of the entry
before, asked that the fix bring words to the standard spelling: nobody writing formally uses
`nầy` or `ròi`. So a change from a spelling no standard dictionary has (`nầy` to `này`, `ròi` and
`ồi` to `rồi`) counts as a typo put right; a real word is a standard spelling the writer meant,
read with the line in view and counted as real when unsure, as before.

Prediction, before any run, on the frozen `wiki` and `forum`, `--slip mark` (fixed right / words
typed right changed; the entry before, decided at the word's end too: 16.8% / 0.011% and 16.4% /
0.042% for "seen under 100,000 times, at 10"):

- Seen under 10,000 times, at 10: 10% to 12% and 0.002% to 0.004% on `wiki`; 9% to 11% and 0.010%
  to 0.016% on `forum`.
- Seen under 100,000 times, at 10: 13% to 16% and 0.006% to 0.009%; 12% to 15% and 0.020% to
  0.035%.
- Every word, at 12: 25% to 35% and 0.008% to 0.015%; 22% to 32% and 0.030% to 0.050%.
- With `--slip mixed`, 99.4% or more of fixes right for all six settings.

Worth an experimental setting, off by default, by the bar of the entry before (at least 10 points
more of the `--slip mark` words put right on `wiki-unseen` and `forum-unseen`, 99% of fixes right
with `--slip mixed`, real words at most 0.006% of the words typed right on both, at most 0.060% of
the words typed right on `social` changed), with real words read as above.

Result on the frozen files (`--slip mark`, then `--slip mixed`; fixed right / fixes right / words
typed right changed):

| `--slip mark` | `wiki` | `subs` | `forum` |
| --- | --- | --- | --- |
| the fix as it is | 3.8% / 99.5% / 0.001% | 4.2% / 99.5% / 0.003% | 3.5% / 99.7% / 0.005% |
| seen under 10,000 times, at 10 | 11.2% / 100.0% / 0.004% | 11.1% / 99.5% / 0.016% | 10.3% / 99.6% / 0.015% |
| seen under 10,000 times, at 12 | 9.2% / 100.0% / 0.004% | 9.0% / 99.6% / 0.016% | 8.4% / 99.5% / 0.011% |
| seen under 100,000 times, at 10 | 15.2% / 100.0% / 0.010% | 14.6% / 99.5% / 0.025% | 14.5% / 99.7% / 0.037% |
| seen under 100,000 times, at 12 | 12.1% / 100.0% / 0.008% | 11.3% / 99.5% / 0.022% | 11.5% / 99.6% / 0.026% |
| every word, at 10 | 30.7% / 100.0% / 0.015% | 31.1% / 99.7% / 0.032% | 29.4% / 99.8% / 0.047% |
| every word, at 12 | 22.9% / 100.0% / 0.014% | 22.1% / 99.7% / 0.028% | 21.1% / 99.8% / 0.030% |

| `--slip mixed` | `wiki` | `subs` | `forum` |
| --- | --- | --- | --- |
| the fix as it is | 27.3% / 99.8% / 0.001% | 27.5% / 99.7% / 0.003% | 27.0% / 99.4% / 0.005% |
| seen under 10,000 times, at 10 | 28.8% / 99.6% / 0.004% | 29.3% / 99.5% / 0.016% | 28.7% / 99.3% / 0.015% |
| seen under 100,000 times, at 10 | 29.3% / 99.6% / 0.010% | 29.7% / 99.5% / 0.025% | 29.3% / 99.3% / 0.037% |
| every word, at 10 | 29.9% / 99.6% / 0.015% | 30.7% / 99.4% / 0.032% | 29.9% / 99.3% / 0.047% |
| every word, at 12 | 29.4% / 99.8% / 0.014% | 29.6% / 99.7% / 0.028% | 28.9% / 99.4% / 0.030% |

Against the prediction, on `wiki` and `forum`:

- Seen under 10,000 times, at 10: hit on all four (11.2% and 0.004%, 10.3% and 0.015%).
- Seen under 100,000 times, at 10: fixed right hit (15.2%, 14.5%); words typed right changed missed,
  0.010% and 0.037%, over 0.009% and 0.035%.
- Every word, at 12: fixed right missed, 22.9% and 21.1%, under 25% and 22%; words typed right
  changed hit (0.014%, 0.030%).
- 99.4% or more of fixes right with `--slip mixed`: missed on `forum` for the three settings at 10
  (99.3%).

Waiting for the next word costs the slips little and saves the words typed right little: "seen under
100,000 times, at 10" decided at the word's end too puts right 16.8% and 16.4% and changes 0.011%
and 0.042%.

A correction to the entry before. Its real words were counted by finding the word in the file, and
where some line had it used right, the change was counted as real. With the words around each
change, which `--changed` now prints, every one of the 25 changes "seen under 100,000 times, at 10"
makes on `forum-unseen` beyond the fix as it is, and every one of its 11 on `wiki-unseen`, is a typo
of the text put right: `sở hưu chất giọng`, `khoa học kí thuật`, `anh đã nghỉ rằng`, `mặc cái ảo
ngủ`, `họ đam bảo`, `đói với`, `hoàng đế từ tước đến nay`. So that setting has no real word on
either file, not 6 and 15. On `social` its 63 changes are mostly typos put right too (`xin lõi`,
`bạn thăn`, `trang diêm`, `ròi`); about 11 are not (`mèo cọ vào chân` to `có`, `để mỡ ra` to
`mở`, `giông giống`, the name `Mỵ` to `Mỹ`, `đi quánh nhau` to `quanh`, `bả`, `bển`). This reading
was made after seeing that list, so it is no test of that setting.

Before the unseen files. The bar stays as written, and its `social` part counts every word typed
right that is changed, typos of the text put right too, which the lists show are most of them. So a
second reading, set here before these runs: as the bar, with `social` read like the other two files,
real words at most 0.010% of its words typed right (11 of 118,316). The settings read are "seen
under 100,000 times, at 10", "every word, at 10" and "every word, at 12", decided after the next word.

Prediction (as the fix is: 4.7% / 0.001%, 4.2% / 0.017% and 1.4% / 0.024% with `--slip mark` on
`wiki-unseen`, `forum-unseen` and `social`):

- Seen under 100,000 times, at 10: 11 to 14 points more on `wiki-unseen` and `forum-unseen`; words
  typed right changed 0.005% to 0.008%, 0.045% to 0.055% and 0.06% to 0.08%; real words 0 to 3, 0 to
  3 and 6 to 14.
- Every word, at 10: 22 to 30 points more on `wiki-unseen`, 20 to 28 on `forum-unseen`; 0.012% to
  0.018%, 0.06% to 0.08% and 0.09% to 0.12%; real words 1 to 6, 1 to 6 and 12 to 30.
- Every word, at 12: 15 to 22 points more on both; 0.010% to 0.016%, 0.045% to 0.065% and 0.07% to
  0.10%; real words 0 to 4, 0 to 4 and 8 to 20.
- With `--slip mixed`, 99.3% to 99.6% of fixes right on both files for all three.
- By the bar as written none passes, on `social`. By the second reading "seen under 100,000 times,
  at 10" passes and "every word, at 10" does not.

Result on the unseen files, decided after the next word:

| `--slip mark` | `wiki-unseen` | `forum-unseen` | `social` |
| --- | --- | --- | --- |
| the fix as it is | 4.7% / 99.9% / 0.001% | 4.2% / 99.3% / 0.017% | 1.4% / 100.0% / 0.024% |
| seen under 10,000 times, at 10 | 13.1% / 100.0% / 0.003% | 11.1% / 99.7% / 0.036% | 4.5% / 99.8% / 0.057% |
| seen under 10,000 times, at 12 | 11.4% / 100.0% / 0.002% | 8.9% / 99.7% / 0.024% | 3.3% / 99.8% / 0.041% |
| seen under 100,000 times, at 10 | 18.0% / 99.9% / 0.007% | 15.2% / 99.8% / 0.051% | 6.1% / 99.8% / 0.070% |
| seen under 100,000 times, at 12 | 15.1% / 100.0% / 0.005% | 11.7% / 99.7% / 0.030% | 4.2% / 99.8% / 0.048% |
| every word, at 10 | 38.0% / 99.9% / 0.016% | 31.9% / 99.9% / 0.071% | 11.8% / 99.7% / 0.098% |
| every word, at 12 | 30.0% / 99.9% / 0.008% | 22.4% / 99.8% / 0.041% | 7.0% / 99.9% / 0.061% |

| `--slip mixed` | `wiki-unseen` | `forum-unseen` | `social` |
| --- | --- | --- | --- |
| the fix as it is | 30.6% / 99.8% / 0.001% | 30.1% / 99.6% / 0.017% | 12.2% / 99.1% / 0.024% |
| seen under 100,000 times, at 10 | 32.8% / 99.7% / 0.007% | 32.4% / 99.6% / 0.051% | 13.1% / 98.6% / 0.070% |
| every word, at 10 | 33.7% / 99.6% / 0.016% | 33.0% / 99.6% / 0.071% | 13.3% / 98.6% / 0.098% |
| every word, at 12 | 32.9% / 99.8% / 0.008% | 32.1% / 99.6% / 0.041% | 12.9% / 99.0% / 0.061% |

Real words among the changes the fix as it is does not make, read with the words around each:

| Setting | `wiki-unseen` | `forum-unseen` | `social` |
| --- | --- | --- | --- |
| seen under 100,000 times, at 10 | 0 of 11 | 0 of 23 | 10 of 55 |
| every word, at 10 | 0 of 25 | 1 of 36 | 13 of 88 |
| every word, at 12 | 0 of 12 | 0 of 16 | 4 of 44 |

The real word on `forum-unseen` is `tay cụ run run`, changed to `cứ`. Those on `social`: the pun
`tư bẩn`, `cọ` twice (scrubbing, changed to `có`), the name `Mỵ` (all three settings); `bả`,
`bển`, `ẻm` (contractions of `bà ấy`, `bên ấy`, `em ấy`), `để mỡ ra` to `mở`, `đi quánh nhau` to
`quanh` and `sắp lăn rồi` (unsure) with "seen under 100,000 times"; those and `mấy ba mấy ma` to
`bà`, `e thề e` to `sẽ`, `thứ t với m` to `tư` with "every word, at 10". The rest are typos of the
text put right, or spellings no standard dictionary has: `khong` and `toi` typed without marks,
`ròi` and `ồi` to `rồi`, `nội dụng` to `nội dung`, `xây dụng`, `biểu tính`, `ghi nhân`.

Against the prediction.

- Seen under 100,000 times, at 10: 13.3 and 11.0 points more (hit); words typed right changed
  0.007%, 0.051% and 0.070% (hit); real words 0, 0 and 10 (hit); fixes right with `--slip mixed`
  99.7% on `wiki-unseen` (missed, over 99.6%) and 99.6% (hit).
- Every word, at 10: 33.3 points more on `wiki-unseen` (missed, over 22 to 30) and 27.7 on
  `forum-unseen` (hit); 0.016%, 0.071% and 0.098% (hit); real words 0 (missed, under 1 to 6), 1 and
  13 (hit); 99.6% and 99.6% (hit).
- Every word, at 12: 25.3 and 18.2 points more (missed on `wiki-unseen`, over 15 to 22; hit on
  `forum-unseen`); 0.008%, 0.041% and 0.061% (all three missed, under); real words 0, 0 (hit) and 4
  (missed, under 8 to 20); 99.8% (missed, over) and 99.6% (hit).
- By the bar as written none passes, on `social` (hit): "every word, at 12" changes 0.061% there
  against 0.060%, one word. By the second reading "seen under 100,000 times, at 10" passes and
  "every word, at 10" does not, by two real words (hit), and, not predicted, "every word, at 12"
  passes too.

Conclusion: worth an experimental setting, off by default, by the second reading. The setting is
"every word, at 12": a word typed with marks, or shown as its keys, is a target for the words that
differ from it only in marks or that a mark key left out leads to, and is decided only once the
next word ends, at margin 12. It puts right 25 and 18 points more of the words with a mark key left
out than the fix as it is (30.0% and 22.4% against 4.7% and 4.2%), keeps 99.6% or more of fixes
right on edited text, and of the 72 words typed right it changes on the three files beyond the fix
as it is, 4 are real words, all on `social`. It needs the next word, so it is for a field whose
earlier words can change, and it searches near every word typed, not only the words the table lacks.

## 2026-11-28 · A third decision for the typed-keys fix, once two words after it are typed

Question: a user typed `khaorng` for `khoảng` in a chat box, after `trong câu này chắc`, and it was
not fixed. On the released table `khoảng` is the best candidate at every stage but short of the
margin: −0.83 at the word's end, +1.81 with `ba` after it, +5.21 with `ba mươi` after it. How many
more mistyped words does the fix put right when a word that misses the margin at its end and after
the next word is decided a third time once the two words after it have ended, and how many more of
the words typed right does it change? (In that user's line the word after was `30%`; a digit ends
the run, so no later decision would have fixed it.)

Setup: `research.telex_typo --then MARGIN --then2`. A word fixed at its end or after the next word
at MARGIN is fixed as before. One that misses both is rated again with the two words after it as
context and fixed when it then beats the runner-up and keeping by the margin of the table row; a
word with fewer than two words after it in its run gets no third decision, and its second decision
must reach MARGIN. Both words after are taken as typed right. Same table, driver, seed and narrow
search as "A second decision for the typed-keys fix", scale 2; `--then 4` against `--then 4
--then2`, and `--then 2` against `--then 2 --then2`, on the three frozen files and the three unseen
ones. The one-off script of that entry rated with two words after in place of one and found it no
better (26.2% against 27.3%); a third decision only adds to the second.

Prediction, before the run, at margin 4 (fixed right / fixes right / words typed right changed; the
second decision at 4 gave 30.6% / 99.8% / 0.001%, 30.1% / 99.6% / 0.017% and 12.2% / 99.1% /
0.024%):

- `wiki-unseen`: 32% to 35% fixed right, 99.5% to 99.9% of fixes right, at most 0.004% changed.
- `forum-unseen`: 31.5% to 35%, 99.2% to 99.7%, 0.018% to 0.030%.
- `social`: 13% to 16%, 98.5% to 99.3%, 0.025% to 0.045%.
- On `wiki`, `subs` and `forum`, 1.5 to 4 points more fixed right than `--then 4` gives.

The third decision is worth building if at margin 4 it puts right at least 2 points more of the
mistyped words than the second decision does on both `wiki-unseen` and `forum-unseen`, keeps at
least 99% of fixes right on both, changes at most 0.006 points more of the words typed right on
each, and at most 0.060% of the words typed right on `social`; and if, read in context with the
rule of the entry before (a spelling no standard dictionary has counts as a typo put right), the
words it adds over the second decision on the five files hold at most 3 real words.

Result (mistyped words fixed right / fixes right / words typed right that were changed). Each run
took 300 to 430 seconds, eight at once.

| margin 4 | `wiki-unseen` | `forum-unseen` | `social` |
| --- | --- | --- | --- |
| at the word's end and after the next word | 30.6% / 99.8% / 0.001% | 30.1% / 99.6% / 0.017% | 12.2% / 99.1% / 0.024% |
| and after the two next words | 33.1% / 99.7% / 0.001% | 33.1% / 99.5% / 0.018% | 13.9% / 99.0% / 0.032% |

| margin 4 | `wiki` | `subs` | `forum` |
| --- | --- | --- | --- |
| at the word's end and after the next word | 27.3% / 99.8% / 0.001% | 27.5% / 99.7% / 0.003% | 27.0% / 99.4% / 0.005% |
| and after the two next words | 30.1% / 99.8% / 0.001% | 30.6% / 99.7% / 0.006% | 30.3% / 99.4% / 0.005% |

| margin 2 | `wiki-unseen` | `forum-unseen` | `social` |
| --- | --- | --- | --- |
| at the word's end and after the next word | 35.9% / 99.6% / 0.002% | 38.0% / 98.8% / 0.027% | 18.9% / 98.0% / 0.077% |
| and after the two next words | 37.4% / 99.5% / 0.002% | 40.0% / 98.8% / 0.029% | 20.5% / 97.9% / 0.090% |

Against the prediction: every number at margin 4 hit, on the unseen files (33.1%, 99.7%, 0.001%;
33.1%, 99.5%, 0.018%; 13.9%, 99.0%, 0.032%) and on the frozen ones (2.8, 3.1 and 3.3 points more in
1.5 to 4). Nothing was predicted for margin 2, where `social` is over the 0.060% of the bar with the
second decision alone.

`--changed 2 4` on the six files, with `--then 4` and with `--then 4 --then2`, matched by the word
and the words around it: the third decision changes 12 words typed right more and none fewer. On the
five files of the bar there are 2: `nộin` to `nội` (`thi hành nộin dung`), a typo put right, and
`ngh` to `ng` in a line of broken encoding (`ngýõi ngh ta s sng`). On `social` there are 10: `choei`
to `chơi`, a typo put right, and 9 chat shorthands, each turned into a shorter word: `nma` (`nhưng
mà`) to `mà` five times, `ktra` (`kiểm tra`) to `trả`, `snghi` (`suy nghĩ`) to `nghĩ`, `nta`
(`người ta`) to `ta`, `tsua` (`trà sữa`) to `sữa`. The second decision alone already turns `nma`
into `mà` five times on the same file. None of these shorthands is in the keep list, which has `ko`
and `k`.

Conclusion: by the bar set before the run the third decision is worth building. At margin 4 it puts
right 2.5 and 3.0 points more of the mistyped words on unseen Wikipedia and forum text, its fixes as
often right, and on those files it changes no real word. On social-media comments it adds 9
shorthands turned into another word, which the five files of the bar have none of; chat is where
such shorthands are typed, and the second decision has the same fault. The word changes two words
behind the cursor; what that costs the person typing was not measured. Limits as before: synthetic
slips in assumed shares, Telex only, both words after taken as typed right.

## 2026-11-29 · Tables without OpenSubtitles

Question: OpenSubtitles comes with no licence (`docs/DATA_SOURCES.md`), so a Linux distribution
cannot package a table counted from it. How much do the small and the large table lose when they
are counted without it, and does a fifth forum file (ODC-By, like the other four) win back what
subtitles gave? Subtitles are 35.1 million words and the only spoken text in the corpora; a forum
file is about 43 million words of conversation in writing.

Setup: two models from the stored corpora, `research.train MODEL wiki forum tech`:
- without subtitles: `forum` is files 1 to 4, as in the released model;
- with a fifth forum file: `research.fetch_fineweb forum 5` first, so `forum` is files 1 to 5.

From each, `research.prune MODEL --bytes 12374504 --min-plain 1000` and `--bytes 50000000
--min-plain 1000`, the released tables' file sizes. Scored with `research.evaluate` on the frozen
`wiki`, `subs` and `forum` files against the released version 3 tables. The `subs` test file stays a
test file: it is held out of the corpus and never ships.

Check that `subs` is left out and the fifth file is in: no `subs` file in either corpus directory,
and the model's token count against the released model's 535,893,473 falls by about 35 million
without subtitles and rises by about 8 million with the fifth file.

Prediction, before training:

- without subtitles: `subs` loses the most, 0.5 to 1.5 points on each table; `forum` 0.05 to 0.3
  points lower; `wiki` within 0.05 points, since the bytes freed by subtitle n-grams go to n-grams
  of the remaining text;
- with the fifth forum file: `forum` back to within 0.1 points of the released tables or above;
  `subs` wins back less than half of its loss, since forum writing is not speech; `wiki` within
  0.05 points;
- every file within 0.5% of its target size.

The check passed: neither corpus directory holds a `subs` file; the model without subtitles has
494,865,151 tokens, 41.0 million fewer than the released model's 535,893,473 (subtitles are 35.1
million words, and their many short lines add an end of segment each), and the one with the fifth
forum file 541,526,502, 5.6 million more (about 8 million predicted; the file holds 42.3
million words, so most of it is not counted, for a reason not yet looked into).

Result. `research.evaluate`, with the "Ca dao and tục ngữ" file (`sayings`) scored too:

| Table | File | `wiki` | `subs` | `forum` | `sayings` |
| --- | --- | --- | --- | --- | --- |
| small, released | 12,374,504 bytes | 96.03% | 95.74% | 93.27% | 75.79% |
| small, without subtitles | 12,312,744 bytes | 96.09% | 94.23% | 93.32% | 75.96% |
| small, without subtitles, fifth forum file | 12,313,592 bytes | 96.01% | 94.35% | 93.34% | 76.04% |
| large, released | 49,687,280 bytes | 97.04% | 96.55% | 94.26% | 80.20% |
| large, without subtitles | 49,687,672 bytes | 97.09% | 94.89% | 94.29% | 80.61% |
| large, without subtitles, fifth forum file | 49,687,520 bytes | 97.00% | 95.04% | 94.45% | 80.58% |

Against the prediction, without subtitles: `subs` loses 1.51 and 1.66 points, just over the 0.5
to 1.5 predicted; `forum` does not lose (0.05 and 0.03 higher, against 0.05 to 0.3 lower predicted),
and `wiki` moves by 0.06 and 0.05, at the edge of the 0.05 predicted. With the fifth forum file:
`forum` is 0.07 and 0.19 above the released tables, as predicted; `subs` wins back 0.12 and 0.15
of its loss, under half as predicted; `wiki` is within 0.05. Every file is within 0.5% of its
target size, the small ones at 0.50% and 0.49%.

Conclusion: leaving subtitles out costs only spoken text, about 1.5 points, and nothing on wiki or
forum text; a fifth forum file adds a little on forum text and does not bring speech back. Which
table ships cannot be decided from these sets: chat, with and without the personal dictionary, is
what users type, and is not measured yet.

## 2026-11-29 · Ca dao and tục ngữ on the released tables

Question: should restore match the words typed against known sayings and take their marks? First,
how well do the released tables restore sayings already?

Setup: verse lines from six Vietnamese Wikiquote pages of ca dao and tục ngữ (CC BY-SA 4.0; the
Sino-Vietnamese page left out), one verse line per line, three words or more, variants in brackets
removed, duplicates dropped: 2,629 lines, 18,052 words. Kept in RAM, not committed. Scored with
`research.evaluate` on both version 3 tables.

Prediction, before the run: 88% to 93% of words right on the small table, against 96.03% on `wiki`:
the vocabulary is old and rural and the lines are short, with little context. The large table is 0.5
to 1.5 points higher.

Result: 75.79% of words right on the small table and 80.20% on the large one (18,041 words
scored); 31.61% and 41.12% of lines all right.

Check that the file is sound: twelve lines drawn at random and restored by hand-run `table.read`
show real misreadings, not a broken file: `cõng voi về dày mả tổ` comes back as `cộng với vẻ đầy ma
tổ`, `có cá đổ vạ cho cơm` as `cò cá độ và chờ cơm`.

Against the prediction: missed by far, the wrong way: 12 to 17 points under the 88% to 93%
predicted on the small table, and the large table 4.41 points higher, not 0.5 to 1.5. A saying puts
common syllables in an order prose never uses, so the counts pull each word to its everyday reading.

Conclusion: restore gets about one word in four of a saying wrong, so taking the marks of a saying
the words typed match is worth building. What decides it is how often a match is wrong on text that
is not a saying: to measure on `wiki`, `forum` and chat, by the number of words that must match.

## 2026-11-29 · Dialogue from stories in place of subtitles

Question: tables counted without OpenSubtitles lose about 1.5 points on `subs` ("Tables without
OpenSubtitles"), and a fifth forum file wins back almost none of it. Does dialogue taken from
FineWeb-2 (ODC-By) win it back? Subtitles are translated film dialogue; the dash-led lines of speech
in stories and interviews are the nearest text with a licence.

Setup: `research.fetch_fineweb dialogue 1` and `dialogue 2` keep, from pages that are not forums or
adult sites, the lines that start with a dash and read as speech (end on a particle or an address
word, or hold `?` or `!`; 2 to 40 words), when such lines are at least five and at least half of
the page's dash lines. A probe of the first 4,000 pages of file 0 kept 65 pages and 27,526 words;
most kept lines were speech, some were interview or FAQ questions. Model: the one with the fifth
forum file plus `dialogue`, `research.train MODEL wiki forum tech dialogue`; pruned to the same two
sizes and scored as in "Tables without OpenSubtitles", against those tables, on `wiki`, `subs`,
`forum`, `sayings`, and the held-out `dialogue-1` test file.

Check: the model's token count rises over 541,526,502 by about the words fetched plus one end of
segment per line.

Prediction, before fetching:

- each file gives 10 to 20 million words of dialogue;
- `subs` wins back 0.5 to 1.0 of the 1.5 points lost, on each table;
- `wiki` within 0.05 points; `forum` within 0.1; `sayings` within 0.3;
- `dialogue-1` at least 1 point higher than without it;
- every file within 0.5% of its target size.

Fetching files 1 and 2 missed the first prediction: 4,031,909 and 4,182,415 words (15,681 and
15,789 pages, mostly story sites such as truyenfull.vn and truyenyy.com), not 10 to 20 million. The
probe's first 4,000 pages held more stories than the rest of the file (1.6% of pages kept against
0.7%). So the setup changes before training: files 1 to 8, about 33 million words, near the 35.1
million of subtitles; the test file is `dialogue-1` and `dialogue-2` joined (537 lines). The other
predictions stand.

Check: `research.train` counted 508,958,879 words against 477,960,135 for the model with the fifth
forum file, 30,998,744 more, exactly the words the eight files fetched. (The token counts quoted in
"Tables without OpenSubtitles" come from another count and are not comparable with these.)

Result. `research.evaluate`; "before" is the table with the fifth forum file and no dialogue:

| Table | `wiki` | `subs` | `forum` | `sayings` | `dialogue` |
| --- | --- | --- | --- | --- | --- |
| small, released (with subtitles) | 96.03% | 95.74% | 93.27% | 75.79% | 91.28% |
| small, before | 96.01% | 94.35% | 93.34% | 76.04% | 90.84% |
| small, with dialogue, 12,313,608 bytes | 95.89% | 94.98% | 93.34% | 76.69% | 92.47% |
| large, released (with subtitles) | 97.04% | 96.55% | 94.26% | 80.20% | 92.00% |
| large, before | 97.00% | 95.04% | 94.45% | 80.58% | 91.88% |
| large, with dialogue, 49,686,112 bytes | 96.95% | 95.63% | 94.38% | 81.11% | 93.71% |

Against the prediction: `subs` wins back 0.63 and 0.59 points, inside the 0.5 to 1.0 predicted;
`dialogue` gains 1.63 and 1.83, over the 1 predicted; `forum` moves by 0 and 0.07, inside 0.1.
Missed: `wiki` loses 0.12 on the small table, more than the 0.05 predicted (0.05 on the large, at
the edge), as dialogue n-grams take bytes from prose; and `sayings` gains 0.65 and 0.53, more than
the 0.3 predicted, the right way. Both files are within 0.01% of the released sizes. The
`dialogue` test file is small (537 lines, 5,897 words), so its gains carry more noise than the
others.

Conclusion: dialogue from stories wins back about 40% of what leaving subtitles out cost on
`subs`, and does better than the released tables on dialogue and sayings, for 0.05 to 0.12 points
of `wiki`. Against the released tables the small one is still 0.76 points behind on `subs` and the
large one 0.92. As before, chat decides which table ships.

## 2026-11-30 · Matching known sayings and verse

Question: restore gets about one word in four of a saying wrong ("Ca dao and tục ngữ on the released
tables"). If a run that matches K words in a row of a listed saying takes that saying's marks, how
much of a saying comes back right, and how often does ordinary text match by mistake?

Setup: `research.fetch_sayings` builds four lists: the six Wikiquote pages (`wikiquote`, the same
lines as the `sayings` test file), Wiktionary's idioms and proverbs (`wiktionary`), Huình Tịnh Của's
1896 book (`huynh1896`) and classic verse on Wikisource (`verse`). `research.evaluate --sayings
LIST... --min-match K` on the released small version 3 table:

- control, the list holding the test lines (`wikiquote` with the others): `sayings` must come back
  nearly all right, or the matcher is broken;
- the list without `wikiquote`: how many lines of one collection another collection covers, which
  is closer to a user typing a saying the list may not hold;
- false matches: the whole list on `wiki`, `subs`, `forum` and `dialogue`, for K from 3 to 6,
  against the table alone.

Prediction, before the lists were complete:

- control, K = 4: `sayings` at least 98% (from 75.79%);
- without `wikiquote`, K = 4: `sayings` 78% to 82%: the collections share their best-known
  sayings, a fifth of the lines or less;
- K = 3: `wiki` and `forum` lose 0.1 to 0.3 points, as three syllables of verse also occur in
  prose; K = 4: within 0.05 points; K = 5 and 6: within 0.02.

The lists: `wikiquote` 2,634 lines (18,081 words), `wiktionary` 916 (3,864), `huynh1896` 1,138
(6,965), `verse` 22,611 (160,129), 27,299 lines in all. Twelve lines drawn at random from
`huynh1896` and `verse` read as sayings and verse, not explanations or markup.

Result, word accuracy on the released small table; "none" is the table alone:

| List, K | `wiki` | `subs` | `forum` | `dialogue` | `sayings` |
| --- | --- | --- | --- | --- | --- |
| none | 96.03% | 95.74% | 93.27% | 91.28% | 75.79% |
| all, 3 | 95.74% | 95.17% | 92.75% | 90.59% | 98.63% |
| all, 4 | 96.03% | 95.72% | 93.27% | 91.32% | 97.26% |
| all, 5 | 96.02% | 95.74% | 93.27% | 91.28% | 90.79% |
| all, 6 | 96.03% | 95.74% | 93.27% | 91.28% | 89.31% |
| without `wikiquote`, 3 | | | | | 77.33% |
| without `wikiquote`, 4 | | | | | 76.73% |
| without `wikiquote`, 5 | | | | | 76.18% |
| without `wikiquote`, 6 | | | | | 76.08% |

Against the prediction:
- Control at K = 4: 97.26%, under the 98% predicted. The matcher works within a run, and runs end
  at commas, which split many verse lines: 8.17% of the test file's words sit in runs shorter than
  4 words, 31.92% shorter than 5, so they can never match. This also explains why K = 5 and 6 fall
  to 90.79% and 89.31%.
- Without `wikiquote`, K = 4: 76.73%, 0.94 points up, far under the 78% to 82% predicted. The
  collections hardly overlap: a saying helps only when it is on the list.
- False matches: K = 3 loses 0.29 on `wiki`, 0.57 on `subs`, 0.52 on `forum` and 0.69 on
  `dialogue`, more than the 0.1 to 0.3 predicted. K = 4 moves no file by more than 0.04, inside the
  0.05 predicted; K = 5 and 6 by 0.01 or less.

Conclusion: four words in a row is the length to match. It costs nothing measurable on ordinary
text and restores a listed saying almost entirely, where the table alone gets one word in four
wrong. What limits it is the list: a saying not on it gains nothing, so the value grows with how
many well-known sayings the list holds, not with the matcher.

## 2026-11-30 · Cleaning the sayings list

Question: the lists hold words copied wrong on Wikisource and Wikiquote (two words run together,
two tone marks on one word, a tone on the wrong vowel as in `lià`) and old southern spellings
(`nhơn`, `chơn`, `sanh`, `bịnh`). A miscopied word would hand its wrong marks to whoever types that
line; an old spelling never matches the modern word typed. Does cleaning them cost the matcher
anything?

Setup: `python -m research.sayings TABLE` merges the four lists into one, word by word: a word the
table knows stays; a word that becomes one the table knows by moving its tone to another vowel is
moved (`lià` → `lìa`); a line with any other unknown word is dropped. A line holding an old
spelling also gets a copy with the modern word (`nhơn` → `nhân`, `chơn` → `chân`, `sanh` → `sinh`,
`bịnh` → `bệnh`, `nhựt` → `nhật`, `hườn` → `hoàn`, `đờn` → `đàn`, `chưn` → `chân`, `quới` → `quý`,
`tánh` → `tính`). Scored as in "Matching known sayings and verse", K = 4, on the released small
table, with the merged list in place of the four.

Prediction, before writing the cleaning:

- 1% of lines or fewer dropped; 150 to 400 modern copies added, most from `huynh1896`;
- `sayings` (the control: its lines are on the list) within 0.3 points of 97.26%;
- `wiki`, `subs`, `forum` and `dialogue` within 0.02 points of the run with the four lists.

A first run moved only 2 tones: the corpora hold the same miscopies a few times (`lià` 6 times), so
the table knows them. Before scoring, the rule became: a tone moves when the word it makes is more
than 20 times as common, and a word with two tone marks is never trusted. The words moved and the
words that drop a line were then read by eye: moves such as `lià` → `lìa`, `gìa` → `già`, `qụa` →
`quạ`; drops mostly words run together (`bannàng`, `tránhcâu`) or with two tones (`vừạ`, `ngồị`),
and a few real words the small table does not know (`sàigòn`, `achilles`, `doành`).

Result: 27,299 lines read, 81 dropped (0.30%), 22 tones moved, 312 modern copies added, 27,382
lines written (duplicates across the four lists counted once). Word accuracy, released small table,
K = 4:

| List | `wiki` | `subs` | `forum` | `dialogue` | `sayings` |
| --- | --- | --- | --- | --- | --- |
| four lists | 96.03% | 95.72% | 93.27% | 91.32% | 97.26% |
| merged and cleaned | 96.03% | 95.72% | 93.27% | 91.32% | 97.16% |

Check that the modern copies do their job: the 312 copies as a test file score 65.14% with the
table alone, 84.58% with the four lists (windows without an old spelling still match) and 97.68%
with the cleaned list.

Against the prediction: 0.30% of lines dropped, under 1%; 312 modern copies, inside 150 to 400;
`sayings` 0.10 points lower, inside 0.3 (lines dropped for a word the table does not know can no
longer be matched); the other files unchanged, inside 0.02.

Conclusion: the cleaned list loses nothing measurable and stops handing out miscopied marks, and a
saying typed in today's spelling now matches its old-spelling source.

## 2026-11-30 · More sayings from Wikiquote and Wiktionary

Question: a saying helps only when it is on the list ("Matching known sayings and verse"). How many
more lines do the other ca dao, thành ngữ and đồng dao pages of Vietnamese Wikiquote and the
Vietnamese idioms and proverbs of English Wiktionary add, and do they bring false matches?

Setup: `research.fetch_sayings` with fifteen more Wikiquote pages (left out: proverbs translated
from other countries, a page of Bible proverbs, and "Ca dao Hồ Chí Minh", which is recent writing)
and the two English Wiktionary categories. The Wikiquote reader also changes: a verse often starts
on a line with `*` and goes on in lines indented with `:`, which it skipped, so even the six pages
already read give more lines now; a Sino-Vietnamese saying loses the meaning after `=`. Then
`research.sayings` merges and cleans as before, and `research.evaluate --min-match 4` scores the
released small table with the new list. The `sayings` test file stays the frozen 2,629 lines.

Prediction, before fetching:

- the merged list grows by 2,000 to 4,000 lines;
- `wiki`, `subs`, `forum` and `dialogue` within 0.02 points of the cleaned list's run;
- `sayings` at least as high as with the cleaned list (97.16%), as lines the old reader cut short
  now match whole.

Result: `wikiquote` 5,330 lines (from 2,634), `wiktionary` 1,236 (from 916); merged and cleaned,
30,204 lines (from 27,382): 84 dropped, 22 tones moved, 315 modern copies. Fifteen lines drawn at
random read as ca dao and idioms; a few long lines carry a short explanation after a colon, and a
few indented lines are a contributor's comment. Both are correctly marked Vietnamese, so a match on
them gives right marks; they are left in.

Word accuracy, released small table, K = 4: `wiki` 96.03%, `subs` 95.72%, `forum` 93.27%,
`dialogue` 91.32%, the same as with the cleaned list; `sayings` 97.14%, against 97.16%.

Against the prediction: 2,822 lines more, inside 2,000 to 4,000; the four ordinary files unchanged,
inside 0.02; `sayings` 0.02 points lower, a miss of the "at least as high" predicted. A likely cause,
not checked: more lines give more windows that two lines read differently, which the matcher
leaves to the table.

Conclusion: the list grows by a tenth at no cost on ordinary text. The frozen test file cannot show
what the new lines add, since they are not in it; that needs sayings from a source on none of the
lists.

## 2026-11-30 · A capital mid-sentence as evidence for a name

Question: names are restored worse than other words. A first count on the released small table,
with capitalized words not first in the line taken as names: 93.70% of them right on `wiki` against
96.61% of the other words, 83.88% against 94.43% on `forum`, 93.61% against 95.81% on `subs`. The
misses are mostly surnames and given names read the everyday way: `Nguyễn` → `nguyên`, `Lê` → `lễ`,
`Trịnh` → `trình`, `Minh` → `mình`, `Nam` → `năm`. The table ignores case, yet `Nguyen` typed with a
capital mid-sentence is almost always `Nguyễn`. How much does using that capital win?

Setup: `research.capitals` counts, over `wiki`, `forum`, `tech` and `dialogue` (the corpora without
subtitles), each word's uses mid-sentence and how many of them are written with a capital
(`text.cased_segments`: not after `.`, `!`, `?`, `:`, a quote or a dash, not in all capitals).
`Model.restore(..., capitals=flags)` adds to each candidate for a word written with a capital the
log of that share. Lower case adds nothing: names are often typed without a capital. `research.evaluate`
now reports `names`, the words written with a capital mid-sentence, and with `--capitals` uses the
counts. Released small version 3 table, frozen `wiki`, `subs`, `forum` and `dialogue`.

Prediction, before counting:

- `names`: `wiki` from about 94% to 96% to 97.5%; `forum` from about 84% to 88% to 92%; `subs`
  and `dialogue` 1 to 3 points up;
- all words: `wiki` 0.4 to 0.8 points up, `forum` 0.4 to 0.9, `subs` 0.03 to 0.1, `dialogue` 0.1 to
  0.4;
- the words not written with a capital move by 0.05 points or less, since only flagged words get
  the extra score.

`research.capitals` over 43 files: 471,540,085 mid-sentence uses, 56,166,965 of them with a
capital; 330,803 words seen at least 5 times mid-sentence. Before scoring, `text.cased_segments` was
checked against `text.segments` on all five frozen files: the same runs on every line (a first
version split two lines of look-alike letters differently, and now reads case by position in the
lower-cased text).

Result, released small table, `research.evaluate` without and with `--capitals`:

| File | all words | `names` | `names` words |
| --- | --- | --- | --- |
| `wiki` | 96.03% → 96.30% | 93.78% → 95.05% | 13,473 |
| `subs` | 95.74% → 95.80% | 93.40% → 95.10% | 939 |
| `forum` | 93.27% → 93.72% | 83.50% → 88.07% | 8,543 |
| `dialogue` | 91.28% → 91.52% | 76.14% → 80.30% | 264 |

Words not written with a capital, from the totals: `wiki` 96.53% → 96.58%, `forum` 94.27% → 94.30%.

Against the prediction:
- `names`: `forum` +4.57 to 88.07%, at the low edge of 88% to 92%; `subs` +1.70, inside 1 to 3;
  `dialogue` +4.16, over the 3 predicted; `wiki` +1.27 to 95.05%, missed (96% to 97.5% predicted).
- all words: `forum` +0.45, `subs` +0.06 and `dialogue` +0.24, inside their ranges; `wiki` +0.27,
  under the 0.4 to 0.8 predicted, following its `names`.
- other words: +0.05 and +0.03, inside 0.05.

Why `wiki` gains less: most names left wrong are a name read as another name, which a capital
cannot settle: `Đồng` → `Đông` 26 times, `Thành` → `Thanh` 10, `Năm` → `Nam` 9, `Lam` → `Lâm` 6,
`Doãn` → `Đoàn` 6. On `forum` one name, `Vu` read as `Vũ`, is 153 of the 1,019 left, most likely
from one long thread.

Conclusion: a capital mid-sentence is worth a quarter to a half point on edited text at no cost to
other words, and costs one number per word in the table. What it leaves is choosing between two
names, which needs the name's neighbours: a list of full names is the next step.

## 2026-11-30 · Tables without subtitles on chat

Question: the tables counted without OpenSubtitles, with dialogue from stories in their place
("Dialogue from stories in place of subtitles"), are to replace the released ones. Chat is what
users type, and subtitles were the only spoken text: how much do the new tables lose on chat,
alone and with the personal dictionary?

Setup: the chat set rebuilt from the same Messenger export as in "Format version 3: one byte per
count, under 50 MB" (the maintainer's own messages, links and repeated messages removed, the
latest 20,000 kept), read from the export's zips in place; `research.chat_testset` makes 17,453
sentences and 117,116 words, fewer than the 18,553 and 126,027 then, as the filtering script was
rewritten. Kept in RAM and deleted after the run. `research.personal TABLE CHAT 0 auto` on the
released small and large tables and on the new ones (`wiki forum tech dialogue`, same sizes).

Prediction, before scoring:

- table alone: the new tables 0.3 to 1.0 points under the released ones of the same size;
- with the personal dictionary: 0 to 0.4 points under, as the dictionary learns the user's own
  spoken style.

Result, word accuracy on 114,571 scored words:

| Table | alone | with the personal dictionary |
| --- | --- | --- |
| small, released | 82.82% | 89.42% |
| small, new | 83.15% | 89.49% |
| large, released | 83.89% | 88.81% |
| large, new | 84.14% | 88.98% |

The released tables score within 0.32 points of their figures on the set built in "Format version
3" (82.92%, 83.93%, 89.24%, 88.49%; 0.10, 0.04, 0.18 and 0.32 apart), so the rebuilt set measures
much the same text. (This entry first said within 0.2; the large table with the personal
dictionary is 0.32 apart.)

Against the prediction: missed, the other way. The new tables are not under the released ones but
above them: 0.33 and 0.25 points alone, 0.07 and 0.17 with the personal dictionary. A likely reason,
not checked: subtitles are translated film dialogue, not how this user writes messages, and the
dialogue lines and the fifth forum file that replace them are closer to it.

Conclusion: leaving subtitles out costs nothing on chat, on this user's messages. The new tables
can replace the released ones; the small one stays the default (89.49% against 88.98% with the
personal dictionary). One user's messages are not all users: the ranking should be checked again
when another chat set exists.

## 2026-11-30 · Names of people and places from Wikidata

Question: with a capital as evidence ("A capital mid-sentence as evidence for a name"), restore
still gets about one name word in 20 wrong on `wiki` and one in 8 on `forum`. A name is a few
common syllables in an order the table may never have counted. If a listed name typed whole takes
its marks, how many more come back right, and how often does it change words that are not names?

Setup: `research.fetch_names` takes from Wikidata (CC0) the titles of the Vietnamese Wikipedia
articles about people (82,916, `P31 Q5`) and about places (243,326, items with coordinates), and
keeps each comma-separated part without its bracketed note, also without a leading kind word
(`xã`, `huyện`, `sông`…), when it has two or more syllables, all Vietnamese, and a mark: 19,299
names of people and 14,831 of places. Most titles are foreign names with no marks, which are
typed as spelled. `research.names` matches a whole name, longest first; two names with the same
letters and different marks match neither. `research.evaluate --capitals --names people places`
on the version 2 small table, against the same run without `--names`:

- gated (the default): a name matches only where each of its words is written with a capital, the
  first possibly starting the sentence;
- `--names-anywhere`: lower case matches too, as in chat where names are often typed without
  capitals; with `--names-min 2` and `--names-min 3`.

`wiki` is drawn from Wikipedia, whose article titles the list is: its gain is an upper bound.
`forum` is the fairer test of names; `subs` and `dialogue` hold few names and show the cost.

Baseline, version 2 small table with `--capitals capitals.npz`: `wiki` 96.22% (names 95.00% of
13,473), `subs` 95.01% (93.40% of 939), `forum` 93.76% (87.90% of 8,543), `dialogue` 92.67%
(85.61% of 264).

Prediction, before scoring:

- gated: names on `wiki` +0.8 to +1.5 points and words +0.1 to +0.25; names on `forum` +0.5 to
  +1.5 and words +0.05 to +0.15; `subs` and `dialogue` words within 0.05;
- anywhere, 2 words: more names right than gated, but `subs` and `dialogue` lose 0.05 to 0.3 on
  words, as two common syllables in a row often spell a place;
- anywhere, 3 words: `subs` and `dialogue` within 0.05; names gain less than gated.

Result, 32,172 names (one per set of letters, ambiguous ones included); words, then names:

| Run | `wiki` | `subs` | `forum` | `dialogue` |
| --- | --- | --- | --- | --- |
| no list | 96.22%, 95.00% | 95.01%, 93.40% | 93.76%, 87.90% | 92.67%, 85.61% |
| gated | 96.18%, 94.77% | 95.00%, 93.18% | 93.66%, 87.15% | 92.71%, 86.36% |
| anywhere, 2 words | 91.57%, 93.04% | 91.40%, 92.55% | 89.65%, 86.00% | 89.01%, 84.85% |
| anywhere, 3 words | 96.19%, 94.99% | 95.00%, 93.40% | 93.76%, 87.97% | 92.62%, 85.61% |

Against the prediction: missed, the wrong way. Gated, names lose 0.23 points on `wiki` and 0.75 on
`forum` instead of gaining; anywhere with 2 words, every file loses 3.6 to 4.6 points, ten times the
cost predicted; with 3 words nothing moves. On `forum` the gated list turns 187 right words wrong
and 97 wrong words right; on `wiki` 121 and 88. The list knows which names exist, not which is
meant: a commune `Đồng Đức` turns every `Đông Đức` (East Germany, whose article has another title)
wrong, `Vũ Dương` every `Vu Dương` (51 words on `forum`), and `Nhà Trắng` overrides
`Nha Trang`. In lower case the list matches ordinary pairs of words.

## 2026-11-30 · Names the corpora write one way

Question: the Wikidata list loses because it cannot tell which of two names with the same letters
is meant ("Names of people and places from Wikidata"). The corpora can: if a listed name's letters
are matched only when the training text writes them, capitalized, with one reading at least 90% of
the time, does the list then gain?

Setup: `python -m research.names trusted.txt people.txt places.txt --corpora wiki forum tech
dialogue` counts, for each set of letters on the list, the readings written with capitals in the
corpora the table is counted from (gated as above), and keeps the most common reading when it holds
at least 90% of at least 5 uses, whichever name on the list it is. Then `research.evaluate
--capitals --names trusted.txt` (gated) on the version 2 small table, against the same baseline.

Prediction, before counting:

- about a third of the 32,172 sets of letters are kept;
- names on `wiki` +0.2 to +0.8 points and on `forum` +0.2 to +1.0; words within +0.02 to +0.15 on
  both; `subs` and `dialogue` within 0.05;
- no file loses on words: a reading the corpora use 90% of the time is what restore with capitals
  mostly picks already, so the gain is small and comes from names the table pruned.

Counting took 19 minutes, most of it the Wikipedia file in one process. 15,625 sets of letters
kept, 49%.

Result, words then names, against the same baseline:

| Run | `wiki` | `subs` | `forum` | `dialogue` |
| --- | --- | --- | --- | --- |
| no list | 96.22%, 95.00% | 95.01%, 93.40% | 93.76%, 87.90% | 92.67%, 85.61% |
| trusted names, gated | 96.26%, 95.22% | 95.01%, 93.40% | 93.80%, 88.20% | 92.69%, 85.98% |

Against the prediction: names gain 0.22 points on `wiki` and 0.30 on `forum`, at the bottom of the
0.2 to 0.8 and 0.2 to 1.0 predicted; words gain 0.04 on both, inside +0.02 to +0.15; `subs` does
not move and `dialogue` gains 0.02; no file loses. Missed: half the sets of letters are kept, not a
third.

Conclusion: checked against the corpora, the list no longer hurts, but it gains little: capital
evidence already gets most names the corpora write one way, and those are the only ones the list
may now spell. It can ship beside the table at no cost in accuracy; it does not reach names the
corpora lack, which the unchecked list showed it cannot spell safely either.

## 2026-11-30 · Capitals and sayings in the crate

Question: capital evidence ("A capital mid-sentence as evidence for a name") and the sayings
matcher ("Matching known sayings and verse") exist only in `research`. Can the crate restore with
them exactly like `research.model`, and what do they cost per key?

Setup: `research.extras` writes one text file beside the table: the log share of capitalized
mid-sentence uses for each table word (from `research.capitals`), the default for the rest, the
sayings as runs with the words a match needs, and names (none in the file measured here, which
was built before "Names the corpora write one way" was scored). `Table::load_extras` reads it; `Typing` adds the capital evidence to each candidate of a
syllable typed with a capital mid-sentence (`Typing::mid_sentence` says a run goes on a sentence,
as after a comma), and respells a run where it types a name or a saying, except syllables typed
with marks. For the version 2 small table, `capitals.npz` and the 30,204 cleaned sayings: a
2.2 MB file (39,533 words with counts).

Same restore: `research.crosscheck.write_extras` writes each run of the frozen `wiki`, `subs`,
`forum`, `dialogue` and the `sayings` test file as typed (capitals kept, `S` or `M` for the start of
a sentence) and how `research.model` restores it with the extras; the `restore` example with
`--extras` must give the same runs. (This check was run before this entry was written; it has no
prediction.) Result: no run differs, of 11,765 (`wiki`), 5,460 (`subs`), 10,179 (`forum`), 933
(`dialogue`) and 3,484 (`sayings`). That the comparison can see a difference: without
`--extras` the crate differs on 361 `wiki`, 557 `forum` and 1,821 `sayings` runs.

Timing: the `latency` example with and without `--extras`, alternately, twice each, on the small
table; the runs are those of `wiki`, `subs` and `forum` as typed above (capitals kept, start marks
dropped), the learned text the first 500 lines of the frozen `subs` file, in runs of 50 and 200.

Prediction, before timing:

- loading the extras file takes under 300 ms and 10 to 30 MB of memory, most of it the sayings
  index;
- p50 per key rises by 0.01 to 0.05 ms, p99 by under 10%, as each key now hashes every window of
  four words in the run once.

Result. `latency` example, release build, Xeon E5-2696 v4, load average 12 to 19 (another counting
job and other sessions ran), 197,650 keys in runs of 50 and 197,600 in runs of 200; rounds 1 and 2:

| | without extras | with extras |
| --- | --- | --- |
| loading the extras | | 207.6, 212.2 ms |
| resident after typing | 19.2, 19.1 MB | 45.7, 38.6 MB |
| p50 per key, runs of 50 | 0.327, 0.318 ms | 0.340, 0.336 ms |
| p99 per key, runs of 50 | 2.330, 2.237 ms | 2.319, 2.299 ms |
| p50 per key, runs of 200 | 0.358, 0.347 ms | 0.406, 0.395 ms |
| p99 per key, runs of 200 | 2.350, 2.277 ms | 2.391, 2.323 ms |

The extras file adds 21.7 MB once loaded (34.2 MB against 12.5 for the table alone). With extras the
crate types other text (the hashes of what was shown differ), each the same in both rounds.

Against the prediction: as predicted. Loading takes 0.21 s and 21.7 MB, inside 300 ms and 10 to
30 MB; p50 rises by 0.013 to 0.018 ms in runs of 50 and by 0.048 in runs of 200, at the top of the
0.01 to 0.05 predicted, as each key hashes every window of the run; p99 moves by 2% or less, inside
the spread between rounds.

Conclusion: the crate restores with capitals and sayings exactly like `research`, at a cost of
0.05 ms per key or less and 22 MB. The run's windows are hashed again on every key; hashing only
the windows that end in the last few syllables would take the cost back if it ever matters.

## 2026-11-30 · The extras file for the version 2 tables

Question: the extras file ("Capitals and sayings in the crate") is to ship beside the version 2
tables, now with the names the corpora write one way ("Names the corpora write one way"). What does
each table score with the file it ships with?

Setup: `python -m research.extras TABLE OUT capitals.npz sayings.txt --names trusted.txt` for each
table: 39,533 words with capital counts, the 30,204 cleaned sayings, 15,625 names; 2.4 MB. The two
tables share a vocabulary, so the two files are the same, byte for byte. `research.evaluate TABLE
TESTS --extras FILE` on the frozen `wiki`, `subs`, `forum`, `dialogue` and the `sayings` test file,
against the tables alone ("Dialogue from stories in place of subtitles"). The crate is checked
against `research.crosscheck.write_extras` with this file on the same files, as before.

Prediction, before scoring:

- small table: `wiki` 96.20% to 96.35% (from 95.89%), `forum` 93.70% to 93.90% (from 93.34%), `subs`
  and `dialogue` within 0.1 above their 94.98% and 92.47%, `sayings` 96.5% to 97.5% (from 76.69%);
- large table: smaller gains on prose, `wiki` 97.10% to 97.30% (from 96.95%), `forum` 94.60% to
  94.85% (from 94.38%), `sayings` 96.5% to 97.5% (from 81.11%);
- no run differs between the crate and `research`.

Result, `research.evaluate`, words:

| Table | `wiki` | `subs` | `forum` | `dialogue` | `sayings` |
| --- | --- | --- | --- | --- | --- |
| small alone | 95.89% | 94.98% | 93.34% | 92.47% | 76.69% |
| small with extras | 96.26% | 94.99% | 93.81% | 92.73% | 97.30% |
| large alone | 96.95% | 95.63% | 94.38% | 93.71% | 81.11% |
| large with extras | 97.21% | 95.63% | 94.69% | 93.91% | 97.73% |

Names (words with a capital mid-sentence) with extras: small 95.22% on `wiki` and 88.18% on
`forum`, large 96.41% and 89.85%. The crate against `research` with this file: no run differs, on
either table, of the 31,821 runs of the five files.

Against the prediction: `wiki` and `forum` inside the ranges on both tables; small `subs` +0.01,
inside. Missed: small `dialogue` gains 0.26, more than the 0.1 predicted, and large `sayings` reaches
97.73%, above 97.5%, both the right way. The `sayings` test lines are on the list (the Wikiquote
pages), so 97.30% and 97.73% are what a listed saying gets; a saying not on the list gets what the
table alone gives ("Matching known sayings and verse").

Conclusion: the file ships beside both version 2 tables. With it the small table gains 0.37 points
on `wiki` and 0.47 on `forum`, the large one 0.26 and 0.31, and nothing is lost on `subs`.

## 2026-11-30 · The extras file on chat

Question: the extras file ships beside the version 2 tables ("The extras file for the version 2
tables"), measured on edited text only. Chat is what users type: mostly lower case, where capitals
say nothing and names do not match, and sayings are rare. Does the file help there, or cost?

Setup: the chat set rebuilt as in "Tables without subtitles on chat" (the maintainer's own
Messenger messages, read from the export's zips in place, kept in RAM and deleted after the run).
`research.personal TABLE CHAT 0 auto`, which now takes `--extras` and, with it, reads each run's
case as `research.evaluate` does, on both version 2 tables, with and without the file. Without it,
the scores must equal those of that entry (83.15% and 89.49% small, 84.14% and 88.98% large) if
the set is the same.

Prediction, before scoring:

- table alone: each table 0 to 0.15 points higher with the file;
- with the personal dictionary: 0 to 0.10 higher;
- no table loses more than 0.02 with the file.

The set came out as before: 17,453 sentences, 114,571 scored words. Word accuracy:

| Table | Alone | With the personal dictionary |
| --- | --- | --- |
| small | 83.15% | 89.49% |
| small with extras | 83.37% | 89.59% |
| large | 84.14% | 88.98% |
| large with extras | 84.34% | 89.04% |

Without the file both tables score exactly what "Tables without subtitles on chat" measured, so
the set is the same and reading each run's case changes nothing by itself.

Against the prediction: with the personal dictionary the file adds 0.10 and 0.06 points, inside 0
to 0.10, and no table loses. Missed the right way on the tables alone: +0.22 and +0.20, above the
0.15 predicted. Which part of the file brings the gain was not split out.

Conclusion: the extras file helps on chat too, most before the personal dictionary has learned
anything. The small table stays the default (89.59% against 89.04% with the personal dictionary).
The chat set was deleted after the run.

## 2026-11-30 · A word-suggestion box: does it save enough keys?

Question: Ngó Sen could show a box of up to three words while a word is typed, completed from the
first letters. Does it save enough keys over typing without marks (Đoán dấu) to be worth building?
An earlier sketch in Python, with the true previous words as context, no filter on the words
offered and no shorthand codes, saved 24.5% to 31.7% of keys with the first word and 33.5% to
39.7% with any of the three, on the version 1 table.

Setup: `Completer` in the crate offers words the typed letters can grow into, longer than what was
typed, scored by the table after the two words before. Candidates are the words seen after the
context plus the most frequent other words with that start; words are offered only if shaped like
a syllable (the rule of `research.text.is_syllable`, on the unmarked form) or, for other words of
ASCII letters with a vowel, seen at least 500 times. `examples/completion_eval.rs` on the small
version 2 table (`small-v3-nosubs`), on `forum-3`, `forum-5` and the chat set (rebuilt in RAM as in
"Tables without subtitles on chat", deleted after the run), runs from `research.crosscheck`:

- the typist types letters without marks and glances at the box after the first, second and third
  letter; the context is the words restoring has shown, not the true ones;
- picking costs one key (Tab for the first word, a digit for the second or third) and adds the
  space; every word costs its letters plus one key for the space or punctuation after it;
- the baseline also types the 34 default chat codes of Ngó Sen (`data/chat-shorthand.tsv`,
  `ko` → không): a word a code spells costs the code's keys (đ is two) plus one;
- on chat, a token of letters then a digit 1 to 3 (`q3`) counts as a wrong pick when the box holds
  that many words after its letters; each costs 2 keys, taken off the digits' gain;
- every call is timed, at every letter of every word, the first call included.

Decision, fixed before the run: Ngó Sen builds the box only if Tab alone saves at least 12% of keys
on each of the three sets, and digits 2 and 3 add at least 4 points on each (on chat, after wrong
picks). Otherwise the work stops here and the crate keeps no completion API.

Prediction, before scoring:

- Tab alone: `forum-3` 18% to 24%, `forum-5` 22% to 28%, chat 13% to 20% (short words, codes and
  unknown words leave less to save);
- digits add 6 to 9 points on the forum sets and 4 to 8 on chat;
- p99 under 1 ms per call and the first call under 3 ms; building under 0.5 s.

Result, `completion_eval` (keys saved against the baseline):

| Set | Words | Tab alone | Tab or digit | Digits add |
| --- | --- | --- | --- | --- |
| `forum-3` | 69,701 | 22.91% | 31.35% | 8.43 points |
| `forum-5` | 47,913 | 24.96% | 33.21% | 8.25 points |
| chat | 114,571 | 13.36% | 21.20% | 7.78 points after wrong picks |

On chat, 247 tokens are letters then a digit 1 to 3; the box would take the digit of 140 of them,
which costs 0.06 points (7.84 before). The chat set came out as before, 17,453 sentences. The codes
are seen: with an empty code file the chat baseline is 476,195 keys instead of 463,432, and Tab
saves 15.27% instead of 13.36%.

Timing, three sets run at once on 88 cores: building takes 32 ms; per call p50 0.065 ms, p99
1.27 ms to 1.30 ms, the first call 0.46 ms to 1.31 ms, the slowest 3.33 ms. The first version
checked every word seen after the context in full and had a p99 near 7.8 ms; checking the unmarked
start first gives the same suggestions (the same savings to the key) at a sixth of the time.

Against the prediction: every saving landed inside its range, chat near its low end. Missed: the
p99 is 1.3 ms, above the 1 ms predicted, though under the 3 ms Ngó Sen needs; the slow calls are
the first letters of a run, where the words seen after the start of a run are many.

Conclusion: the box passes both thresholds on all three sets. Tab alone saves 13.36% on chat, 1.36
points above the bar, and digits add about 8 points everywhere. The crate keeps `Completer`; Ngó
Sen builds the box. The chat set was deleted after the run.

## 2026-12-01 · Showing the keys as typed while an English word is on its way

Question: Ngó Sen shows `té` while `test` is typed and switches to `test` only at the space. Could
it show the keys as pressed from the first key where they differ from what the core composed, when
the table, after the two words shown before, expects a word spelled by those keys? How many English
words would show right early, how many Vietnamese words would show as keys for a moment, and how
much more would already shown text change (each change is a delete and retype in an app without
preedit)?

Setup: `Completer::raw_share` gives, after the two words shown before, the share of the table's
weight that goes to words growing from the keys as pressed (`tes` → test, testing) among those and
the words growing from what the core composed (`té` → tét, tế), offered words only, each counted
once by its score. `research.mixed_readings` now keeps what the core shows after each key, from a
driver of Ngó Sen's typing engine alone at default settings (ngosen/ngosen 7c40539e, autoNonVnRestore
on; `test` → t te té tét, then tét at the space). `examples/raw_prefix_eval.rs` shows the keys at a
key where they differ from the core when the share reaches c (0.9, 0.99, 0.999), else what the
core shows; the word end is decided as today, the raw reading when `Choices::takes_raw` at 0.99
says so, word by word as typed. The small version 2 table (`small-v3-nosubs`). Text: Vikey's
`chat_lazy` and `synthetic_lazy` at commit 6b29780151 (the two-column lines, 20,676 and 87,038
words, as before; fetched into RAM as data, none of its code run) and the frozen `wiki` as a
mostly Vietnamese control. "English" here is a word typed as written whose keys the core showed as
something else at some key; "Vietnamese" a word that needs marks and that the core read right.

Prediction, before scoring:

- English words shown as keys from the first key where they differ: 35% to 55% at 0.9, 15% to 35%
  at 0.99, 5% to 20% at 0.999 on chat and synthetic; today none.
- Vietnamese words shown as keys at some key: chat 100 to 400 at 0.9, 20 to 120 at 0.99, 2 to 40
  at 0.999; synthetic about 4 times chat; `wiki` 200 to 800, 30 to 200, 5 to 50. Most common:
  words whose keys start an English word, `tôi` (`too`), `rồi` (`roo`, room), `có` (`cos`), `cả`
  (`car`), `thế` (`thes`, these), `sẽ` (`sex`).
- Changes to shown text: today 700 to 1,000 per 1,000 words on chat (most marked words change at
  least once as they are composed); the rule adds 15 to 60 at 0.9, 5 to 30 at 0.99, 1 to 15 at
  0.999, and less than half as much on `wiki`. Words switching between keys and composed text more
  than once: 0.5% to 2% of words at 0.9, 0.1% to 0.8% at 0.99.
- English word types whose keys compose a Vietnamese word the table knows: 40 to 90 on chat, 200
  to 500 on synthetic; most common `is` → í, `this` → thí, `now` → nơ, `too` → tô, `there` → thể,
  `has` → há, `test` → tét. Right at the word end today: `is` under 10%, `test` over 80%.
- `raw_share` p99 under 2 ms a call.

Result. The driver printed one reading per key for every word, and the word counts are those of
2026-11-02 (20,676 and 87,038). "Shown as keys from the first key" counts words whose display was
the keys at the first key where they differ from the core, whatever the word end then decides.

| | chat (20,676 words) | synthetic (87,038) | `wiki` (73,604) |
|---|---|---|---|
| English composed on the way | 1,664 | 7,918 | 1,168 |
| … right at the end today (end / never) | 1,433 / 231 | 6,294 / 1,624 | 912 / 256 |
| 0.9: first key / later key / end only / never | 338 / 200 / 919 / 207 | 2,010 / 644 / 3,791 / 1,473 | 340 / 81 / 522 / 225 |
| 0.99 | 163 / 155 / 1,127 / 219 | 965 / 527 / 4,840 / 1,586 | 255 / 56 / 617 / 240 |
| 0.999 | 78 / 148 / 1,215 / 223 | 425 / 472 / 5,417 / 1,604 | 184 / 55 / 687 / 242 |
| Vietnamese shown as keys at 0.9 / 0.99 / 0.999 | 2 / 0 / 0 | 1 / 0 / 0 | 5 / 1 / 1 |
| Changes per 1,000 words: today / 0.9 / 0.99 / 0.999 | 959.8 / 925.5 / 943.0 / 951.1 | 922.3 / 876.5 / 899.3 / 911.3 | 1,300.5 / 1,291.3 / 1,293.4 / 1,295.5 |
| Words switching more than once at 0.9 / 0.99 / 0.999 | 53 / 44 / 44 | 161 / 107 / 102 | 24 / 17 / 18 |
| English types composing a known Vietnamese word | 39 | 75 | 48 |

The Vietnamese words shown as keys: `rồi` and `à` on chat at 0.9, `rồi` on synthetic, and on `wiki`
`chíp`, `gả`, `sẻ`, `vỉa` and `ải` at 0.9, `chíp` alone at 0.99 and 0.999. The most common English
types, with how often today's word end gets them right: on chat `test` → tét 31 of 53, `is` → í
21 of 34, `this` → thí 11 of 29, `of` → ò 17 of 20, `now` → nơ 7 of 19, `down` → dơn 6 of 16,
`room` → rôm 0 of 12, `there` → thể 0 of 8, `too` → tô 0 of 8; on synthetic `is` 357 of 583,
`this` 71 of 244, `of` 233 of 235, `now` 61 of 127, `too` 1 of 94, `there` 0 of 59, `these` → thế
0 of 36, `car` → cả 0 of 16. `raw_share` takes 0.061 ms to 0.068 ms at p50 and 0.75 ms to 0.78 ms
at p99 (at most 2.98 ms), 28,031 to 147,438 calls.

Against the prediction:

- English shown from the first key: 20% and 25% at 0.9, 10% and 12% at 0.99, under the 35% to 55%
  and 15% to 35% predicted (missed low); 4.7% and 5.4% at 0.999, inside 5% to 20% on synthetic,
  just under on chat. A guess, not checked: a share that high needs a context that points to
  English, and the words before are often Vietnamese.
- Vietnamese shown as keys: 2, 1 and 5 at 0.9 against 100 to 400, about 400 and 200 to 800; missed
  low by two orders of magnitude, the good way. `tôi` never shows as `too`: after Vietnamese words
  the share of `too` stays far below 0.9. None of the predicted words appears.
- Changes to shown text: today 960 and 922 per 1,000 words (held, 700 to 1,000). The rule removes
  changes instead of adding them: 34 and 46 fewer per 1,000 at 0.9. Missed, in direction: keys
  shown early are kept to the end (`tes`, `test`) instead of being composed (`té`) and then
  replaced at the space.
- Words switching more than once: 0.26% and 0.18% of words at 0.9, under 0.5% to 2% (missed low);
  0.21% and 0.12% at 0.99, inside 0.1% to 0.8%. Which words they are was not broken down; a word
  shown as keys that the word end, still decided at 0.99, composes again switches twice.
- Types: 39 and 75, under 40 to 90 and 200 to 500 (missed low). `is` ends right 62% and 61% of
  the time, not under 10%; `test` 58% and 57%, not over 80% (both missed). The word end here is
  decided as each word ends, with only the words before it.
- `raw_share` p99 0.78 ms (held, under 2 ms).

Conclusion: the rule is safe for Vietnamese text: at 0.99 no Vietnamese word on chat or synthetic
shows as keys, and one on 73,604 words of `wiki`. It also cuts the delete-and-retype changes a
little. It shows only a minority of English words early, 10% to 12% from the first key at 0.99.
Words that switch twice (44 and 107 at 0.99) may come from the prefix rule and the word end
disagreeing; deciding both from one rule might remove them, not measured here. Nothing ships from this entry
but `Completer::raw_share` and the measurement.

## 2026-12-01 · A word end that agrees with the keys shown

Question: with the keys shown early at 0.99 ("Showing the keys as typed while an English word is on
its way"), 44, 107 and 17 words switch between keys and composed text more than once, as the word
end still decides on its own. Two ways to make the word end agree:

- A, sticky: the word end keeps what the last key showed unless the other reading wins with 0.99
  (`Choices::takes_raw` for the keys, the same test the other way for the composed text);
- B, same share: the word end shows the keys when `Completer::raw_share` of the whole keys against
  the whole composed word reaches 0.99.

Setup: same table, driver, texts and per-key rule as that entry. `examples/raw_end_eval.rs` decides
each word at its end and again while it stays in `Run`'s window of four words and once more at the
run end, as `Run` does: today and the per-key rule alone redecide with `takes_raw` each time; A
and B keep what is shown unless the other reading wins with 0.99. A crude word needs
`SENSITIVE_CONFIDENCE` either way. Today's policy is checked against `Run` itself after every push.
Note: the first trial run on chat, made to check the program against `Run`, printed B's last lines
on chat before this prediction (the six watched words right at the end: `test` 16 of 53, `is` 3 of
34, `this` 2 of 29, the others 0; no Vietnamese word wrong). Nothing else was seen.

Checks: today must match `Run` after every push on all three texts; English words right at the end
today must be close to that entry's "end" column (1,433, 6,294, 912), which decided each word with
the run so far only.

Prediction, before scoring (B on chat partly seen, above):

- English right at the end: A 1% to 5% above today; B 10% to 30% below today on synthetic and
  `wiki`, since the share has no word after it and needs 0.99 alone.
- Vietnamese wrong at the end: today, per-key rule and A at most 2 on chat and synthetic (`rồi`,
  `à`) and at most 3 on `wiki` (`chíp`); B 0 to 3.
- Words switching more than once: A and B at most a quarter of the per-key rule's (44, 107, 17).
- Changes per 1,000 words: A and B 1 to 10 under the per-key rule.
- Words changed after their end: A and B 30% to 70% fewer than today, since they move a shown
  word only when the other reading wins with 0.99.

Result (`cargo run --release --example raw_end_eval TABLE TEXT.readings`, chat / synthetic /
`wiki`; today matched `Run` after every push on all three):

| | today | per-key rule | A, sticky | B, same share |
| --- | --- | --- | --- | --- |
| English right at the end, chat | 1,433 | 1,433 | 1,437 | 1,374 |
| English right at the end, synthetic | 6,294 | 6,294 | 6,308 | 5,665 |
| English right at the end, `wiki` | 912 | 912 | 919 | 896 |
| Vietnamese wrong at the end | 0 / 0 / 0 | 0 / 0 / 0 | 0 / 0 / 1 | 0 / 0 / 1 |
| Words switching more than once | 5 / 110 / 1 | 49 / 217 / 19 | 42 / 98 / 13 | 42 / 97 / 13 |
| … of them while the keys are typed | 0 / 0 / 0 | 38 / 96 / 9 | 38 / 96 / 9 | 38 / 95 / 9 |
| Changes per 1,000 words | 963.1 / 929.6 / 1,300.8 | 946.3 / 906.4 / 1,293.7 | 945.9 / 905.0 / 1,293.6 | 945.9 / 905.1 / 1,293.5 |
| Words changed after their end | 68 / 635 / 25 | 68 / 635 / 25 | 63 / 527 / 23 | 135 / 1,176 / 53 |

The only Vietnamese word wrong is `chíp`, once on `wiki`, shown as `chip` under A and B. Watched
words right at the end on chat (synthetic): today and the per-key rule `test` 31 of 53 (29 of 51),
`is` 21 of 34 (357 of 583), `this` 11 of 29 (71 of 244), `room` 0 of 12 (2 of 10), `there` 0 of 8
(0 of 59), `too` 0 of 8 (1 of 94); A the same except `test` 33 on chat; B `test` 16 (9), `is` 3
(97), `this` 2 (7), `room` 0 (2), `there` 0 (0), `too` 0 (0). After the later decisions B ends
almost where A does (1,497 against 1,498 on chat, 6,829 against 6,835 on synthetic).

"Words switching more than once" here counts later decisions too, so the per-key rule's row is
higher than the entry before (44, 107, 17). The row "while the keys are typed" was added after
the prediction, to see where the remaining switches are.

Against the prediction:

- English right at the end: A gains 0.3%, 0.2% and 0.8%, below the 1% to 5% predicted. B loses
  4%, 10% and 2%: within the range on synthetic only.
- Vietnamese wrong at the end: within the prediction (one `chíp` on `wiki`).
- Words switching more than once: missed. A and B remove the switches at the word end and after
  it, but 38, 96 and 9 words already switch twice while their keys are typed (the share passes
  0.99 at one key and falls below it at a later one). No word-end policy can remove those.
- Changes per 1,000 words: missed on chat and `wiki` (0.4 and 0.1 under the per-key rule; 1.4 on
  synthetic).
- Words changed after their end: A 7%, 17% and 8% fewer, below the 30% to 70% predicted. B has
  about twice as many as today: missed in direction. Without the next word the share often stays
  under 0.99 for a word the run then takes as keys.

Conclusion: A is the better word end of the two. It costs nothing measured and removes the
switches it can reach. B shows fewer English words right at the end and moves twice as many words
later. The switches left come from the per-key rule itself.

## 2026-12-01 · Keeping the keys shown once they show

Question: in "A word end that agrees with the keys shown", 38, 96 and 9 words still switch twice
while their keys are typed: the share passes 0.99 at one key and falls below it at a later one. Does
keeping the keys shown remove those switches without losing the English shown early?

- H, hysteresis: a word starts composed. At a key where the core's text differs from the keys, the
  keys show once `Completer::raw_share` reaches 0.99 (0.9999 for a crude word, as before). Once they
  show, they stay unless the composed side wins with 0.99, that is a share of 0.01 or less. Word end
  and later decisions as A in that entry.
- H2, hold: as H, but once the keys show they stay until the word ends, whatever the share. The upper
  bound on what hysteresis can remove.

Setup: same table, driver, texts and program (`examples/raw_end_eval.rs`) as that entry, with the
two policies added; English words are now also counted by when the keys first show, as in "Showing
the keys as typed while an English word is on its way" (318 of 1,664, 1,492 of 7,918 and 311 of 1,168
shown early at 0.99). A word switching more than once counts as switching "while typed" if it
switches twice before its end, else "at the end or later". Today is still checked against `Run`.

Prediction, before running:

- English shown early (first key and later key): H and H2 within 2% of the per-key rule (163 + 155,
  965 + 527, 255 + 56), since the keys first show at the same key; only the words shown before differ.
- English right at the end: H 0% to 1% above A, H2 0% to 2% above A.
- Vietnamese shown as keys at some key: as the per-key rule (0, 0, 1). Wrong at the end: H as A
  (`chíp` once on `wiki`); H2 0 to 3 on each text.
- Words switching more than once: H 5 to 15 on chat, 10 to 40 on synthetic, 4 to 8 on `wiki`, of them
  while typed at most a third of 38, 96, 9. H2 none while typed, 2 to 8 on each text in all.
- Changes per 1,000 words: H 2 to 4 under A on chat, 1 to 2.5 on synthetic, 0.1 to 0.3 on `wiki`.
- Words changed after their end: H and H2 within 10% of A (63, 527, 23).

Result (chat / synthetic / `wiki`; today matched `Run` after every push on all three):

| | today | per-key rule | A, sticky | H, hysteresis | H2, hold |
| --- | --- | --- | --- | --- | --- |
| English, keys from the first differing key | 0 / 0 / 0 | 163 / 974 / 255 | 163 / 974 / 255 | 164 / 975 / 255 | 164 / 975 / 255 |
| … from a later key | 0 / 0 / 0 | 155 / 521 / 56 | 155 / 521 / 56 | 154 / 520 / 56 | 154 / 520 / 56 |
| … only at the end | 119 / 1,114 / 90 | 68 / 642 / 27 | 68 / 642 / 27 | 68 / 642 / 27 | 68 / 642 / 27 |
| … never | 1,545 / 6,804 / 1,078 | 1,278 / 5,781 / 830 | 1,278 / 5,781 / 830 | 1,278 / 5,781 / 830 | 1,278 / 5,781 / 830 |
| English right at the end | 1,433 / 6,294 / 912 | 1,433 / 6,294 / 912 | 1,437 / 6,308 / 919 | 1,439 / 6,319 / 924 | 1,439 / 6,325 / 924 |
| … after later decisions | 1,491 / 6,713 / 935 | 1,491 / 6,713 / 935 | 1,498 / 6,835 / 942 | 1,499 / 6,844 / 947 | 1,499 / 6,850 / 947 |
| Vietnamese shown as keys at some key | 0 / 0 / 0 | 0 / 0 / 1 | 0 / 0 / 1 | 0 / 0 / 1 | 0 / 0 / 1 |
| Vietnamese wrong at the end | 0 / 0 / 0 | 0 / 0 / 0 | 0 / 0 / 1 | 0 / 0 / 1 | 0 / 0 / 1 |
| Words switching more than once | 5 / 110 / 1 | 49 / 217 / 19 | 42 / 98 / 13 | 5 / 13 / 4 | 3 / 0 / 4 |
| … while typed | 0 / 0 / 0 | 38 / 96 / 9 | 38 / 96 / 9 | 2 / 13 / 0 | 0 / 0 / 0 |
| … at the end or later | 5 / 110 / 1 | 11 / 121 / 10 | 4 / 2 / 4 | 3 / 0 / 4 | 3 / 0 / 4 |
| Changes per 1,000 words | 963.1 / 929.6 / 1,300.8 | 946.3 / 906.4 / 1,293.7 | 945.9 / 905.0 / 1,293.6 | 941.6 / 902.3 / 1,293.3 | 941.7 / 901.7 / 1,293.2 |
| Words changed after their end | 68 / 635 / 25 | 68 / 635 / 25 | 63 / 527 / 23 | 62 / 525 / 23 | 62 / 525 / 23 |

The Vietnamese word shown as keys and wrong at the end is `chíp`, once on `wiki`. Watched words right
at the end under H and H2 are those of A ("A word end that agrees with the keys shown"). The per-key
rule's early counts on synthetic (974 + 521) differ from that entry's (965 + 527) because the words
shown before, the share's context, are decided here as `Run` decides them.

Against the prediction:

- English shown early: within 2% of the per-key rule (318, 1,495 and 311 under H). Hit.
- English right at the end: H 0.1%, 0.2% and 0.5% above A; H2 up to 0.3%. Hit.
- Vietnamese shown as keys and wrong at the end: as predicted (`chíp` once on `wiki`).
- Words switching more than once: H 5, 13 and 4, of them 2, 13 and 0 while typed. Hit. H2 3, 0 and
  4: missed on synthetic (0, below the 2 to 8 predicted).
- Changes per 1,000 words: H 4.3, 2.7 and 0.3 under A. Above the range on chat and synthetic.
- Words changed after their end: within 10% of A. Hit.

Conclusion: H keeps all the English shown early and brings the words switching more than once to
today's level (5, 13, 4 against today's 5, 110, 1), with no Vietnamese word added. H2 removes the
last 15 words switching while typed but gains nothing else.

## 2026-12-01 · Hysteresis in the crate, checked against the simulation

Question: does the crate's version of H ("Keeping the keys shown once they show") give the
simulation's results, and what does the `Completer` cost an input method that builds it for the
per-key decision?

The crate now has `Completer::shows_keys` and `shows_keys_at` for the per-key step (with
`RAW_CONFIDENCE`, 0.99, and the crude-word floor inside), `Run::push_either_keys` for a word that
ends with its keys shown, and `Run::keeping_shown` for the later decisions. One rule differs from
the simulation: a word on its keys goes back to the composed reading when that ranks first with
0.99, also as the only spelling (the table does not know the keys as a word); the simulation used
`Choices::takes_raw`, which needs a second spelling. `examples/raw_end_eval.rs` now calls the crate
for H and checks A, H and H2 (and today and the per-key rule) against `Run`, the crate's code, after
every push.

Checks: every policy but B matches `Run` after every push on all three texts.

Prediction, before running:

- H on each text within 3 words of "Keeping the keys shown once they show" on every row, and
  changes per 1,000 words within 0.2; A and H2 the same.
- `Completer::new` on the small v3 table: 50 to 300 ms and 5 to 30 MB held; on the large v3 table
  four times that.

Result of that first run: every policy but B matched `Run` after every push on all three texts,
but the prediction missed. H switched more than once 6, 24 and 8 words (5, 13, 4 before), A 43, 107
and 13 (42, 98, 13). The cause is the one rule that differed: an English word the table does not
know, such as `nassau`, `missouri` or `hassan`, goes back to its composed reading (`nasau`), the
only spelling there is, and then to the keys again. The old rule keeps the keys there, which is
right. It did take `chíp` on `wiki` back to its composed reading (0 Vietnamese words wrong at the
end instead of 1), but that one word does not pay for the rest.

The crate now uses `Choices::takes_raw` for that rule too, as the simulation did. Prediction for
the second run, before running: every row of A, H and H2 equal to "Keeping the keys shown once they
show", and every policy but B matching `Run` after every push.

Result of the second run: every row of A, H and H2 on all three texts equals "Keeping the keys
shown once they show" (H: switching more than once 5, 13 and 4; English right at the end 1,439,
6,319 and 924; 318, 1,495 and 311 shown early), and every policy but B matched `Run` after every
push. As predicted.

`Completer::new` (counted with a global allocator that saw a 20 MB test allocation as 20.0 MB):
0.87 MB held and 31 to 40 ms on both the small and the large v3 table, which share one vocabulary.
Missed: far less memory than the 5 to 30 MB predicted, and no growth with the larger table, since
the index holds the vocabulary only.

## 2026-12-01 · Hysteresis as Ngó Sen wires it

Question: Ngó Sen pushes a word with its keys shown (`Run::push_either_keys`) only when the keys
show because `Completer::shows_keys` held them at the last key and the core's text differs from the
keys there. "Hysteresis in the crate, checked against the simulation" also pushed so a word whose
last key the core itself showed as the keys, which Ngó Sen cannot do: a word typed without marks
(`toi`) composes to its keys too, and must stay open to marks. Does the narrower rule move a number?

Setup: as that entry, with `push_either_keys` (and A's and H's sticky word end) only where the last
key differs from the core's text and shows the keys. The program also counts the words this
touches: read two ways, with the core showing the keys themselves at the last key.

Prediction, before running: those words are rare in these texts, typed with their tones, fewer than
20 on each; every number of A, H and H2 moves by at most 3 words and 0.2 changes per 1,000.

Result: the narrower rule touches 0, 1 and 0 words (chat, synthetic, `wiki`), and every number of
A, H and H2 is the same as before; every policy but B still matches `Run` after every push. As
predicted. The count saw the one word on synthetic, so it can see them.

## 2026-12-01 · Should the suggestion box use the learned words?

Question: the word-suggestion box ("A word-suggestion box: does it save enough keys?") reads the
table alone, while restoring also reads the personal dictionary. Chat is where the box saves the
least and where the personal dictionary helps restoring the most. How many more keys does the box
save on chat when its candidates and scores come from the table and the learned counts together?

Setup: `completion_eval` as in that entry, same typist, codes and small version 2 table
(`small-v3-nosubs`), on a chat set rebuilt in RAM from the same Messenger export (own messages,
messages with links and repeated messages dropped, the latest 20,000 kept, oldest first) and
deleted after the run. The script that built the set on 2026-11-30 is gone; this rebuild has
18,554 sentences against 17,453 then, so its baseline is measured again and nothing here is
compared with a number of that entry across sets.

Three boxes, each with the same typist:

- table: as the earlier entry, context restored by the table alone;
- A: the context restored with the personal dictionary (what Ngó Sen shows today when Đoán dấu
  learns), the box still from the table;
- B: the same context, the box from the table and the learned counts: candidates are the words
  seen after the context in the table or in the learned text, plus the most frequent other words
  by the combined counts, scored as restoring scores a word after the two before it. A learned
  word the table lacks is offered only once learned 3 times, and only if shaped like a syllable or
  made of ASCII letters with a vowel, so one slip is not offered back.

The dictionary learns in two ways: 5-fold over contiguous fifths of the runs (the other four
fifths learned, as `personal_eval` does over lines), which is the box after long use; and in
order, each run scored first and learned after, which is the first weeks. The wrong-pick cost of
digits is left out of A and B (it needs one dictionary for the whole text).

Checks that the instrument sees what it measures, before any scored run of A or B:

- on `forum-3` and `forum-5` the table box gives 69,701 words and 22.91%, 47,913 words and
  24.96%, as the earlier entry (done: both to the digit); on this chat rebuild it gives 13.32% for
  Tab alone and 21.22% for Tab or digit (123,082 words, 496,734 keys);
- B with an empty dictionary gives the table box's numbers to the key;
- with a learned dictionary, the number of calls where B offers something else than A is counted
  and must be above zero, as must the learned words B offered that the table lacks.

Decision, fixed before the run: Ngó Sen's box reads the learned counts if B saves at least 1.0
point more than A with Tab alone on chat, 5-fold, and B's p99 stays under 3 ms per call. Otherwise
the crate keeps the table-only box and this entry is the record.

Prediction, before scoring:

- A against the table box: +0.1 to +0.4 points (a better context);
- B against A, 5-fold: +1 to +3 points for Tab alone, +1 to +3 for Tab or digit;
- B against A, in order: half of the 5-fold gain or less, since the dictionary starts empty;
- B's p99 between 1.3 ms and 2.5 ms, as each prefix word costs one more lookup.

Checks: the table box gives the same numbers after the change on all three sets. B with an empty
dictionary gives the table box's keys to the key (430,548 and 391,351), and the two boxes differ
in 0 of 262,311 calls.

Result, `completion_eval ... --learned folds` and `--learned order`, keys saved on chat:

| Box | Tab alone | Tab or digit |
| --- | --- | --- |
| table, context from the table | 13.32% | 21.22% |
| A, 5-fold | 13.93% | 21.82% |
| B, 5-fold | 17.16% | 25.76% |
| A, in order | 13.87% | 21.75% |
| B, in order | 17.08% | 25.57% |

B against A: +3.23 points for Tab alone and +3.94 for Tab or digit, 5-fold; +3.21 and +3.82 in
order. The boxes differ in 178,957 of the 262,311 calls 5-fold (148,514 in order); B makes 75,502
offers of 116 words the table box never offers for the same start (52,253 offers of 112 words in
order). B's p99 is 1.40 ms 5-fold and 1.37 ms in order (1.15 ms for the table box in the same
run); the slowest call of a run was between 2.1 ms and 4.1 ms.

In order, on the start of the set only: the first 300 runs (1,568 words) give +0.43 points for Tab
alone, the first 1,000 (5,389 words) +1.11, the first fifth (4,804 runs, 25,367 words) +2.12, the
whole set +3.21. Written before that run: a dictionary that learns as it goes gives under 2 points
on the first 1,000 runs and more later; it did.

The 116 words were read on the machine and are not listed here. Most are names of brands, products
and services and English words; about a tenth look like slips typed three times or more.

Against the prediction:

- A against the table box: missed, +0.61 and +0.55 points for Tab alone, above the +0.1 to +0.4
  predicted;
- B against A, 5-fold: missed, just above the range for Tab alone (+3.23 against +1 to +3) and
  above it for Tab or digit (+3.94);
- B against A in order: missed. It is not half the 5-fold gain but all of it. A likely reason, not
  checked beyond the starts above: most of the gain is there after 25,000 words, and a message
  scored in order has the messages just before it learned, which a held-out fifth has not;
- B's p99: as predicted.

Conclusion: the box with the learned counts passes: +3.23 points for Tab alone against the 1.0
asked, and a p99 under 3 ms. The crate gets `Completer::complete_learned`, and Ngó Sen's box can
read the snapshot restoring already reads. `Personal` now also keeps, per word, the words learned
after it: one id per distinct learned pair. Limits: one user's messages; the typist counts keys,
not time; the wrong-pick cost of digits is not in A or B; and a slip typed three times is offered
like any learned word, since learned counts do not fade. The chat set was deleted after the run.

## 2026-12-01 · Learned words the table lacks scored as `<unk>` in the box

A review of `Completer::complete_learned` found that the box scored every learned word the table
lacks as `<unk>`, the way restoring does. Restoring compares spellings of one unmarked form, where
that is right. The box compares different words, so all such words got one score after a context:
the pooled count of every unknown word learned there, on top of the table's own `<unk>` counts. A
word learned three times anywhere ranked like one typed a hundred times after this context, and
ties went by id, which follows the order words were learned in and changes when the file is
loaded.

Change 1: in the box, a learned word the table lacks scores by its own counts, and words that
score alike go by spelling. Two tests fail without it, one for each half.

A review of that change found the box could give another first word when asked for fewer words.
After a word the table lacks, scoring reads the counts of all such words together, but the words
tried were only those learned after that very word; and words were cut by their raw counts where
scoring cannot tell counts under 0.5 apart.

Change 2: the words learned after any word the table lacks are tried after each of them, and the
cut uses the count scoring uses. A test fails without each half, and over random learned text
asking for fewer words gives the first of asking for more.

A third review found one more such case: two counts one rounding step apart give one score, the
cut kept the larger count and the final order put the table's word first.

Change 3: equal scores go by count before spelling, as the cut does. This is the order of the
table box too, where two words tie.

Commands, with TABLE the small version 2 table without substitutions (`small-v3-nosubs`), RUNS
and TRUTH from `research.crosscheck` on the set, CODES Ngó Sen's `chat-shorthand.tsv`, and the
chat set the rebuild of the entry above (123,082 words):

```sh
cargo run --release --example completion_eval -- TABLE RUNS TRUTH CODES                   # table box
cargo run --release --example completion_eval -- TABLE RUNS TRUTH CODES --learned empty
cargo run --release --example completion_eval -- TABLE RUNS TRUTH CODES --learned folds   # 5-fold
cargo run --release --example completion_eval -- TABLE RUNS TRUTH CODES --learned order   # in order
```

Checks that the rest did not move, after each change, change 3 included: the table box gives
22.91% on `forum-3`, 24.96% on `forum-5` and 13.32% on chat as before; `--learned empty` gives the table box's keys
(430,548 and 391,351) with 0 of 262,311 calls differing; and A, the table box with the learned
context, is unchanged below.

Predictions, each made before its run: change 1 moves Tab alone on chat by less than 0.3 points
either way from 17.16%, since few calls have two learned-only words to choose between; change 2
moves it by less than 0.1 points from the result of change 1, since a word the table lacks is
seldom the word before. No prediction was written for change 3; its numbers were read off the
timing runs below.

Result, keys saved on chat:

| | Tab | Tab or digit | p99 |
| --- | --- | --- | --- |
| A, table box, 5-fold | 13.93% | 21.82% | |
| B before, 5-fold | 17.16% | 25.76% | 1.40 ms |
| B after change 1, 5-fold | 18.29% | 27.20% | 1.45 ms |
| B after change 2, 5-fold | 18.29% | 27.19% | 1.51 ms |
| B after change 3, 5-fold | 18.31% | 27.21% | 1.48 ms |
| A, in order | 13.87% | 21.75% | |
| B before, in order | 17.08% | 25.57% | 1.37 ms |
| B after change 1, in order | 17.80% | 26.41% | 1.39 ms |
| B after change 2, in order | 17.80% | 26.41% | 1.44 ms |
| B after change 3, in order | 17.82% | 26.43% | 1.44 ms |

Offers of words only the learned counts give, 5-fold: 75,502 of 116 words before, 4,518 of 103
after change 1, 4,530 of 104 after change 2, 4,554 of 104 after change 3. Change 2 moves 6 keys
of 405,871 for Tab alone, change 3 another 99.

Time per call on a warm table, reported as `measure-latency` asks. The p99 column above is from single runs; these are the
figures to quote. `--learned folds` on chat, 262,311 calls per run, every letter of every word, a
warm table; before is `main` at 2fbbc06, after is change 3; the two run alternately, twice, in a
release build on a Xeon E5-2696 v4 with other jobs running (load average 3.7 to 4.9), so these
are ceilings. Building the completer takes 25 to 30 ms once and is not in the figures.

| table | version | p50 | p95 | p99 | max |
| --- | --- | --- | --- | --- | --- |
| small | before, run 1 | 0.083 ms | 1.015 ms | 1.422 ms | 2.726 ms |
| small | after, run 1 | 0.085 ms | 1.044 ms | 1.475 ms | 3.149 ms |
| small | before, run 2 | 0.083 ms | 1.016 ms | 1.428 ms | 3.003 ms |
| small | after, run 2 | 0.085 ms | 1.050 ms | 1.479 ms | 2.914 ms |
| large | before, run 1 | 0.144 ms | 1.320 ms | 1.842 ms | 3.961 ms |
| large | after, run 1 | 0.145 ms | 1.347 ms | 1.893 ms | 3.052 ms |
| large | before, run 2 | 0.142 ms | 1.313 ms | 1.824 ms | 3.598 ms |
| large | after, run 2 | 0.145 ms | 1.343 ms | 1.885 ms | 3.412 ms |

The first timed call of a run takes 0.62 to 0.92 ms, but it comes right after the table box
answered the same letters, so it is not a cold call. Opening the table and a first call on a cold
table are not measured here; nothing in these changes touches either. The fixes cost about 0.05 ms at p99 on either
table, more than the 0.004 to 0.018 ms between two runs of one version; the maximum moves more
between runs than between versions. Predicted before these runs, with the single-run 1.40 and
1.51 ms already seen: p50 within 0.005 ms, p99 up by 0.05 to 0.15 ms, p99 on the large table
between 1.5 and 2.5 ms. All three held. On the large table the box saves 18.14% for Tab alone
after the fixes, from 16.92%.

Against the predictions: the first missed. Tab alone gains 1.13 points 5-fold and 0.72 in order.
The pooled score did more than misorder two learned words: it lifted every learned-only word that
fit the letters above table words, about seventeen times as many offers as their own counts earn,
and those offers took slots from the right word. The second held.

Conclusion: the box with the learned counts is now +4.38 points over the table box for Tab alone
5-fold, +3.95 in order. The gate of the entry above was passed with these faults in; a gate on
keys saved does not show that the ranking is right. Limits as above. The chat set is kept in
memory only and deleted when this series of measurements ends, not after the first run as the
entry above says.

## 2026-12-01 · Should one pick take two words?

When the first word of the box, `w`, is nearly always followed by one word `x` after the word
before it (`ngư` → `người`, then `ta`), the box could offer `w x` for one key. The table already
holds what is needed: the trigrams. No list of phrases is added.

Setup: `completion_eval --phrases SHARE`, the table box (no learned counts), same typist as the
entries above. At each glance the box holds the three words of today. With `v` the last word
shown and `w` the first word of the box, `x` is the word the table saw most often after `v w`,
and its share is `count(v w x) / count(v w)`; `x` must be a word the box may offer. When the share
is at least SHARE, the phrase `w x` takes a slot:

- placement B: `w`, then `w x`, then the second word of today. Tab means what it means today;
  the third word of today loses its slot. Scored at SHARE 0.5, 0.7 and 0.9.
- placement A: `w x`, then `w`, then the second word of today. Scored at SHARE 0.9 only.

A phrase is picked only when both its words are the next two words of the run; the pick costs
the letters typed plus one key and pays for both words and their spaces. A run is typed with the
fewest keys, found by dynamic programming over single picks, phrase picks and plain typing; chat
codes are typed as before. The typist never picks a wrong phrase, so a wrong second word costs a
slot and nothing else.

Checks before the numbers count:

- without `--phrases` the three sets give the keys of the entries above (22.91%, 24.96% and
  13.32% for Tab alone);
- with SHARE above 1 no phrase shows, and both placements give those same keys;
- with SHARE 0 placement B shows a phrase at nearly every glance and Tab alone still does not
  move, since Tab's slot is unchanged.

Gate, set before the run, on forum-3, forum-5 and chat alike:

- B: Tab or digit gains at least 2 points over today's box, net of the slot the phrase takes;
- A: Tab alone gains at least 2 points and Tab or digit does not fall;
- both: at the glances where a phrase shows and its first word is the word wanted, the second
  word is right at least 85% of the time.

Prediction: B gains 0.5 to 2 points on the forum sets and under 1 on chat at SHARE 0.5, less at
0.9; the second word is right 60 to 75% of the time at 0.5 and 85 to 92% at 0.9 on the forum
sets, 5 to 10 points lower on chat; the slot lost costs 0.2 to 0.8 points at 0.5. A at 0.9 gains
under 1 point for Tab alone everywhere. So no placement passes the gate on chat.

Commands, with TABLE, RUNS, TRUTH and CODES as in the entry above, per set and SHARE:

```sh
cargo run --release --example completion_eval -- TABLE RUNS TRUTH CODES --phrases SHARE
```

Checks, all before a scored run: without `--phrases` the sets give 22.91%, 24.96% and 13.32%.
With SHARE 1.5 no phrase shows at any of 150,740, 102,814 and 245,427 glances, and today's box, B
and A give those numbers and 31.35%, 33.21% and 21.22% for Tab or digit. With SHARE 0 on
`forum-3` a phrase shows at 139,578 of 150,740 glances and B's Tab alone is still 22.91%.

Result. Points gained over today's box, and how often the second word is right where a phrase
shows and its first word is the word wanted:

| set | SHARE | B, Tab or digit | A, Tab alone | A, Tab or digit | second word right | phrase picks |
| --- | --- | --- | --- | --- | --- | --- |
| forum-3 | 0.5 | +0.78 | +0.89 | +0.78 | 68.9% of 6,185 | 2,276 |
| forum-3 | 0.7 | +0.63 | +0.85 | +0.63 | 76.2% of 4,271 | 1,747 |
| forum-3 | 0.9 | +0.29 | +0.46 | +0.29 | 87.4% of 1,758 | 774 |
| forum-5 | 0.5 | +1.08 | +1.27 | +1.08 | 76.7% of 4,160 | 1,731 |
| forum-5 | 0.7 | +0.87 | +1.15 | +0.87 | 86.3% of 2,803 | 1,324 |
| forum-5 | 0.9 | +0.37 | +0.55 | +0.37 | 94.2% of 1,199 | 580 |
| chat | 0.5 | -0.05 | -0.06 | -0.05 | 44.6% of 3,780 | 945 |
| chat | 0.7 | 0.00 | +0.05 | 0.00 | 53.4% of 2,470 | 723 |
| chat | 0.9 | 0.00 | +0.10 | 0.00 | 74.9% of 785 | 328 |

B's Tab alone is today's on every row. The slot the phrase takes, read from B with no phrase
ever picked, costs 0.54, 0.43 and 0.39 points at SHARE 0.5 and 0.16, 0.14 and 0.12 at 0.9. The
table gives A at 0.5 and 0.7 too, which the setup did not ask for. The time the lookup takes was
not predicted, so it is not reported.

Against the gate: no placement passes on any set. B gains at most 1.08 points, on `forum-5` at
0.5, where the second word is right 76.7% of the time; where it is right 85% of the time or more
B gains under 0.9 points. A at 0.9, the SHARE it was to be judged at, gains 0.46, 0.55 and 0.10
points for Tab alone; its most at any SHARE is 1.27, on `forum-5` at 0.5, and 1.15 at 0.7 where
the second word is right 86.3% of the time. On chat B gains nothing at any SHARE and A at most
0.10.

Against the prediction:

- B on the forum sets at 0.5, 0.5 to 2 points: held (0.78 and 1.08); under 1 on chat: held; less
  at 0.9: held;
- second word right at 0.5 on the forum sets, 60 to 75%: held on `forum-3`, missed on `forum-5`
  (76.7%); at 0.9, 85 to 92%: held on `forum-3`, missed on `forum-5` (94.2%);
- chat 5 to 10 points lower: missed. It is 24 to 32 points lower at 0.5 and 12 to 19 lower at
  0.9; what the table saw follow two words is a poor guide to what this user writes next;
- the slot lost at 0.5, 0.2 to 0.8 points: held;
- A at 0.9 under 1 point for Tab alone: held;
- no placement passes on chat: held, and none passes on the forum sets either.

Conclusion: the box keeps offering single words. A phrase built from the table's trigrams is
right often enough only where it is rare, and on chat, where the box is used most, its second
word is wrong more often than right at SHARE 0.5 and right half the time at 0.7. `Completer::follower` stays, hidden from the docs, so
`completion_eval --phrases` can be run again; nothing else reads it. Not measured: phrases from
the learned counts, which would know this user's own pairs; the typist here never picks a wrong
phrase, so a real one would do no better than these numbers. Limits as in the entries above.

## 2026-12-01 · Does the learned box still pay when the dictionary learns as Ngó Sen does?

The two entries on the learned box teach the dictionary every word of the learned text. Ngó Sen
does not. It learns a word that is known to be right: one typed with a mark, or put back after an
undo. A word without marks that nothing knows is learned once, the third time it is typed and
left alone; from then on the dictionary knows it and it is not learned again. A word picked from
the box is not learned. So a brand name typed every day stays at a learned count of 1, under the
3 the box asks for, and is never offered: typing `gemini` 30 times in Ngó Sen does not put it in
the box (ngosen/ngosen#1092). Most of the 104 words that only the learned counts offered in the
entry above are words of that kind.

Setup: the table, typist, codes and chat set of the entry above. The set was deleted after that
series and is rebuilt from the same export with the same script. `completion_eval --learned`
gets two more ways to learn, each for `folds` and `order`:

- `folds-marked`, `order-marked`: a word of the learned text is learned when it has a mark, that
  is when it differs from the plain form of its run. A word without marks that neither the table
  nor the dictionary knows (`Run::may_fix`) is learned once, at its third occurrence. Every other
  word is a gap, and no n-gram is learned across a gap. This is a typist who typed every mark of
  the learned text and used neither guessing nor the box on it;
- `folds-meant`, `order-meant`: the same, but a word without marks that the table lacks is
  learned at its third occurrence and at every one after it. This is what Ngó Sen would learn if
  it kept counting such a word.

The typist scored is unchanged, and the boxes are A and B of the entry "Should the suggestion box
use the learned words?": the table box and the learned box on the same restored context.

Checks before a scored run:

- the rebuilt set has 18,554 runs and 123,082 words; the table box gives 13.32% and 21.22%;
  `--learned folds` gives 13.93% and 18.31% for Tab alone and `--learned order` 13.87% and
  17.82%, as above, so the set is the same and the two old ways did not move;
- each new way prints the words it learned of the words it read: `marked` must learn fewer than
  all, and `meant` more than `marked`.

Gate, the one of that entry: B saves at least 1.0 point more than A with Tab alone on chat,
5-fold, with both learned the new way.

Prediction:

- `marked` learns 65 to 80% of the words read;
- `folds-marked`: B saves 1.2 to 2.8 points more than A for Tab alone (4.38 when every word is
  learned), so the gate passes; A is between 13.5% and 13.9%;
- `order-marked`: within 0.5 points of the 5-fold gain;
- words only the learned counts offer: under 60 words and under half of the 4,554 offers;
- `meant`: 0.1 to 0.6 points above `marked` for B against A, and its words only the learned
  counts offer are between `marked`'s and 104.

The time of a call is not measured here.

Commands, with TABLE, RUNS, TRUTH and CODES as in the entry above, MODE one of `folds-marked`,
`order-marked`, `folds-meant` and `order-meant`:

```sh
cargo run --release --example completion_eval -- TABLE RUNS TRUTH CODES --learned MODE
```

Checks: the rebuilt set has 18,554 sentences in 24,020 runs and 123,082 words. The table box
gives 13.32% and 21.22%; `--learned folds` gives 13.93% and 18.31% with 4,554 offers of 104 words
only the learned counts offer, and `--learned order` 13.87% and 17.82%, all as above. Of the
492,328 words the four learning passes of `folds` read, `folds-marked` learns 374,487 and
`folds-meant` 377,008; of the 123,082 that `order` reads, `order-marked` learns 93,618 and
`order-meant` 94,289.

Result, keys saved on chat with Tab alone, and the words only the learned counts offer:

| Learns | A | B | B against A | only learned |
| --- | --- | --- | --- | --- |
| every word, 5-fold | 13.93% | 18.31% | +4.38 | 4,554 offers of 104 words |
| `folds-marked` | 13.65% | 16.23% | +2.58 | 804 offers of 4 words |
| `folds-meant` | 13.65% | 16.33% | +2.68 | 3,377 offers of 51 words |
| every word, in order | 13.87% | 17.82% | +3.95 | 3,765 offers of 99 words |
| `order-marked` | 13.62% | 15.86% | +2.24 | 817 offers of 4 words |
| `order-meant` | 13.63% | 15.97% | +2.34 | 2,853 offers of 53 words |

For Tab or digit, B against A is +3.48 (`folds-marked`), +3.64 (`folds-meant`), +2.89
(`order-marked`) and +3.06 (`order-meant`), against +5.39 and +4.68 when every word is learned.

Against the gate: it passes, +2.58 points for Tab alone against the 1.0 asked.

Against the prediction, all held:

- `marked` learns 76.1% of the words read;
- `folds-marked`: +2.58 points, A at 13.65%;
- `order-marked`: 0.34 points under the 5-fold gain;
- 4 words and 804 offers that only the learned counts give;
- `meant`: 0.10 points above `marked`, 5-fold and in order, at the low end of the range, with 51
  and 53 words.

Conclusion: the learned box pays with the dictionary Ngó Sen builds, by about three fifths of what
the entries above reported: +2.58 points, not +4.38. Those entries measure a dictionary that was
taught every word, which no input method has. Nearly all the words that only the learned counts
offered there were words without marks: learning as Ngó Sen does offers 4 such words where there
were 104. Counting
such a word every time it is meant brings back about half of them for 0.10 points, so it matters
for whether a name the user types is offered, not for the keys saved. The rest of the gap is the
24% of words typed without a mark, which are gaps in what is learned.

Limits, besides those above: the typist of the learned text types every mark, which is the most
this learning can get; one who lets guessing mark the words, or picks them from the box, teaches
the dictionary less, down to nothing, and that was not measured. Putting a word back after an
undo is not modelled. A word without marks is counted wherever it is typed, while Ngó Sen counts
it only in fields that ask for it and only if it could be meant. The chat set was deleted after
the run.

Correction after review, before a second run. The code of the run above differs from Ngó Sen in
two ways the entry did not state. Ngó Sen's counter starts again once a word is learned, so a
word nothing knows that is typed five times in one run is learned once, not three times; and it
counts only words of 2 to 10 ASCII letters. Both ways now follow Ngó Sen: `marked` learns such a
word at every third occurrence for as long as nothing knows it, and neither way counts other
words. The set has 18,554 sentences in 24,020 runs, not 18,554 runs as the setup says.

Prediction for the second run: every gain of the table above moves by under 0.03 points;
`folds-marked` offers 3 or 4 words only the learned counts give, and `folds-meant` 48 to 51.

Second run, same commands. `--learned folds` and `--learned order` give the numbers above
again. `empty-marked` and a RUNS file that does not match TRUTH are now refused.

| Learns | A | B | B against A | only learned |
| --- | --- | --- | --- | --- |
| `folds-marked` | 13.65% | 16.23% | +2.58 | 803 offers of 3 words |
| `folds-meant` | 13.65% | 16.33% | +2.68 | 3,367 offers of 50 words |
| `order-marked` | 13.62% | 15.86% | +2.24 | 816 offers of 3 words |
| `order-meant` | 13.63% | 15.97% | +2.34 | 2,840 offers of 52 words |

`folds-marked` learns 374,474 of the 492,328 words read and `folds-meant` 376,994;
`order-marked` 93,615 of 123,082 and `order-meant` 94,285. The prediction held: no gain moved at
the second decimal, with 3 and 50 words. The conclusion stands, with 3 words where it says 4 and
50 where it says 51.

Still not as Ngó Sen: it counts a word without marks only in fields that ask for it and where
fixing is on; it does not learn a word it changed, held back or expanded from a macro; its counts
are lost when learning is turned off or the session ends. Each of these teaches Ngó Sen less than
`marked` learns here.

## 2026-12-01 · What does fading the learned counts cost?

The entry above ends on a word without marks that Ngó Sen learns once and never counts again.
Ngó Sen is to go on counting such a word (`Run::learned_only`), which also means a slip typed
five times is then offered by the box, and nothing ever takes a learned word away short of
forgetting everything. The proposal is to fade: once the dictionary weighs more than a cap, every
count of every n-gram is halved, rounding down, lines that come to nothing are dropped, and this
is repeated until the cap holds. The weight is the count of learned words still counted: the
counts of the one-word lines of the saved file added up, run ends left out, so each word learned
adds one. A word learned 5 times goes 5, 2, 1, 0 in three fades and is no longer offered after
the first, the box asking for 3. What this entry measures is what the fading costs the words
that should stay.

Setup: the table (`small-v3-nosubs`), typist, codes and chat set of the entry above, the set
rebuilt in RAM from the same export with the same script and kept unchanged for the whole series.
`completion_eval` gets:

- `--learned order-counted`, what Ngó Sen will learn: a word with a mark is learned; a word
  without marks that neither the table nor the dictionary knows at that moment is learned at its
  third occurrence, and the count starts again (`order-marked` so far); a word without marks that
  the dictionary alone knows (`Run::learned_only`) is learned every time. `order-meant` is not
  used for the gates: it learns a word again at its first occurrence after it was forgotten,
  where Ngó Sen needs three, so it would hide the harm looked for;
- `--fade CAP` after an `order` way: the text is read once with two dictionaries, each scored on
  a run and then taught it, one never faded and one faded after any run that leaves it over CAP.
  A fade uses the public API only: `Personal::save`, the text halved (`examples/shared/fade.rs`),
  `Personal::load`. Scores are kept per stretch between two fades, so both dictionaries are
  compared on the same words. Before the first fade the two are the same dictionary, so the
  gates are read on the text after the first fade, and the whole text is reported beside it;
- `--from WEIGHT`: the second dictionary grows to WEIGHT before fading starts, as a dictionary
  that existed before fading did. Its first fade then halves more than once;
- `--probe`: twenty invented words (ten shaped like a syllable with marks, ten in ASCII with a
  vowel, none in the table or the set, which the tool checks) are learned 5 times each before the
  text and followed through the fades.

Scored, per dictionary: the words `Personal::restore` gives the right marks ("marks right"); the
words typed right without marks that `Run::may_fix` holds unknown, as a share of the words read
("unknown plain"), which is where a forgotten name shows; and boxes A and B of the entries
above, keys saved with Tab alone. `fade_count FILE` prints what fading would take from a saved
dictionary, in numbers only, for a user to run on their own file.

Caps tried: 12,500, 25,000 and 50,000. The set teaches about 94,000 words, so a cap from there up
never fades and proves nothing.

Gates, on the text after the first fade, faded against not faded:

- (a) marks right falls by at most 0.1 points;
- (a2) B falls by at most 0.3 points;
- (a3) unknown plain rises by at most 0.1 points;
- the same three with `--from` at 2 and 4 times the cap for 12,500 and at 2 times for 25,000,
  which is all the set is long enough for;
- (c) one fade (saved, halved and loaded) of a dictionary just over its cap takes at most 20 ms
  at the worst of at least 30 samples, release build, on the small and the large table. With
  `--from` at 4 times the cap the time is reported and not gated.

The smallest cap that passes (a), (a2) and (a3) is taken. If none passes, or (c) fails, the work
stops there.

Checks of the instrument, before any gate is read:

1. without `--fade`, `order-marked` gives A 13.62%, B 15.86% and learns 93,615 words, and
   `order-meant` gives 13.63%, 15.97% and 94,285, as recorded above, on a set of 24,020 runs and
   123,082 words;
2. without `--fade`, `order-counted` is within 0.01 points of `order-meant` on A and B and learns
   at most 60 words fewer: the two differ only where a word without marks shares its plain form
   with a learned word that has marks;
3. `--fade` with a cap of 1,000,000,000 never fades, gives the same numbers for both
   dictionaries, and A, B and words learned as in check 2;
4. the weight of the unfaded dictionary's file at the end equals the words the tool learned;
5. the weight of a learned count against the table's is 3000 throughout for both dictionaries
   (the dictionary stays far under the 192,000 tokens where it starts to fall);
6. control: a cap of 1,000 lowers B by at least 0.5 points after the first fade. How far it must
   move marks right and unknown plain is written below once check 3 gave the unfaded numbers,
   and before any other faded run. A gate the cap of 1,000 does not move is not a gate.

Predictions, written before the tool was run on any text:

- fades: 11 to 13 at a cap of 12,500, 5 or 6 at 25,000, 2 at 50,000; a fade leaves 35% to 50% of
  the cap;
- (a) marks right falls by 0.05 to 0.20 points at 12,500, 0.02 to 0.10 at 25,000, under 0.05 at
  50,000;
- (a2) B falls by 0.3 to 0.7 points at 12,500, 0.15 to 0.40 at 25,000, 0.05 to 0.20 at 50,000;
- (a3) unknown plain rises by 0.05 to 0.20 points at 12,500, 0.02 to 0.10 at 25,000, under 0.05
  at 50,000;
- so 12,500 fails (a2), 25,000 is within 0.1 points of the (a2) gate on either side, and 50,000
  passes all three and is the cap taken;
- with `--from`, each number is within 0.1 points of the same cap without it;
- the probe at 12,500: all 20 listed by the box and known before the first fade, none listed
  after it, all 20 unknown after the third, the same after saving and loading;
- (c): the worst of 30 is 10 to 30 ms at 12,500, 20 to 60 ms at 25,000 and 40 to 120 ms at
  50,000 on the small table, and within a quarter of that on the large one. So (c) is expected to
  fail at 50,000, and the cap the accuracy gates would take is expected to be one that a fade
  done this way is too slow for.

Checks 1 to 5, run before any faded run. `order-marked` gives 13.62%, 15.86% and 93,615 words;
`order-meant` 13.63%, 15.97% and 94,285; `order-counted` 13.63%, 15.97% and 94,283, two words
fewer, offering 51 words only the learned counts give where `order-meant` offers 52. With a cap
of 1,000,000,000 nothing fades, both dictionaries give marks right 86.621%, unknown plain 0.978%
(1,204 words), A 13.627% and B 15.971%, the unfaded file weighs 94,283 for 94,283 words learned,
and the weight of a learned count is 3000 from first to last. The set has 18,554 sentences in
24,020 runs and 123,082 words; its messages span 775 days, so the dictionary learns about 3,700
words a month from them, which is a floor: the set leaves out repeated messages and those with
links, and holds one chat app only.

For check 6, written before any faded run: a cap of 1,000 must lower marks right by at least 0.2
points and raise unknown plain by at least 0.2 points after the first fade, besides the 0.5
points of B.

Results. Machine: two Xeon E5-2696 v4, release build, load average 6 to 8 during the runs (the
eight runs on the small table ran together, then the three on the large one), so the times are
ceilings. All numbers but the last column are on the text after the first fade, faded against
not faded, in points.

| Run | Fades | Marks right (a) | B (a2) | Unknown plain (a3) | Worst fade |
| --- | --- | --- | --- | --- | --- |
| cap 1,000 (control) | 149 | -2.895 | -2.310 | +0.367 | 2.4 ms |
| cap 12,500 | 13 | -1.782 | -1.447 | +0.177 | 18.6 ms |
| cap 25,000 | 6 | -1.157 | -1.070 | +0.098 | 33.0 ms |
| cap 50,000 | 2 | -0.538 | -0.657 | +0.031 | 66.8 ms |
| cap 12,500 from 25,000 | 12 | -1.879 | -1.582 | +0.191 | 33.7 ms |
| cap 12,500 from 50,000 | 8 | -2.182 | -1.850 | +0.192 | 52.3 ms |
| cap 25,000 from 50,000 | 5 | -1.393 | -1.360 | +0.125 | 66.7 ms |
| large table, cap 12,500 | 13 | -1.293 | -1.196 | +0.177 | 16.8 ms |
| large table, cap 25,000 | 6 | -0.926 | -0.897 | +0.098 | 33.0 ms |
| large table, cap 50,000 | 2 | -0.585 | -0.554 | +0.031 | 60.3 ms |

The stretches differ from row to row: 106,572 words after the first fade at 12,500, 89,977 at
25,000, 57,778 at 50,000, and the `--from` rows are read on the stretch of the weight they start
from. On the whole text the three caps on the small table lose 1.543, 0.846 and 0.253 points of
marks right and 1.256, 0.787 and 0.310 of B. Times are over 30 samples a fade: p50 12.0, 21.9
and 61.8 ms and p99 18.5, 31.1 and 66.8 ms at the three caps on the small table. The weight of a
learned count was 3000 in every run.

- Check 6 held: the cap of 1,000 moves all three gates past the least asked of it, so each gate
  sees fading.
- (a) fails in every row, by 5 to 22 times the 0.1 points allowed. (a2) fails in every row, by 2
  to 6 times the 0.3 allowed. (a3) passes at 25,000 and 50,000, fails at 12,500 and fails at
  25,000 from 50,000. (c) passes only at 12,500. No cap passes, on either table, so by the rule
  above the work stops here: fading by halving every count is not built.
- The probe at 12,500 did what the design says. Before the first fade the box lists all 20
  invented words and none is unknown; after the first fade the box lists none; after the third
  all 20 are unknown again, in the dictionary and in what loading its file gives.
- A fade leaves 47% of the weight but 20% to 25% of the lines: 16,213 lines to 3,163 at the
  first fade at 12,500, 52,894 to 10,933 at 50,000, while the distinct words go from 1,363 to
  897 and from 2,433 to 1,711. Most pairs and triples are learned once, and a count of one does
  not survive a halving.

Predictions: the fades held (13, 6 and 2, each leaving 47% of the cap), as did (a3), the probe
and the times of a fade. The cost did not. Marks right was predicted to fall by 0.05 to 0.20
points at 12,500 and under 0.05 at 50,000, and fell by 1.78 and 0.54; B by 0.3 to 0.7 and 0.05 to
0.20, and fell by 1.45 and 0.66. So 50,000 does not pass, where it was predicted to pass all
three. The `--from` rows were predicted within 0.1 points of the same cap and are up to 0.4 off,
on other stretches. The large table was predicted within a quarter of the small one on time,
which held, and no prediction was made for its accuracy.

Conclusion: no cap tried passes, so fading by halving every count at a cap is not built. On the
same words, the dictionary that kept everything beats the one halved at 50,000 by half a point
of marks right, and by more at each lower cap; no cap under the 94,000 words this set teaches
was found that costs little. The invented words were forgotten at the third fade, 34,051 words
read after they were learned at a cap of 12,500, which is about two caps of learning, so a cap
that costs less also keeps a slip longer. `Run::learned_only` and the `order-counted` way stay,
as does `--fade` for whatever is tried next.

Two readings of these numbers are not measured. One is that the loss comes mostly from pairs
and triples learned once, which a halving drops: the line counts above fit it, but no run kept
those lines and faded the rest. The other is that a fade touching only words the table lacks
would cost less, those being the words a slip adds; a slip that is itself a word of the table is
not one of them. Also not measured: a dictionary heavy enough for the weight of a count to fall
under 3000, and more than one user's text. The typist of the learned text types every mark, as
in the entry above. The chat set was deleted after the series.

Corrections after review, with no run repeated. The setup says `order-counted` needs three
occurrences to learn a word again after it was forgotten. It can need fewer: a word typed more
than three times in the run that taught it leaves a count of one or two behind, which is kept
while the dictionary knows the word and counts again once it is forgotten. Ngó Sen keeps such a
count for a session too, so the way of learning was left as it is; where it happens, unknown
plain is understated for the faded dictionary. The setup also says the first fade with `--from`
halves more than once: at twice the cap one halving can be enough, and was at 25,000 from
50,000, where a second fade followed 976 words later. `fade.rs` now leaves a one-word line for
the start of a run out of the weight, as it does the end, and refuses counts that overflow;
neither occurs in a dictionary the tool taught, so the numbers above stand.

## 2026-12-01 · Does fading only the words the table lacks cost less?

The entry above halved every count and lost 0.5 to 1.8 points of marks right. A slip that a
user leaves alone is a word the table lacks (`gemibi` for `gemini`); so are the names, English
words and teen code a user means. The words the table knows, and the pairs and triples made
only of them, are what restoring uses most. This entry fades only the first kind and keeps the
rest whole.

Setup: as the entry above, with the same chat set rebuilt again (same counts and the same
`chat.runs` and `chat.truth` bytes), and `completion_eval ... --fade CAP --only-new`:

- a word is new when the table lacks it in that spelling, which is what `Run::learned_only`
  answers for a learned word. Lines that fade are those holding a new word, pairs and triples
  too, so a new word whose own count comes to nothing is forgotten with every line it is in;
  learning never writes a pair counting more than either of its words, so the halving that takes
  the word takes those lines. Every other line is written back unchanged;
- the weight is the sum of the counts of the one-word lines of new words, and CAP applies to it;
- the tool prints, at each fade, the lines left alone before and after, which must be equal, and
  at the end the weight of the unfaded dictionary in new words.

The gates are those of the entry above, on the text after the first fade: (a) marks right falls
by at most 0.1 points, (a2) B by at most 0.3, (a3) unknown plain rises by at most 0.1. A fade
here rebuilds the whole dictionary from its saved text, so its time follows the size of the
dictionary, not CAP, and says nothing about a fade that changes only the lines of new words: it
is reported, and the time gate is left to the library change, which cannot rebuild the whole
dictionary this way.

Caps: one eighth, one quarter and one half of the new-word weight of the unfaded dictionary at
the end of the set, rounded to two significant digits, read from a run with a cap that never
fades and written below before any faded run. The `--from` cases start at twice and four times
the smallest of them, and the probe runs at the smallest.

Checks, before any gate is read:

1. a cap of 1,000,000,000 with `--only-new` gives the unfaded numbers of the entry above for
   both dictionaries: marks right 86.621%, unknown plain 0.978%, A 13.627%, B 15.971%, 94,283
   words learned;
2. at every fade the lines left alone are the same number before and after;
3. control: a cap of 10 raises unknown plain by at least 0.1 points after the first fade, so
   (a3) sees the fading. Marks right and B were shown to see fading in the entry above; if a cap
   of 10 does not move them here, forgetting the new words does not touch them, which is an
   answer and not a broken gate;
4. the probe: all 20 invented words listed by the box before the first fade, none after it, all
   unknown again after the third, the same after saving and loading.

Predictions, written before any run with `--only-new`:

- (a) marks right falls by 0.02 to 0.15 points at an eighth, 0.01 to 0.08 at a quarter, under
  0.05 at a half;
- (a2) B falls by 0.02 to 0.15 points at an eighth, under 0.10 at a quarter and a half: B gained
  0.11 points from counting words without marks the table lacks (`order-meant` against
  `order-marked`), which bounds what forgetting them can take, besides new words with marks;
- (a3) unknown plain rises by 0.05 to 0.20 points at an eighth, 0.02 to 0.10 at a quarter,
  under 0.05 at a half;
- so a quarter and a half pass all three, and an eighth fails (a3);
- the cap of 10 raises unknown plain by 0.2 to 0.5 points and moves marks right by under 0.2;
- the new-word weight at the end is 2,000 to 6,000 of the 94,283;
- a fade takes 30 to 130 ms at the worst of 30, growing with the dictionary.

Check 1 held: with a cap of 1,000,000,000 and `--only-new` nothing fades, and both dictionaries
give 86.621%, 0.978%, 13.627%, 15.971% and 94,283 words learned. The unfaded dictionary ends
with a new-word weight of 1,043 in 318 words, against 94,283 for all words: the prediction of
2,000 to 6,000 missed low. So the caps are 130, 260 and 520, the `--from` cases are 130 from 260
and 130 from 520, and the probe runs at 130, where its 100 learned counts are most of the cap.
Written before any faded run but the control.

The control with a cap of 10 was stopped unfinished: it fades every few runs and times each fade
30 times, so it would have run for hours. `--samples N` now sets how many times a fade is timed,
which changes nothing else; the control is run again with one. Two runs are added, written here
before they start: a cap of 260 from 520, the upgrade case for the cap that the results below
take, and a cap of 260 on the large table.

Results. Same machine as the entry above, load average 4 to 12 during the runs, so the times are
ceilings. On the text after the first fade, faded against not faded, in points:

| Run | Fades | Marks right (a) | B (a2) | Unknown plain (a3) |
| --- | --- | --- | --- | --- |
| cap 10 (control) | 84 | -0.099 | -0.138 | +0.363 |
| cap 130 | 10 | -0.055 | -0.025 | +0.145 |
| cap 260 | 5 | -0.037 | -0.027 | +0.083 |
| cap 520 | 2 | -0.008 | -0.010 | +0.023 |
| cap 130 from 260 | 9 | -0.048 | -0.043 | +0.162 |
| cap 130 from 520 | 6 | -0.061 | -0.049 | +0.172 |
| cap 260 from 520 | 4 | -0.042 | -0.025 | +0.078 |
| large table, cap 130 | 10 | -0.068 | -0.041 | +0.145 |
| large table, cap 260 | 5 | -0.054 | -0.040 | +0.083 |

On the whole text the cap of 260 loses 0.024 points of marks right, 0.017 of B and adds 0.052
of unknown plain. The text after the first fade is 96,726 words at 130, 77,482 at 260 and 52,033
at 520.

- Check 2 held: in all 146 fades of these runs (the 135 of the table and the 11 of the probe
  run) the lines left alone are the same number before and after. At the first fade at 520, for instance, 56,875 lines became 55,702 and the 55,419
  left alone stayed 55,419.
- Check 3 held: the cap of 10 raises unknown plain by 0.363 points and moves marks right by
  0.099 and B by 0.138. It forgets most new words soon after they are learned, but not all: a
  word learned often enough halves back to a few counts and stays. So this is what a cap of 10
  costs, an upper end for the caps tried, and not the cost of forgetting every new word.
- Check 4 held: at 130 the box lists all 20 invented words before the first fade and none after
  it, and all 20 are unknown after the third, also after saving and loading.
- The cap of 130 fails (a3), on both tables and in both upgrade cases. The caps of 260 and 520
  pass all three, and so do 260 from 520 and 260 on the large table. By the rule of the entry
  above the cap taken is 260, in the weight of new words.
- At 260 the fades come after 45,600, 58,755, 82,958, 102,491 and 115,806 words read: every
  13,000 to 24,000 words read, which is about three to five months at the 4,800 words read a
  month of this set (123,082 in 775 days). A slip learned 5 times and never learned again goes
  5, 2, 1, 0: it leaves the box at the first halving after it and is forgotten at the third,
  sooner when one fade halves more than once, later or never if it is learned again.
- Time, reported and not gated: a fade that rebuilds the whole dictionary from its text took 172
  to 432 ms, growing with the dictionary, at the worst of 30 samples. At 260 a fade touches 450
  to 841 lines of 38,163 to 81,377; one that changes only those has to be built and timed in the
  library.

Predictions: marks right, B and unknown plain each fell in the range predicted at each of the
three caps; a quarter and a half passed and an eighth failed (a3), as predicted; the control
moved unknown plain by 0.363 and marks right by 0.099, within the ranges predicted. Missed: the
new-word weight was 1,043, under the 2,000 to 6,000 predicted, and a fade took 172 to 432 ms,
over the 30 to 130 ms predicted.

Conclusion: fading only the words the table lacks, at a cap of 260 on their weight, passes the
three accuracy gates on this user's chat, where halving every count failed at every cap. It
keeps what restoring uses; a slip that is not learned again leaves the box at the next fade and
is forgotten at the third halving, which at the intervals above comes about six to fifteen
months after it was learned. Not measured, as above: more
than one user's text; a dictionary whose learned counts weigh less than 3000 times the table's;
how much a real user's new-word weight differs from this set's, which `fade_count FILE --new
TABLE` reports from a saved file; and the time of a fade done in place, which the library change
must measure. The chat set is deleted after the series.

After review: lines a table cannot take, kept from a loaded file, never fade, since their word
has no id to be found new by; the dictionaries of these runs start empty and hold none. A
`--samples` of 0 is now refused, as is one over 1,000.

## 2026-12-01 · Does the library's fade give the same counts, fast enough?

The entry above takes a cap of 260 on the weight of the words the table lacks. Its fade saves the
dictionary, halves the text and loads it again, which took 172 to 432 ms. This adds the fade to
the crate: `Personal::faded(cap)` builds the faded dictionary from the counts it holds, with no
text in between, and `Dictionary` fades in `learn` once a cap is set (none by default).

Setup: the same chat set, rebuilt in RAM with the same sha256 prefixes, and `completion_eval
--learned order-counted --fade CAP --only-new --library`. At each fade the tool runs both fades
and stops with an error unless the library's dictionary saves exactly the text of the tool's;
then it times `Personal::faded` alone.

Checks:

1. Same counts: every fade of the runs at 260 and 130 on the small table and 260 on the large one
   saves the same text by both ways, and each log matches the log of the entry above except for
   the time lines.
2. The library faded: `--library` without `--only-new` is refused, and a run where the library
   does not fade when the tool does stops with an error.

Predictions:

- Every fade gives the same text (0 errors) and the three logs match line for line apart from
  the times.
- `Personal::faded` takes 15 to 60 ms at the largest dictionary (81,377 lines), against 394 ms for
  the tool's way, since it skips writing, sorting and reading 81,000 lines of text but still adds
  every n-gram again. The machine is loaded (load average 13 to 18 while writing this), so the
  figures are a ceiling.
- If it is over 20 ms, the next step is a fade that changes only the lines of new words in place.

Added before the copy is timed: `Dictionary::learn` copies the dictionary first while a run still
holds the snapshot, so at a fade it takes a copy and a fade. A run at 260 on the small table with
`--library` now also times `Personal::clone` at each fade. Prediction: a copy takes 2 to 8 ms at
the largest dictionary, and a copy and a fade together stay under 20 ms at the worst sample.

Results (load average 11 to 16 throughout, with other jobs running):

- Check 1 held: no run stopped, so every fade (5 at 260, 10 at 130, 5 at 260 on the large table,
  and 5 in the run that also times a copy) saved the same text both ways, and each log matches
  the log of the entry above line for line apart from the times. The comparison does see a
  difference: run on the logs of 130 and 260 it reports 82 lines.
- Check 2 held: `--library` without `--only-new` is refused before the run.
- `Personal::faded` took 4.60 to 9.14 ms at the median and 11.89 ms at the worst of all samples,
  over dictionaries of 38,163 to 81,377 lines, against 172 to 432 ms for the save, halve and load
  of the tool. On the large table: 7.17 ms at the median, 11.54 ms at the worst.
- A copy of the dictionary at a fade took 0.27 ms at the median and 0.47 ms at the worst. The
  fade and the copy were timed apart; their worst samples add up to 12.36 ms. Learning the run
  itself, and dropping the old dictionary, are not in these times.

Predictions: same counts at every fade, held. The fade was predicted at 15 to 60 ms and took 4.60
to 11.89 ms; the copy was predicted at 2 to 8 ms and took 0.27 to 0.47 ms. Both missed low. The
likely reasons, not measured apart: the old way also wrote, sorted and read 81,000 lines of
text, and a map of fixed-size counts copies as one block.

Conclusion: the library's fade gives the same dictionary as the measured one, and the fade plus
a copy for a held snapshot stay under the 20 ms of gate (c) at the largest dictionary of this
chat set, on a loaded machine. No fade that changes lines in place is needed. The chat set is
deleted after the series.

After review, with no run repeated: unsaved runs are learned again with the cap they were
learned with, not the cap set now; the weight sums without overflow on a file of very large
counts; a line loaded at 0 that does not fade stays; and a line kept for another table comes
back after a fade once forgotten spellings leave room for it, as on reloading the file, which
can take the weight over the cap until the next fade. None of these occur in the chat runs,
whose dictionaries start empty, so the results above stand.

## 2026-12-02 · Picked words and code words as sure context, and a typist who leaves the marks to guessing

Two things the box's measurements so far left out.

First, Ngó Sen commits a word picked from the box, and the words a chat code spells, as written:
the words after it read it as it is and never guess it again (`Diacritics::committed_as_written`,
which pushes them with `Run::push_as_typed`). `completion_eval` pushes every word as its letters
without marks and reads the context restoring makes of them, so a picked `không` can be read back
as `khong`'s best guess. A comparison with Laban Key's rules, run outside this repository with a
change to this program that was not kept, gave the table box about 2.9 more points on chat and 3.6
on `forum-3` (Tab alone) with the true previous words as context; neither number is reproducible
from this repository, and `forum-5` was not run. How much of that the picks and codes give back
was not measured.

Second, every learned-box entry so far has a typist who types every mark of the learned text. One
who types none and lets restoring add them teaches Ngó Sen only the words restoring gets wrong and
the typist puts right, since a guessed word is not learned; the entry "Does the learned box still
pay when the dictionary learns as Ngó Sen does?" names this as not measured.

Setup: the table (`small-v3-nosubs`), typist, codes and the chat set of the entries above, the set
rebuilt in RAM from the same export with `extract_messenger.py 20000 drop all filter-first exact`,
`research.chat_testset` and `research.crosscheck`; `forum-3` and `forum-5` from `data-store/test`.
`completion_eval` gets:

- `--sure picks`: a word a typist picked is pushed as written (`Typing::push_either(w, w)`, which
  keeps it as typed, as `push_context` does inside the crate). Each typist, Tab alone and Tab or
  digit for each box, keeps its own context, since each picks other words;
- `--sure codes`: the words a code spells are pushed as written; `--sure both` does both;
- `--learned folds-guessed` and `order-guessed`: a word with marks is learned only when restoring
  the run's letters with the dictionary so far gets it wrong, as the typist then types it with its
  marks; restored right, it is a gap. A word without marks is counted as with `-marked`.

Checks before a scored run, both already run:

- without `--sure` the numbers are those of the entries above: chat 13.32% and 21.22%, `forum-3`
  22.91% and 31.35%, `forum-5` 24.96% and 33.21%; `--learned folds-marked` 13.65% and 16.23%
  for Tab alone, 374,474 of 492,328 words learned. The set's sha256 starts `95af470585b6ae54`
  (runs) and `c47c55f5b9a3818b` (truth), as in the fade series;
- with `--sure picks` but every word pushed as its letters (a change made for this check only),
  the numbers must be those without `--sure` to the key.

Decision for the guessing typist, fixed before the run: if the 5-fold learned box against the table
box gains at least 1.0 point less with `guessed` than with `marked`, Tab alone on chat, a plan
follows for learning a word restoring marked and the typist left alone. Otherwise the record
stands. The sure context changes no decision: Ngó Sen already reads picks and codes as written,
so it only corrects what the earlier entries report.

Prediction, keys saved, in points against the same run without `--sure`:

- table box, `--sure picks`: chat +0.3 to +1.2 (Tab alone) and +0.4 to +1.5 (Tab or digit); the
  forum sets +0.4 to +1.5 and +0.5 to +1.8, as the box is picked more there;
- table box, `--sure codes`: +0.1 to +0.6 on each set, both ways;
- `--sure both`: within 0.2 points of the two added; every gain under the gap to the true context
  (2.9 on chat, 3.6 on `forum-3`);
- `--learned folds-marked --sure both`: the learned box against the table box within 0.3 points of
  the +2.58 above.

Prediction for the guessing typist, chat, 5-fold, without `--sure`:

- `folds-guessed` learns 8% to 18% of the words read (`folds-marked` 76.1%);
- the learned box against the table box: +0.4 to +1.2 points for Tab alone (+2.58 with `marked`),
  so the gap is 1.4 to 2.2 points and the plan follows;
- `order-guessed` within 0.5 points of `folds-guessed`.

The first scored run of `--sure codes` gave the numbers without `--sure` on every set. The change
covered only codes that spell several words: a word one code spells (`ko`) is scored in the main
path, which still pushed its letters. Review then found that `--sure codes` alone kept one context
for every typist, so a word the digit typist picked was still read as the code's text. Both are
fixed: each typist has its own context whenever `--sure` is given, a picked word is read as written
only with `picks`, and a word typed by its code and not picked only with `codes`. The program now
also prints the keys of Tab alone and of Tab or digit.

Second check, after the fixes, with the set rebuilt and its sha256 checked again: with both flags
on but nothing pushed as written (a change made for this check only), every set gives the keys of
the run without `--sure`: chat 430,548 and 391,351, `forum-3` 230,001 and 204,843, `forum-5`
151,692 and 135,019. The numbers below are of this last series.

Results, keys saved and points against the same set without `--sure`, the points worked out from
the key totals:

| Set | `--sure` | Tab alone | Tab or digit |
| --- | --- | --- | --- |
| chat | picks | 13.38% (+0.05) | 21.67% (+0.46) |
| chat | codes | 13.34% (+0.02) | 21.24% (+0.02) |
| chat | both | 13.39% (+0.07) | 21.69% (+0.48) |
| `forum-3` | picks | 22.98% (+0.07) | 32.19% (+0.84) |
| `forum-3` | codes | 22.93% (+0.01) | 31.36% (+0.01) |
| `forum-3` | both | 22.99% (+0.08) | 32.20% (+0.86) |
| `forum-5` | picks | 25.02% (+0.06) | 34.10% (+0.89) |
| `forum-5` | codes | 24.96% (+0.01) | 33.21% (+0.01) |
| `forum-5` | both | 25.02% (+0.06) | 34.11% (+0.90) |

In keys saved against the run without `--sure`, `codes` saves 98 and 101 keys on chat, 36 and 30
on `forum-3`, 13 and 15 on `forum-5`; `picks` 253 and 2,275 on chat.

With `--sure`, the calls and the differences between the two boxes are counted for every typist's
context, so they are not comparable with runs without it; the keys are.

With `--learned folds-marked --sure both` (run before the review fixes, which do not change `both`),
the table box saves 13.76% and the learned box 16.29%
with Tab alone (+2.53), 22.12% and 25.73% with Tab or digit (+3.61).

The guessing typist, chat, without `--sure`:

| Learns | words learned of read | A | B | B against A |
| --- | --- | --- | --- | --- |
| `folds-marked` (above) | 374,474 of 492,328 (76.1%) | 13.65% | 16.23% | +2.58 |
| `folds-guessed` | 62,340 of 492,328 (12.7%) | 13.40% | 13.78% | +0.38 |
| `order-guessed` | 15,404 of 123,082 (12.5%) | 13.39% | 13.67% | +0.28 |

With Tab or digit, `folds-guessed` gives +0.68 (21.31% and 21.99%). With Tab alone, the table box
falls too, from 13.65% to 13.40%, as its context is restored with a dictionary that learned less. The learned box
offers 1 word only the learned counts give, where `folds-marked` offers 3.

Against the decision: `guessed` gains 2.20 points less than `marked`, over the 1.0 asked, so a
plan follows for learning a word restoring marked and the typist left alone.

Against the prediction:

- `--sure picks`: missed low for Tab alone (+0.05 on chat against +0.3 to +1.2, +0.07 and +0.06
  on the forum sets against +0.4 to +1.5); held for Tab or digit (+0.46 on chat against +0.4 to
  +1.5, +0.84 and +0.89 on the forum sets against +0.5 to +1.8);
- `--sure codes`: missed low, +0.01 to +0.02 against +0.1 to +0.6;
- `--sure both` is within 0.02 points of the two added; for Tab alone, the only way the true
  context was run, its gain is far under that gap on chat (+0.07 against 2.9) and on `forum-3`
  (+0.08 against 3.6);
- the learned box against the table box with `--sure both`: +2.53, within 0.3 of +2.58, held;
- `folds-guessed` learns 12.7%, held; its gain of +0.38 missed the range by 0.02, and the gap of
  2.20 is at its top; `order-guessed` is 0.10 under `folds-guessed`, held.

Conclusion: reading picks and codes as written, as Ngó Sen does, adds almost nothing for Tab
alone and about half a point on chat, and under a point on the forum sets, for Tab or digit. So
the 2.9 points of the true context do not come from picks or codes. Guesses, none measured here:
the first word of the box, which Tab picks, is mostly a word restoring already gets right, and the
second and third less often; codes spell words restoring nearly always gets right; and the rest of
the 2.9 points comes from words restoring gets wrong and the typist leaves unfixed while typing on,
which the typist of this program never fixes. The earlier entries
underrate the box by under half a point on chat.

A typist who leaves the marks to guessing teaches Ngó Sen an eighth of the words, and the learned
box then saves 0.38 points more than the table box, not 2.58. Most of what learning gives is lost
to a typist who types no marks.

Limits: a pick in the learned text is not modelled, and a picked word is not learned, which
teaches still less; restoring for `guessed` uses `Typing` with the dictionary, not Ngó Sen's run
with its fixes. The chat set is deleted after the series.

## 2026-12-02 · Learning the words restoring marked and the typist left alone

The entry above found that a typist who types no marks teaches Ngó Sen an eighth of the words,
and the learned box then gains 0.38 points over the table box where one who types the marks
gains 2.58. Ngó Sen could also learn a word restoring marked and the typist left alone. The cost:
a wrong guess the typist does not notice is learned wrong, and the next guess of it is surer.

Setup: the table, typist, codes and chat set of the entry above, the set rebuilt the same way.
`completion_eval` gets:

- `--learned folds-accepted --unfixed SHARE` and `order-accepted`: the typist who types no marks;
  every word restoring marked is learned as the typist left it: restored right, as it is; of the
  words restored wrong, the share SHARE as restored (left unfixed, so learned wrong), spread evenly
  over them, and the rest as put right. A word without marks restored right is counted as with
  `-marked`;
- in every learned mode, the scored runs are also restored whole with the dictionary, and the
  words restored right are counted: how much a dictionary that learned wrong guesses costs
  restoring itself.

Checks, run with the scored runs:

- `folds-marked` and `folds-guessed` give the box numbers and words learned of the entry above;
- with `empty`, the words restored right equal those of `research.crosscheck`'s restored runs
  (`chat.expected`) against the truth, word for word, counted by a separate script;
- on `forum-3`, `--unfixed 0` leaves no wrong guess and `--unfixed 1` leaves all of them.

Gate, fixed before the run (plan in Ngó Sen's notes, approved 02/12): Ngó Sen learns such words
only if, at `--unfixed 0.25`, 5-fold on chat, the learned box gains at least 1.0 point more over
the table box (Tab alone) than with `folds-guessed`, and restoring gets right no fewer than 0.1
points under `folds-guessed`. Otherwise one variant is tried, learning only words restored with a
clear margin, and the work stops if it fails too.

Prediction, chat, 5-fold:

- restoring right with `empty`: 84% to 87%; `folds-marked` 1.5 to 3.5 points above `empty`;
  `folds-guessed` 0.5 to 1.5 points above `empty`;
- `--unfixed 0`: learns 74% to 80% of the words read; box and restoring within 0.3 points of
  `folds-marked`;
- each step of `--unfixed` costs restoring: 0.1 is 0.2 to 0.8 points under 0, 0.25 is 0.5 to 2.0
  under 0, 0.5 is 1.5 to 4.0 under 0; the learned box gain falls less, 0.25 still +1.6 to +2.4
  over the table box;
- so at 0.25 the box part of the gate passes; restoring lands between 0.5 under and 1.5 above
  `folds-guessed`, and that part could go either way;
- `order-accepted --unfixed 0.25`: box gain within 0.5 of the 5-fold one.

Checks held. The set's sha256 starts `95af470585b6ae54` and `c47c55f5b9a3818b` as before. With
`empty`, restoring gets 102,402 of 123,082 words right, and the separate count of `chat.expected`
against the truth gives 102,402 too. `folds-marked` and `folds-guessed` give the box keys and the
words learned of the entry above. On `forum-3`, `--unfixed 0` left 0 of 15,679 wrong guesses and
`--unfixed 1` left 20,893 of 20,893.

Results, chat, points worked out from the key totals; B against A is the learned box against the
table box:

| Learns | B against A, Tab | Tab or digit | Restoring right |
| --- | --- | --- | --- |
| nothing (`empty`) | 0 | 0 | 83.198% |
| `folds-marked` | +2.58 | +3.48 | 86.827% |
| `folds-guessed` | +0.38 | +0.67 | 85.065% |
| `folds-accepted`, unfixed 0 | +2.78 | +3.79 | 88.132% |
| unfixed 0.1 | +2.75 | +3.79 | 87.844% |
| unfixed 0.25 | +2.75 | +3.76 | 87.372% |
| unfixed 0.5 | +2.64 | +3.72 | 86.175% |
| `order-guessed` | +0.28 | +0.48 | 84.832% |
| `order-accepted`, unfixed 0.25 | +2.34 | +3.11 | 86.877% |

(The entry above gives +0.68 for `folds-guessed` with Tab or digit, from the rounded
percentages; the key totals give +0.67.)

`folds-accepted` learns 384,543 to 386,947 of the 492,328 words read (78.1% to 78.6%), against
374,474 for `folds-marked`. Restoring got 61,896 to 70,604 of them wrong while learning; 6,309,
16,432 and 35,300 were left so at 0.1, 0.25 and 0.5.

Against the gate: at 0.25 the learned box gains 2.75 points, 2.38 more than `folds-guessed`
(asked: 1.0), and restoring gets 87.372% right, 2.31 points above `folds-guessed` (asked: no lower
than 0.1 under). The gate passes, and Ngó Sen may learn such words.

Against the prediction:

- restoring with `empty`, 83.20%: missed low (84% to 87%); `folds-marked` 3.63 points above it
  and `folds-guessed` 1.87 above: both missed high (1.5 to 3.5, and 0.5 to 1.5);
- unfixed 0 learns 78.1%, held; its box is 0.20 points above `folds-marked`, held, but its
  restoring is 1.31 points above, missed (within 0.3 predicted);
- the cost of leaving wrong guesses, against unfixed 0: 0.29 points of restoring at 0.1, 0.76
  at 0.25 and 1.96 at 0.5, all held; the box gain at 0.25, +2.75, missed high (+1.6 to +2.4);
- the gate: the box part passed as predicted; restoring at 0.25 came out 2.31 points above
  `folds-guessed`, above the range predicted (0.5 under to 1.5 above);
- `order-accepted` at 0.25 is 0.42 points under the 5-fold gain, held.

Conclusion: learning the words restoring marked and the typist left alone gives the typist who
types no marks what one who types the marks gets, and a little more: 2.75 points of box gain
where Ngó Sen now gives 0.38, and restoring 87.4% right where it now gets 85.1%. Leaving wrong
guesses learned costs restoring, about 0.8 points per quarter left, but even with half of them
left restoring stays 1.1 points above what Ngó Sen gets today. It does better than `marked`
because it also learns a word without marks that restoring marked and the typist put back, which
tells restoring to leave that word alone; this is a reading of the counts, not measured apart.

Limits: how many wrong guesses a typist leaves is not known; the share is set here. The wrong
guesses left are spread evenly, while a typist may miss the same word every time, which would
teach it more surely. Restoring is scored on whole runs after typing, not as the words are typed.
The chat set is deleted after the series.

Correction after review, before a second run. The run above does not decide the question, for
two reasons that both favour `accepted`:

- Ngó Sen adds no marks to the first word of a run, which has no word before it to go on
  (`unmarked_first` in Ngó Sen's `diacritics.rs`). `accepted` learned such words as if the typist
  had seen and kept their marks.
- When restoring marks a word meant without marks and the typist puts it back, Ngó Sen learns the
  word as typed at the third put-back (its default). `accepted` learned it at the first, while
  `folds-guessed` applied neither. With nothing left unfixed, this is the only difference between
  `accepted` and `marked`, so the 1.31 points of restoring `accepted` gained over `marked` are not
  evidence for learning guesses.

Also, a word restoring left as its letters and the typist left so was learned at once; Ngó Sen
counts it as a word without marks.

So the typist is now one model for both sides of the gate. `--learned folds-fixes` and
`folds-accepted` (and `order-`), each with `--unfixed SHARE`: the typist types no marks and sees
the run as Ngó Sen shows it, restored with no marks added to its first word. Of the words shown
wrong, SHARE is left, spread evenly, and the rest put right: a word put right with its marks is
learned; a word put back to its letters is learned at every third put-back; a word left as its
letters is counted as with `-marked`. `fixes` stops there, which is what Ngó Sen learns now;
`accepted` also learns every word restoring marked that the typist left, as shown. Restoring the
scored runs is counted both as restoring gives it and as Ngó Sen shows it. `-guessed` is kept as
it was, for the entry above.

The gate keeps its thresholds, with `folds-fixes` at the same SHARE in place of `folds-guessed`:
at `--unfixed 0.25`, `accepted` must gain at least 1.0 point more box gain (Tab alone) than
`fixes`, and get no fewer words right as shown than 0.1 points under `fixes`.

Checks: `folds-marked` and `folds-guessed` give the numbers above; with `empty` the words restored
right equal `chat.expected`'s; on `forum-3`, `folds-accepted` leaves none of the wrong words at
`--unfixed 0` and all at `--unfixed 1`.

Prediction for the second run, chat, 5-fold:

- `fixes` at 0.25: box gain +0.2 to +0.5; as shown, within 1.0 point of `folds-guessed`;
- `accepted` at 0.25 against `fixes` at 0.25: box gain +1.6 to +2.4 more; as shown, 0.5 under to
  1.5 above, so the box part passes and restoring could go either way;
- `accepted` at 0: box within 0.3 of `folds-marked`, restoring as restoring gives it within 0.5;
- leaving wrong words costs `accepted` as shown 0.2 to 0.8 points at 0.1, 0.5 to 2.0 at 0.25 and
  1.5 to 4.0 at 0.5, against 0;
- `order-accepted` against `order-fixes` at 0.25: within 0.5 of the 5-fold difference in box gain.

Second run. Checks held: the set's sha256 starts as before; with `empty`, restoring gets 102,402
words right, as the separate count of `chat.expected` does; `folds-marked` and `folds-guessed`
give the keys and words learned of the first run; on `forum-3`, `--unfixed 0` left 0 of 36,614
words shown wrong and `--unfixed 1` left 40,651 of 40,651.

Results, chat, 5-fold unless named; key totals are the table box A and the learned box B with Tab
alone; points worked out from them over 496,734 keys; restoring right over 123,082 words:

| Learns | A, B keys (Tab) | B against A, Tab | Tab or digit | Restoring right | As shown |
| --- | --- | --- | --- | --- | --- |
| nothing (`empty`) | 430,548, 430,548 | 0 | 0 | 83.198% | 73.185% |
| `folds-marked` | 428,943, 416,130 | +2.58 | +3.48 | 86.827% | 75.856% |
| `folds-guessed` | 430,178, 428,296 | +0.38 | +0.67 | 85.065% | 74.466% |
| `fixes`, unfixed 0 | 429,613, 424,982 | +0.93 | +1.89 | 85.896% | 75.034% |
| `fixes`, unfixed 0.25 | 429,831, 425,700 | +0.83 | +1.63 | 85.427% | 74.652% |
| `accepted`, unfixed 0 | 428,891, 415,588 | +2.68 | +3.61 | 87.571% | 76.567% |
| `accepted`, unfixed 0.1 | 428,930, 415,865 | +2.63 | +3.57 | 87.355% | 76.361% |
| `accepted`, unfixed 0.25 | 428,975, 416,229 | +2.57 | +3.44 | 86.785% | 75.881% |
| `accepted`, unfixed 0.5 | 429,125, 417,949 | +2.25 | +3.10 | 85.519% | 74.739% |
| `order-fixes`, 0.25 | 429,908, 426,627 | +0.66 | +1.26 | 85.096% | 74.381% |
| `order-accepted`, 0.25 | 429,065, 418,274 | +2.17 | +2.84 | 86.372% | 75.513% |

Against the gate: at 0.25, `accepted` gains 8,615 keys more than `fixes` (12,746 against 4,131),
1.73 points (asked: 1.0), and gets 1,513 more words right as shown, 1.23 points above `fixes`
(asked: no lower than 0.1 under). The gate passes.

Against the prediction of the second run:

- `fixes` at 0.25, box +0.83: missed high (+0.2 to +0.5): with the first word shown without
  marks, more words are shown wrong and put right, so more are learned; as shown, 0.19 above
  `folds-guessed`, held;
- `accepted` against `fixes` at 0.25: +1.73 box, held (+1.6 to +2.4); +1.23 as shown, held
  (0.5 under to 1.5 above);
- `accepted` at 0: box 0.10 above `folds-marked`, held; restoring 0.74 points above it, missed
  (within 0.5). The gap is not explained here and not part of the gate, which compares two arms
  with one typist;
- leaving wrong words costs `accepted` as shown 0.21, 0.69 and 1.83 points at 0.1, 0.25 and 0.5,
  all held;
- `order-`: 1.51 points between the arms, 0.22 under the 5-fold 1.73 (from the key totals), held.

Conclusion: with Ngó Sen's own rules on both sides, learning the words restoring marked and the
typist left alone still clears the gate. For a typist who types no marks, the learned box gains
2.57 points where Ngó Sen's present learning gives 0.83, and Ngó Sen shows 75.9% of words right
where it shows 74.7%. Leaving a quarter of wrong guesses costs 0.7 points as shown against
leaving none; at half left, it stays 0.09 points above `fixes` at a quarter. The first run
measured against `guessed` and whole-run restoring, the second against `fixes` and restoring
as shown, so their margins are not comparable one to one.

Limits, as for the first run: the share left is set, not measured; wrong guesses left are spread
evenly, where a typist may miss the same word every time; restoring is scored on whole runs after
typing. `fixes` at 0.5 was not run. The chat set was deleted after the series.

Second review, before a third run. In `fixes` and `accepted`, the boxes still read the run's
first word as restoring marked it, where Ngó Sen shows it as typed. This can favour `accepted`,
which learns more marked words, so the boxes now read the first word as typed in both modes
(`--sure` is refused with them: a word read as written is not a guess). Also noted, not changed:
a plain word left as typed is counted as with `-marked`, which stops counting it once the
dictionary would leave it alone, where Ngó Sen keeps counting a plain word it knows; both arms
share it, as did the entries above.

Prediction for the third run, chat, 5-fold:

- words learned, restoring right and right as shown: the same counts as the second run, word for
  word, in every mode (only what the boxes read changed);
- `folds-marked` and `folds-guessed`: unchanged;
- `accepted` against `fixes` at 0.25: 1.3 to 1.8 points more box gain (1.73 before), so the gate
  still passes; `order-` within 0.5 of it.

Third run. Check held: words learned, words wrong and left, restoring right and right as shown are
the second run's counts in every mode, and `folds-marked` and `folds-guessed` give their keys
unchanged. The table box A loses 4,500 to 5,600 keys in `fixes` and `accepted` (it reads a plain
first word now), so the boxes did read something else.

Results, chat, 5-fold unless named; A and B key totals with Tab alone, then with Tab or digit;
points over 496,734 keys:

| Learns | A, B (Tab) | A, B (Tab or digit) | B against A: Tab, Tab or digit |
| --- | --- | --- | --- |
| `fixes`, unfixed 0 | 435,180, 430,785 | 395,555, 386,206 | +0.88, +1.88 |
| `fixes`, unfixed 0.25 | 435,363, 431,321 | 395,808, 387,682 | +0.81, +1.64 |
| `accepted`, unfixed 0 | 434,452, 422,630 | 394,813, 377,731 | +2.38, +3.44 |
| `accepted`, unfixed 0.1 | 434,487, 422,678 | 394,901, 377,959 | +2.38, +3.41 |
| `accepted`, unfixed 0.25 | 434,541, 422,849 | 394,895, 378,411 | +2.35, +3.32 |
| `accepted`, unfixed 0.5 | 434,653, 423,797 | 395,091, 379,832 | +2.19, +3.07 |
| `order-fixes`, 0.25 | 435,430, 432,224 | 395,900, 389,731 | +0.65, +1.24 |
| `order-accepted`, 0.25 | 434,606, 424,802 | 394,989, 381,614 | +1.97, +2.69 |

Restoring right and right as shown are those of the second run's table.

Against the gate: at 0.25, `accepted` gains 7,650 keys more than `fixes` (11,692 against 4,042),
1.54 points (asked: 1.0), and shows 1.23 points more words right (unchanged). The gate passes.

Against the prediction of the third run: counts unchanged, held; `folds-marked` and
`folds-guessed` unchanged, held; 1.54 points between the arms, held (1.3 to 1.8); `order-` 1.33
points, 0.21 under, held.

Conclusion, replaced by the fourth run below: with Ngó Sen's rules on both sides, and the boxes
reading what Ngó Sen shows, learning the words restoring marked and the typist left alone clears
the gate. For a typist who types no marks and leaves a quarter of wrong guesses, the learned box
gains 2.35 points over the table box where Ngó Sen's present learning gives 0.81, and Ngó Sen
shows 75.9% of words right where it shows 74.7%. Reading the first word as typed took 0.19
points from the margin between the arms.

Third review, before a fourth run. A run that starts with a code (`dc` for `được`) commits the
code's text, which Ngó Sen does not strip of marks, yet the third run read it as typed. Now the
first word is read as typed only when no code typed it; a code's words are otherwise read as the
rest of this evaluator reads them without `--sure`.

Prediction for the fourth run, chat, 5-fold: words learned and restoring counts as in the second
and third runs; `accepted` against `fixes` at 0.25 within 0.1 of the third run's 1.54 points
(runs starting with a code are few), so the gate still passes.

Fourth run. Check held: words learned and restoring counts are the second run's in every mode.

| Learns | A, B (Tab) | A, B (Tab or digit) | B against A: Tab, Tab or digit |
| --- | --- | --- | --- |
| `fixes`, unfixed 0 | 434,790, 430,290 | 395,310, 385,875 | +0.91, +1.90 |
| `fixes`, unfixed 0.25 | 434,973, 430,879 | 395,564, 387,350 | +0.82, +1.65 |
| `accepted`, unfixed 0 | 434,062, 422,090 | 394,567, 377,400 | +2.41, +3.46 |
| `accepted`, unfixed 0.1 | 434,097, 422,148 | 394,655, 377,645 | +2.41, +3.42 |
| `accepted`, unfixed 0.25 | 434,153, 422,349 | 394,650, 378,106 | +2.38, +3.33 |
| `accepted`, unfixed 0.5 | 434,263, 423,443 | 394,845, 379,544 | +2.18, +3.08 |
| `order-fixes`, 0.25 | 435,039, 431,754 | 395,656, 389,375 | +0.66, +1.26 |
| `order-accepted`, 0.25 | 434,219, 424,288 | 394,744, 381,280 | +2.00, +2.71 |

Against the gate: at 0.25, `accepted` gains 7,710 keys more than `fixes` (11,804 against 4,094),
1.55 points (asked: 1.0), and shows 1.23 points more words right. The gate passes. Against the
prediction: counts unchanged, held; 1.55 points, 0.01 from the third run, held. `order-`: 1.34.

Conclusion of the entry: both arms share one simulated typist, who follows Ngó Sen's rules for
the first word and put-backs, and whose boxes keep a code's text on the first word, but who
counts a plain word left as typed as `-marked` does. Restoring as shown is simulated too: it
shows the first word as typed even when a code typed it. For that typist, who types no marks and
leaves a quarter of wrong guesses, learning the words restoring marked and the typist left alone
makes the learned box save 2.38 points of keys over the table box, where present learning saves
0.82, and the simulation shows 75.9% of words right where present learning shows 74.7%. Even
with half the wrong guesses left, restoring as shown stays 0.09 points above present learning at
a quarter. The gate passes, so Ngó Sen may learn such words. The chat set was deleted after the
series.

## 2026-12-02 · What a spelling rule takes out of the suggestion box

The table counts typos as well as words, so the box offers `đâuo`, `đầuu` and `đâuu` once `đâu` is
typed. `Completer::with_rule` lets an input method hide words. Ngó Sen's rule: a word of the table
shows if it is in Ngó Sen's Vietnamese word list (`vietnamese.cm.dict`), in either tone placement,
or in a keep list, and is not in a junk list. Does it hide words a typist wants?

Setup: `examples/rule_eval`, the small table (`small-v3-nosubs`, sha256 `08210b6b9b1cc2df`),
`forum-3` and `forum-5` through `research.crosscheck`, nothing learned, the box looked at after
every key. One typist types no marks and reads the context as restored; the other types Telex through
bamboo-core and reads the context as written. A unit is one hidden word in one box of `Completer::new`.

```
cargo run --release --example rule_eval -- TABLE RUNS TRUTH OUT 20261202 vietnamese.cm.dict \
    suggest-keep.txt --junk suggest-junk.txt --meant meant.txt
```

How the lists were made: the English words of Ngó Sen's `english-common.txt` the table has, except
unmarked forms of listed words (`that`, `my`); hand-picked brands, names and loanwords; correct
Vietnamese words the list lacks, found by reading every off-list word of the table with marks and
the words `forum-3` hides most. The junk list holds listed forms that are no words. `meant.txt` holds
unmarked forms of listed words and chat spellings, which are hidden on purpose.

| List | Lines | sha256 |
| --- | --- | --- |
| `vietnamese.cm.dict` | 7,896 | `1b7f9b8bcd12edba` |
| keep, frozen before `forum-5` | 3,989 | `d38462bdf7415cee` |
| junk, frozen before `forum-5` | 20 | `aa4dead4fab816a4` |
| `meant.txt`, frozen before `forum-5` | 833 | `1d86707ef4c2b0c0` |
| keep, final | 4,001 | `593b74daffa9412f` |
| junk, final | 38 | `bab37f2627f04997` |

Gate, fixed before the run: of 300 units drawn at random per typist on `forum-5`, at most 7 are
correct words (upper end of the 95% Wilson interval at most 5%). Graded by hand by the agent that
made the lists: correct is a correctly spelled Vietnamese word, or a loanword, brand, name or place
common in Vietnamese text. A foreign name or word Vietnamese text seldom uses (`anhalt`, Latin
species) or a site name written as one word is hidden on purpose and counted apart.

Predictions, written before the first run: 10% to 25% of the plain typist's boxes have a hidden word
and 25% to 45% of the Telex typist's; the same word at another tone place is under 1% of boxes without
the rule and 0 with it; y for i 0.05% to 0.5%; 0.5% to 2% of restored words are hidden; the rule
leaves a box shorter in under 10% (plain) and 20% to 40% (Telex); over half of the Telex typist's
hidden units come once the word is complete; building takes up to 5 ms longer; p99 of a call under
3 ms both ways and within 10%. Written after `forum-3` and before `forum-5`: 0 to 5 correct units
per typist, 15 to 60 foreign ones (plain) and 5 to 35 (Telex).

A first run typed Telex by a rule of its own, not through bamboo-core, and counted the live guess of
the last words as the restored text. Its figures were 12.25% of Telex boxes, 3 correct and 42 foreign
Telex units, and 49 restored words. The tool was corrected after review and run again with the same
lists and seed. Predicted for the rerun: the plain typist's figures and sample unchanged, Telex boxes
within 500, hidden share 12.0% to 12.5%, 0 to 6 correct and 30 to 60 foreign Telex units, 49 ± 15
restored words, the median build 3 to 5 ms longer. All held.

Result, `forum-5` with the frozen lists, corrected tool:

| | Plain | Telex |
| --- | --- | --- |
| boxes with a word | 146,412 | 186,695 |
| with a hidden word | 9.81% | 12.36% |
| units hidden, meant | 19,466 and 2,036 | 31,661 and 1,349 |
| boxes left shorter | 7.24% | 10.02% |
| same word, other tone place: without, with the rule | 0.199%, 0 | 0.303%, 0 |
| two rows alike but for y and i, with the rule | 0.059% | 0.051% |
| correct units of 300 | 2 (`síp`, `luang`) | 2 (`satoshi`, `đãn`) |
| upper end of the interval | 2.40% | 2.40% |
| foreign and site names of 300 | 94 | 39 |
| calls timed, each way | 159,783 | 222,113 |
| without the rule: p50, p95, p99, max | 0.054, 0.565, 1.238, 2.079 ms | 0.054, 0.547, 1.160, 1.998 ms |
| with the rule: p50, p95, p99, max | 0.056, 0.572, 1.210, 1.898 ms | 0.056, 0.557, 1.139, 2.002 ms |

The gate passes for both typists. 254 Telex words end as other text than the word, as `test` does.
`forum-3` gave 9.4% and 12.1% of boxes with a hidden word with the same lists (first tool). Restoring
gave 52 hidden words of 47,913 on `forum-5`, 28 of them `ko`.

300 shown words per typist, drawn from the first run's `.shown` files with their counts as weights,
each typist with a fresh generator:

```
python -c 'import random, sys
rows = [line.rstrip("\n").split("\t") for line in open(sys.argv[1], encoding="utf-8")]
weights = [int(n) for _, n in rows]
print(*random.Random(20261202).choices([w for w, _ in rows], weights, k=300))' OUT/plain.shown
```

2 wrong (`điêng`, `ẳn`) and 1 (`nhửng`). All three are
listed words. `điêng` is half of `điêng điếng`, so it stays.

Against the predictions, over all runs with the frozen or earlier lists: hidden words in the plain
typist's boxes 9.4% to 10.4%, partly under; in the Telex typist's 12.1% to 12.9%, missed; tone place
and y for i held; restored words 0.10% to 0.45%, missed low; shorter boxes, plain held, Telex about 10%, missed;
p99 held; correct units held; foreign units missed high, as Latin species and foreign places fill
rare prefixes. Whether most Telex units come at a complete word was not measured.

Building: the first version of the rule took 5.9 and 6.1 ms longer at the median of 100 alternate
builds (32.9 to 38.8 ms, 31.9 to 38.0 ms), over the 5 ms asked. `with_style` collected every word
into a vector of letters; it now looks at the last letters only. Three runs after that: 4.3, 4.1 and
3.8 ms longer. Those builds were timed with the drop and always in the same order; timed without the
drop and with the order alternating, 100 builds have p50 31.9 and 36.1 ms, p95 33.0 and 37.8, p99 33.7
and 42.3, max 34.8 and 43.5. The time to read the lists is not in these figures. Xeon E5-2696 v4, load
average 9 to 24; an idle machine was not measured.

Changes to the lists after the gate, not graded again. They were partly prompted by `forum-5`: `síp`,
`muay`, `luang`, `coóng` and `lêô` came from its graded samples, `vali`, `gruzia` and `costa` from its
restored words, `nhửng` from its shown words. So `forum-5` cannot judge the final lists. Keep: those
eight, `silic`, `caro`, `dinamo`, `siberi`. Junk: 18 listed forms that are no words: `tiềng`, `tiêng`,
`nênh`, `nhửng`, `thiềng`, `ởi`, `ởn`, `miêng`, `bẳng`, `nhiêm`, `ngưởi`, `chắng`, `nhìu`, `ấng`, `dịnh`,
`lơng`, `đên`, `ẩng`, picked from the marked words the box showed on `forum-3` that `forum-1` to
`forum-4`, `wiki`, `subs` and `dialogue-1` to `-8` never write. They are the only words the final lists
hide and the frozen ones did not. With the final lists 19,750 (plain) and 33,389 (Telex) units are
hidden on `forum-5`. Ngó Sen ships the final lists.

Conclusion: on `forum-5` the rule hides a word in 10% to 12% of boxes, mostly typos and foreign names.
Of the hidden units outside `meant.txt`, at most 2.4% are words this grading calls correct, by the
interval; counting foreign and site names as losses too it is 96 and 41 of 300. This holds for the
frozen lists, one reader and these two typists. It says how often a hidden row is a right word, not how
often it is the word being typed. Two rows alike but for y and i are 0.05% to 0.10% of boxes; a checked
pair list can remove those that are one word, which `hy` and `hi` are not.

## 2026-12-03 · Keys spent putting text right, and learning the words picked from the box

Two questions. Keys saved says nothing of the keys a typist spends deleting and retyping, so a change
could save keys and cost more corrections: how many are there per 1,000 words, and does the box lower
them? And Ngó Sen never learns a word picked from the box, nor any pair across it, so the more the box
is used the less it learns: does learning picked words pay?

Setup: `examples/effort_eval`, described at its top. The table is the small one (`small-v3-nosubs`,
sha256 `08210b6b9b1cc2df`), the codes and the lists are Ngó Sen's on `next` at caff6930
(`chat-shorthand.tsv`, `vietnamese.cm.dict`, `suggest-keep.txt`, junk `suggest-junk.txt`), without its
pairs of spellings. The chat set is rebuilt in RAM as in the entries above and read in the order it was
written, each run scored before it is learned. Two typists, one without marks and one of Telex; three
arms each: no box, picks a gap (Ngó Sen now), picks learned. Cost of correction: for each typed word
shown wrong at the end of its run, the letters deleted from the first that differs and the Telex keys
of what replaces them. Moving the cursor there, Cứu dấu and Backspace taking a guess back are not
modelled, nor are slips of the finger and Ngó Sen's fixes of them.

Checks, before a scored run:

1. the set has 24,020 runs and 123,082 words and its sha256 starts `95af470585b6ae54` and
   `c47c55f5b9a3818b`;
2. with `--learn none` and an empty code file, the arm with no box and no marks restores 102,402 words
   right and shows 33,004 words wrong (123,082 less the 73.185% the entry "Learning the words restoring
   marked and the typist left alone" shows right, give or take one for its rounding);
3. with `--guess off` the letters deleted and keys typed for the typist without marks equal a count
   by a separate script from RUNS and TRUTH (with an empty code file and no box), and the Telex typist
   has none;
4. with `--learn none`, no LIST, the first word read as restoring marks it (a change made for this
   check only), the typist without marks has the keys of `completion_eval ... --sure both`, Tab or
   digit;
5. with `--rows 0` the three arms give the same numbers;
6. `rule_eval` prints the same counts on `forum-3` after its Telex typist moved to a shared file.

Gate for learning picks, fixed before the run: with `--takes 0.5 --left 0.05`, for both typists over the
whole text, picks learned against picks a gap: at least 0.5 points more keys saved against no box;
restoring right no more than 0.1 points lower; no more keys of correction per 1,000 words.

Predictions, chat, `--takes 0.5 --left 0.05`, whole text:

- correction with no box, no marks: 700 to 1,100 keys per 1,000 words; Telex 20 to 150;
- the box as it is (a gap) lowers that by 15% to 35% for the typist without marks;
- picks learned against a gap: +0.3 to +1.0 points of keys saved without marks, +0.2 to +0.8 with Telex;
  restoring +0.2 to +1.0 points; correction lower by 5 to 40 keys per 1,000 words without marks;
- with `--takes 1` the gain of learning is larger: +0.8 to +2.5 points of keys saved without marks;
- so the gate could go either way at half the chances taken.

Rows, `--takes 1 --left 0`, picks a gap, against 3 rows: 5 rows save 3 to 5 points more keys without marks
and 2 to 4.5 with Telex; 6 rows 4 to 6.5 and 3 to 6. With `--raw`, the tokens of letters then 4, 5 or 6
are 30 to 200 in all, and the box takes over half of them.

Checks, all held. 1: the set is the same. 2: 102,402 restored right and 33,005 shown wrong. 3: both
count 93,464 words, 185,898 letters deleted and 319,334 keys typed, and the Telex typist has none. 4:
388,985 keys on chat in both programs, and 202,291 on `forum-3` (32.20%, as the entry of 2026-12-02
gives). 5: the arms are equal on `forum-3`. 6: the 24 lines of counts and every list are the same.

Commands, with TABLE, RUNS, TRUTH and CODES as above; OPTIONS as in the tables:

```sh
cargo run --release --example effort_eval -- TABLE RUNS TRUTH CODES vietnamese.cm.dict \
    suggest-keep.txt --junk suggest-junk.txt OPTIONS
```

Result, chat, whole text. Saved is against no box of the same typist; correction is letters deleted and
keys typed in their place per 1,000 words; restoring is the whole run without marks restored with the
dictionary of that arm.

| Options | Typist | Arm | Keys | Saved | Correction | Restoring right |
| --- | --- | --- | --- | --- | --- | --- |
| any | no marks | no box | 496,734 | | 1,191.3 | 86.251% |
| any | Telex | no box | 621,884 | | 66.0 | 86.615% |
| `--takes 0.5 --left 0.05` | no marks | a gap | 439,737 | 11.47% | 916.5 | 85.657% |
| | | learned | 437,198 | 11.99% | 888.7 | 86.594% |
| | Telex | a gap | 514,561 | 17.26% | 56.7 | 85.766% |
| | | learned | 510,546 | 17.90% | 55.4 | 87.096% |
| `--takes 0.5` | no marks | a gap | 439,716 | 11.48% | 903.4 | 85.616% |
| | | learned | 436,671 | 12.09% | 879.5 | 86.599% |
| | Telex | a gap | 514,181 | 17.32% | 55.3 | 85.728% |
| | | learned | 509,679 | 18.04% | 52.9 | 87.152% |
| `--takes 1` | no marks | a gap | 382,085 | 23.08% | 629.4 | 85.008% |
| | | learned | 370,107 | 25.49% | 581.7 | 87.080% |
| | Telex | a gap | 413,003 | 33.59% | 48.2 | 84.666% |
| | | learned | 396,048 | 36.31% | 45.8 | 87.349% |
| `--takes 1 --left 0.05` | no marks | a gap | 383,870 | 22.72% | 644.9 | 84.900% |
| | | learned | 372,575 | 25.00% | 601.7 | 86.953% |
| | Telex | a gap | 415,553 | 33.18% | 49.3 | 84.655% |
| | | learned | 399,479 | 35.76% | 47.9 | 87.242% |

Against the gate (`--takes 0.5 --left 0.05`), points from the key totals: learning picks saves 0.51 points
more without marks and 0.65 with Telex (asked: 0.5); restoring is 0.94 and 1.33 points higher (asked: no
more than 0.1 lower); correction is 27.8 and 1.3 keys per 1,000 words lower (asked: no higher). The gate
passes, the saving without marks by 0.01 points.

Rows, `--takes 1`:

| Rows | Typist | Saved, a gap | Saved, learned | Correction, a gap | Correction, learned |
| --- | --- | --- | --- | --- | --- |
| 3 | no marks | 23.08% | 25.49% | 629.4 | 581.7 |
| 5 | no marks | 27.40% | 30.19% | 505.6 | 458.3 |
| 6 | no marks | 28.88% | 31.79% | 464.2 | 419.7 |
| 3 | Telex | 33.59% | 36.31% | 48.2 | 45.8 |
| 5 | Telex | 38.13% | 41.03% | 45.1 | 39.2 |
| 6 | Telex | 39.74% | 42.66% | 43.8 | 37.1 |

Letters then one digit in the set, and those a box of six would take for a pick: `2` 50 and 48, `3` 31
and 24, `4` 12 and 12, `5` 10 and 9, `6` 6 and 4.

Against the predictions:

- correction with no box: without marks 1,191, missed high (700 to 1,100); Telex 66, held;
- the box as it is lowers it by 23% without marks, held;
- learning picks: +0.51 and +0.65 points saved, held; restoring +0.94 without marks, held, and +1.33 with
  Telex, missed high; correction 27.8 lower without marks, held;
- `--takes 1` without marks: +2.41 points saved, held;
- 5 rows against 3: +4.32 points without marks, held, +4.54 with Telex, missed high by 0.04; 6 rows: +5.80,
  held, and +6.16, missed high by 0.16;
- letters then 4, 5 or 6: 28 tokens, missed low (30 to 200), 25 taken, over half, held.

Conclusion, replaced by the third run below: the box lowers the keys of correction, by 23% for a typist without marks who takes half the
chances. But with picks a gap, the more the box is used the worse restoring gets: 86.25% right with no
box, 85.66% with half the chances taken and 85.01% with all. Learning picks turns that round, to 86.59%
and 87.08%, and passes the gate even when one pick in twenty is a wrong row left in the text. More rows
save more keys and lower correction, with no cost counted for reading them.

Limits: one user's messages. A typist who looks at every box and never hesitates does not exist; the share
taken is set. A wrong row left in the text is no cost of correction here, in either arm. A wrong row
noticed costs a Backspace and a key, which follows from the picks and is not added. The typist may need
more time for a box of five or six than the keys it saves. The set leaves out short messages, where
`t5` may be more common, and repeated ones. The chat set was deleted before the review.

Correction after review, before a second run. The first run passes its gate by 55 keys, and a review found
the simulation unlike Ngó Sen in ways that can move more than that:

- Ngó Sen learns the words known to be right when a run ends, and the guesses left alone once the next run
  has ended, apart from each other. The first run learned both in one go, so it learned pairs Ngó Sen does
  not, in every arm and more of them with picks learned. Now they are apart, and there are two arms that
  learn picks: with the words known to be right, and with the guesses.
- Which chances were taken, which picks were wrong and which wrong words were left followed from how many
  came before, so one more offer in one arm changed the choices after it. Now each place in the text has
  its own draw, the same in every arm, from `--seed`. The gate is read on the mean of seeds 1 to 5.
- The Telex typist committed the word wanted, not what its keys compose. Now it commits what bamboo-core
  composes, with the keys as its second reading, as Ngó Sen does.
- A pick that ends a run saved the key that ends it. The pick types a space, so a mark or Enter is still
  needed, and a pick there now costs one key more.
- Keys to retype `ươ` were counted short, a code was typed even where typing the words is cheaper, and with
  `--guess off` the box still read guesses.
- Learned words were kept in the box whatever they are. Now a learned word the rule hides is kept if it has
  only ASCII letters or is listed. Ngó Sen also keeps a marked one that could be a syllable, which is not
  modelled, nor is Ngó Sen's showing of the keys while an English word is typed.

The conclusion of the first run also set numbers with `--left 0.05` beside numbers with `--left 0`: at half
the chances taken and no wrong row left, restoring gets 85.62% with a gap and 86.60% with picks learned.

Checks before the second run:

1. the set is the same, by the same sha256;
2. with `--learn none`, `--rows 0` and an empty code file, the typist without marks restores 102,402 words
   right and shows 33,005 wrong;
3. with `--guess off` besides, its wrong words, letters deleted and keys typed equal those the script below
   counts (93,464 words and 185,898 letters, and more than 319,334 keys, `ươ` being counted in full), and the
   Telex typist's wrong words equal what `rule_eval` prints as `words that end as other text` for the set;
4. in `effort_eval` with `as_shown` returning the run unchanged and no key added at the end of a run, with
   `--learn none` and no LIST, the typist without marks has the keys of `completion_eval ... --sure both`,
   Tab or digit, on chat and on `forum-3` (388,985 and 202,291);
5. with `--rows 0` the four arms are equal;
6. the same seed gives the same numbers twice, and seeds 1 and 2 differ.

The script of check 3, run as `python3 count.py RUNS TRUTH`:

```python
import sys, unicodedata as u

TONES = "̣̀́̃̉"
nfd = lambda s: u.normalize("NFD", s)


def telex(word):
    flat = u.normalize("NFC", "".join(c for c in nfd(word) if c not in TONES))
    keys = sum(2 if c == "đ" else len(nfd(c)) for c in flat)
    keys -= sum(flat[i : i + 2] == "ươ" and i + 2 < len(flat) for i in range(len(flat)))
    return keys + any(c in TONES for c in nfd(word))


wrong = deleted = typed = 0
for plain, truth in zip(open(sys.argv[1], encoding="utf-8"), open(sys.argv[2], encoding="utf-8")):
    for p, w in zip(plain.split(), truth.split()):
        if p != w:
            k = next((i for i, (a, b) in enumerate(zip(p, w)) if a != b), min(len(p), len(w)))
            wrong, deleted, typed = wrong + 1, deleted + len(p) - k, typed + telex(w[k:])
print(wrong, deleted, typed)
```

Gate, thresholds unchanged, on the means of seeds 1 to 5 with `--takes 0.5 --left 0.05` over the whole text,
for both typists, read for each learning arm against picks a gap: at least 0.5 points more keys saved,
restoring no more than 0.1 points lower, no more correction. If both arms pass, Ngó Sen builds the one that
saves more keys when the means differ by 0.1 points or more for a typist and the other typist does not lose
as much, else the one with the guesses, which waits longer before it learns.

Predictions for the second run, against picks a gap:

- keys saved falls by 0.5 to 2 points in every box arm, from the key at the end of a run;
- with the typed words: +0.3 to +0.6 points without marks and +0.5 to +0.9 with Telex;
- with the guesses: +0.35 to +0.65 points without marks, +0.1 to +0.4 with Telex, whose picks are then
  seldom learned beside its typed words; so this arm fails the gate and the other could go either way;
- restoring +0.5 to +1.5 points in both arms; correction lower in both for the typist without marks;
- the five seeds differ by under 0.1 points of keys saved within an arm.

Second run. Checks: 1, the same set. 2, 102,402 right and 33,005 wrong; the keys typed in place of wrong text
go from 104,467 to 104,617, so the `ươ` fix is seen. 3, the script and the program both give 93,464 words,
185,898 letters and 319,334 keys; the key count was declared to rise and did not, because a word typed without
marks differs from `ươ` at the `u`, so the old count was right there. The Telex typist's wrong words and
`rule_eval`'s are both 2,006. 4, 388,985 and 202,291 keys. 5, the four arms are equal. 6, same and different.

Commands as for the first run, with `--takes 0.5 --left 0.05 --seed 1` to `5`, and `--takes 1 --rows 3`, `5`
and `6`. Means of the five seeds, chat, whole text; points and keys against picks a gap:

| Typist | Arm | Keys | Saved | Correction | Restoring right |
| --- | --- | --- | --- | --- | --- |
| no marks | no box | 496,734 | | 1,225.2 | 85.391% |
| no marks | a gap | 445,940 | 10.23% | 953.4 | 85.116% |
| no marks | learned with the typed words | 444,451 | 10.53% (+0.30) | 931.8 (-21.7) | 85.890% (+0.77) |
| no marks | learned with the guesses | 443,838 | 10.65% (+0.42) | 939.1 (-14.3) | 85.683% (+0.57) |
| Telex | no box | 621,884 | | 123.6 | 86.804% |
| Telex | a gap | 520,944 | 16.23% | 110.2 | 86.124% |
| Telex | learned with the typed words | 517,928 | 16.72% (+0.48) | 107.4 (-2.8) | 87.106% (+0.98) |
| Telex | learned with the guesses | 519,744 | 16.42% (+0.19) | 109.9 (-0.3) | 86.267% (+0.14) |

Against the gate: both arms that learn picks fail it. Neither saves 0.5 points more keys for either typist;
the nearest is 0.485, for Telex with the typed words. The other two parts hold in both arms and for both
typists. The first run passed on pairs of words Ngó Sen does not learn, on a key not counted, and on one
schedule of choices.

Every chance taken and no wrong row left, seed 1; saved and correction for a gap and for picks learned with
the typed words:

| Rows | Typist | Saved, a gap | Saved, learned | Correction, a gap | Correction, learned |
| --- | --- | --- | --- | --- | --- |
| 3 | no marks | 20.59% | 22.19% | 672.8 | 629.7 |
| 5 | no marks | 24.66% | 26.77% | 550.1 | 502.3 |
| 6 | no marks | 26.10% | 28.35% | 506.0 | 461.6 |
| 3 | Telex | 31.39% | 33.97% | 93.7 | 90.2 |
| 5 | Telex | 35.70% | 38.47% | 91.4 | 83.4 |
| 6 | Telex | 37.24% | 40.06% | 87.2 | 80.7 |

With `--rows 5 --takes 0.5 --left 0.05`, seed 1, a gap saves 12.28% without marks and 18.45% with Telex, against
10.26% and 16.28% for 3 rows with the same seed.

Against the predictions of the second run:

- keys saved falls by 0.5 to 2 points: held at half the chances (1.0 to 1.5), missed with all of them taken
  (2.5 without marks and 2.2 with Telex for a gap);
- with the typed words: +0.2997 without marks, missed low by a hair (+0.3 to +0.6); +0.485 with Telex, missed
  low (+0.5 to +0.9);
- with the guesses: +0.42 without marks and +0.19 with Telex, both held, and the arm fails as predicted;
- restoring +0.5 to +1.5 points: held but for Telex with the guesses (+0.14); correction lower without marks,
  held;
- seeds within 0.1 points: held without marks, missed with Telex (0.11 to 0.16).

Conclusion, replaced by the third run below: by the gate fixed before either run, learning picked words does not pay enough in keys. What it
does is undo a harm: with picks a gap, a typist who takes half the chances gets 0.28 (no marks) and 0.68
(Telex) points fewer words restored right than with no box, and with all taken 0.70 and 2.07. Learned with the
typed words, restoring is 0.50 and 0.30 points above no box at half the chances. Whether that is worth building
is not what the gate asked, and a new gate for it must be read on text not scored here. Five and six rows save
more keys than three and lower correction, at no cost counted for reading them.

Limits: those of the first run, and those in the correction above. Cursor movement, Cứu dấu and noticing a
wrong word late are not in correction. The chat set was deleted before the second review.

Second correction after review, before a third run. The second run's verdict follows from its numbers, but
the review found the simulation still unlike Ngó Sen, and one more run is worth it because the next
measurements use the same typists. Which of the changes between the first two runs moved the numbers was not
measured, so the second run's sentence on what the first one "passed on" is a guess. This third run is the last
for this gate, whatever it gives.

- The text shown now comes from `Run`, as in Ngó Sen: the keys of a Telex word replace what it composed only
  when sure, and the reading is fixed once the word is four words back. The box reads what `Run` shows.
- A run is learned as it ends, wrong words with marks included, and the typist puts wrong words right after
  that. A word put right is learned alone, next to nothing, not with the words around it. A word put
  right that has no marks counts toward being learned only if it is what was typed and Đoán dấu had changed it.
- Codes and picked words are kept as written, not weighed as two readings.
- A learned word in the junk list no longer comes back into the box.
- Seeds shared draws: the choices of rows in seed 1 were those of taking in seed 2. Now the seed is mixed
  before the rest.
- Letters Telex does not have are counted as one key in `repair`.

Not changed: a code of several words is typed wherever it is cheaper than typing the words, though picking them
could be cheaper still; it is so in every arm. Slips are not drawn, so fixing typos stays off. Ngó Sen also
shows a run over 200 words as two. How a word put right is learned when the typist does it at once, before the
next word, is not modelled.

Checks before the third run: 1, 2, 4, 5 and 6 as before the second, with check 4 made with `unmarked_first`
returning every change; 3 as before, with the same numbers as then (93,464, 185,898 and 319,334, and 2,006);
7, on `forum-3` without a box the Telex typist has more wrong words than the 1,056 of the second run, since a
raw reading now needs confidence; 8, of the draws for 10,000 places, worked out by a script with both ways of mixing, the
row draws of seed 1 equal the taking draws of seed 2 at every place with the old one and at none with the new.

Gate: as for the second run.

Predictions for the third run, against picks a gap:

- with the typed words: +0.2 to +0.5 points of keys without marks, +0.3 to +0.6 with Telex;
- with the guesses: +0.3 to +0.6 without marks, +0.1 to +0.3 with Telex; neither arm passes for both typists;
- restoring +0.4 to +1.4 points with the typed words; correction lower for both typists in that arm;
- restoring in every arm lower than in the second run by 0.3 to 2 points without marks, for want of the pairs
  that words put right used to teach.

Third run. Checks: 1 to 6 as declared, with the same numbers as before the second run. 7, the Telex typist has
1,184 wrong words on `forum-3` without a box (1,056 before). 8, 10,000 and 0.

Means of seeds 1 to 5 with `--takes 0.5 --left 0.05`, chat, whole text; in brackets, against picks a gap:

| Typist | Arm | Keys | Saved | Correction | Restoring right |
| --- | --- | --- | --- | --- | --- |
| no marks | no box | 496,734 | | 1,271.7 | 83.741% |
| no marks | a gap | 448,318 | 9.75% | 1,046.5 | 83.571% |
| no marks | learned with the typed words | 447,065 | 10.00% (+0.25) | 1,040.3 (-6.2) | 83.831% (+0.26) |
| no marks | learned with the guesses | 446,113 | 10.19% (+0.44) | 1,026.8 (-19.7) | 84.320% (+0.75) |
| Telex | no box | 621,884 | | 147.7 | 86.327% |
| Telex | a gap | 521,423 | 16.15% | 129.4 | 85.699% |
| Telex | learned with the typed words | 518,255 | 16.66% (+0.51) | 127.6 (-1.8) | 86.672% (+0.97) |
| Telex | learned with the guesses | 520,142 | 16.36% (+0.21) | 128.2 (-1.2) | 85.888% (+0.19) |

The keys saved by seed, 1 to 5:

| Typist | Arm | 1 | 2 | 3 | 4 | 5 |
| --- | --- | --- | --- | --- | --- | --- |
| no marks | a gap | 9.706 | 9.831 | 9.714 | 9.764 | 9.718 |
| no marks | with the typed words | 9.963 | 10.085 | 9.953 | 10.036 | 9.958 |
| no marks | with the guesses | 10.165 | 10.282 | 10.151 | 10.225 | 10.131 |
| Telex | a gap | 16.122 | 16.249 | 16.107 | 16.173 | 16.121 |
| Telex | with the typed words | 16.613 | 16.761 | 16.603 | 16.708 | 16.633 |
| Telex | with the guesses | 16.331 | 16.462 | 16.294 | 16.390 | 16.325 |

Against the gate: both arms fail, as in the second run. With the typed words, Telex reaches the 0.5 points of
keys and the typist without marks gets half of them; with the guesses, neither typist reaches them. The other
two parts hold in both arms and for both typists.

Every chance taken and no wrong row left, seed 1, for a gap and for picks learned with the typed words:

| Rows | Typist | Saved | Correction | Restoring right |
| --- | --- | --- | --- | --- |
| 3 | no marks | 19.84%, 21.00% | 806.5, 795.3 | 83.487%, 84.243% |
| 5 | no marks | 24.18%, 25.93% | 650.0, 638.7 | 83.409%, 84.813% |
| 6 | no marks | 25.76%, 27.68% | 602.2, 580.2 | 83.377%, 85.112% |
| 3 | Telex | 31.33%, 33.90% | 109.9, 109.0 | 84.449%, 86.957% |
| 5 | Telex | 35.67%, 38.40% | 103.0, 101.0 | 84.178%, 87.152% |
| 6 | Telex | 37.22%, 39.99% | 97.3, 97.9 | 83.964%, 87.224% |

With `--rows 5 --takes 0.5 --left 0.05`, seed 1, a gap saves 11.79% without marks and 18.31% with Telex, against
9.71% and 16.12% for 3 rows, and correction is 973.7 and 126.3.

Against the predictions: keys saved held in both arms and for both typists, and neither arm passes for both, as
predicted. Restoring with the typed words missed low without marks (+0.26, against +0.4 to +1.4) and held with
Telex. Correction is lower for both typists in that arm, held. Restoring without marks is 1.36 to 2.06 points
lower than in the second run, against 0.3 to 2: held but for the arm with the typed words, missed by 0.06.

Conclusion: learning picked words is closed as a way to save keys; two runs that learn as Ngó Sen does fail the
gate. The harm of picks a gap stays: at half the chances taken, restoring is 0.17 (no marks) and 0.63 (Telex)
points below no box. Learned with the typed words it is 0.09 and 0.35 above no box; with the guesses, 0.58
above and 0.44 below. Whether to build it for restoring is a different question, whose gate has to be written
first and read on chat not scored here. With every chance taken, a box of 5 or 6 rows saves more keys than one
of 3 and needs less correction in all three arms; with the guesses, for 3, 5 and 6 rows, 21.57%, 26.35% and
28.07% without marks and 32.84%, 37.50% and 39.17% with Telex, and correction 781.0, 627.1 and 564.9, and 108.6,
100.7 and 97.3. With picks a gap, more rows also restore a little fewer words. The time to read more rows is not
counted.

Known differences from Ngó Sen that the third review found and this run keeps, to be put right before the next
measurement with these typists:

- the last word of a run is first shown as if the run went on, then as ended; Ngó Sen does only the second when
  a mark ends the word, so a raw reading gets one more chance here;
- a plain word left as typed is counted as with typo fixing and that counting on, whatever the settings;
- a word put right is taught with gaps around it, also where it stood first or last in the run.

What they do to the numbers was not measured. They bear most on Telex with the typed words, which is over the
0.5 points by 59 keys; the typist without marks is far enough under them that the verdict is not expected to turn.

Limits: those of the first run and of both corrections. Cursor movement, Cứu dấu and noticing a wrong word late
are not in correction. The chat set was deleted before the review.

## 2026-12-03 · Phrases of two words from what the typist taught

Question: the suggestion box offers single words. Phrases built from the table were wrong too often (2026-12-01,
and on `forum-3` both words right for 33 to 37% of the phrases shown). Do phrases built only from pairs of words
the typist taught, one after the other, do better?

Setup: `examples/effort_eval` with `--seen K --follows S`, on the chat set of the entry above (24,020 runs,
123,082 words, oldest first; counts only are recorded). A box of 3 gives its last row to a phrase: the first of
its words that was followed by another learned word at least K times and in at least the share S of the times a
learned word followed it. The table adds no phrase. Arms: no box; picks a gap, as Ngó Sen learns now; the same
with phrases. A picked phrase is a gap too, since the entry above closed learning picks. A phrase is taken when
both its words are the ones wanted next, for one key, and the first time it or the word wanted is in the box.

The typists are those above with the three differences its third review found put right: a run that ends with a
mark right after a typed word is shown as ended only; a word put right is taught at its place in the run, with
nothing beside it; plain words are still counted as with that counting and typo fixing on. The pairs do not fade,
and Ngó Sen's do only where they hold a word the table lacks.

Choosing K and S: on the first half of the runs alone (the first 12,010), seed 1, `--takes 0.5 --left 0.05`, for K
of 2, 3, 5 and 8 and S of 0.3, 0.5 and 0.7. One pair of values for both typists. Of those with both words right
for 50% or more of the phrases shown, the box right no more than 1 point less often and correction no higher, for
both typists, the one with the highest sum of the two typists' keys saved. If there is none, the one with the
highest both-right rate of the worse typist, among those that show 200 phrases or more to each.

Gate, read once on the second half (which the run goes through after the first, learning all the time), means of
seeds 1 to 5, `--takes 0.5 --left 0.05`, against picks a gap, for both typists:

- both words right for at least 50% of the phrases shown;
- at least 0.5 points more keys saved;
- the box holds what is wanted no more than 1 point less often, of the looks at a box with something in it;
- correction no higher.

If it fails, phrases of two words are closed. The second half was read in the entry above for other arms, never
for phrases. Boxes of 5 rows are also run, for information only.

Checks before:

1. the chat set has the same sha256 as above;
2. with `--learn none --rows 0` and an empty code file, 102,402 words right and 33,005 shown wrong, as before;
3. on `forum-3` with `--seen 1000000`, the arm with phrases has the same numbers as picks a gap, and with
   `--learn none` no phrase is shown;
4. on `forum-3` with `--seen 1 --follows 0`, phrases are shown at more than half of the looks;
5. on 400 runs of `xin chào mọi người nhé`, `--seen 3 --follows 0.5 --takes 0.5`, both words are right for more
   than 80% of the phrases of the second half, for both typists, so the instrument can see a good phrase;
6. on `forum-3` without a box, the Telex typist has no more than 1,184 wrong words.

Predictions:

- first half: both words right for 25 to 45% at S 0.5 and 35 to 55% at S 0.7; more K, fewer phrases, a little
  more often right; no values reach 50% for both typists with 0.5 points of keys;
- second half: both right 30 to 50%, +0.2 to +1.0 points of keys, the box right 0 to 2 points less often, and
  correction a little lower since fewer words are typed;
- the gate fails on both words right.

Checks, all as declared: 1, the same set. 2, 102,402 and 33,005. 3, the same numbers, and no phrase shown with
`--learn none`. 4, phrases at 92% of the looks. 5, 832 phrases of 832 both right for either typist. 6, 1,183.

The first half, seed 1, against picks a gap (K, S; phrases shown and both words right; keys saved in points; for the
typist without marks, then Telex):

| K, S | Shown | Both right | Keys saved |
| --- | --- | --- | --- |
| 2, 0.3 | 23,494; 28,647 | 2.29%; 2.68% | -0.061; -0.052 |
| 2, 0.5 | 13,920; 17,079 | 2.41%; 3.26% | -0.030; +0.038 |
| 2, 0.7 | 5,258; 6,396 | 3.33%; 3.66% | +0.008; +0.052 |
| 3, 0.3 | 11,377; 16,244 | 3.55%; 3.80% | +0.047; +0.070 |
| 3, 0.5 | 5,911; 8,772 | 4.09%; 4.92% | +0.046; +0.113 |
| 3, 0.7 | 2,850; 3,208 | 4.84%; 5.80% | +0.020; +0.067 |
| 5, 0.3 | 4,245; 7,243 | 5.94%; 5.34% | +0.061; +0.087 |
| 5, 0.5 | 1,843; 3,701 | 6.89%; 8.02% | +0.036; +0.097 |
| 5, 0.7 | 1,081; 1,080 | 6.94%; 9.91% | +0.010; +0.048 |
| 8, 0.3 | 2,458; 3,314 | 5.74%; 6.85% | +0.036; +0.066 |
| 8, 0.5 | 969; 1,843 | 7.95%; 10.63% | +0.021; +0.064 |
| 8, 0.7 | 571; 563 | 9.11%; 10.30% | +0.008; +0.026 |

No values reach 50%. By the rule, K 8 and S 0.7 go to the second half. The prediction of both words right (25 to
55%) missed by far: the box offers the phrase on its first word that has a next one, sure or not, and that word is
seldom the one wanted.

Before the second half is read: this way to show phrases asks nothing of the first word, so failing with it does
not say that no way could do. `--oracle` gives the most any way could: a phrase is shown only where both its words
are wanted and the first is in the box, and takes no row. K 2, so any pair of words learned twice counts, whatever
else was learned after the first. It has nothing to choose, so it is read on both halves, seed 1, `--takes 0.5
--left 0.05`, with the pairs Ngó Sen learns and with `--pairs-of-text`, those of all the text. The second half is
scored for K 8 and S 0.7 only after that.

Decision, written before the run: if the oracle with the pairs Ngó Sen learns saves under 0.5 points more keys on
the second half for either typist, phrases of two words are closed, whatever filter. Otherwise one design with a
condition on the first word is written, its thresholds chosen on the first half, and scored once.

Predictions: with the pairs Ngó Sen learns, +0.4 to +0.9 points on the second half without marks and +0.5 to
+1.0 with Telex; with those of all the text, 1.3 to 2.5 times that; both words right for 100% of the phrases shown,
by construction.

The oracle, seed 1, against picks a gap:

| Pairs | Typist | Whole: shown, taken | Whole: keys saved | Second half: keys saved |
| --- | --- | --- | --- | --- |
| learned | no marks | 6,167, 2,524 | +1.45 | +2.10 |
| learned | Telex | 9,425, 3,533 | +2.01 | +2.83 |
| all the text | no marks | 24,740, 9,497 | +5.59 | +7.06 |
| all the text | Telex | 28,684, 10,336 | +5.63 | +7.07 |

Correction falls by 4.3 and 0.3 on the second half with the pairs learned, and by 33.6 and 10.3 with those of the
text. The predictions were low: +0.4 to +0.9 and +0.5 to +1.0 for the pairs learned, and 1.3 to 2.5 times that for
the text, against 3.4 and 2.5 times. By the decision written before the run, phrases are not closed and one design
with a condition on the first word follows.

The design: `--sure P`. From the pairs and words learned, and nothing else, a word's sureness is its share of the
learned words that begin with the letters typed, after the word before, with two more sightings shared by how often
each was learned anywhere. The phrase is the row of the box whose word, times the share of its most common next word,
is the surest, if that next word was learned there K times or more and the two are sure by P or more.

Choosing: on the first half, seed 1, K of 2, 3 and 5 and P of 0.2, 0.3, 0.4, 0.5 and 0.6, with the pairs Ngó Sen
learns, by the rule above; then that one pair of values is scored on the second half, seeds 1 to 5, against the gate
above, unchanged. The values that the first design left for the second half, K 8 and S 0.7, are scored there too,
as declared, for information. The same grid runs with `--pairs-of-text`, whose own best values by the same rule are
also scored, for information only: keeping the pairs of picked words is something Ngó Sen does not do now, and
whether it should is for the maintainer. Nothing in this second source can pass the gate.

Checks: with `--sure 1.1` the numbers equal picks a gap on `forum-3`; on the 400 made runs, `--seen 3 --sure 0.5`,
both right for more than 80% of the phrases shown in the second half.

Predictions:

- first half, pairs learned: both words right 35 to 65% at P 0.5, 15 to 40% at P 0.2, and 100 to 1,500 phrases
  shown at P 0.5; no more than +0.5 points of keys for either typist with both right at 50%;
- second half, the values chosen: both right 40 to 60%, +0.2 to +0.8 points; the gate fails on keys saved for the
  typist without marks;
- pairs of the text, second half: both right 40 to 60%, +0.8 to +2.5 points.

Checks: with `--sure 1.1` the numbers equal picks a gap, and on the made runs 832 phrases of 832 are right.

The second design on the first half, seed 1, against picks a gap (shown, both words right, points of keys saved;
no marks, then Telex):

| K, P, pairs learned | Shown | Both right | Keys saved |
| --- | --- | --- | --- |
| 2, 0.2 | 2,062; 2,303 | 4.51%; 6.04% | -0.007; +0.022 |
| 2, 0.3 | 757; 819 | 4.23%; 8.06% | -0.006; +0.012 |
| 2, 0.4 | 394; 275 | 5.58%; 9.09% | -0.008; +0.003 |
| 2, 0.5 | 240; 118 | 7.08%; 12.71% | -0.008; +0.002 |
| 2, 0.6 | 150; 76 | 8.67%; 15.79% | -0.008; +0.002 |
| 3, 0.2 | 1,021; 1,366 | 6.27%; 7.47% | -0.004; +0.018 |
| 3, 0.3 | 327; 432 | 6.42%; 10.19% | -0.006; +0.005 |
| 3, 0.4 | 168; 100 | 8.93%; 15.00% | -0.006; +0.002 |
| 3, 0.5 | 99; 31 | 13.13%; 29.03% | -0.006; +0.001 |
| 3, 0.6 | 79; 23 | 11.39%; 34.78% | -0.008; +0.001 |
| 5, 0.2 | 669; 729 | 5.83%; 9.19% | +0.002; +0.016 |
| 5, 0.3 | 223; 261 | 6.28%; 9.96% | -0.004; +0.005 |
| 5, 0.4 | 135; 70 | 7.41%; 10.00% | -0.004; +0.002 |
| 5, 0.5 | 77; 18 | 10.39%; 22.22% | -0.004; +0.001 |
| 5, 0.6 | 62; 10 | 6.45%; 30.00% | -0.008; +0.001 |

| K, P, pairs of all the text | Shown | Both right | Keys saved |
| --- | --- | --- | --- |
| 2, 0.2 | 2,716; 2,942 | 18.45%; 17.17% | +0.156; +0.159 |
| 2, 0.3 | 1,136; 1,250 | 30.72%; 28.16% | +0.128; +0.115 |
| 2, 0.4 | 621; 625 | 43.80%; 43.36% | +0.103; +0.090 |
| 2, 0.5 | 361; 340 | 52.08%; 53.24% | +0.078; +0.076 |
| 2, 0.6 | 184; 151 | 53.26%; 54.97% | +0.040; +0.035 |
| 3, 0.2 | 2,193; 2,310 | 20.29%; 18.87% | +0.134; +0.133 |
| 3, 0.3 | 910; 1,005 | 34.51%; 31.14% | +0.110; +0.095 |
| 3, 0.4 | 501; 501 | 49.70%; 48.70% | +0.092; +0.079 |
| 3, 0.5 | 285; 268 | 59.30%; 60.45% | +0.066; +0.065 |
| 3, 0.6 | 139; 113 | 64.03%; 65.49% | +0.034; +0.028 |
| 5, 0.2 | 1,709; 1,715 | 22.41%; 21.69% | +0.106; +0.108 |
| 5, 0.3 | 689; 748 | 40.20%; 36.63% | +0.093; +0.076 |
| 5, 0.4 | 404; 395 | 55.20%; 55.44% | +0.080; +0.067 |
| 5, 0.5 | 233; 213 | 65.24%; 68.54% | +0.057; +0.057 |
| 5, 0.6 | 110; 86 | 71.82%; 75.58% | +0.030; +0.024 |

Pairs learned: no values have both words right for 50% of the phrases shown to both typists. Of those that show 200 or
more to each, the worse typist's rate is highest at K 3 and P 0.3. Pairs of all the text: of the values with 50% for both,
the highest sum of keys saved is at K 2 and P 0.5. These and K 8, S 0.7 of the first design are scored on the second
half, once, seeds 1 to 5.

Predictions of the first half: both right at P 0.5 missed by far with the pairs learned (35 to 65% against 7 to 29%), and
at P 0.2 (15 to 40% against 5 to 9%). Phrases shown at P 0.5 are 18 to 240, against 100 to 1,500, missed but for K 2.

The second half, means of seeds 1 to 5, `--takes 0.5 --left 0.05`, 3 rows, against picks a gap; no marks, then Telex:

| Values | Shown | Both right | Keys saved | Box right | Correction |
| --- | --- | --- | --- | --- | --- |
| pairs learned, K 3, P 0.3 (the gate) | 812; 877 | 7.46%; 20.91% | +0.000; +0.037 | -0.08; -0.06 | +0.2; 0.0 |
| pairs learned, K 8, S 0.7 (first design) | 1,862; 2,716 | 5.45%; 8.78% | +0.029; +0.096 | -0.14; -0.16 | +0.2; 0.0 |
| pairs of all the text, K 2, P 0.5 | 301; 397 | 67.42%; 66.43% | +0.075; +0.069 | -0.03; -0.05 | -0.4; -0.4 |

With a box of 5 rows, seed 1: +0.015 and +0.040 with the pairs learned, +0.094 and +0.073 with those of the text.

Against the gate: it fails on both words right and on keys saved, for both typists, and on correction without marks
by 0.2. The box right rate holds.

Against the predictions of the second half: both right 40 to 60% missed by far with the pairs learned; +0.2 to +0.8
points missed low; the gate does fail on keys saved without marks, as predicted, but on both right too. With the pairs
of the text, both right is above the 40 to 60% predicted and keys saved, +0.8 to +2.5 points predicted, missed low by
ten times.

Conclusion: phrases of two words are closed, by the rule written before. The oracle says there is room, 2 to 3 points
with the pairs learned and 7 with all of them, but it knows what will be typed. What was tried to tell right phrases
from wrong ones finds only a small part of it: with the pairs Ngó Sen learns it is seldom right, and with those of all
the text it is right two times in three but shown a few hundred times in 12,010 runs. Keeping the pairs of picked words
would not make phrases worth it, going by these designs.

Limits: the simulated typist of the entry above, with its limits; one person's chat; the pairs do not fade; sureness
weighs the word before and not the two before. A phrase in the row beside a wrong pick counts as its first word only.
Only one design with a condition was tried after the first, so this does not rule out better ones, only these.

What the review found, kept as it was in the runs above; none of it can turn the gate alone, since both typists fail:

- no look is taken after the last key of a word, so a phrase is never offered on a first word already typed in full,
  nor before the first letter of a word. Those two places to offer a next word were not measured;
- `--sure` looks up learned words by what Telex shows, so a word the box offers for its raw keys (`web` after `w`)
  is never sure; this can understate Telex;
- the oracle takes the first phrase it can, which is not always the cheapest way, so it is a high mark for phrases on
  a word in the box and not the most that any filter could save;
- looks are counted along the whole word even where a code is typed instead, and a phrase taken counts as taken when
  the row beside it was;
- `--pairs-of-text` learns every word wanted, codes and words left wrong included, not only what picks would add;
- of the three differences from Ngó Sen, two were put right; counting plain words stays an assumption;
- the grid of the pairs of the text leaves out the box right rate and correction, which the choice also asks for: at
  K 2 and P 0.5 they are -0.06 and -0.05 points, and -0.3 and -0.1 keys.

Two long functions of the example were split after the runs. Its output on `forum-3` is the same to the byte before and
after, with the arms that learn picks, `--seen 3 --follows 0.5`, `--seen 2 --sure 0.2 --pairs-of-text` and `--seen 2
--oracle`.

## 2026-12-03 · Digits that pick rows 4 to 6 of the suggestion box

The box of Ngó Sen is to show 5 words by default, 3 or 6 by choice. The digits 2 and 3 already pick a row after any
letter. With more rows, 4, 5 and 6 would too, and `t5` or `q5` would turn into a word. The rule proposed: 4, 5 and 6
pick only once the word shown has two letters or more; 2 and 3 stay as they are.

Setup: `effort_eval --after-one N`, where only the first N rows can be taken while the word shown has one letter, on
the chat set of the entries above, the arm "picks a gap" (how Ngó Sen learns). The typist has no mouse. `--raw` now
also counts the tokens of one letter, and apart from them those with more digits after the first (`a52`), which the
earlier count left out.

Gate, means of seeds 1 to 5, `--takes 0.5 --left 0.05`, for both typists. If any fails, no code is written for the app
before the maintainer has seen the numbers:

- of the tokens of letters then one digit from 4 to 6 that a box of six takes, the rule gives back at least half;
- 5 rows with `--after-one 3` save at least 1 point more keys than 3 rows;
- and spend no more keys on correction.

For information: the same with `--takes 1`; 6 rows; and `--after-one 1`, the rule for 2 and 3 too.

Checks before, on `forum-3`, `--takes 0.5 --left 0.05`:

1. the chat set has the same sha256 as above, and the one-digit tokens are 28 for 4 to 6, 25 of them taken;
2. `--rows 5 --after-one 5` prints the same as `--rows 5`, and `--rows 3 --after-one 3` the same as `--rows 3`;
3. `--rows 5 --after-one 0` takes fewer words than `--after-one 3`, and that fewer than `--after-one 5`.

Predictions:

- at least 60% of the 25 taken have one letter;
- the rule costs under 1 point of keys without marks and under 1.5 with Telex, against 5 rows without it, at
  `--takes 0.5` and at 1;
- the gate passes; 5 rows with the rule against 3: +1.2 to +2.0 points without marks and +1.0 to +2.0 with Telex;
- `--after-one 1` costs 1 to 3 points more than `--after-one 3` for either typist.

Checks: 1, the same set. The first count read all the messages kept instead of the sentences of `test/chat` that the
earlier one read, and gave 35 tokens and 32 taken; on `test/chat` it is 28 and 25, as declared. 2, the same, both. 3,
20,487, 25,315 and 25,884 words taken without marks for `--after-one` 0, 3 and 5, and 22,971, 28,126 and 28,606 with
Telex.

Letters then a digit on `test/chat` (tokens; taken by a box of six; taken with one letter):

| First digit | One digit | More digits (`a52`) |
| --- | --- | --- |
| 2 | 50; 48; 45 | 50; 11; 7 |
| 3 | 31; 24; 23 | 25; 6; 3 |
| 4 | 12; 12; 12 | 18; 1; 0 |
| 5 | 10; 9; 9 | 8; 0; 0 |
| 6 | 6; 4; 4 | 13; 1; 1 |

Picks a gap, no marks then Telex; keys saved against no box, and keys of correction per 1,000 words. Half is
`--takes 0.5 --left 0.05`, means of 5 seeds; all is `--takes 1`, seed 1:

| Rows, `--after-one` | Half: saved | Half: correction | All: saved |
| --- | --- | --- | --- |
| 3 | 10.14%; 16.15% | 982.8; 128.9 | 20.53%; 31.33% |
| 5, no rule | 12.19%; 18.37% | 919.7; 125.1 | 24.62%; 35.67% |
| 5, 3 | 11.37%; 17.51% | 927.0; 125.4 | 23.08%; 34.07% |
| 5, 1 | 10.01%; 15.99% | 933.5; 125.7 | 20.35%; 31.13% |
| 6, no rule | 12.94%; 19.15% | 895.7; 122.3 | 26.06%; 37.22% |
| 6, 3 | 11.82%; 17.98% | 905.3; 122.5 | 23.98%; 35.07% |

The numbers of 3, 5 and 6 rows without marks differ from those of the entry on learning picks, since the simulated
typist was put right after it; 3 rows here are the same to the key as "picks a gap" in the entry on phrases.

Against the gate, it passes:

- the rule gives back all 25 of the 25 one-digit tokens a box of six takes;
- 5 rows with the rule save 1.23 points more than 3 without marks and 1.36 with Telex;
- correction is 55.8 lower and 3.5 lower.

Against the predictions: one letter in at least 60% of those taken held (100%). The rule costs 0.82 and 0.86 points at
half, held, and 1.54 and 1.60 with every chance taken, missed (under 1 and under 1.5). 5 rows with the rule against 3
held, without marks at the low end. `--after-one 1` costs 1.36 and 1.52 points more at half and 2.73 and 2.94 at all,
held: with it 5 rows save no more than 3 do now, though it would also give back 68 of the 72 tokens with 2 or 3.

Conclusion: 4, 5 and 6 pick only from two letters on; 2 and 3 stay as they are. The default of 5 rows stands.

Limits: one person's chat, with few such tokens; the typist has no mouse and loses nothing by reading more words; a
digit pressed by habit for a row that does not take it is not drawn.

The review found that the tokens counted are of letters without marks, so `đ5` is left out, and that the box asked has no
learned words. Learned words cannot turn the gate: were all 28 tokens taken, 25 would still be given back. Marked ones
could, so they are counted too, apart. Predictions, before the run: no more than 10 marked tokens for 4 to 6, the first
gate passes with them, and the other counts stay the same but for `a52` ones with marks.

Run: no marked token has a digit after it, 4 to 6 or other, and every other count is the same, so the gate passes as
before. The count does see them: on a made file with `đ5 học5 học4 t5 ab52` it finds three marked tokens, two with 5
and one with 4. `test/chat` has 93,464 words with marks, and a pattern search over it finds none right before a digit.

## 2026-12-03 · Forgetting learned words the box shows and nobody takes

Question: Mozc drops a learned word once it was picked in less than 5% of the times it was shown
(`MaybeRemoveUnselectedHistory` in `src/prediction/user_history_predictor.cc` at google/mozc 26a0f5ee).
Would that clear slips the box learned, such as a doubled letter, without costing the real words the
table lacks?

Setup: `effort_eval` with `--rows 5 --after-one 3` (what Ngó Sen ships), the table `small-v3-nosubs`
(sha256 `08210b6b9b1cc2df`), Ngó Sen's codes and lists at caff6930, and the chat set of the entries above
rebuilt in RAM with `extract_messenger.py 40000 drop all filter-first exact`, its last 20,000 messages
(24,020 runs, 123,082 words, sha256 `95af470585b6ae54` and `c47c55f5b9a3818b`, as before). New options:
`--slips` draws slips left in the text, `--habits` makes them a habit of some words, `--forget TIMES,SHARE`
adds the arm that forgets (`Personal::forgot`, hidden from the docs: only this tool calls it). A slip onto
a word of the text, or one Telex cannot type as it stands, is not drawn. A word typed by a code counts as
neither shown nor wanted.

Gate, fixed before any run (Ngó Sen's plan of the day), `--takes 0.5 --left 0.05 --slips 0.01
--forget 10,0.05`, means of seeds 1 to 5, both typists: slips shown in the box per 1,000 words down by
half or more; keys saved and restoring no more than 0.1 points lower; real learned words forgotten no
more than 5% of those the box showed.

Checks, before a scored run:

1. without the new options, `--takes 1`, seed 1, picks a gap saves 23.08% and 34.07%, as in the entry on
   digits: held, to the key;
2. with `--forget 1000000,0` the arm that forgets equals picks a gap: held, to the key;
3. with `--slips 0.01` the box shows slips: missed. It showed none, for either typist. Without the lists
   (so no spelling rule), 0 and 7 in 123,082 words. A slip drawn by place is seldom typed the same way
   three times, and the box offers a learned word the table lacks only from the third time; a marked
   slip such as a doubled vowel is also hidden by the spelling rule unless it has only ASCII letters.

As check 3 failed, the gate cannot be read as fixed. After it, not before: `--slips 0.02 --habits`, a
habit on 2% of the different words, each slipped the same way in half of its times, seed 1. The box
showed slips while another word was typed 12 times without marks and 21 with Telex (0.10 and 0.17 per
1,000 words), against 605 and 123 such showings of real learned words (25 and 15 words). With
`--forget 10,0.05` besides, nothing is forgotten, slips nor real words: every arm is the same to the key.

A first run counted a word's uses only from its first showing, and so forgot 7 of 22 and 4 of 15 real
words; a review found that and four smaller faults (a slip landing on a real word, code words counted as
shown, a kept line bringing a forgotten word back, and this entry's wording), all fixed before the run
above.

Conclusion: not built. On what Ngó Sen ships, a learned slip is offered while the typist wants another
word less than twice per 10,000 words even as a habit, since the box waits for three learnings and the
spelling rule hides marked slips, and Mozc's rule then forgets nothing. A slip offered while the typist
wants that very spelling is not counted. One seed, no prediction written for the habit run, one typist's
chat: enough to close, not to quote as a size.

## 2026-12-03 · Learning picked words for restoring, on chat not scored before

Question: the entry "Keys spent putting text right, and learning the words picked from the box" closed
learning picks as a way to save keys, but found picks a gap make restoring worse than no box, and left
open whether to learn picks for restoring, "whose gate has to be written first and read on chat not
scored here". This is that gate.

Setup: `effort_eval` unchanged from `main`, with `--rows 5 --after-one 3 --takes 0.5 --left 0.05` (the box
Ngó Sen ships), the table `small-v3-nosubs` (sha256 `08210b6b9b1cc2df`), Ngó Sen's codes and lists at
caff6930. Text: the 20,000 messages before those of the chat set, from the same export, filtered the same
way (`extract_messenger.py 40000 drop all filter-first exact`, the first 20,000 lines): 18,227 sentences
in 24,887 runs and 116,299 words, sha256 of runs and truth `cfdd3b958832538a` and `f853e4acd24cb523`.
Nothing was run on it before this entry. It is older text than the chat set, by up to three years.

Arms as in that entry: no box, picks a gap, picks learned with the typed words (A), with the guesses (B).
A third way, picks learned as sure words with the pairs they make with guesses learned later, is left
out: Ngó Sen learns no pair across a sure word and a guess for typed words either, so it needs its own
change.

Known differences from Ngó Sen kept, as that entry lists them: a plain word left as typed is counted as
with typo fixing on (the maintainer's setting). The other two are gone or do not apply: the last word of a
run is shown once since #123, and Ngó Sen too teaches a word put right alone in a run of its length.

Gate, read once, means of seeds 1 to 5, for an arm against picks a gap, both typists: restoring right at
least 0.3 points higher and not lower than with no box; keys saved not lower; correction not higher. A is
built if it passes; else B if it passes, which needs Ngó Sen to learn guesses left alone first.

Predictions: picks a gap restores 0.1 to 0.5 points below no box without marks and 0.4 to 1.0 with Telex.
A against a gap: +0.15 to +0.45 without marks, +0.7 to +1.3 with Telex. B: +0.5 to +1.0 and +0.05 to +0.4.
Keys saved +0.2 to +0.6 for A and both typists. So A passes with Telex, and without marks it could go
either way; B fails with Telex.

Result, the unscored text, means of seeds 1 to 5; in brackets, against picks a gap:

| Typist | Arm | Saved | Correction | Restoring right |
| --- | --- | --- | --- | --- |
| no marks | no box | | 1,311.8 | 83.211% |
| no marks | picks a gap | 10.81% | 962.7 | 83.066% |
| no marks | A, with the typed words | 11.26% (+0.45) | 954.7 (-8.0) | 83.563% (+0.50) |
| no marks | B, with the guesses | 11.45% (+0.63) | 940.1 (-22.6) | 84.079% (+1.01) |
| Telex | no box | | 159.1 | 85.023% |
| Telex | picks a gap | 16.79% | 136.0 | 84.357% |
| Telex | A, with the typed words | 17.44% (+0.65) | 133.2 (-2.8) | 85.538% (+1.18) |
| Telex | B, with the guesses | 17.13% (+0.34) | 134.0 (-2.0) | 84.645% (+0.29) |

Against the gate: A passes for both typists: restoring +0.50 and +1.18 points, above no box in both
(83.56% against 83.21%, 85.54% against 85.02%), more keys saved and less correction. B fails with Telex:
+0.29 points, and below no box. So A is built.

Against the predictions: picks a gap below no box by 0.15 and 0.67, held. A +0.50 without marks, missed
high (0.15 to 0.45), and +1.18 with Telex, held. B +1.01, missed high by 0.01, and +0.29, held. Keys saved
by A +0.45, held, and +0.65 with Telex, missed high (0.2 to 0.6).

Limits: one typist's messages, older than the chat set; the typist who takes half the chances is set,
not observed. The time a pick takes is not counted.

Correction to the setup, found in review: "the last word of a run is shown once since #123" holds only
when a mark ends a typed word. The tool still shows a final pick twice, as the pick types a space first,
and Ngó Sen shows a typed word twice when Enter commits it, where the tool shows it once. Neither was
measured on its own; both touch the last word of a run only.

## 2026-12-03 · Ranking words used lately first in the box

Question: Rime weighs each learned entry by a count that decays with every later learning (`formula_d`
in `src/rime/algo/dynamics.h` at rime/librime 492eec0f: `d + da·e^((ta−t)/200)`), and Mozc's history
predictor ranks by the time of last use alone. Ngó Sen's box ranks by counts only. Does lifting the words
used lately save keys?

Setup: `effort_eval --recency H,BETA` adds an arm, picks a gap, where each word the box offers that was
learned or picked before gets `ln(1 + BETA·e^(−d/H))` added to its score, `d` counting the words learned
or picked since. `Completer::complete_boosted` (hidden from the docs: only this tool calls it) adds the
lift and widens the words scored by their own count alone fourfold, so a word used lately but seldom can
enter. The box Ngó Sen ships (`--rows 5 --after-one 3`), `--takes 0.5 --left 0.05`, the table
`small-v3-nosubs` and Ngó Sen's lists at caff6930.

Steps, fixed now: on the chat set (the last 20,000 messages, scored many times), seeds 1 and 2, the four
arms H in {500, 2000} and BETA in {1, 4}; the one that saves the most keys, both typists averaged, is
then read once on the 20,000 messages before those (the text of the entry "Learning picked words for
restoring, on chat not scored before"), seeds 1 to 5.

Gate, on that text: at least 0.5 points more keys saved than picks a gap for both typists; correction not
higher; restoring no more than 0.1 points lower.

Checks before the four arms: with BETA 0 the arm equals picks a gap to the key (the wider cut changes
nothing by itself); with BETA 4 it differs.

Predictions: the best arm saves 0.2 to 0.8 points more on the chat set; on the unscored text 0.1 to 0.6,
so the gate more likely fails than passes. Learning in order already came close to five folds in "Should
the suggestion box use the learned words?", so counts catch most of what recency would.

Checks: BETA 0 equals picks a gap to the key, for both typists; BETA 4 differs. Both held.

The four arms on the chat set, seeds 1 and 2, keys saved against picks a gap (no marks; Telex): H 500,
BETA 1 +0.43; +0.41. H 500, BETA 4 +0.83; +0.80. H 2000, BETA 1 +0.39; +0.36. H 2000, BETA 4 +0.72; +0.67.
Restoring 0.01 to 0.07 points lower in all. H 500, BETA 4 is read on the unscored text.

Result, the unscored text, means of seeds 1 to 5; in brackets, against picks a gap:

| Typist | Arm | Saved | Correction | Restoring right |
| --- | --- | --- | --- | --- |
| no marks | picks a gap | 10.81% | 962.7 | 83.066% |
| no marks | recent first | 11.71% (+0.89) | 934.5 (-28.2) | 83.057% (-0.01) |
| Telex | picks a gap | 16.79% | 136.0 | 84.357% |
| Telex | recent first | 17.67% (+0.88) | 134.7 (-1.4) | 84.297% (-0.06) |

Against the gate: passes for both typists. Against the predictions: on the chat set +0.83 without marks missed high
(0.2 to 0.8) and +0.80 with Telex held; +0.89 and +0.88 on the unscored text missed high (0.1 to 0.6), so counts
alone miss more than "learning in order came close to five folds" suggested.

Limits: one typist's messages; the lift counts words learned or picked, so a typist who picks more ages
words faster. Only the largest lift and the shortest H were tried; a stronger one might do more. Picks here
are a gap, as Ngó Sen now has them; with picks learned the two changes were not run together. A word's
last use is noted when its run is learned, as Ngó Sen learns, so a word picked twice in one run gets no
lift the second time; noting each pick at once was not measured.

## 2026-12-03 · Words used lately first, with picked words learned

Question: "Ranking words used lately first in the box" passed its gate with picks a gap, and "Learning
picked words for restoring" passed with picks learned with the typed words (A). Ngó Sen is to ship both.
Learning picks already raises the counts of words the typist picks, so does ranking by recency still add
enough on top of it?

Setup: as in those two entries, on the unscored text (the 20,000 messages before the chat set), `--rows 5
--after-one 3 --takes 0.5 --left 0.05 --recency 500,4`, seeds 1 to 5. The run with `--recency` now also has
A and A with recency. A pick that is learned notes its last use once, when its run is taught, as Ngó Sen
would; a pick a gap still notes it when picked, so the arms of the earlier entry do not change.

Checks, from the same runs: picks a gap, recent first, equals that entry's logs to the key; A equals the
logs of "Learning picked words for restoring" to the key.

Gate, read once, means of seeds 1 to 5, A with recency against A, both typists: keys saved at least 0.5
points higher, as for recency alone; correction not higher; restoring no more than 0.1 points lower.

Predictions: keys saved +0.6 to +0.9 for both typists, a little below recency alone (+0.89 and +0.88),
since learned picks lift the words the typist picks by count; correction lower; restoring -0.1 to +0.05.
So the gate likely passes.

Checks: both held. Picks a gap, recent first, and A equal the earlier logs to the key, for every seed.

Result, the unscored text, means of seeds 1 to 5; in brackets, A with recency against A:

| Typist | Arm | Saved | Correction | Restoring right |
| --- | --- | --- | --- | --- |
| no marks | picks a gap | 10.81% | 962.7 | 83.066% |
| no marks | A | 11.26% | 954.7 | 83.563% |
| no marks | A, recent first | 12.18% (+0.92) | 916.9 (-37.8) | 83.728% (+0.17) |
| Telex | picks a gap | 16.79% | 136.0 | 84.357% |
| Telex | A | 17.44% | 133.2 | 85.538% |
| Telex | A, recent first | 18.29% (+0.85) | 132.1 (-1.1) | 85.606% (+0.07) |

Against the gate: passes for both typists. Against the predictions: keys saved +0.92 without marks missed
high (0.6 to 0.9) and +0.85 with Telex held; restoring +0.17 and +0.07 missed high (-0.1 to +0.05). The two
changes add up nearly in full (+0.45 and +0.89 alone, +1.37 together, without marks), so counts from
learned picks do not take recency's place. Why restoring rises is not measured.

Limits: as in the two entries before; one typist's messages, a typist who takes half the chances is set.

Correction to the setup, found in review: a pick a gap notes its last use when its run ends, not when it is
picked, as in the entry before. With `--learn none` the learned-picks arm notes nothing, as Ngó Sen with
learning off would; this run had learning on.

## 2026-12-03 · A table with only standard marked words

Question: the version 2 tables offer marked spellings from 5 uses on, so they hold typos and chat
spellings (`đuờng`, `nghiệ`, `đc`); 23,961 of 30,812 marked words are outside the list below. The maintainer wants the table to hold standard
Vietnamese only. What does restoring lose without them?

Setup: the version 2 model counted again (`research.train MODEL.npz wiki forum tech dialogue`, the
saved corpora), then `research.prune` with `--bytes 12374504 --min-plain 1000`:

- A: as released. It must give sha256 `08210b6b9b1cc2df` again, or the model is not the same one.
- B: with `--marked-words`, the list being Ngó Sen's spelling list and the words its suggestion box
  keeps, less those it calls junk, at 151be93b (`vietnamese.cm.dict`, `suggest-keep.txt`,
  `suggest-junk.txt`). Unmarked words stay: English words in the table are what `raw_share` needs to
  show the keys of an English word early, and what keeps the syllable fix off them.
- C: B without the unmarked words the spelling list lacks either, only to see what it would cost.

`research.evaluate` on the frozen `wiki`, `subs` and `dialogue`, on the held-out lines of forum files 1
to 5 together (8,920 lines; the frozen `forum` file is not in the saved store), and, read from a local
copy and not fetched here, social-media comments typed with marks: 1,500 of
`huyleit/vietnamese-social-emotion` without its machine translations and 1,500 of ViHOS (train).
The second two hold chat spellings, which B cannot give back.

Prediction, before any of these tables exists:

- A is the released file, byte for byte, and scores 95.89%, 94.98% and 92.47% on `wiki`, `subs`
  and `dialogue`;
- B holds 6,700 to 6,900 marked words (about 28,400 in A) and gives no marked word outside the list;
- B against A: `wiki` and `subs` -0.10 to +0.10 points, `forum` -0.15 to +0.10, `dialogue` -0.30 to
  +0.10, emotion comments -0.25 to +0.05, ViHOS -0.50 to -0.10;
- C against B: within 0.15 points on every file.

Added after the tables were scored, before the fix was measured on them: fewer known words means more
fix targets, so the fixes could change words typed right. `research.typo --typing` on A and B at the
crate's margin (4), and `research.telex_typo` on the same. Prediction:

- `typo`, words typed right and changed, B over A: `forum` at most +0.05 points, emotion comments at
  most +0.15, ViHOS at most +0.30; mistyped words put right: +0 to +6 points;
- `telex_typo`, words typed right and changed, B over A: `forum` at most +0.05 points, emotion comments
  at most +0.20, ViHOS at most +0.50.

Added after B was built: it lost 6,245 unmarked words too (`tea`, `put`). Each was in A only because its
plain form also had a marked spelling; alone and seen under 1,000 times it fell to `--min-plain`. The
list also lacks some standard words. All 5,941 syllable-shaped marked words B lacks were listed by
count and those seen 45 times or more read by one reader; 22 are words of a dictionary: ngoạ, trư,
yển, miểu, giắc, hoóc, gioăng, alô, xiêng, phớ, rụp, dợt, pênh, iốt, dẹo, nhợn, lậm, khộp, dão, tễu,
báp, roẹt. Prediction for D, which is B with both put right, and for the large table (`--bytes 50000000`):

- D holds the unmarked words of A and no fewer, and 6,873 marked words;
- D scores within 0.06 points of B on every file;
- the fix changes no more words typed right than B does, at most 0.01 points more on any file;
- the large D within 0.10 points of the large v2 table on `wiki`, `subs`, `forum` and `dialogue`.

Added after D was scored: the list itself holds abbreviations (`đt`, `ưcv`), pieces of words (`ợc`, `ớng`,
`ấ`) and spellings of speech (`rùi`, `mún`). The words of D that are no syllable, or whose rime or onset
the orthography does not have, were read, with a few spellings of speech looked up; 59 were taken off
the list (`drop-words.txt` beside the logs). Prediction for E, D without them, small and large:

- at most 59 marked words fewer than D, the same unmarked words;
- every file within 0.05 points of D, ViHOS 0 to 0.20 below it;
- the fixes change no more words typed right than D's, at most 0.01 points more.

Result. A is not the released file byte for byte: words with equal counts came out in another order, so
7 plain forms list their spellings in another order (`toii` alone gives `tôii` in A, `toii` in the
released file). The words, their counts and the 2- and 3-grams with their counts are the released ones,
all of them, and A scores 95.89%, 94.98% and 92.47%. Words restored:

| Table | Marked words | `wiki` | `subs` | `forum` | `dialogue` | emotion | ViHOS |
| --- | --- | --- | --- | --- | --- | --- | --- |
| A, v2 rebuilt | 30,812 | 95.89% | 94.98% | 94.37% | 92.47% | 88.07% | 85.34% |
| B | 6,851 | 95.85% | 95.08% | 94.44% | 92.57% | 88.05% | 85.02% |
| C | 6,851 | 95.61% | 95.02% | 94.20% | 92.37% | 88.09% | 83.93% |
| D | 6,873 | 95.82% | 95.06% | 94.43% | 92.59% | 88.06% | 85.02% |
| **E** | 6,815 | 95.82% | 95.07% | 94.43% | 92.59% | 88.07% | 84.98% |
| large v2, released | 30,812 | 96.95% | 95.63% | 95.14% | 93.71% | 89.34% | 86.79% |
| D, large | 6,873 | 96.84% | 95.67% | 95.13% | 93.66% | 89.20% | 86.53% |
| **E, large** | 6,815 | 96.84% | 95.67% | 95.13% | 93.66% | 89.20% | 86.47% |

A, D and E hold the same 12,736 unmarked words. In the same byte budget E takes 47,373 more 2-grams and
213,451 more 3-grams than A. B was built before `keep_marked` kept the unmarked words, so today's code
does not give it again. C takes out every unmarked word that is not in `vietnamese.cm.dict`
alone, so also 3,667 that `suggest-keep.txt` holds, such as `game`: it does not say what removing only
the words outside the whole list would cost.

The fixes at the crate's margin of 4, as a share of words typed right and changed, and of the slips the
tool made that were put right (`typo --typing`; `telex_typo --ways one`, scale 2, the crate's). The
second counts every slip the input method did not resolve, including forms that are no target. `typo`
draws its slips from the forms a table knows; A, D and E got the same number on every file, B 5,437
against 5,443 on `forum-5`, so its rows are no exact comparison:

| | `forum-5` | emotion | ViHOS |
| --- | --- | --- | --- |
| `typo`, changed, A | 0.000% | 0.019% | 0.020% |
| `typo`, changed, B | 0.004% | 0.038% | 0.051% |
| `typo`, changed, E | 0.000% | 0.019% | 0.020% |
| `typo`, put right, A | 14.6% | 8.2% | 7.0% |
| `typo`, put right, E | 15.4% | 9.1% | 7.6% |
| `telex_typo`, changed, A | 0.000% | 0.010% | 0.000% |
| `telex_typo`, changed, B | 0.000% | 0.034% | 0.016% |
| `telex_typo`, changed, E | 0.000% | 0.024% | 0.012% |
| `telex_typo`, put right, A | 16.0% | 8.4% | 7.9% |
| `telex_typo`, put right, E | 16.6% | 8.8% | 8.0% |

Against the predictions. Missed: A is not the same bytes, and holds 30,812 marked words, not about 28,400;
C is worse than B by more than 0.15 points on `wiki` (0.24), `forum` (0.24), `dialogue` (0.20) and ViHOS
(1.09); D, large is 0.11 points below the large v2 table on `wiki`, with 0.10 allowed. The fixes were measured on the
small tables only. The rest came out inside the ranges.

Conclusion: a table with only the listed marked words restores as well on edited and forum text, and
0.36 points worse on ViHOS, whose writers use `đc` and `đm`. The unmarked words stay. E is what the next
version of both tables is built from.

Limits: the list is Ngó Sen's, not a dictionary of record: it leaves out foreign names such as `méxico`,
and not every word in it was checked. The 22 words added and the 59 taken off were picked by one reader.
Chat and the personal dictionary were not scored. A word typed with marks that the table no longer holds
(`zậy`) is now one it does not know, which the personal dictionary learns and can forget.

Correction after review: `keep_marked` could add an unmarked word the table did not hold, when all marked
spellings of its form went. Fixed; E and E, large come out byte for byte the same.

## 2026-12-04 · Marks for a selected run, asking about the words the model is unsure of

Ngó Sen's Cứu dấu is to take a selected run typed with some marks or none and give it its marks:
change the words the model is sure of at once, offer at most three spellings for the others.
`research.selection` is the rule; `Table::restore_selection` in the crate must pick the same way.

Rule: every word may take any spelling with the same letters that keeps its typed letter marks (đ,
â, ơ...). Keeping a word as typed is worth 4 nats for a plain word in a run at least half marked, 4
for a marked word that only gains marks, and 10 for one whose typed marks change. A word is changed
without asking when its best spelling holds at least 0.98 of the probability over its spellings,
each scored by its best path through the run, and the change only adds marks; otherwise it is asked
about. An unsure word that only gains marks is written with its best spelling while it is asked about;
one whose typed marks would change stays as typed until the user picks. The box offers the three best
spellings that keep the typed letter marks, with the word as typed in the last place when the model
ranks it lower. The thresholds were chosen on the scoring sets below, so the numbers are not
held out.

Setup: the small table with standard marked words only (`small-v4-standard`, as Ngó Sen ships it),
1,500 comments of `huyleit/vietnamese-social-emotion` without its machine translations and 1,500 of
ViHOS (train), lines at least 60% marked, read from a local copy (the "emotion" and "ViHOS" files of
the previous entry). Each comment is typed as one of the typists in `research.selection.TYPISTS`
would type it. `python -m research.selection TABLE LINES TYPIST`.

Prediction, before the crate has the rule:

- `research.selection` gives the numbers the throwaway script that chose the rule gave, to the
  last digit (on emotion comments, `1 wrong tone in 10`: sure 90.5%, right 98.98%, 2.05 right words
  changed per 1,000, 1.32 asked per line, 97.4% of the asked mistyped words with the truth in the
  best three, 10.4% of mistyped words kept without asking).
- The crate's `selection` example gives the same picks as `research.selection --check` for every
  word of both files and all five typists: 0 words differ.
- Read by hand, the words of fully marked comments the rule changes without asking (2.15 and 4.53 per
  1,000 above, all on emotion, 60 drawn at random on ViHOS): 40–60% are real harm; the rest are typos
  in the comment that the change puts right, or two spellings that are both fine.

Results (`research.selection`, both files, logs kept outside the repository):

| Typist | Sure, right (emotion / ViHOS) | Asked per comment | Truth in the box when asked |
| --- | --- | --- | --- |
| every mark | 96.8%, 99.78% / 95.6%, 99.53% | 0.45 / 0.75 | 100% / 100% |
| no marks | 69.1%, 97.16% / 66.6%, 95.58% | 4.31 / 5.66 | 89.3% / 87.7% |
| tones only | 86.1%, 98.57% / 84.3%, 97.85% | 1.94 / 2.65 | 94.9% / 94.2% |
| no breve or horn | 92.9%, 99.29% / 91.8%, 99.13% | 1.00 / 1.39 | 96.5% / 96.8% |
| 1 wrong tone in 10 | 90.6%, 98.98% / 89.7%, 98.61% | 1.32 / 1.75 | 98.0% / 97.3% |

"Truth in the box" counts the box as offered, with the word as typed in it. Of the mistyped tones, 89.6% /
88.2% are asked about and 97.4% / 96.3% of those have the truth in the model's best three; 10.4% / 11.8%
are kept as typed without asking, the model being sure of the wrong tone.

- The selection module gives the throwaway script's numbers exactly, as predicted.
- The crate's `selection` example and `research.selection --check` agree on every word of the ten runs
  (231,765 words), as predicted, once scores apart only by rounding count as a tie that table order
  breaks: before that, 48 words listed their second and third choices the other way round (`ma` and `mã`
  after `mà` scored −31.506022050951874 and −31.50602205095187).
- Missed: the words of fully marked comments changed without asking are mostly the comments' own
  typos put right, not harm. On emotion 43 of 45 put a typo right (`trơi` → `trời`, `cánh của sắt` →
  `cánh cửa sắt`); 2 are wrong or unclear. On ViHOS 53 of 60 put one right; 7 are wrong or unclear
  (`sủa` → `sửa` of a barking dog, the interjection `ưi` → `ửi` twice, names and slang). Real harm is
  about 0.10 and 0.53 per 1,000 words, not 40–60% of 2.15 and 4.53. The same typos in the comments
  taken as the truth make every "right" figure here somewhat low.

Correction after review: the box could offer a spelling that drops a typed letter mark (`gố` offered
`gõ`); a word no spelling could keep was asked about with only itself to offer (`gơ` at confidence
0.625), and a word with two tones lost one (`hòá` came out `hoà`). Now the box holds only spellings that
keep the typed letter marks, a spelling counts once in the confidence however many placements of its
tone the table holds, those words stay as typed without asking, and the best spelling always comes
first. Run again without a new prediction: the crate and `research.selection --check` still agree on all
231,765 words; three figures move by 0.1 point (emotion, `1 wrong tone in 10`: sure 90.5% → 90.6%, asked
9.5% → 9.4%; ViHOS, `no breve or horn`: truth in the best 3 92.6% → 92.5%), the rest are unchanged.

A second review found Rust and Python breaking one exact tie differently (Python penalized every candidate
of a word with nothing to choose from, the crate none) and Python dropping the second tone of a two-tone
word, which `--check` then accepted; both fixed, with the best spelling kept to one that keeps the typed
letter marks even when extras outweigh the penalty. Predicted before running, and so: 0 words differ on
all ten runs, and every figure above is unchanged.

## 2026-12-06 · Names the corpora write with capitals

Question: the trusted names hold Wikidata titles that are also ordinary words (`hỗ trợ`, `khả năng`,
`thành phố`). Matched only when typed with capitals they do little harm, but a caller cannot treat a
listed pair as one to write with capitals, as Ngó Sen's suggestion box wants for `Việt` → `Việt Nam`.
How many trusted names do the corpora write with capitals mid-sentence, and what does keeping only
those cost in names typed without marks?

Setup: `research.names trusted.txt people.txt places.txt --corpora wiki forum tech dialogue --counts
counts.tsv` counts, beside the capitalized uses, the uses of each listed reading written in lower case
mid-sentence. A name's capital share is capital uses over both. Then Ngó Sen's engine, on the version 2
small table, types every fifth trusted name (3,125) without marks, each word capitalized, after
`toi gap`, with each list loaded as a names-only extras file.

Prediction, before counting:

- the list without a share is `trusted.txt` byte for byte;
- 65–80% of the names have a share of at least 0.9;
- `hỗ trợ`, `khả năng`, `lực lượng`, `hạnh phúc`, `thiết kế`, `búp bê` and `thành phố` fall below 0.5;
  `việt nam`, `hà nội`, `sài gòn`, `đà nẵng`, `nhật bản` and `hoa kỳ` stay above 0.9;
- names right: 3,030–3,045 with the 0.5 list, 3,005–3,030 with the 0.9 list.

Result: the list without a share is `trusted.txt` byte for byte. Shares: 15,170 names (97.1%) at 0.5 or
more, 14,925 at 0.7, 14,719 at 0.8, 14,295 (91.5%) at 0.9, 13,783 at 0.95. The ordinary words have
shares of 0.000 (`khả năng`) to 0.029 (`búp bê`), `thành phố` 0.005; the names 0.962 (`đà nẵng`) to
0.999 (`hoa kỳ`). Names right of 3,125: 2,712 with no list, 3,046 with the whole list, 3,031 with the
0.5 list, 2,998 with the 0.9 list.

Against the prediction: the ordinary words and the names fell where predicted, and the 0.5 list inside
its range. Missed: 91.5% of the names reach 0.9, not 65–80%; and the 0.9 list keeps fewer names right
than predicted (2,998, below 3,005). Between 0.5 and 0.9 the names are mostly real (`bình định` 0.76,
`lan hương` 0.89, `ngộ không` 0.87) with a few words of two senses (`đồng tâm` 0.58).

Conclusion: a share of 0.5 drops the ordinary words for 0.5 points of names typed without marks, and
leaves a list a caller can write with capitals; 0.9 costs three times as much.

## 2026-12-07 · Keeping only verse lines from poem pages

Question: some Wikisource pages put notes and prose inside `<poem>`: a note on a line of Cung oán
ngâm khúc, the medical explanations of Ngư Tiều y thuật vấn đáp, văn tế and hịch. Ngó Sen's
suggestion box then offered a note as the rest of a saying after `là một trong những`. Does keeping
only lines of four to eight syllables, with no note run into them, clean the list without losing verse
people quote?

Setup: `research.fetch_sayings` keeps a poem line when `verse_line` holds: four to eight syllables
(hyphens split them) and no lower-case letter right before a capital. Applied to the stored
`verse.txt`, it keeps 21,827 of 22,611 lines; a sample of 60 of the 784 dropped is prose or notes
but for a few long lines of hát nói and văn tế. The stored files are rebuilt first with the old list,
and match byte for byte: `research.sayings` on the version 1 small table (`small-v3.timsen`, which
drops 7 more lines than the version 2 table) gives `sayings.txt`, and `research.extras` on the version 2 small
table gives `v2.extras`. Then with the new list. Ngó Sen's box is measured as for its suggestion block
list (FineWeb-2 web text, 16.8M words, and chat comments, 3.6M words, neither used to pick the nine
windows it holds back): sayings offered where the text goes on otherwise, per 10k words.
`research.evaluate --extras` scores restore with each extras file on the version 2 small table.

Prediction, before rebuilding:

- `sayings.txt` 29,400–29,500 lines (from 30,204); 41,000–42,000 runs in the extras file (from 42,985);
- the box: web 0.97 → 0.85–0.95 per 10k words, chat 0.80 → 0.75–0.80; no quote of a listed saying
  lost or late that was not before;
- the nine windows Ngó Sen holds back, recounted on the first web text with the new list, are the
  same nine;
- restore on `wiki`, `forum-5` and `dialogue-frozen` within 0.02 points of the old list.

Result: `sayings.txt` 29,438 lines; the extras file 40,889 runs (82,964 windows of four words, from
87,638). The box, nine windows held back: web 0.97 → 0.80 per 10k words (1,631 → 1,345 offers the
text did not take), chat 0.80 → 0.70 (285 → 250); of the quotes each list offers, 7 and 2 late both times and
none lost by the held-back windows. The nine
windows recounted with the new list are the same nine. Restore, old → new: `wiki` 96.26% → 96.27%,
`forum-5` 95.14% → 95.15%, `dialogue-frozen` 92.73% both.

The web text quoted 803 offers with the old list and 760 with the new. Counted on the first web text,
the windows the new list no longer offers had been taken 77 times: 38 by `không biết làm thế`
(`nào`), from a line of Ngư Tiều y thuật vấn đáp that ordinary text writes the same way, the others
once or twice each, mostly long lines of văn tế and hát nói by Trần Tế Xương and Nguyễn Công Trứ.
Chat quoted 192 offers with the old list and 185 with the new.

The rule misses both ways. Of the 784 lines dropped, 15 split at `.`, `;`, `!` or `?` into pieces that
would each pass; one or two of them are two verse lines on one source line (`Hội binh một khắc giải
liền hai vây. Khác gì hùm cũi ra ngoài`), the rest parallel prose of the medical work, so lines are
not split. And short medical prose passes, such as `Mạch Sác một hơi thở đến sáu lần` (eight syllables);
how much was not counted, as the work mixes it with lục bát on the same topics.

Against the prediction: the line count, the nine windows and restore fell as predicted. The box's
quotes cannot be checked as predicted: the probe counts quotes per list, so a quote of a line the new
list drops is missing, not lost; the 43 web quotes fewer are read above instead. Missed: fewer
runs than predicted (40,889, below 41,000), as the long lines split into many runs at commas; and the
box gained more than predicted, web 0.80 (predicted 0.85–0.95) and chat 0.70 (0.75–0.80).

Conclusion: the rule drops most of the prose from poem pages for a few one-off quotes of long văn tế
and hát nói lines; restore does not move. Short prose lines need a source that marks them, not a count.

## 2026-12-07 · Fixing misspelled copies of sayings

Question: 98 windows of four words in the sayings list read two ways, so a saying typed there without
marks takes none. Some are two lines that share four words (`đôi ta như lửa` / `như lúa`), some old or
southern spellings (`mầy`, `nầy`, `chẩy`); others are a copy with a typo (`bờ song` beside `bờ sông`,
`êch ngồi đáy giếng`). How many windows does fixing only the sure typos give back?

Setup: `research.sayings` fixes the phrases in `FIXES` before it repairs tones. A phrase is listed
only when one of its readings is not a word in that place (`chử dạ`, `huynh đẹ`) or breaks a
well-known line (`hải đường là ngọn` for Kiều's `lả ngọn`, `rừng như biển thánh` for `rừng nho`).
Spellings a source uses on purpose stay: Huình Tịnh Của's 1896 spelling (`đóng cữa`, `bỉ cực`,
`vô yểm`), southern `au` written `âu` (`mày châu`), a printed edition's reading (`dẫn thân` in Hoa
Tiên), a Wiktionary title (`ông chẳng bà chuộc`), and variants both written today (`thấm thoát`,
`góc`/`gốc con người`). The stored sources are rebuilt as on 2026-12-07 above (the verse filter
applied to `verse.txt`, `research.sayings` on `small-v3.timsen`, `research.extras` on
`small-v3-nosubs.timsen`); without `FIXES` the sayings section matches Ngó Sen's
`data/diacritics.sayings` byte for byte. Windows read two ways are counted on the runs of the extras
file.

Prediction, before rebuilding, for a first list of 24 phrases:

- 98 → 66–70 windows read two ways;
- `sayings.txt` 29,436–29,438 lines, as a fixed copy can repeat a line (`êch ngồi đáy giếng`);
- every phrase in `FIXES` is found at least once.

Result, 24 phrases: 68 windows, 29,430 lines. Reading the changed lines and the sources, seven
phrases were spellings a source uses on purpose (`lão nhan`, in all eleven lines of one work, and the
six named above) and were taken out. Predicted for the 17 left: 77 windows.

Result, 17 phrases: 77 windows read two ways, none new; `thuốc đắng … tật` goes from three readings
to two (`dã`, `đã`). `sayings.txt` 29,432 lines, 40,883 runs (from 40,889); every phrase was found.

Against the prediction: the windows fell as predicted each time. Missed: 6 lines fewer, not 0–2, as
fixed copies became the same as a line already listed (`chim trời ai dễ đếm lông`, `huynh đệ như thủ
túc`).

Conclusion: of the 98 windows, 21 came from typos; the 77 left are two lines sharing four words, old
or southern spellings, or variants in use, and are right to stay unmarked.

## 2026-12-09 · How long `Completer::prefix_weight` takes

Question: Ngó Sen's Android keyboard will weigh the keys a touch near a key's edge may have meant,
about four, by `Completer::prefix_weight`, on the UI thread as the finger lands. How long does one
call take on the table Ngó Sen ships?

Setup: `cargo run --release --example prefix_weight_latency TABLE TESTFILE LEARNED` with TABLE
`small-v4-standard.timsen` (as Ngó Sen ships it) and `large-v4-standard.timsen`, TESTFILE
`test/dialogue-frozen`, LEARNED `test/forum-1` (public text, as a stand-in for what a typist learned).
For each letter of each word, the call is made for the prefix ending in that letter and in three keys
next to it on QWERTY, typed without marks (typed = keys), after the two words before as the test file
marks them: the weights after what a keyboard restored could differ where it restored wrong. Both
files are NFC.
Each call is timed alone with `Instant`; a touch is the four calls without the personal dictionary.
Machine: Xeon E5-2696 v4, shared, load average near 20 of 88 threads.

Prediction, before running: the first letter of a word reads the longest list (every word starting
with it), so it sets the tail. Small table, table only: p50 under 0.05 ms, p99 under 1 ms; with the
personal dictionary up to twice that; the large table up to twice the small. The letter meant weighs
most of the four on more than 70% of touches.

Result, two runs per table, 75,732 calls and 18,933 touches each, the table-only and the personal
calls replayed apart (ranges are over the two runs):

| Table | Call p50 / p99, table only | Call p50 / p99, with personal |
| --- | --- | --- |
| small | 0.022 / 0.82 ms | 0.024 / 0.99–1.00 ms |
| large | 0.022–0.023 / 0.90–0.92 ms | 0.025–0.026 / 1.10–1.11 ms |

| Table | Touch at a first letter, p50 / p99 | Touch at a later letter, p50 / p99 |
| --- | --- | --- |
| small, table only | 1.57–1.60 / 2.87–2.88 ms | 0.10 / 0.72–0.73 ms |
| small, with personal | 1.95–1.97 / 3.04–3.08 ms | 0.12 / 0.83 ms |
| large, table only | 1.65 / 3.57–3.64 ms | 0.11 / 0.75 ms |
| large, with personal | 2.05–2.10 / 4.01–4.07 ms | 0.12–0.13 / 0.86 ms |

A touch is four calls: 5,844 touches at a first letter, 13,089 at later ones. Without the personal
dictionary the letter meant weighs more than the other three on 81.2% of touches (small) and 81.5%
(large), and ties the most on 0.4%.

Earlier runs of the example are a different workload, not a baseline: they had two keys at a row's
end the same (`a` → `s`, `s`, `z`), timed both modes in one replay, joined words across punctuation
and left-out words, and ran a function that read the words of one prefix twice where typed and keys
are the same. Their numbers were close to these (small, table only: call p50 0.024 ms, p99 0.82–0.87
ms).

Against the prediction: p50 and the table-only p99 held, and the personal dictionary costs a fifth to a quarter
more, not up to twice. The large table costs barely more than the small one, not up to twice. The
first letter does set the tail: its calls read every word starting with that letter, about fifteen
times the later ones.

Conclusion: one call is well under a millisecond on this machine, but a touch at a word's first
letter costs 1.6–4.1 ms here, and a phone is slower; if that shows on the UI thread, the caller can
skip weighing at a word's first letter or weigh fewer keys there. The 81% is not an accuracy of key
choice: touches here are the letter meant and its neighbours with no geometry, so it only says the
weights favour what was typed.

## 2026-12-09 · `Completer::word_weight` for a tone key mid-word

Question: Ngó Sen's Android keyboard weighed a Telex tone key pressed mid-word by `prefix_weight`,
which credits every word growing from the syllable, so after `ki` the tone key `s` (kí, with kích,
kín, kíp) beat `a` (kia). Scored instead as `word_weight("kí") + prefix_weight("kis", "kis")`, does
`a` win, and how long does a call to `word_weight` take?

Setup: `cargo run --release --example word_weight_check TABLE test/dialogue-frozen` with TABLE
`small-v4-standard.timsen` and `large-v4-standard.timsen`. Part one prints both scores of `s` and the
score of `a` after no context and after `cái`, `người`, `anh` and `nhìn`. Part two times
`word_weight` once for each word of the test file, marked as the file has it, after the two words
before; each call is timed alone with `Instant`, table only. Same machine as the entry above.

Part one was first run as a throwaway example before this entry was written, so it shows the change
and is not a prediction tested. That run, on the small table: after no context, before
`prefix_weight("kí", "kis")` 9.2e-4 against `prefix_weight("kia", "kia")` 1.7e-4, so `s` won; after,
`s` scores 3.7e-5 and `a` wins. After the four words, `a` won both ways.

Prediction for part two, before running: `word_weight` reads only the words with the same unmarked
letters, a handful, so p50 under 0.01 ms and p99 under 0.05 ms on both tables, far below
`prefix_weight` at a first letter.

Result, two runs per table (part one gives the same numbers each run):

- Part one, small table: as the throwaway run. Large table: after no context and after `anh`, `s`
  won before (9.3e-4 and 5.2e-4 against 1.7e-4 and 5.1e-4) and `a` wins after (3.7e-5 and 7.8e-5);
  after the other three, `a` won both ways.
- Part two, 5,861 calls: small p50 0.009–0.010 ms, p99 0.033–0.034 ms, max 0.058–0.066 ms; large
  p50 0.009–0.010 ms, p99 0.031–0.032 ms, max 0.051–0.058 ms. Earlier versions of the example
  joined words across punctuation (5,902 calls) and timed the 48 Greek and Cyrillic words of the
  test file as words and as context (5,909 calls), and one of the function read every learned word
  starting with the letters; their p99 was 0.028–0.036 ms. These runs are from the fixed ones.

Against the prediction: held on both tables. A first version gathered every word that starts with the
letters and kept those of the same length (524 for `a` on the small table, where six have the
unmarked form `a`); it was not timed.

Conclusion: scored by the word it finishes, a tone key mid-word no longer takes the credit of every
longer word, and `a` wins where `s` won. One call to `word_weight` took at most 0.066 ms in this
replay (whole words of the test file, table only); a tone key's score also calls `prefix_weight`,
timed in the entry above. Five contexts are an illustration: how often the keyboard now picks the right
key is for Ngó Sen's touch bench to measure.

## 2026-12-09 · How long cloning a `Run` takes

Question: Ngó Sen's Android keyboard will try a key on a copy of its live engine, Đoán dấu included,
cloning the `Run` once per candidate key, about four times per edge touch, with the whole of
`rank_keys` under 8 ms at p99. How long does `Run::clone` take for a full run?

Setup: `cargo run --release --example clone_cost TABLE TESTFILE LEARNED` with TABLE
`small-v4-standard.timsen` and `large-v4-standard.timsen`, TESTFILE `test/dialogue-frozen`, LEARNED
`test/forum-1`. The unmarked syllables of the test file are pushed into runs of `MAX_RUN` (200)
syllables, ending each word as Ngó Sen does (`Run::change`, `Run::apply`, fixing at `FIX_MARGIN`),
one run with the table alone and one with the personal dictionary. Each run is then cloned 2,000
times, each clone timed alone with `Instant` and dropped outside the timing. Runs of 20 syllables
are timed the same way, for a run of ordinary length.

Prediction, before running: a run keeps per syllable its candidates and a score and back-pointer
table of a few hundred numbers, about 2 KB, so a run of 200 copies some 400 KB: p50 0.1–0.3 ms,
p99 under 1 ms on both tables, with or without the personal dictionary (it is shared, not copied).
Runs of 20 syllables: under 0.05 ms at p99.

Result. The first version of the example built one run per length and cloned it 2,000 times:
one clone of 200 syllables p50 0.087–0.101 ms, p99 0.142–0.168 ms; of 20 syllables p50 0.005 ms,
p99 0.017–0.020 ms. The conclusion first drawn from it multiplied the single-clone p99 by four and
left out the drops. A second version built runs from 100 places in the test file and timed four
clones with their drops as one sample, but ended the run after every word and timed each batch
right after a clone of the same run. The version kept ends a word as Ngó Sen does at a space
(`change(false, …)`) and the run at a line's end, and times batches in their own loop; both kinds
are warm, as the run was just built. Runs of 200 syllables span many lines, which Ngó Sen would
split into several runs, so they are a stress test. Two runs per table, 2,000 samples each:

| Table | One clone, 200 syl., p50 / p99 | Four clones and drops, 200 syl., p50 / p99 |
| --- | --- | --- |
| small, table only | 0.101–0.112 / 0.158–0.167 ms | 0.565–0.628 / 0.737–0.793 ms |
| small, with personal | 0.102–0.112 / 0.168 ms | 0.563–0.623 / 0.757–0.781 ms |
| large, table only | 0.105–0.107 / 0.160–0.174 ms | 0.590–0.605 / 0.782–0.902 ms |
| large, with personal | 0.106–0.111 / 0.160–0.185 ms | 0.592–0.639 / 0.915–0.916 ms |

Runs of 20 syllables, all four: one clone p50 0.005 ms, p99 0.017–0.021 ms; four clones and drops
p50 0.028–0.032 ms, p99 0.062–0.079 ms. The largest four-clone sample of a full run took 1.45 ms
(3.05 ms in the second version).

Against the prediction: the single-clone p99 held, far under 1 ms, and the personal dictionary costs
nothing, as it is shared. The p50 of one clone fell at the bottom of the predicted 0.1–0.3 ms, once
below it (0.087 ms) with the fixed run. Runs of 20 syllables held. Four clones and their drops cost
more than four single clones (p50 0.6 ms against 0.45 ms): freeing a clone is not free.

Conclusion: a touch that clones a full run four times costs under 1 ms at p99 on this machine, warm,
of the 8 ms `rank_keys` may take; a run of ordinary length costs under 0.1 ms. A phone is slower,
and the first touch after a pause may find caches cold, which this does not measure.

## 2026-12-09 · `Completer::exact_word_weight` for Space on an edge tap

Question: Ngó Sen's Android keyboard will score Space on an edge tap by the word the field gets when
the word ends there. Where the user types tones, `word_weight` credits a bare `ca` with cá and cả,
and a bare `da` with đã. Does `exact_word_weight`, which counts only the word with exactly the marks
typed, separate them, and do the exact weights of every form of a bare word add up to its
`word_weight`?

Setup: `cargo run --release --example exact_word_check TABLE test/dialogue-frozen` with TABLE
`small-v4-standard.timsen` and `large-v4-standard.timsen`. Part one prints `word_weight` and
`exact_word_weight` of `da`, `đa`, `đã` after `tôi`, and of `ca`, `cá`, `cả` after `khó khăn
nhất`, and the sum of the exact weights over every form `da` and `ca` cover. Part two times
`exact_word_weight` once for each word of the test file, as marked, after the two words before,
table only; punctuation, line ends and non-Latin words end a run.

Prediction, before running (the `word_weight` figures are the handoff's, on the small table):

- after `tôi`, `word_weight("da")` about 5.4e-2, `exact_word_weight("đã")` most of it, and
  `exact_word_weight("da")` under a hundredth of it;
- after `khó khăn nhất`, `word_weight("ca")` about 6.4e-4, `exact_word_weight("cá")` about 4.5e-4,
  `exact_word_weight("cả")` about 1.7e-4 and `exact_word_weight("ca")` about 1.7e-5;
- the exact weights of the forms add up to `word_weight` within 1e-12 of it, on both tables;
- timing as `word_weight`, which reads the same words: p50 about 0.01 ms, p99 under 0.05 ms.

Result, two runs per table (identical but for timing):

| | small-v4-standard | large-v4-standard |
| --- | --- | --- |
| after `tôi`: `word_weight("da")` / exact `da`, `đa`, `đã` | 5.40e-2 / 1.9e-6, 6.9e-6, 5.39e-2 | 5.40e-2 / 6.2e-7, 4.2e-6, 5.39e-2 |
| after `khó khăn nhất`: `word_weight("ca")` / exact `ca`, `cá`, `cả` | 6.38e-4 / 1.7e-5, 4.5e-4, 1.7e-4 | 5.14e-4 / 1.4e-5, 3.6e-4, 1.3e-4 |
| sum of exact over the forms of `da` (36), `ca` (18), off by | 1.3e-16, 0 | 1.3e-16, 2.1e-16 |
| `exact_word_weight`, 11,722 calls, p50 / p95 / p99 / max | 0.010 / 0.019 / 0.025 / 0.052–0.106 ms | 0.010 / 0.017–0.020 / 0.022–0.026 / 0.051–0.059 ms |
| `word_weight`, same calls, p50 / p95 / p99 / max | 0.010–0.011 / 0.021–0.022 / 0.027–0.029 / 0.062–0.079 ms | 0.011 / 0.021–0.022 / 0.027–0.029 / 0.046–0.048 ms |

The timing rows are from the third version of the example, which replays the test file once per
function, twice in turned order (two replays of 5,861 calls each). The first version timed
`exact_word_weight` alone (p50 0.009–0.010 ms, p99 0.027–0.029 ms); the second timed both on each
call in turn, so the second call found the first one's lookups warm (p99 0.024–0.027 against
0.028–0.030 ms). As predicted on every line. The sums are not bit-exact: they
add the same terms in another grouping. The property test `exact_words_add_up_to_the_bare_word`
checks the sum for 17 bare words, with and without learned words, one of them with two tones
(`hòá`), which the personal dictionary accepts and no table word has. It fails when `đ` is left out
of the forms (red-checked on `dinh`) and when forms with two tones are (on `hoa`, learned).

Conclusion: `exact_word_weight` tells a bare word from the marked words it covers, at the cost of
`word_weight`, and the forms add up to `word_weight`, so Ngó Sen can use either for Space
depending on who places the marks.

## 2026-12-11 · `Table::near_plain` for multi-key slips

Question: Ngó Sen will try fixing a syllable nothing knows the way Laban Key does, to a known
syllable up to two or three substituted keys away. Typing every candidate key string through its
engine costs 35–120 µs a string, so two or three substitutions would cost 0.5–3 s per Space.
`Table::near_plain` walks the table's unmarked forms by prefix instead. Does a call stay under 1 ms
at p99 for 9 letters, `max_subs` 3 and about 5 keys per place, on both tables?

Setup: `cargo run --release --example near_plain_latency TABLE test/dialogue-frozen test/forum-3`
with TABLE `small-v4-standard.timsen` and `large-v4-standard.timsen`. Each place may take the keys
around it on a QWERTY keyboard (2–6, most often 5–6). Three sets: every word of the dialogue set
without marks, slipped in 1–3 places by a key beside, at `max_subs` 3; the same at the Laban limit
(2, 3 from 7 letters, at most (letters − 1) / 2); and 9 letters at `max_subs` 3, the 9-letter words
of `forum-3` slipped in three places, then random letters up to 4,000 calls. Each set is replayed
twice per run; the machine is the 88-thread Xeon E5-2696 v4, shared with other jobs.

Prediction, before running: the walk stops on the first letter no form starts with, and most forms
are 1–7 letters, so most branches die within three letters. Words at `max_subs` 3: p50 about
0.02 ms, p99 about 0.15 ms. The Laban limit about half that. 9 letters: p50 under 0.02 ms (random
letters die at once), p99 about 0.2 ms. The large table at most 1.5 times the small one: its extra
forms are rare syllables and foreign words, which add branches only where their prefixes go.

Result, two runs per table, each replaying every set twice (four replays per table; ranges over
them):

| Set, calls | small-v4-standard p50 / p99 / max | large-v4-standard p50 / p99 / max |
| --- | --- | --- |
| words, `max_subs` 3, 5,844 | 0.025–0.026 / 0.070–0.076 / 0.10–0.12 ms | 0.024 / 0.066–0.068 / 0.09–0.13 ms |
| words, Laban limit, 5,844 | 0.005–0.006 / 0.036–0.039 / 0.07–0.08 ms | 0.005–0.006 / 0.031–0.037 / 0.05–0.06 ms |
| 9 letters, `max_subs` 3, 4,000 | 0.023–0.024 / 0.063–0.071 / 0.10–0.14 ms | 0.022–0.033 / 0.058–0.089 / 0.09–0.12 ms |

The words found 112,252 forms at `max_subs` 3 and 11,495 at the Laban limit, the same on both
tables: both hold the same 12,910 unmarked forms (header `n_plain`) and differ only in n-grams.
The 9-letter set held 58 slipped words of `forum-3` and 3,942 random strings, which found 38 forms.
Load average 8–9 on 88 threads during the runs.

Against the prediction: p99 came in under it (0.07 against 0.15 ms for words, 0.06–0.09 against
0.2 ms for 9 letters), p50 as predicted for words and the Laban limit, and above it for 9 letters
(0.023 against under 0.02 ms): random letters do not die at once, since most two-letter prefixes
start some form. The tables did not differ, as they hold the same forms; the prediction's reason
was wrong.

Conclusion: `near_plain` takes under 0.15 ms for every call measured, far inside the 1 ms budget,
so Ngó Sen can look for two- and three-key slips on every Space. Typing the forms found back into
spellings, and scoring them, is Ngó Sen's cost and is not measured here.

## 2026-12-13 · Units of the `Run::push_slip` margin

Not a measurement: what the margin an input method passes to `Run::push_slip` means, so that it is
tuned in the right units. The margin is in nats, as `FIX_MARGIN` (4.0) and `MARKS_MARGIN` (12.0): the
summed log-probability of the trigrams ending at the word (only the words before it, since it is
the last word of the run when pushed), with the near word less `NEARBY_SCALE` (2.0) times its cost,
against keeping the word as the best of its readings. A near word whose cost is `c` units above
another's needs `2c` more nats of context. A ratio of 30 between the two words' probabilities is
3.4 nats; 1,000 is 6.9.

The cost, and with it how near a touch must be, is the input method's. Ngó Sen's Android keyboard
plans to weigh only touches outside 85 % of the key (near odds at least 0.932) and to tune the margin
on held-out subtitles with its tap bench; that measurement belongs to Ngó Sen.

On the test table: `bàn` for `bạn` after `cái` wins by 12.26 nats at cost 1; `gỗ` for `gõ` after
`bạn thích` loses by 2.69 (`run::tests::a_slip_into_a_known_word_is_fixed_by_the_words_before`).

## 2026-12-14 · A swap's bonus against the runner

Question: Ngó Sen's Android keyboard leaves `vfi`, `gfi`, `ddso`, `chsu` (the tone key typed before
the vowel) as typed and only offers `vì`, `gì`, `đó`, `chú`. The swap reading wins, but a rival
that drops a key (`fi` for `vfi`) sits within the runner margin; the swap's keep bonus counted only
against keeping the keys. Change: under split margins, `over_runner` is the larger of the scores'
gap and the gap with each word's keep bonus added.

Measured with Ngó Sen's Android tap bench (wide fixing on), on held-out subtitles and sets built
from them; the bench, sets and raw logs are Ngó Sen's. Predicted before the run: rescues stay those
of a first variant that always added the bonus (subtitles +675), broken words on subtitles 8–20,
on four foreign-text sets 0–2.

| Set | Rescued | Broken |
| --- | --- | --- |
| Subtitles, 2 sets (~400k words, touches σ 22 and 20 px low) | 675 | 14 |
| Foreign text, 4 sets | 55 | 1 |
| 3,000 sentences, first word typed tone-early, σ 0 | 247 | 1 |
| 3,000 sentences, any word typed tone-early, σ 0 | 113 | 0 |

As predicted. The broken words are mostly names or foreign words made Vietnamese (`soran` to oán,
`hiro` to hỏi, `en` to em) and one slang word (`mịa` to mại). The first variant, which also let a
runner's bonus lower the margin, broke 45 on subtitles, most of them words left as typed that the
scores alone had fixed; taking the larger of the two gaps removed those.


## 2026-12-18 · An English word read as typed, at a cost

Question: with marks added, Ngó Sen gives an English word typed as its letters the table's marks
when the table knows a reading (`it` to ít, `that` to thật, `but` to bút), whatever the words
around it are. A hard rule on the input method's side (keep it as typed after another English
word) chained through plain Vietnamese that spells English words (`tap hop tat ca` stayed plain)
and broke 203 words in 6,000 sentences typed with no marks. Change: `Typing::or_as_typed` lets the
caller give such a syllable one more candidate, read as typed and scored as a word the table does
not know less a cost, so the words around it decide.

Cost tuned on even sentences of four 6,000-sentence probe sets (clean keys, learning off) and
reported on the odd ones; predicted before each run. Held-out halves, rescued / broken against
the input method without the change:

| Set (3,000 sentences) | Hard rule | Cost 6 |
| --- | --- | --- |
| English among Vietnamese | 51 / 0 | 56 / 0 |
| Marks typed on ~70% of words | 3 / 9 | 3 / 3 |
| Full Telex | 3 / 0 | 3 / 1 |
| No marks typed | 9 / 115 | 4 / 15 |

Then Ngó Sen's Android tap bench (touches, app settings) with cost 6. Predicted: 400–900 rescued
on the English-among-Vietnamese set, 2–15 Vietnamese words broken per subtitle set.

| Set | Rescued | Broken | Vietnamese words broken |
| --- | --- | --- | --- |
| Subtitles, 3 sets (~606k words) | 42 | 1 | 1 |
| English among Vietnamese (468k words, 54k English) | 277 | 14 | 7 |

Rescues were lower than predicted (277: about 40% of the English words that got marks), broken
Vietnamese words fewer (1 on subtitles). Most of the 14 broken on the English set are slips the
input method no longer fixes (`dfi` for đi, `kyoon` for luôn): an English word read as typed next
to them gives weaker context. `that` to thật (3) goes the other way.
