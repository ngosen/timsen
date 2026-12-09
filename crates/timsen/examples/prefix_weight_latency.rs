//! Times `Completer::prefix_weight` as a touch keyboard would call it: for each letter of each word
//! of a test file, once for the letter meant and once for each of three keys next to it, after the
//! words before, as restored.
//!
//! usage: cargo run --release --example prefix_weight_latency TABLE TESTFILE LEARNED
//! TESTFILE: marked text, one run per line. LEARNED: marked text learned into a personal dictionary
//! for the calls with one. Prints percentiles per call without and with the personal dictionary,
//! and per touch (four calls) at a word's first letter and at later ones, and how often the letter
//! meant weighs most of the four.

use std::time::{Duration, Instant};

use timsen::{Completer, Personal, Table};

/// Three keys next to each letter on a QWERTY layout, as a touch near its edge may land.
fn neighbours(c: char) -> [char; 3] {
    let rows = ["qwertyuiop", "asdfghjkl", "zxcvbnm"];
    let (r, i) = (rows.iter().enumerate())
        .find_map(|(r, row)| row.find(c).map(|i| (r, i)))
        .unwrap_or((0, 0));
    let at = |r: usize, i: usize| rows[r].as_bytes()[i.min(rows[r].len() - 1)] as char;
    let left = if i > 0 { at(r, i - 1) } else { at(r, i + 1) };
    let right = if i + 1 < rows[r].len() {
        at(r, i + 1)
    } else {
        at(r, i - 1)
    };
    let other = if r + 1 < rows.len() {
        at(r + 1, i)
    } else {
        at(r - 1, i)
    };
    [left, right, other]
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

fn words(line: &str) -> Vec<String> {
    (line.split_whitespace())
        .map(|w| w.chars().filter(|c| c.is_alphabetic()).collect::<String>())
        .filter(|w| !w.is_empty() && unmarked(w).bytes().all(|b| b.is_ascii_lowercase()))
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
    for line in learned.lines() {
        let run: Vec<String> = words(line).iter().map(|w| w.to_lowercase()).collect();
        let run: Vec<Option<&str>> = run.iter().map(|w| Some(w.as_str())).collect();
        p.learn(&run);
    }
    let text = std::fs::read_to_string(test).expect("cannot read test file");
    let (mut plain, mut personal) = (Vec::new(), Vec::new());
    let (mut first, mut later) = (Vec::new(), Vec::new());
    let (mut meant_first, mut touch_count) = (0usize, 0usize);
    for line in text.lines() {
        let line = words(line);
        for (k, word) in line.iter().enumerate() {
            let context: Vec<&str> = line[k.saturating_sub(2)..k]
                .iter()
                .map(String::as_str)
                .collect();
            let keys = unmarked(word);
            for (n, meant) in keys.char_indices() {
                let before = &keys[..n];
                let candidates = std::iter::once(meant).chain(neighbours(meant));
                let tries: Vec<String> = candidates.map(|c| format!("{before}{c}")).collect();
                let touch = Instant::now();
                let mut weights = Vec::new();
                for typed in &tries {
                    let start = Instant::now();
                    weights.push(c.prefix_weight(&t, None, &context, typed, typed));
                    plain.push(start.elapsed());
                }
                let at = if n == 0 { &mut first } else { &mut later };
                at.push(touch.elapsed());
                for typed in &tries {
                    let start = Instant::now();
                    std::hint::black_box(c.prefix_weight(&t, Some(&p), &context, typed, typed));
                    personal.push(start.elapsed());
                }
                touch_count += 1;
                if weights[1..].iter().all(|&w| weights[0] >= w) {
                    meant_first += 1;
                }
            }
        }
    }
    percentiles("call, table only", &mut plain);
    percentiles("call, with personal", &mut personal);
    percentiles("touch (4 calls) at a first letter, table only", &mut first);
    percentiles("touch (4 calls) at a later letter, table only", &mut later);
    println!(
        "letter meant weighs most of the four: {meant_first} of {touch_count} touches ({:.1}%)",
        100.0 * meant_first as f64 / touch_count as f64
    );
}
