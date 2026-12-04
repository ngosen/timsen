//! Marks for a run the user selected, typed with some marks or none; see [`Table::restore_selection`].

use super::Typing;
use crate::table::UNK;
use crate::{Personal, Table, ToneStyle, tone};

/// What keeping a word as typed is worth, in nats: a plain word in a run at least half marked (in a
/// run with fewer marks a plain word says nothing), a marked word that only gains marks, and one whose
/// typed marks would change.
const PLAIN: f64 = 4.0;
const ADD: f64 = 4.0;
const CHANGE: f64 = 10.0;
/// Spellings that drop a typed letter mark stay in the lattice, so the word still gives its
/// neighbours context, but never win.
const DROPPED: f64 = -1e6;

/// How sure the model must be of a word to change it without asking: the share of the probability
/// its best spelling holds.
pub const SURE_CONFIDENCE: f64 = 0.98;

/// One word of a selected run, as [`Table::restore_selection`] leaves it.
#[derive(Clone, Debug, PartialEq)]
pub struct Selected {
    /// What to write at once: the best spelling, or the word as typed when the best one would change
    /// or drop a mark the user typed.
    pub shown: String,
    pub best: String,
    /// Whether `shown` may stay without asking the user.
    pub sure: bool,
    /// At most three spellings to offer, best first, the word as typed among them.
    pub choices: Vec<String>,
    /// The share of the probability the best spelling holds, each spelling scored by its best path.
    pub confidence: f64,
}

impl Table {
    /// Marks for a run the user selected and typed with some marks or none, such as the words between
    /// two punctuation marks. A letter mark the user typed (đ, â, ơ...) is never dropped. A word is
    /// `sure` when its best spelling holds at least [`SURE_CONFIDENCE`] and only adds marks; a typed
    /// mark is never changed without asking. Words the table does not know stay as typed. Picks the
    /// same as `research.selection`, which lowercases its input and reads no extras file.
    pub fn restore_selection(&self, run: &[&str], style: ToneStyle) -> Vec<Selected> {
        select(Typing::new(self), run, style)
    }
}

impl Personal<'_> {
    /// [`Table::restore_selection`] with the learned counts on top of the table's.
    pub fn restore_selection(&self, run: &[&str], style: ToneStyle) -> Vec<Selected> {
        select(Typing::with_personal(self), run, style)
    }
}

/// A word's tone and its letters without it.
type Shape = (u8, String);

fn is_marked(word: &str) -> bool {
    tone::strip(word) != word
}

/// Whether `letters` keeps every letter mark of `typed`, adding marks at most.
fn keeps_letters(typed: &str, letters: &str) -> bool {
    typed.chars().count() == letters.chars().count()
        && (typed.chars().zip(letters.chars()))
            .all(|(x, y)| x == y || tone::strip(&y.to_string()) == x.to_string())
}

/// Whether `word` is `typed` with marks added and none changed or dropped.
fn only_adds(typed: &Shape, word: &Shape) -> bool {
    (typed.0 == 0 || typed.0 == word.0) && keeps_letters(&typed.1, &word.1)
}

