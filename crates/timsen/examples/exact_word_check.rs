//! Shows how `Completer::exact_word_weight` separates a bare word from the marked words it covers,
//! checks that the exact weights of every form of a bare word add up to its `word_weight`, and times
//! both on the words of a test file.
//!
//! usage: cargo run --release --example exact_word_check TABLE TESTFILE
//! Part one: `word_weight` and `exact_word_weight` of `da`, `đa`, `đã` after `tôi` and of `ca`,
//! `cá`, `cả` after `khó khăn nhất`, and the sum over every form of `da` and `ca`. Part two:
//! `exact_word_weight` and `word_weight`, each in its own replay, twice in turned order, once for
//! each word of TESTFILE (marked text in NFC; punctuation, line ends and non-Latin words end a
//! run), as marked, after the two words before; prints percentiles per call.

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

/// Every lowercase form a bare word covers, one per letter shape and tone sequence: each letter as
/// typed or with a hat, breve, horn or stroke, and each vowel with no tone or one of five.
fn forms(bare: &str) -> Vec<String> {
    const GROUPS: [&str; 6] = [
        "aàáảãạăằắẳẵặâầấẩẫậ",
        "eèéẻẽẹêềếểễệ",
        "iìíỉĩị",
        "oòóỏõọôồốổỗộơờớởỡợ",
        "uùúủũụưừứửữự",
        "yỳýỷỹỵ",
    ];
    type Form = (String, Vec<usize>, Vec<usize>);
    let mut words: Vec<Form> = vec![(String::new(), Vec::new(), Vec::new())];
    for c in bare.chars() {
        // Each choice: the letter, its shape, its tone.
        let choices: Vec<(char, usize, usize)> = match GROUPS.iter().find(|g| g.starts_with(c)) {
            Some(g) => (g.chars().enumerate())
                .map(|(i, l)| (l, i / 6, i % 6))
                .collect(),
            None if c == 'd' => vec![('d', 0, 0), ('đ', 1, 0)],
            None => vec![(c, 0, 0)],
        };
        words = (words.iter())
            .flat_map(|(w, shapes, tones)| {
                choices.iter().map(move |&(l, shape, tone)| {
                    let mut tones = tones.clone();
                    if tone > 0 {
                        tones.push(tone);
                    }
                    (
                        format!("{w}{l}"),
                        [shapes.clone(), vec![shape]].concat(),
                        tones,
                    )
                })
            })
            .collect();
    }
    // Forms with the same shapes and tones in the same order are one word, wherever the tones sit.
    let mut seen = std::collections::HashSet::new();
    (words.into_iter())
        .filter(|(_, shapes, tones)| seen.insert((shapes.clone(), tones.clone())))
        .map(|(w, _, _)| w)
        .collect()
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
        // Relative to the weight when there is one; both are 0 on a table without the word.
        let off = (sum - whole).abs() / if whole > 0.0 { whole } else { 1.0 };
        println!(
            "; sum over {} forms {sum:.6e}, off by {off:.1e} of word_weight",
            forms.len()
        );
    }
    let text = std::fs::read_to_string(test).expect("cannot read test file");
    // The same calls for each, one function per replay so neither finds the other's lookups warm;
    // two rounds in turned order.
    let runs = runs(&text);
    let calls: Vec<(Vec<&str>, &str)> = (runs.iter())
        .flat_map(|run| {
            (0..run.len()).map(move |k| {
                let context = run[k.saturating_sub(2)..k].iter().map(String::as_str);
                (context.collect(), run[k].as_str())
            })
        })
        .collect();
    let replay = |exactly: bool, samples: &mut Vec<Duration>| {
        for (context, word) in &calls {
            let start = Instant::now();
            if exactly {
                std::hint::black_box(c.exact_word_weight(&t, None, context, word));
            } else {
                std::hint::black_box(c.word_weight(&t, None, context, word));
            }
            samples.push(start.elapsed());
        }
    };
    let (mut exact, mut whole): (Vec<Duration>, Vec<Duration>) = (Vec::new(), Vec::new());
    replay(true, &mut exact);
    replay(false, &mut whole);
    replay(false, &mut whole);
    replay(true, &mut exact);
    report("exact_word_weight", &mut exact);
    report("word_weight", &mut whole);
}

fn report(name: &str, samples: &mut [Duration]) {
    if samples.is_empty() {
        println!("{name}: no samples");
        return;
    }
    samples.sort();
    let at =
        |p: f64| samples[((samples.len() - 1) as f64 * p).round() as usize].as_secs_f64() * 1e3;
    println!(
        "{name}, table only: {} calls, p50 {:.4} p95 {:.4} p99 {:.4} max {:.4} ms",
        samples.len(),
        at(0.5),
        at(0.95),
        at(0.99),
        at(1.0)
    );
}
