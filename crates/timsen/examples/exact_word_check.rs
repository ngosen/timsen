//! Shows how `Completer::exact_word_weight` separates a bare word from the marked words it covers,
//! checks that the exact weights of every form of a bare word add up to its `word_weight`, and times
//! it on the words of a test file.
//!
//! usage: cargo run --release --example exact_word_check TABLE TESTFILE
//! Part one: `word_weight` and `exact_word_weight` of `da`, `đa`, `đã` after `tôi` and of `ca`,
//! `cá`, `cả` after `khó khăn nhất`, and the sum over every form of `da` and `ca`. Part two:
//! `exact_word_weight` once for each word of TESTFILE (marked text in NFC; punctuation, line ends
//! and non-Latin words end a run), as marked, after the two words before; prints percentiles per
//! call.

use std::time::{Duration, Instant};

use timsen::{Completer, Table};

/// Whether a letter is Latin, as Vietnamese letters are: ASCII, Latin-1 to IPA, or Latin Extended
/// Additional.
fn is_latin(c: char) -> bool {
    c.is_ascii_alphabetic()
        || ('\u{c0}'..='\u{2af}').contains(&c)
        || ('\u{1e00}'..='\u{1eff}').contains(&c)
}

/// The runs of a text, in lower case: punctuation, line ends and words in another script end a
/// run, and punctuation ends a word.
fn runs(text: &str) -> Vec<Vec<String>> {
    let (mut runs, mut run, mut word) = (Vec::new(), Vec::new(), String::new());
    for c in text.chars().chain(std::iter::once('\n')) {
        if c.is_alphabetic() {
            word.extend(c.to_lowercase());
            continue;
        }
        if !word.is_empty() {
            if word.chars().all(is_latin) {
                run.push(std::mem::take(&mut word));
            } else {
                // A word in another script ends the run, so it is neither timed nor taken as context.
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

/// Every lowercase form a bare word covers: each letter as typed or with a hat, breve, horn or
/// stroke, and the word with no tone or one of five, put on its first vowel.
fn forms(bare: &str) -> Vec<String> {
    const GROUPS: [&str; 6] = [
        "aàáảãạăằắẳẵặâầấẩẫậ",
        "eèéẻẽẹêềếểễệ",
        "iìíỉĩị",
        "oòóỏõọôồốổỗộơờớởỡợ",
        "uùúủũụưừứửữự",
        "yỳýỷỹỵ",
    ];
    let group = |c: char| GROUPS.iter().find(|g| g.starts_with(c));
    let mut shaped = vec![Vec::<(char, usize)>::new()];
    for c in bare.chars() {
        let shapes: Vec<(char, usize)> = match group(c) {
            Some(g) => (0..g.chars().count() / 6).map(|s| (c, s)).collect(),
            None if c == 'd' => vec![('d', 0), ('đ', 0)],
            None => vec![(c, 0)],
        };
        shaped = (shaped.iter())
            .flat_map(|w| shapes.iter().map(move |&s| [w.clone(), vec![s]].concat()))
            .collect();
    }
    let mut out = Vec::new();
    for word in shaped {
        let first_vowel = word.iter().position(|&(c, _)| group(c).is_some());
        for tone in 0..6 {
            let spelled = word
                .iter()
                .enumerate()
                .map(|(i, &(c, shape))| match group(c) {
                    Some(g) => {
                        let t = if Some(i) == first_vowel { tone } else { 0 };
                        g.chars().nth(shape * 6 + t).unwrap()
                    }
                    None => c,
                });
            out.push(spelled.collect());
            if first_vowel.is_none() {
                break;
            }
        }
    }
    out
}

fn main() {
    let args: Vec<String> = std::env::args().collect();
    let [_, table, test] = args.as_slice() else {
        eprintln!("usage: exact_word_check TABLE TESTFILE");
        std::process::exit(2);
    };
    let t = Table::open(table).expect("cannot open table");
    let c = Completer::new(&t);
    for (context, bare, marked) in [
        (&["tôi"][..], "da", &["da", "đa", "đã"][..]),
        (&["khó", "khăn", "nhất"], "ca", &["ca", "cá", "cả"]),
    ] {
        let whole = c.word_weight(&t, None, context, bare);
        print!("after {context:?}: word_weight({bare}) {whole:.3e}");
        for m in marked {
            print!(
                "; exact({m}) {:.3e}",
                c.exact_word_weight(&t, None, context, m)
            );
        }
        let forms = forms(bare);
        let sum: f64 = (forms.iter())
            .map(|f| c.exact_word_weight(&t, None, context, f))
            .sum();
        println!(
            "; sum over {} forms {sum:.6e}, off by {:.1e} of word_weight",
            forms.len(),
            (sum - whole).abs() / whole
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
            std::hint::black_box(c.exact_word_weight(&t, None, &context, word));
            samples.push(start.elapsed());
        }
    }
    if samples.is_empty() {
        println!("exact_word_weight: no samples");
        return;
    }
    samples.sort();
    let at =
        |p: f64| samples[((samples.len() - 1) as f64 * p).round() as usize].as_secs_f64() * 1e3;
    println!(
        "exact_word_weight, table only: {} calls, p50 {:.4} p95 {:.4} p99 {:.4} max {:.4} ms",
        samples.len(),
        at(0.5),
        at(0.95),
        at(0.99),
        at(1.0)
    );
}
