//! Times `Run::clone` on runs of `MAX_RUN` syllables and of 20, from 100 places in a text, with the
//! table alone and with a personal dictionary: each clone alone, and four clones with their drops
//! as one sample, as a touch tries four keys.
//!
//! usage: cargo run --release --example clone_cost TABLE TESTFILE LEARNED
//! TESTFILE: marked text; its syllables, unmarked, are pushed into the runs, each word ended as
//! Ngó Sen ends it at a space and the run at a line's end, with fixing on. Runs of `MAX_RUN` span
//! many lines, as a stress test. LEARNED: marked text learned into the personal dictionary.

use std::time::{Duration, Instant};

use timsen::{FIX_MARGIN, MAX_RUN, Personal, Reach, Run, Table, ToneStyle, Typing};

const CLONES: usize = 2_000;
/// Places in the text the runs start from, so runs of one length differ in what they hold.
const WINDOWS: usize = 100;

/// The words of a text in lower case, split at anything but letters.
fn words(text: &str) -> Vec<String> {
    text.split(|c: char| !c.is_alphabetic())
        .filter(|w| !w.is_empty())
        .map(str::to_lowercase)
        .collect()
}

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
    word.chars()
        .map(|c| (groups.iter().find(|g| g.contains(c))).map_or(c, |g| g.chars().next().unwrap()))
        .collect()
}

/// A run of `len` syllables of `words` from `start` on, each word ended as Ngó Sen ends it at a
/// space, and the run at a line's end. A run longer than a line goes on into the next one, as a
/// stress test: Ngó Sen starts a new run there.
fn filled<'t>(typing: Typing<'t>, words: &[(String, bool)], start: usize, len: usize) -> Run<'t> {
    let mut run = Run::new(typing, 0.99).fixing(Some(FIX_MARGIN));
    for (w, last) in words.iter().cycle().skip(start).take(len) {
        run.push(&unmarked(w));
        if let Some(c) = run.change(*last, Reach::Run, ToneStyle::New) {
            // A change just taken is never stale.
            assert!(run.apply(&c));
        }
    }
    assert_eq!(run.shown().len(), len);
    run
}

fn report(name: &str, samples: &mut [Duration]) {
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

/// Times clones of runs from `WINDOWS` places in the text: each clone alone, and four in a row
/// with dropping them, as one touch.
fn time_clones<'t>(
    name: &str,
    typing: impl Fn() -> Typing<'t>,
    words: &[(String, bool)],
    len: usize,
) {
    let (mut one, mut four) = (Vec::new(), Vec::new());
    for w in 0..WINDOWS {
        let run = filled(typing(), words, w * words.len() / WINDOWS, len);
        // Each kind in its own loop, so a batch does not follow a clone of its own. Both are warm:
        // the run was just built.
        for _ in 0..CLONES / WINDOWS {
            let start = Instant::now();
            for _ in 0..4 {
                drop(std::hint::black_box(run.clone()));
            }
            four.push(start.elapsed());
        }
        for _ in 0..CLONES / WINDOWS {
            let start = Instant::now();
            let copy = run.clone();
            one.push(start.elapsed());
            drop(std::hint::black_box(copy));
        }
    }
    report(&format!("{name}, one clone"), &mut one);
    report(&format!("{name}, four clones and drops"), &mut four);
}

fn main() {
    let args: Vec<String> = std::env::args().collect();
    let [_, table, test, learned] = args.as_slice() else {
        eprintln!("usage: clone_cost TABLE TESTFILE LEARNED");
        std::process::exit(2);
    };
    let t = Table::open(table).expect("cannot open table");
    let mut p = Personal::new(&t);
    let learned = std::fs::read_to_string(learned).expect("cannot read learned text");
    for line in learned.lines() {
        let line = words(line);
        p.learn(&line.iter().map(|w| Some(w.as_str())).collect::<Vec<_>>());
    }
    let text = std::fs::read_to_string(test).expect("cannot read test file");
    // Each word with whether it ends its line.
    let mut ws: Vec<(String, bool)> = Vec::new();
    for line in text.lines() {
        let line: Vec<String> = words(line)
            .into_iter()
            .filter(|w| unmarked(w).bytes().all(|b| b.is_ascii_lowercase()))
            .collect();
        let n = line.len();
        ws.extend(line.into_iter().enumerate().map(|(i, w)| (w, i + 1 == n)));
    }
    for len in [MAX_RUN, 20] {
        let name = format!("{len} syllables");
        time_clones(&format!("{name}, table only"), || Typing::new(&t), &ws, len);
        time_clones(
            &format!("{name}, with personal"),
            || Typing::with_personal(&p),
            &ws,
            len,
        );
    }
}
