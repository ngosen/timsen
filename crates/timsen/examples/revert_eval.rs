//! What a key that puts every changed word of the run back as typed would do, when the user types
//! with marks but forgets some.
//!
//! usage: cargo run --release --example revert_eval TABLE RUNS TRUTH
//! RUNS and TRUTH come from `research.crosscheck`. Each run is typed as written, except that each
//! word with marks is typed without them at a rate of 0, 2% or 5% (forgotten marks). After the last
//! word, with the run still open, each word shown other than written is scored: changed from what
//! was typed and typed as meant (put back right), changed from a word typed without its marks (the
//! written word second or third among its spellings, or not among them), or left as typed without
//! its marks. For runs with a changed word shown wrong, putting changed words back is scored too,
//! four ways: every changed word, those among the last 3 words, and those guessed with a confidence
//! under 0.9 or under 0.99: whether the run is then right, breaks a word shown right, or leaves a
//! word wrong.

use timsen::{Table, ToneStyle, Typing};

const FORGOTTEN: [f64; 3] = [0.0, 0.02, 0.05];
const WAYS: [&str; 4] = [
    "every changed word",
    "the last 3",
    "confidence under 0.9",
    "confidence under 0.99",
];

fn read_runs(path: &str) -> std::io::Result<Vec<Vec<String>>> {
    let text = std::fs::read_to_string(path)?;
    Ok(text
        .lines()
        .map(|l| l.split(' ').map(str::to_string).collect())
        .collect())
}

/// The same draw for the same word on every run of the example.
fn draw(run: usize, word: usize) -> f64 {
    let mut z = (run as u64) << 20 ^ word as u64 ^ 0x9e37_79b9_7f4a_7c15;
    z = (z ^ (z >> 30)).wrapping_mul(0xbf58_476d_1ce4_e5b9);
    z = (z ^ (z >> 27)).wrapping_mul(0x94d0_49bb_1331_11eb);
    z ^= z >> 31;
    (z >> 11) as f64 / (1u64 << 53) as f64
}

#[derive(Default)]
struct Tally {
    words: usize,
    forgotten: usize,
    changed: usize,
    changed_right: usize,
    /// Changed words shown wrong: typed as meant, or typed without their marks with the written
    /// word second, third, or not among its spellings.
    as_typed: usize,
    second: usize,
    third: usize,
    absent: usize,
    /// Words typed without their marks and shown so.
    left_plain: usize,
    runs_wrong: usize,
    /// Per way of putting back, runs with a changed word shown wrong where that leaves the run
    /// right, breaks a word shown right (and how many), leaves a word wrong.
    clean: [usize; 4],
    breaks: [usize; 4],
    broken: [usize; 4],
    leaves: [usize; 4],
}

impl Tally {
    fn add(&mut self, table: &Table, plain: &[String], truth: &[String], run: usize, rate: f64) {
        let typed: Vec<&String> = (0..truth.len())
            .map(|j| {
                let marked = truth[j] != plain[j];
                if marked && draw(run, j) < rate {
                    &plain[j]
                } else {
                    &truth[j]
                }
            })
            .collect();
        let mut typing = Typing::new(table);
        for word in &typed {
            typing.push(word);
        }
        let shown = typing.guess(ToneStyle::New);
        let n = typed.len();
        let mut wrong_changed = 0;
        for j in 0..n {
            self.words += 1;
            let forgot = *typed[j] != truth[j];
            self.forgotten += usize::from(forgot);
            let changed = shown[j] != *typed[j];
            self.changed += usize::from(changed);
            if shown[j] == truth[j] {
                self.changed_right += usize::from(changed);
                continue;
            }
            if !changed {
                self.left_plain += 1;
                continue;
            }
            wrong_changed += 1;
            if !forgot {
                self.as_typed += 1;
                continue;
            }
            let spellings = &typing.choices(n - j, false, ToneStyle::New)[0].spellings;
            match spellings.iter().position(|s| *s == truth[j]) {
                Some(1) => self.second += 1,
                Some(2) => self.third += 1,
                _ => self.absent += 1,
            }
        }
        if wrong_changed == 0 {
            return;
        }
        self.runs_wrong += 1;
        let sure: Vec<f64> = (typing.choices(n, false, ToneStyle::New).iter())
            .map(|c| c.confidence)
            .collect();
        for (w, _) in WAYS.iter().enumerate() {
            let back = |j: usize| {
                shown[j] != *typed[j]
                    && match w {
                        0 => true,
                        1 => j + 3 >= n,
                        2 => sure[j] < 0.9,
                        _ => sure[j] < 0.99,
                    }
            };
            let broken = (0..n).filter(|&j| back(j) && shown[j] == truth[j]).count();
            let after = |j: usize| if back(j) { typed[j] } else { &shown[j] };
            let wrong = (0..n).any(|j| *after(j) != truth[j]);
            self.broken[w] += broken;
            self.breaks[w] += usize::from(broken > 0);
            self.leaves[w] += usize::from(wrong);
            self.clean[w] += usize::from(!wrong);
        }
    }

    fn print(&self, rate: f64) {
        let pct = |n: usize, d: usize| 100.0 * n as f64 / d.max(1) as f64;
        let wrong = self.as_typed + self.second + self.third + self.absent;
        println!(
            "forgotten {:.0}%: {} words, {:.2}% forgotten, {:.2}% changed ({:.2}% right), {:.3}% changed wrong ({wrong}), {:.3}% left without marks",
            rate * 100.0,
            self.words,
            pct(self.forgotten, self.words),
            pct(self.changed, self.words),
            pct(self.changed_right, self.words),
            pct(wrong, self.words),
            pct(self.left_plain, self.words),
        );
        println!(
            "  of changed wrong: as typed right {:.1}%, written word second {:.1}%, third {:.1}%, not among them {:.1}%",
            pct(self.as_typed, wrong),
            pct(self.second, wrong),
            pct(self.third, wrong),
            pct(self.absent, wrong),
        );
        for (w, way) in WAYS.iter().enumerate() {
            println!(
                "  putting back {way}, of {} runs: all right {:.1}%, breaks a right word {:.1}% ({} words), leaves a word wrong {:.1}%",
                self.runs_wrong,
                pct(self.clean[w], self.runs_wrong),
                pct(self.breaks[w], self.runs_wrong),
                self.broken[w],
                pct(self.leaves[w], self.runs_wrong),
            );
        }
    }
}

fn main() -> Result<(), Box<dyn std::error::Error>> {
    let args: Vec<String> = std::env::args().skip(1).collect();
    let [table, runs, truth] = &args[..] else {
        return Err("usage: revert_eval TABLE RUNS TRUTH".into());
    };
    let table = Table::open(table)?;
    let (runs, truth) = (read_runs(runs)?, read_runs(truth)?);
    for rate in FORGOTTEN {
        let mut tally = Tally::default();
        for (k, (run, truth)) in runs.iter().zip(&truth).enumerate() {
            tally.add(&table, run, truth, k, rate);
        }
        tally.print(rate);
    }
    Ok(())
}
