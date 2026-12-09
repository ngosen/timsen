//! Times `Completer::prefix_weight` as a touch keyboard would call it: for each letter of each word
//! of a test file, once for the letter meant and once for each of three keys next to it, after the
//! words before as the test file marks them, not as a keyboard would have restored them.
//!
//! usage: cargo run --release --example prefix_weight_latency TABLE TESTFILE LEARNED
//! TESTFILE: marked text in NFC; punctuation and line ends end a run. LEARNED: marked text learned into a
//! personal dictionary for the calls with one. Prints percentiles per call without and with the
//! personal dictionary, and per touch (four calls) at a word's first letter and at later ones, and
//! how often the letter meant weighs more than the other three, or ties the most.

use std::time::{Duration, Instant};

use timsen::{Completer, Personal, Table};

/// Three keys next to each letter on a QWERTY layout, as a touch near its edge may land: the keys
/// left and right in its row (two on one side at a row's end) and the one below (above, last row).
fn neighbours(c: char) -> [char; 3] {
    let rows = ["qwertyuiop", "asdfghjkl", "zxcvbnm"];
    let (r, i) = (rows.iter().enumerate())
        .find_map(|(r, row)| row.find(c).map(|i| (r, i)))
        .unwrap_or((0, 0));
    let row = rows[r].as_bytes();
    let (a, b) = match i {
        0 => (1, 2),
        i if i + 1 == row.len() => (i - 1, i - 2),
        i => (i - 1, i + 1),
    };
    let other = rows[if r + 1 < rows.len() { r + 1 } else { r - 1 }].as_bytes();
    [
        row[a] as char,
        row[b] as char,
        other[i.min(other.len() - 1)] as char,
    ]
}

/// The word in lower case without marks, as the keys of a word typed without marks.
fn unmarked(word: &str) -> String {
    let groups = [
        "aàáảãạăằắẳẵặâầấẩẫậ",
        "eèéẻẽẹêềếểễệ",
        "iìíỉĩị",
        "oòóỏõọôồốổỗộơờớởỡợ",
        "uùúủũụưừứửữự",
        "yỳýỷỹỵ",
        "dđ",
    ];
    (word.to_lowercase().chars())
        .map(|c| (groups.iter().find(|g| g.contains(c))).map_or(c, |g| g.chars().next().unwrap()))
        .collect()
}

fn percentiles(name: &str, samples: &mut [Duration]) {
    if samples.is_empty() {
        println!("{name}: no samples");
        return;
    }
    samples.sort();
    let at =
        |p: f64| samples[((samples.len() - 1) as f64 * p).round() as usize].as_secs_f64() * 1e3;
    println!(
        "{name}: {} samples, p50 {:.4} p95 {:.4} p99 {:.4} max {:.4} ms",
        samples.len(),
        at(0.5),
        at(0.95),
        at(0.99),
        at(1.0)
    );
}

/// The runs of a text, in lower case: punctuation, line ends and words whose keys are not ASCII
/// letters end a run.
fn runs(text: &str) -> Vec<Vec<String>> {
    let (mut runs, mut run, mut word) = (Vec::new(), Vec::new(), String::new());
    for c in text.chars().chain(std::iter::once('\n')) {
        if c.is_alphabetic() {
            word.extend(c.to_lowercase());
            continue;
        }
        if !word.is_empty() {
            if unmarked(&word).bytes().all(|b| b.is_ascii_lowercase()) {
                run.push(std::mem::take(&mut word));
            } else {
                // A word left out ends the run, so its neighbours are not taken as a pair.
                word.clear();
                if !run.is_empty() {
                    runs.push(std::mem::take(&mut run));
                }
            }
        }
        if (!c.is_whitespace() || c == '\n') && !run.is_empty() {
            runs.push(std::mem::take(&mut run));
        }
    }
    runs
}

/// Times each call for `tries` and returns the weights.
fn weigh(
    c: &Completer,
    t: &Table,
    p: Option<&Personal>,
    context: &[&str],
    tries: &[String],
    samples: &mut Vec<Duration>,
) -> Vec<f64> {
    tries
        .iter()
        .map(|typed| {
            let start = Instant::now();
            let w = c.prefix_weight(t, p, context, typed, typed);
            samples.push(start.elapsed());
            w
        })
        .collect()
}

fn main() {
    let args: Vec<String> = std::env::args().collect();
    let [_, table, test, learned] = args.as_slice() else {
        eprintln!("usage: prefix_weight_latency TABLE TESTFILE LEARNED");
        std::process::exit(2);
    };
    let t = Table::open(table).expect("cannot open table");
    let c = Completer::new(&t);
    let mut p = Personal::new(&t);
    let learned = std::fs::read_to_string(learned).expect("cannot read learned text");
    for run in runs(&learned) {
        let run: Vec<Option<&str>> = run.iter().map(|w| Some(w.as_str())).collect();
        p.learn(&run);
    }
    let text = std::fs::read_to_string(test).expect("cannot read test file");
    let (mut plain, mut personal) = (Vec::new(), Vec::new());
    let (mut first, mut later) = (Vec::new(), Vec::new());
    let (mut wins, mut ties, mut touches) = (0usize, 0usize, 0usize);
    for run in runs(&text) {
        for (k, word) in run.iter().enumerate() {
            let context: Vec<&str> = run[k.saturating_sub(2)..k]
                .iter()
                .map(String::as_str)
                .collect();
            let keys = unmarked(word);
            for (n, meant) in keys.char_indices() {
                let before = &keys[..n];
                let candidates = std::iter::once(meant).chain(neighbours(meant));
                let tries: Vec<String> = candidates.map(|c| format!("{before}{c}")).collect();
                // Alternate which goes first, so neither finds the table warmed by the other.
                let (weights, touch) = if touches % 2 == 0 {
                    let start = Instant::now();
                    let w = weigh(&c, &t, None, &context, &tries, &mut plain);
                    let touch = start.elapsed();
                    weigh(&c, &t, Some(&p), &context, &tries, &mut personal);
                    (w, touch)
                } else {
                    weigh(&c, &t, Some(&p), &context, &tries, &mut personal);
                    let start = Instant::now();
                    let w = weigh(&c, &t, None, &context, &tries, &mut plain);
                    (w, start.elapsed())
                };
                if n == 0 { &mut first } else { &mut later }.push(touch);
                touches += 1;
                let best = weights[1..].iter().copied().fold(0.0f64, f64::max);
                if weights[0] > best {
                    wins += 1;
                } else if weights[0] == best {
                    ties += 1;
                }
            }
        }
    }
    percentiles("call, table only", &mut plain);
    percentiles("call, with personal", &mut personal);
    percentiles("touch (4 calls) at a first letter, table only", &mut first);
    percentiles("touch (4 calls) at a later letter, table only", &mut later);
    let share = |n: usize| 100.0 * n as f64 / touches.max(1) as f64;
    println!(
        "letter meant, table only, of {touches} touches: weighs most {wins} ({:.1}%), ties the most {ties} ({:.1}%)",
        share(wins),
        share(ties)
    );
}
