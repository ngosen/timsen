//! Times `Run::clone` on a run of `MAX_RUN` syllables and on one of 20, with the table alone and
//! with a personal dictionary.
//!
//! usage: cargo run --release --example clone_cost TABLE TESTFILE LEARNED
//! TESTFILE: marked text; its syllables, unmarked, are pushed into the runs, each word ended as
//! Ngó Sen ends it, with fixing on. LEARNED: marked text learned into the personal dictionary.

use std::time::{Duration, Instant};

use timsen::{FIX_MARGIN, MAX_RUN, Personal, Reach, Run, Table, ToneStyle, Typing};

const CLONES: usize = 2_000;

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

/// A run of `len` syllables of `words`, each word ended as Ngó Sen ends it.
fn filled<'t>(typing: Typing<'t>, words: &[String], len: usize) -> Run<'t> {
    let mut run = Run::new(typing, 0.99).fixing(Some(FIX_MARGIN));
    for w in words.iter().cycle().take(len) {
        run.push(&unmarked(w));
        if let Some(c) = run.change(true, Reach::Run, ToneStyle::New) {
            // A change just taken is never stale.
            assert!(run.apply(&c));
        }
    }
    assert_eq!(run.shown().len(), len);
    run
}

fn time_clones(name: &str, run: &Run) {
    let mut samples: Vec<Duration> = Vec::with_capacity(CLONES);
    for _ in 0..CLONES {
        let start = Instant::now();
        let copy = run.clone();
        samples.push(start.elapsed());
        drop(std::hint::black_box(copy));
    }
    samples.sort();
    let at =
        |p: f64| samples[((samples.len() - 1) as f64 * p).round() as usize].as_secs_f64() * 1e3;
    println!(
        "{name}: {} clones, p50 {:.4} p95 {:.4} p99 {:.4} max {:.4} ms",
        samples.len(),
        at(0.5),
        at(0.95),
        at(0.99),
        at(1.0)
    );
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
    let ws: Vec<String> = words(&text)
        .into_iter()
        .filter(|w| unmarked(w).bytes().all(|b| b.is_ascii_lowercase()))
        .collect();
    for len in [MAX_RUN, 20] {
        time_clones(
            &format!("{len} syllables, table only"),
            &filled(Typing::new(&t), &ws, len),
        );
        time_clones(
            &format!("{len} syllables, with personal"),
            &filled(Typing::with_personal(&p), &ws, len),
        );
    }
}
