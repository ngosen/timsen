# Data sources

Every corpus used to train or test a model, its licence, and whether counts derived from it may ship
in a release. "Research only" means it may be used to measure, not to build a released model, until
the licence question is answered.

| Corpus | Fetch | Licence | Ships? |
| --- | --- | --- | --- |
| Vietnamese Wikipedia, `wikimedia/wikipedia` 20231101.vi | `research.fetch_wiki` | CC BY-SA 4.0 | Yes, with attribution; the released count table is CC BY-SA 4.0 |
| OpenSubtitles 2018, monolingual vi (OPUS) | `research.fetch_subs` | No formal licence; OPUS asks for a link to opensubtitles.org and a citation (see below) | No; test only (`test/subs`) from the version 2 tables on (see below) |
| FineWeb-2 `vie_Latn` (Common Crawl, filtered by Hugging Face) | `research.fetch_fineweb` | ODC-By 1.0, plus the Common Crawl terms of use | Yes, with attribution |
| Sayings and verse lists: Vietnamese Wikiquote ca dao and tục ngữ pages, Vietnamese and English Wiktionary idiom and proverb titles, Huình Tịnh Của's "Tục ngữ, cổ ngữ, gia ngôn" (1896) and classic verse on Vietnamese Wikisource | `research.fetch_sayings` | Wikiquote and Wiktionary CC BY-SA 4.0; the 1896 book and the verse public domain by age (authors who died before 1930) | Yes, as text in the extras file beside the version 2 tables (`research.extras`), under CC BY-SA 4.0 with attribution |
| Names of people and places: titles of Vietnamese Wikipedia articles about people and places, as Wikidata lists them | `research.fetch_names` | Wikidata CC0 | Yes, in the extras file beside the version 2 tables, only the names the corpora write one way (`research.names`) |
| Ngó Sen's spelling list (`vietnamese.cm.dict`, `suggest-keep.txt`, less `suggest-junk.txt`) with 22 words added and 59 taken off | none, read from a checkout | `vietnamese.cm.dict` GPL-3.0 with sources under GPL and CC BY-SA; `suggest-keep.txt` LGPL-2.1-or-later with the SCOWL notice; `suggest-junk.txt` LGPL-2.1-or-later | As a filter only: it says which marked words a table keeps (`--marked-words`), its text is not shipped |
| ViLexNorm social media comments (UIT), `test/social` | `research.fetch_vilexnorm` | CC BY-NC-SA 4.0, research only | Never; test only, never trained on |
| `huyleit/vietnamese-social-emotion` (Hugging Face), comments without its machine translations | none, read from a local copy | MIT on the dataset card; the comments are from UIT-VSMEC, whose terms were not reviewed | Never; test only, never trained on |
| ViHOS, `phusroyal/ViHOS` (Hugging Face) | none, read from a local copy | MIT on the dataset card | Never; test only, never trained on |
| Vikey `chat_lazy` and `synthetic_lazy` (github.com/tonyminibot/Vikey), read from a local checkout, not fetched or copied here | Repository GPL-3; the files' own terms not reviewed | Never; test only, never trained on, not in this repository |
| Your own messages (`test/chat`) | `research.chat_testset` | Private | Never; test only, never committed |

## OpenSubtitles

OPUS releases the corpus without a licence. Its page asks users to link to
<http://www.opensubtitles.org/> and to cite P. Lison and J. Tiedemann, 2016, "OpenSubtitles2016:
Extracting Large Parallel Corpora from Movie and TV Subtitles", LREC 2016. It states that OPUS does
not own the text and removes material on a valid takedown request; the Hugging Face card lists the
licence as unknown.

The subtitles themselves are user translations of copyrighted films, so no clean licence exists for
the text. The version 1 tables (`table-small-v1`, `table-large-v1`) ship its counts (never its
text) with attribution, as `wordfreq` does, and their release notes keep the link and the citation
above. A Linux distribution cannot package data whose licence is unknown, so tables are no longer
counted from it: the version 2 tables (`table-small-v2`, `table-large-v2`) are counted from
Wikipedia and FineWeb-2 forum, technology and dialogue pages only, and the subtitles stay a test
file for spoken text. Leaving them out costs about 1.5 points on that file; dialogue from stories
wins back about 40% of it ("Tables without OpenSubtitles" and "Dialogue from stories in place of
subtitles" in `docs/EXPERIMENTS.md`). On chat the version 2 tables score higher ("Tables without
subtitles on chat").

## ViLexNorm

10,467 comments from Facebook, YouTube and TikTok, collected for lexical normalization by UIT
(Nguyen et al., "ViLexNorm: A Lexical Normalization Corpus for Vietnamese Social Media Text", EACL
2024; <https://github.com/ngxtnhi/ViLexNorm>). The authors release it under CC BY-NC-SA 4.0 and for
research only. NonCommercial rules out a table that may be sold under a commercial licence, and
ShareAlike would put anything trained on it under CC BY-NC-SA, which GPL does not allow; so it is a
test set and nothing else. It is also small (about 100,000 words against hundreds of millions in
the training corpora). Only the comments as typed are used; the authors' normalized versions spell
out abbreviations (`ko` → `không`), which restore deliberately keeps as typed.

## Considered and not used

- **UIT-ViHSD** (social media comments, UIT): the authors limit it to research, access is gated, and
  it is small (33,400 comments).
- **CulturaX** (mC4 + OSCAR): gated behind accepting terms; FineWeb-2 covers the same Common Crawl text
  without a gate.
- **Scraping forums or Facebook directly**: against the sites' terms, and the posts belong to their
  authors. Forum text is taken from FineWeb-2 instead, which follows `robots.txt`.

## Filtering

- Pages with fewer than 60% words carrying a mark are dropped (`MIN_MARKED`): unaccented text would
  teach the wrong spellings.
- Forum pages are picked by URL (`/threads/`, `/showthread`, `forum` in the host, …); classified-ad,
  real-estate and SEO hosts are dropped (`NOT_DISCUSSION` in `research/fetch_fineweb.py`).
- Technology pages (`research.fetch_fineweb tech`) are picked by host (`TECH_HOSTS`: tinhte.vn,
  voz.vn, daynhauhoc.com, viblo.asia, kipalog.com) from FineWeb-2 files 1 to 29, with a 50%
  marked-word bar, since their English terms carry no marks. The forum corpus leaves these hosts
  out, so no page is counted twice.
- Dialogue (`research.fetch_fineweb dialogue`) keeps only the dash-led lines that read as speech
  from pages that are not forums, mostly story sites; it stands in for the spoken text of subtitles.
  Hosts whose name marks adult content are dropped (`ADULT`), so ambiguous syllables do not learn
  explicit readings.
- The sayings lists are merged by `research.sayings TABLE` into `sayings.txt`: a tone on the wrong
  vowel moves where it makes a word far more common, a line with a word the table does not know is
  dropped, and a line with an old southern spelling (`nhơn`, `sanh`) also gets a modern copy.
- Tone placement is normalized to the new style (`hoà`, `thuỷ`) before counting.
