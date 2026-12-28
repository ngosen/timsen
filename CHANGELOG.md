# Changelog

All notable changes to Tim Sen. The format follows [Keep a Changelog](https://keepachangelog.com/).

## Unreleased

## 0.3.0 - 2026-12-28

### Added

- `Personal::learned_words` lists every learned word with its count, table words included, where
  `new_words` lists only the words the table lacks.
- `Dictionary::forget_learned` and `Personal::forgot_learned` forget what was learned of any word,
  the table's included, whose own counts stay; `forget_word` still refuses the table's words.
- `Table::count` gives how often a word occurs, case and tone place aside, as a prior for a
  caller that weighs a whole vocabulary, such as a swipe decoder.
- `Typing::or_as_typed` lets a syllable typed without marks, such as an English word, also be read
  as typed at a cost the caller gives, so the words around it decide.

### Changed

- `Typing` and `Run` are no longer `UnwindSafe`, since they may hold the caller's closure of
  `Typing::or_as_typed`. A crate that captures one in `catch_unwind` has to wrap it in
  `AssertUnwindSafe`, so this release is `0.3.0` rather than `0.2.1`.

### Fixed

- `Run::change` spells a word it fixed in the tone style asked for: `khỏe` in the old style, where it
  gave `khoẻ`.

## 0.2.0 - 2026-12-18

### Added

- `Run::push_misspelled` fixes a word the table knows though its keys spell no word of the
  language (`cso`, typed for `có` with the tone key early) as `Run::push_slip` does, except that a
  capital first letter does not mark a name: a keyboard capitalizes the first word, so `Cso` is
  fixed to `Có`. Words in capitals, or with a capital inside, are still left as typed.
- `Run::context` gives the words a run carries from the run before, which `Run::shown` leaves out.
- `with_style` spells a word from the table in the old or new tone place, for a caller that takes a
  word from elsewhere than `Run` or `Completer`.
- `Personal::learned_count` says how many times a word was learned, whether the table has it or
  not; `Personal::new_words` lists only the words the table lacks.
- `Run::offering` lets the word after one that `Run::push_slip` left as typed weigh its fix again,
  now with words on both sides, and offer it when it wins by the margin the input method gives.
  `Run::offer` holds it, spelled in the tone style asked for, until the next syllable;
  `Run::take_offer` makes it once the user picks it. A word the user has moved on from is never
  changed unasked (`bàn gõ lim` offers `gỗ`).
- `Run::push_slip` fixes a word the table knows that a slip typed in place of another known word
  (`đàn` for `đang`), from the words before it only, when a word near its keys wins over keeping it
  by the margin the input method gives. A word with a capital letter stays as typed. It returns the
  best fix weighed, made or not, so that a close call can be told apart.
- `Table::near_plain` finds the unmarked forms the table knows a few substituted letters away from
  a typed word, each place only to the letters the caller allows there and at their cost, so an
  input method can fix two- and three-key slips. It walks the forms by prefix: under 0.15 ms per
  call for 9 letters and three substitutions on Ngó Sen's tables.
- `Run::keep_penalty`, `Run::fixing_split` and `Run::nearby_share` tune how a run fixes a syllable
  nothing knows: a handicap on keeping it as typed, separate margins over keeping it and over the
  next word, and the least share of the table a nearby word must be. `Typing::fix_with` and
  `Typing::fix_nearby_with` take the same as a `FixScoring`, and `Fix` reports `over_keep` and
  `over_runner` beside `margin`. Each is off by default, and the defaults fix as before.
- `Dictionary::set_pinned` names words that fading leaves whole and leaves out of the weight set
  against the cap, so words a user adds on purpose never fade and never crowd out what was learned
  from typing; `Personal::faded_sparing` is the same on one set of counts.
- `Dictionary::forget_word` forgets one learned word the table lacks and every n-gram holding it,
  in the runs not yet saved too, so a reloaded file does not learn it back. `Personal::forgot` is
  public API now, and `Personal::new_words` lists the words it can forget.
- `Dictionary::take_in` takes in a saved file, each n-gram at the larger of its two counts
  (`Personal::joined`), so restoring a backup twice adds no count.
- `Completer::exact_word_weight` gives the weight of the word that is exactly what was typed, marks
  and tone included (`ca`: ca only, not cá, cả or câ), so a touch keyboard can weigh Space by the
  word the field keeps when the user types tones. A bare word's `word_weight` is the sum of it over
  every form the word covers. After `tôi` on Ngó Sen's table, `da` weighs 1.9e-6 against 5.4e-2
  for `đã`; a call takes 0.01 ms at p50 and 0.03 ms at p99.
- `Table::from_shared` reads a table from bytes shared with other processes, such as a file each
  one maps into memory, instead of a copy of its own. It checks the bytes as `from_bytes` does and
  restores the same. Each read goes through the owner, so a key on Ngó Sen's table takes about a
  fifth longer than on a table of its own: 0.09 against 0.07 ms at p50, 0.51 against 0.42 at p95.

### Changed

- `Fix` has two new public fields, `over_keep` and `over_runner`. Existing `Fix` struct literals
  need both fields to compile, so this release is `0.2.0` rather than `0.1.3`.
- With split margins (`Run::fixing_split`), a nearby word with a keep bonus, such as keys swapped
  into it, now beats a runner without one by that bonus too, so `vfi` is fixed to `vì` rather than
  held back by `fi`. A runner with a bonus of its own is weighed as before, and the single margin
  of `Run::fixing` does not change.

## 0.1.2 - 2026-12-09

### Added

- `Completer::word_weight` gives the weight after the context of the words that are what was typed
  and no more (`kí`, not kích or kín), counted as `prefix_weight` counts each word, so a touch
  keyboard can weigh a tone key by the word it finishes rather than every word that grows from it.
  At the start of a sentence on Ngó Sen's table, `ki` + `a` (kia) now outweighs `ki` + `s` scored as
  `word_weight("kí") + prefix_weight("kis", "kis")`; scored as `prefix_weight("kí", "kis")`, `s` won. A
  call on Ngó Sen's table takes 0.01 ms at p50 and 0.03 ms at p99.
- `Run` and `Typing` are `Clone`, so an input method can try a key on a copy of its live run and
  keep the original as it was. A clone shares the table and the personal dictionary and guesses on
  its own exactly as the run would; neither writes anything. Cloning a run of `MAX_RUN` syllables
  takes 0.11 ms at p50 and 0.17 ms at p99 on Ngó Sen's table; four clones and their drops, 0.6 and
  0.8 ms.

## 0.1.1 - 2026-12-09

### Added

- `Completer::prefix_weight` gives the weight after the context of every word that grows from a
  start, counted as `raw_share` counts its whole but not divided, optionally with learned counts, so a
  touch keyboard can compare the keys a touch may have meant. A call on Ngó Sen's table takes 0.02 ms
  at p50 and 0.8 ms at p99; the tail is a word's first letter.

## 0.1.0 - 2026-12-09

First release on crates.io, from every change below.

### Fixed

- The crate can go on crates.io: its package leaves out the measurement examples, which need
  bamboo-core from git, so `cargo test` passes on the published crate, and it carries the licence
  file. CI tests the packaged crate.

- `research.sayings` corrects 17 typos in the saying sources (`bờ song`, `êch ngồi đáy giếng`) that
  gave a saying two readings, so it took no marks typed without them: windows of four words read two
  ways in Ngó Sen's list 98 → 77. Old spellings a source uses on purpose stay.

### Added

- `Completer::phrases` gives runs of two or three words that begin with the word typed or one it
  grows into, ranked by how likely the whole run is after the context (`cong` → `công ty`, `cộng
  hoà`; `troi` → `trời ơi`, `trời đất`), for a box that offers phrases beside single words. A call
  on Ngó Sen's table takes 0.4 to 6 ms.
- `Table::saying_rests` gives every way listed sayings go on from the last words typed, up to
  `MAX_SAYING_RESTS` (3), so variants of one saying are offered side by side (`công cha như núi` →
  `thái sơn`, `ngất trời`); `Table::saying_rest` now also gives the rest where another line ends at
  those words. In Ngó Sen's list, 1,138 windows of four words were found in places that go on
  differently: 1,099 now give their rests (257 one, 786 two, 56 three) and 39 still give none.
- `Table::saying_rest` gives the words that finish the one listed saying the last words typed come
  from, so a caller can offer the rest of a saying once its first words are typed. Of the 21,501
  sayings of five words or more in Ngó Sen's list, its first four words give the right rest for
  20,020 and a wrong one for none; the others share their first words with a saying that goes on
  differently. A saying listed twice counts once.
- `research.names --capital-share S` keeps only the names the corpora write with capitals at least
  `S` of the time mid-sentence, so ordinary words that are also titles on Wikidata (`hỗ trợ`) drop
  out; `--counts TSV` writes each listed reading's capital and lower-case uses.
- `Typing::listed` and `Run::listed` say which syllables a listed name or saying respells, so a
  caller can give marks there where it would leave a guess alone, such as a sentence's first word.
- `Table::listed_name` gives the marks of the listed name spelled with some letters, so a caller can
  tell a word pair it offers is a name and write it with capitals (`Việt Nam`).
- `Table::set_extras` loads another extras file into a table already shared, so a program can turn
  the sayings on or off while it runs; typing begun before keeps the file it began with.
- `Completer::next_words` gives the offered words seen after a context, by the table and what was
  learned, each with its score there, best first: a box before a letter is typed. On chat
  typed without marks, showing two rows when the first word scores at least 0.2 shows the box
  before 21% of the words, the word is in those rows 27% of the times, and keys saved rise by 1.4
  points; `effort_eval --next ROWS --next-share S` measures it.
- `Completer::with_floor` leaves out, when what was typed is itself an offered word, the words
  counted far fewer times than it (`nhân` → nhâng), so a finished word is not shown rare longer ones.
- `Completer::whole_words` gives the offered words with exactly the letters typed (`ha` → hà, hạ)
  and how much of the weight after a context goes to them among the offered words that grow from
  those letters (hai, hay), with what was learned and the completer's rule applied. Ngó Sen offers
  only those spellings for a sentence's plain first word, and puts one first only when the letters
  are more likely a whole word than the start of a longer one.
- `Table::restore_selection` and `Personal::restore_selection` give marks for a run the user selected,
  typed with some marks or none. A typed letter mark is never dropped and a typed tone never changed
  without asking. Each word comes with whether it is `sure` (its best spelling holds at least
  `SURE_CONFIDENCE`, 0.98, and only adds marks) and up to three spellings to offer, the word as typed
  among them. On emotion and ViHOS comments typed without marks, 69.1% and 66.6% of the words are sure
  and 97.16% and 95.58% of those right. Typed with every mark, 0.45 and 0.75 words a comment are asked
  about (`docs/EXPERIMENTS.md`, "Marks for a selected run").
- `research.prune --marked-words FILE` writes a table with only the marked words of a list. With Ngó
  Sen's spelling list, 22 words added and 59 entries taken off, the small table holds 6,815 marked words
  in place of 30,812 and the same unmarked ones. Against the version 2 small table counted again it
  restores within 0.12 points on edited, forum and story text and on emotion comments, and 0.36 points
  worse on ViHOS comments, which hold chat spellings (`docs/EXPERIMENTS.md`, "A table with only standard
  marked words").
- `Personal::knows` tells whether a word is the table's or still has a learned count, so a caller
  keeping its own data by word can drop the words a fade forgot.
- `stored_spelling` gives a word lowercased with the table's tone placement (`Hòa` → `hoà`), the
  spelling learned counts keep it under, for a caller that keys its own data by word, such as the
  lifts of `Completer::complete_boosted`.
- Suggestion box: `Completer::complete_boosted` adds a lift the caller gives for each word to its
  score, so the box can rank words used lately first. On one user's chat, a lift of
  `ln(1 + 4·e^(−d/500))`, `d` counting words learned since the word was last used, saves 0.92 points
  more keys without marks and 0.85 with Telex than the same box without it, both learning the words
  picked (`docs/EXPERIMENTS.md`, "Words used lately first, with picked words learned").
- Suggestion box: `Completer::with_twins` takes pairs of words that are two spellings of one (`lý`,
  `lí`) and offers the better of the two, filling the box with the next word if there is one. Without
  it nothing changes.
- Fading what is learned: `Dictionary::set_fade(Some(cap))` halves every learned n-gram that holds
  a word the table lacks whenever learning takes those words over `cap` (`Personal::new_weight`),
  so a slip left alone is forgotten while the table's words keep their counts. Off by default.
  On one user's chat a cap of 260 lowers restoring by 0.037 points on the text after the first
  fade (`docs/EXPERIMENTS.md`).
  `Personal::faded` does it on its own.
- Showing an English word's keys while it is typed: `Completer::shows_keys` (and `shows_keys_at`)
  decide after each key, holding the keys once shown until the composed word wins with
  `RAW_CONFIDENCE`. `Run::push_either_keys` ends a word on its keys, and `Run::keeping_shown`
  keeps the reading the field shows in later decisions. Without them nothing changes.
- `Table::load_extras` reads an extras file beside the table (`research.extras`): a capital typed
  mid-sentence counts as evidence for a name, and a run takes the marks of a listed saying or verse
  line once four of its words match. `Typing::mid_sentence` says a run goes on a sentence already
  begun. Restores exactly like `research.model` with the same file.
- The version 2 releases carry an extras file (`small.extras`, `large.extras`): capital counts,
  30,204 sayings and lines of verse, and 15,625 names of people and places from Wikidata that the
  corpora write one way. With it the small table scores 96.26% on Wikipedia and 93.81% on forum
  text, from 95.89% and 93.34% (`docs/TABLES.md`). `research.evaluate --extras` scores a table with
  such a file.
- `Completer` offers up to n words a partly typed word can grow into, likeliest first after the
  words shown before it, for a suggestion box, in the tone placement asked for (`khoẻ` or
  `khỏe`). On the small table, picking the first with one key saves 22.91% to 24.96% of keys on
  forum text and 13.36% on chat, against typing without marks plus Ngó Sen's chat codes; p99
  1.3 ms per call (`completion_eval`).
- `Run::learned_only` says whether the personal dictionary learned a word the table lacks, by
  the counts the run started with, so an input method can go on counting a word typed without
  marks once it has learned it.
- `Completer::complete_learned` offers words from the table and a personal dictionary together:
  learned word pairs reorder the box, and a learned word the table lacks is offered once learned
  `MIN_LEARNED_COUNT` (3) times, by its own counts. On one user's chat, picking the first with one
  key saves 18.31% of keys against 13.93% from the table alone, with the other four fifths of the
  text learned; p99 1.5 ms per call on the small table, 1.9 ms on the large
  (`completion_eval --learned folds`).
- `Completer::with_rule` lets the caller hide words, since the table counts typos too: which words of
  the table the box goes on offering, and which others it offers once learned `MIN_LEARNED_COUNT`
  times. `Completer::new` offers what it did, and `raw_share` is the same either way.
- `Completer::raw_share` gives the share of the table's weight, after the words shown, that goes
  to words spelled by the keys as pressed (`tes` → test) rather than by what the input method
  composed of them (`té` → tét), for showing the keys early when an English word is coming.
- `Nearby::keep_bonus` raises a nearby word's margin over keeping the typed word, and only that:
  its margin over the other nearby words stays the same. For slips that rarely make another word;
  0 gives the margins as before. `Nearby::later_bonus` takes its place when `Run` decides the word
  again after the next word ends. A `Nearby` written as a struct literal now needs both fields.

### Changed

- A listed name or saying is kept as one string, split when a match is read, not one string a word.
  Ngó Sen's list of 15,625 names takes 2.0 MB once loaded on its table, in place of 4.7 MB.
- Tables are no longer counted from OpenSubtitles, which has no licence a Linux distribution can
  accept; the version 2 tables (`table-small-v2`, `table-large-v2`) use Wikipedia and FineWeb-2
  forum, technology and dialogue pages only. Against version 1 they score 0.76 and 0.92 points
  lower on subtitle text and higher on chat: 89.49% and 88.98% with the personal dictionary, from
  89.42% and 88.81% (`docs/TABLES.md`).
- Table format version 3: a count is one byte (one of 256 levels) and a bigram's trigrams are found
  from a length byte, so the same n-grams take about half the file: the small table goes from
  22.65 MB to 12.37 MB with the same accuracy. The crate reads version 3 only; a version 2 file is
  an `Error`. Opening no longer passes over every n-gram, and the table takes no memory beyond its
  file.
- The large table is now 49.69 MB instead of 130.96 MB, and scores 97.04% on Wikipedia, 96.55% on
  subtitles and 94.26% on forum text (the 130.96 MB one: 97.15%, 96.59%, 94.30%). On chat with
  the personal dictionary the small table stays ahead (89.24% and 88.49%), so it stays the default.

### Fixed

- The verse list held notes and prose that Wikisource pages put among a poem's lines, such as the
  medical explanations of Ngư Tiều y thuật vấn đáp, so `là một trong những` matched a note on Cung
  oán ngâm khúc. `research.fetch_sayings` now keeps a poem line only with four to eight syllables and
  no note run into it: 784 of 22,611 lines drop, and restore with the extras file does not move.
- A one-letter word in a heading typed in capitals counted as a capital mid-sentence, so a listed
  name could match there: `nen CHU Y VUONG mac` came out `nên CHU Ý VƯƠNG mắc` with the names list.
  A one-letter capital after a word in capitals now says nothing about case, in the crate and in
  `research.text.cased_segments` alike.
- `research.prune --bytes` kept every n-gram when the budget had room for none, and could write a
  file over the budget when many n-grams weighed the same as the last one kept.
- A table written from the same model is now the same file on every machine: the floats it stores
  are rounded to single precision, since `exp` and `log` differ in the last bit between CPUs.

### Added

- `Run::keep` keeps any syllable as typed, whatever changed it (a fix or the guess), and returns a
  `Held` that `Run::release` takes to bring the syllable back as it went in. For an input method's
  key that puts the changed words of a run back as typed, and a second press that undoes that.
  `Run::confidence` gives how sure the guess is of one syllable.
- `Run::push_marks` and `Typing::fix_marks` fix a word the table knows to one that differs from it
  only in marks (`những` typed as `nhuwng`, `được` as `dduowc`), given the words an input method
  found near the keys typed. Keeping the word is scored as that word, and the word is decided only
  once the word after it ends (`Run::fixing_again`), by `MARKS_MARGIN`, 12. On unseen Wikipedia
  and forum text it puts right 30.0% and 22.4% of words with one mark key left out (4.7% and 4.2%
  without it); of the words typed right it changes beyond what the fix changes now, 4 of 72 on
  three files were real words, all in chat (`docs/EXPERIMENTS.md`, "A mark key left out, decided
  only once the next word ends").
- `research.quant`: scores a table with its counts rounded to a few bits; one byte per count loses
  nothing measurable.
- `research.external`: scores another program's restoration of a test file on the words
  `research.evaluate` counts; used to measure VietTelex's 2 MB model on the frozen test files.
- `Typing::shared`, `Typing::with_shared_personal`, `Personal::shared` and `Personal::load_shared`
  take the table or dictionary as an `Arc`, so an input method can keep a run in each field with no
  lifetime. The borrowing constructors are unchanged.
- `Dictionary` keeps one personal dictionary for every field. `Dictionary::typing` starts a run on
  the snapshot taken then; `learn`, `clear` and `reload` make a new snapshot that only later runs
  see, so a run never mixes two sets of counts. A file that fails to reload leaves it as it was.
- `Dictionary::open` keeps the dictionary in a file it never loses. A file that does not load is
  left byte for byte and saving stops until `start_empty`, which renames it to `<name>.broken`.
  `begin_save`, `SaveJob::write`, `finish_save`, `SyncJob::sync` and `finish_sync` replace the
  file whole (readable by the user only, synced, renamed into place), one save at a time, and drop
  a save begun before a clear or reload. Writing and syncing need no access to the dictionary, so
  an input method does both with its lock released. `reload_file` keeps what was learned since the last save. Lines naming a word the table
  cannot take are written back unchanged.
- `Run` tracks a run as the field shows it and, when a word ends, gives one `Change`: the syllables
  it replaces as the field shows them and their new spellings, so the input method checks the old
  text before it deletes. `Reach::LastWord` keeps the change to the word that just ended, for fields
  that do not report their text; `pop` handles backspace into a word. A raw reading replaces the
  interpreted one only with the confidence the run was given. `Run::apply` refuses a change the run
  has moved past instead of panicking.
- `MAX_RUN` (200 syllables), `Run::is_full` and `Run::next`: at the cap the input method ends the
  run and goes on in a new one, on a typing it takes from the dictionary again, that reads the last
  two syllables as context only, neither shown again nor learned twice. A key at word end stays
  under 2.5 ms at p99 at 50 and 200 syllables on both tables with a 193,000-word personal
  dictionary (Xeon E5-2696 v4, busy machine), and near 3 ms with one word in 20 read two ways.
- `Typing::fix` finds the known syllable one edit away that scores best in context for a syllable
  the table does not know (`khogn` → `không`), with its margin over the runner-up and over keeping
  it, exactly as `research.typo` decides. `Run::fixing(Some(FIX_MARGIN))` makes a run fix a word
  when it ends, from the words before it, if the fix wins by the margin; fixing is off by default.
  `Run::undo_fix` takes the latest fix back and keeps the syllable as typed, also after the run
  ended; `Run::last_fix` says where that fix is, so a key can undo only the fix just made, and
  `Run::push_as_typed` takes a word that must stay as typed, such as one reopened by an undo and
  committed again; `Run::apply` refuses a change taken earlier that would alter such a word.
  Only words of plain letters in lowercase, capitals or with a capital first are fixed, and keep
  that case; a word the personal dictionary knows is never fixed, so learning an undone fix as
  typed keeps it as typed.
- `Typing::fix_nearby` and `Run::push_nearby` fix a syllable nothing knows to one of the words an
  input method found near the keys typed (`mguoifw` → `người`), which one plain-letter edit does
  not reach once Telex marks were typed. Each `Nearby` word has a cost, 1 for a slip made easily,
  and loses 2 points of score per unit; the fix is the word's best spelling and must win by the
  same margin, exactly as `research.telex_typo` decides. `Run::may_fix` says whether a syllable
  could be fixed, so the input method looks for nearby words only then. With Ngó Sen's core
  finding the words one slip away, at `FIX_MARGIN` it puts right 12.6% to 17.1% of mistyped Telex
  words (`Typing::fix` alone: 4.3% to 6.0%), is right 99.5% to 99.9% of the time and changes at
  most 0.006% of the words typed right. `Fix::word` is the form to show for either fix.
- `Run::fixing_again` decides a syllable `Run::push_nearby` left as typed once more when the word
  after it ends, with that word as context too, as `research.telex_typo --then` does. The fix then
  changes the word before the last, so it is for a field whose earlier words can change
  (`Reach::Run`). At `FIX_MARGIN` on unseen Wikipedia and forum text it puts right 30.6% and 30.1%
  of mistyped Telex words (17.1% and 14.4% without it) and is right 99.8% and 99.6% of the time.
  The setting counts when the word after ends, not when the syllable does, so it can be turned on
  for a field that shows its text only from its second word.
- `scripts/abuse.sh` builds an abuse binary with Ngó Sen's release profile (`panic = "abort"`) and
  again with overflow checks, and feeds it truncated and corrupt tables and personal files, odd text
  and calls in any order; CI runs it. A table cut short is an error unless the cut took only the
  padding after the last section, and then it restores exactly like the whole one.

### Changed

- A word pushed with `Run::push_either` is weighed on each key only while it is among the last four
  syllables, then keeps the reading decided when it leaves them, so its cost no longer grows with
  the run. It ends as weighing the whole run would in 99.9% of cases.
- Errors read "cannot read file" and "not a valid file", since they come from personal files too.
- The crate declares Rust 1.88 as its minimum, Ngó Sen's, and CI builds and tests on it.
- `Table::open` reads the whole table into memory instead of mapping it, so a table file written
  over during an update no longer changes, or crashes, a running program. The crate no longer
  depends on `memmap2`. Opening the small table takes about 12 ms more; memory once typing has
  touched it is the same (31 MB).
- `Choices::takes_raw` decides whether a raw reading replaces the interpreted one, and asks
  `SENSITIVE_CONFIDENCE` (0.9999) for crude words (`sex`, `ass`, `piss`, `tits`): on mixed text
  at 0.99 it removes the one `sẽ` → `sex` and fixes the same English words.
- `Personal` in the crate, `research.crosscheck` and `research.personal auto` weigh a learned n-gram
  min(3000, table total / tokens learned) times one from the corpora instead of a fixed 1000, so a
  dictionary of years of text no longer drowns the table: on the user's messages +0.35 to +0.48 points
  with up to a year learned, the same as the best fixed weight with more; +0.22 on chat. `WEIGHT` is
  replaced by `MAX_WEIGHT` and `Personal::weight`.
- The tables are trained with a technology-forum slice of FineWeb-2 (`research.fetch_fineweb
  tech`, 30 million words from tinhte.vn, voz.vn, viblo.asia and others): +0.31 points on chat with
  the personal dictionary for the small table, +0.53 for the large one, edited prose within 0.08.
  The forum corpus leaves those hosts out, so no page is counted twice; forum pages from FineWeb-2
  files 5 to 29 are not used, since they cost up to 0.95 points on wiki and nothing on chat.
- `research.personal --learn FILE`: learns the personal dictionary from one file and scores another,
  for a split by time instead of 5 folds.
- `research.prune --min-candidate N`: how often a spelling must be seen to be offered, for corpora
  large enough to bring more rare spellings than a table has word ids.
- Table format version 2: n-grams grouped by their first words, 6 bytes each plus 4 per bigram
  instead of 12, counts unchanged. Version 1 files are no longer read. The small table holds 65% more
  n-grams in the same 22.65 MB (+0.43 points on wiki, +0.57 on forum), and restore is faster (p99
  per syllable 0.63 ms against 1.50).
- `research.prune --bytes N`: keeps as many n-grams as fit in a file of that size.
- Restore, in `research.model` and the crate, charges more for backing off from a context whose
  continuations the table kept nearly whole: +0.21 on wiki and +0.27 on forum with the small
  weighted table. Opening a table takes one pass over its n-grams (about 50 ms for the small one).
- `Personal` in the crate and `research.crosscheck` weigh a learned n-gram 1000 times one from the
  corpora, up from 100: 0.66 to 0.71 points more on chat.
- `Personal` scores learned words the table lacks as the table's `<unk>`, so a personal dictionary
  learned from text with English or code words guesses the Vietnamese around them as well as
  `research.personal` does (#20).
- `research.personal` adds learned counts to a table file's total instead of recomputing it from the
  words the file keeps (#18).
- `docs/DATA_SOURCES.md`: OpenSubtitles counts may ship in released tables, with a link to
  opensubtitles.org and the OPUS citation (#17).
- `docs/PLAN.md`, `docs/TABLES.md`: the small table ships first; stupid backoff stays after measuring
  Kneser-Ney at the shipped sizes (#11).
- `docs/PLAN.md`: two shipped tables, 44 MB and 177 MB, chosen by the user (#9).
- `docs/PLAN.md`: mixed marked/unmarked input, both readings of a word, abbreviations kept as typed,
  new words in the personal dictionary, and what is taken from users (#5).

### Added

- `research.train --breaks` and `research.evaluate --breaks`: runs that go on across commas, digits
  and symbols, which become one `<p>` word. Not used for the shipped tables (+0.01 to +0.13 points at
  the small size).
- `research.prune`: builds a table that keeps the n-grams whose removal would change scores most, at a
  given number of n-grams: +0.59 points on wiki at the small table's size, +0.32 at the large one's.
- `research.coverage`: the share of words whose right spelling is among restore's candidates.
- `research.evaluate --backoff X` and `research.personal --backoff X`.
- `Personal` in the `timsen` crate: a personal dictionary that learns runs known to be right,
  including words the table lacks, and saves them as a text file; `Typing::with_personal` and
  `Personal::restore` use it (#18).
- `Typing::push` keeps a word typed with marks as typed, in either tone placement, and uses it as
  context; `Typing::push_either` chooses between an input method's reading of a word and its raw
  letters (#16).
- `Typing::choices`: up to three spellings for each of the last few words, best first, with a
  confidence for the first (#15).
- `Typing` in the `timsen` crate: the best spelling of a run after each syllable, with `pop` for
  backspace; `Table::restore` now goes through it (#14).
- `timsen` crate: maps a `.timsen` table and restores a run of unmarked syllables, keeping
  capitalization, in new or old tone placement; same output as `research.model` (#12).
- `research.crosscheck` and `research.fixture`: compare another implementation with the Python model
  run by run (#12).
- `research.table --min-plain N`: leaves rare words that restore as typed out of the table, which
  shrinks the small table from 44 MB to 22.6 MB; `research.personal` reads `.timsen` files (#11).
- `docs/TABLES.md`: accuracy of every measured table size, to help users choose between the two
  shipped tables (#10).
- `research.table`: writes a pruned model as a fixed binary table (`.timsen`) that can be mapped from
  disk without parsing; `research.evaluate` scores such a table directly (#8).
- `research.personal --min-tri/--min-bi`: the personal dictionary on top of a pruned table (#8).
- `docs/PLAN.md`: steps from the research code to a Rust library (#4).
- `research.train --order 4`: stupid-backoff 4-grams, kept for comparison with Kneser-Ney (#3).
- `research.kn_export` and `research.kn_model`: Kneser-Ney models estimated with KenLM, read from
  ARPA and scored with beam search (#2).
- `research.typing_sim`: accuracy when words are fixed as typed, and how often the model could ask
  instead of guessing (#1).
- Research code to train a syllable trigram model from Wikipedia, OpenSubtitles and FineWeb-2 and to
  measure diacritic restoration, context spell checking and a personal dictionary.

### Fixed

- `Personal`: a saved file reloads as it was saved. Words with spaces, tabs or control characters
  and the run markers `<s>`, `</s>` are no longer learned, since they broke the file; equal-scoring
  new spellings keep their order; counts saturate instead of overflowing, and `load` rejects counts
  above 2^40. One unmarked form keeps at most 256 spellings (#22).
- `Table::open` and `Table::from_bytes` return an `Error` for damaged files that could panic: section
  sizes that overflow, unmarked forms with no, repeated or too many spellings. `Table::word` is no
  longer public, since a wrong id panicked (#21).
