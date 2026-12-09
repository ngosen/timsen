//! Shows how `Completer::word_weight` changes the weight of a tone key pressed mid-word, and times
//! it on the words of a test file.
//!
//! usage: cargo run --release --example word_weight_check TABLE TESTFILE
//! Part one: after `ki`, the tone key `s` scored as `prefix_weight("kí", "kis")` and as
//! `word_weight("kí") + prefix_weight("kis", "kis")`, against `a` scored as
//! `prefix_weight("kia", "kia")`, after a few contexts. Part two: `word_weight` once for each word
//! of TESTFILE (marked text in NFC; anything but letters and spaces ends a run), as marked, after
//! the two words before; prints percentiles per call.

use std::time::{Duration, Instant};

use timsen::{Completer, Table};

fn runs(text: &str) -> Vec<Vec<String>> {
    let mut runs = Vec::new();
    for line in text.lines() {
        let mut run: Vec<String> = Vec::new();
        for token in line.split_whitespace() {
            let word: String = token.chars().filter(|c| c.is_alphabetic()).collect();
            if !word.is_empty() {
                run.push(word.to_lowercase());
            }
            // A word with anything but letters ends its run after it.
            if word.chars().count() != token.chars().count() && !run.is_empty() {
                runs.push(std::mem::take(&mut run));
            }
        }
        if !run.is_empty() {
            runs.push(run);
        }
    }
    runs
}

fn main() {
    let args: Vec<String> = std::env::args().collect();
    let [_, table, test] = args.as_slice() else {
        eprintln!("usage: word_weight_check TABLE TESTFILE");
        std::process::exit(2);
    };
    let t = Table::open(table).expect("cannot open table");
    let c = Completer::new(&t);
    for context in [&[][..], &["cái"], &["người"], &["anh"], &["nhìn"]] {
        let before = c.prefix_weight(&t, None, context, "kí", "kis");
        let after = c.word_weight(&t, None, context, "kí")
            + c.prefix_weight(&t, None, context, "kis", "kis");
        let a = c.prefix_weight(&t, None, context, "kia", "kia");
        let wins = |s: f64| if s > a { "s" } else { "a" };
        println!(
            "after {context:?}: s before {before:.3e}, after {after:.3e}; a {a:.3e}; wins before {}, after {}",
            wins(before),
            wins(after)
        );
    }
    let text = std::fs::read_to_string(test).expect("cannot read test file");
    let mut samples: Vec<Duration> = Vec::new();
    for run in runs(&text) {
        for (k, word) in run.iter().enumerate() {
            let context: Vec<&str> = run[k.saturating_sub(2)..k]
                .iter()
                .map(String::as_str)
                .collect();
            let start = Instant::now();
            std::hint::black_box(c.word_weight(&t, None, &context, word));
            samples.push(start.elapsed());
        }
    }
    if samples.is_empty() {
        println!("word_weight: no samples");
        return;
    }
    samples.sort();
    let at =
        |p: f64| samples[((samples.len() - 1) as f64 * p).round() as usize].as_secs_f64() * 1e3;
    println!(
        "word_weight, table only: {} calls, p50 {:.4} p95 {:.4} p99 {:.4} max {:.4} ms",
        samples.len(),
        at(0.5),
        at(0.95),
        at(0.99),
        at(1.0)
    );
}