fn select(mut typing: Typing<'_>, run: &[&str], style: ToneStyle) -> Vec<Selected> {
    let lower: Vec<String> = run.iter().map(|w| w.to_lowercase()).collect();
    let typed: Vec<Shape> = lower.iter().map(|w| tone::split_tone(w)).collect();
    let marked = lower.iter().filter(|w| is_marked(w)).count();
    let plain_bonus = if 2 * marked >= run.len() { PLAIN } else { 0.0 };
    let mut shapes = Vec::with_capacity(run.len());
    let mut as_typed = Vec::with_capacity(run.len());
    for (i, word) in run.iter().enumerate() {
        let plain = tone::strip(&lower[i]);
        let o = typing.src.options(&plain).unwrap_or_else(|| vec![UNK]);
        let own: Vec<Shape> = (o.iter())
            .map(|&id| {
                tone::split_tone(if id == UNK {
                    &plain
                } else {
                    typing.src.word(id)
                })
            })
            .collect();
        let keeps: Vec<bool> = own
            .iter()
            .map(|s| keeps_letters(&typed[i].1, &s.1))
            .collect();
        // With nothing to choose from, the word is kept as typed and its candidates only give context.
        let unknown = (o.len() == 1 && o[0] == UNK) || !keeps.contains(&true);
        let bonus = (own.iter().zip(&keeps))
            .map(|(s, &keep)| match () {
                _ if unknown || *s == typed[i] => 0.0,
                _ if !keep => DROPPED,
                _ if !is_marked(&lower[i]) => -plain_bonus,
                _ if only_adds(&typed[i], s) => -ADD,
                _ => -CHANGE,
            })
            .collect();
        typing.push_weighed(word, o, bonus);
        shapes.push(own);
        as_typed.push(unknown);
    }
    let path = typing.best_path(true);
    let marginals = typing.max_marginals(0, true);
    (marginals.iter().enumerate())
        .map(|(i, mm)| {
            let spelled = |k: usize| -> (Shape, String) {
                if as_typed[i] {
                    (typed[i].clone(), run[i].to_string())
                } else {
                    (shapes[i][k].clone(), typing.spell_one(i, k, style))
                }
            };
            let (best_shape, best) = spelled(path[i]);
            let mut order: Vec<usize> = (0..mm.len()).collect();
            // Scores apart only by rounding are a tie, which table order breaks, as in research.selection.
            let key: Vec<f64> = mm.iter().map(|m| (m * 1e9).round_ties_even()).collect();
            order.sort_by(|&x, &y| key[y].total_cmp(&key[x]));
            let top = mm[order[0]];
            let confidence = 1.0 / mm.iter().map(|&m| (m - top).exp()).sum::<f64>();
            let adds = only_adds(&typed[i], &best_shape);
            let mut ranked: Vec<(Shape, String)> = Vec::new();
            for s in order.iter().map(|&k| spelled(k)) {
                if !ranked.iter().any(|r| r.0 == s.0) {
                    ranked.push(s);
                }
            }
            if ranked.iter().take(3).any(|r| r.0 == typed[i]) {
                ranked.truncate(3);
            } else {
                ranked.truncate(2);
                ranked.push((typed[i].clone(), run[i].to_string()));
            }
            Selected {
                shown: if adds {
                    best.clone()
                } else {
                    run[i].to_string()
                },
                best,
                sure: adds && confidence >= SURE_CONFIDENCE,
                choices: ranked.into_iter().map(|r| r.1).collect(),
                confidence,
            }
        })
        .collect()
}

#[cfg(test)]
mod tests {
    use super::*;

    fn table() -> Table {
        let path = concat!(env!("CARGO_MANIFEST_DIR"), "/tests/fixtures/tiny.timsen");
        Table::open(path).unwrap()
    }

    #[test]
    fn a_plain_run_takes_the_marks_restore_gives() {
        let t = table();
        let run = ["toi", "da", "go", "phim"];
        let picked: Vec<String> = (t.restore_selection(&run, ToneStyle::New).into_iter())
            .map(|s| s.best)
            .collect();
        assert_eq!(picked, t.restore(&run, ToneStyle::New));
    }

    #[test]
    fn a_mistyped_tone_is_asked_about_and_kept_until_then() {
        // Pinned on the same run in tests/test_selection.py.
        let picks = table().restore_selection(&["tôi", "da", "gỏ", "phim"], ToneStyle::New);
        let shown: Vec<&str> = picks.iter().map(|p| p.shown.as_str()).collect();
        assert_eq!(shown, ["tôi", "da", "gỏ", "phím"]);
        let sure: Vec<bool> = picks.iter().map(|p| p.sure).collect();
        assert_eq!(sure, [true, true, false, true]);
        assert_eq!(picks[2].choices, ["gõ", "gỗ", "gỏ"]);
    }

    #[test]
    fn a_typed_letter_mark_is_never_dropped() {
        let t = table();
        for s in t.restore_selection(&["tôi", "đa", "go"], ToneStyle::New) {
            for word in [&s.shown, &s.best] {
                assert!(!word.is_empty());
            }
        }
        let picked = t.restore_selection(&["đa"], ToneStyle::New);
        assert!(picked[0].best.starts_with('đ'));
        assert!(picked[0].choices.iter().all(|c| c.starts_with('đ')));
    }

    #[test]
    fn the_word_as_typed_is_always_offered() {
        let t = table();
        for run in [
            &["toi", "da", "go", "phim"][..],
            &["tối", "đà"],
            &["xyz", "da"],
        ] {
            for (s, word) in t.restore_selection(run, ToneStyle::New).iter().zip(run) {
                assert!(s.choices.len() <= 3);
                assert!(
                    s.choices.iter().any(|c| c == word),
                    "{word}: {:?}",
                    s.choices
                );
            }
        }
    }

    #[test]
    fn a_typed_tone_is_never_changed_without_asking() {
        let t = table();
        for s in t.restore_selection(&["tối", "đá", "gỏ", "phím"], ToneStyle::New) {
            let (typed_tone, _) = tone::split_tone(&s.shown);
            assert!(typed_tone != 0, "{:?}", s);
        }
    }

    #[test]
    fn an_unknown_word_stays_as_typed() {
        let t = table();
        let picked = t.restore_selection(&["Xyz", "da"], ToneStyle::New);
        assert_eq!(picked[0].shown, "Xyz");
        assert_eq!(picked[0].best, "Xyz");
        assert!(picked[0].sure);
    }
}
