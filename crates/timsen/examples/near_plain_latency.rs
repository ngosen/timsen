//! Times `Table::near_plain` as a desktop input method would call it after Space on a word nothing
//! knows: each place may take any key around the one typed on a QWERTY keyboard.
//!
//! usage: cargo run --release --example near_plain_latency TABLE TESTFILE LONGFILE
//!
//! Three sets, each timed per call: every word of TESTFILE without marks, with one to three of its
//! letters (never more than it has) turned into a key beside them, at `max_subs` 3; the same at the
//! Laban limit (2, 3 from 7 letters, never above (letters - 1) / 2); and 9 letters at `max_subs`
//! 3: the words of LONGFILE that long, slipped in three places, then random letters up to 4,000. Prints percentiles and how many
//! forms the calls found.

use std::time::{Duration, Instant};

use timsen::Table;

const ROWS: [&str; 3] = ["qwertyuiop", "asdfghjkl", "zxcvbnm"];

/// The keys around `c`: beside it in its row, and the two touching it in the rows above and below.
fn around(c: char) -> Vec<(char, f64)> {
    let Some((r, i)) = (ROWS.iter().enumerate()).find_map(|(r, row)| row.find(c).map(|i| (r, i)))
    else {
        return Vec::new();
    };
    let mut keys = Vec::new();
    let mut add = |row: usize, at: isize| {
        let row = ROWS[row].as_bytes();
        if at >= 0 && (at as usize) < row.len() {
            keys.push((row[at as usize] as char, 1.0));
        }
    };
    let i = i as isize;
    add(r, i - 1);
    add(r, i + 1);
    if r > 0 {
        add(r - 1, i);
        add(r - 1, i + 1);
    }
    if r + 1 < ROWS.len() {
        add(r + 1, i - 1);
        add(r + 1, i);
    }
    keys
}

/// The word in lower case without marks.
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

/// A fixed pseudo-random sequence, so every run times the same calls.
struct Lcg(u64);

impl Lcg {
    fn below(&mut self, n: usize) -> usize {
        self.0 = self
            .0
            .wrapping_mul(6364136223846793005)
            .wrapping_add(1442695040888963407);
        ((self.0 >> 33) as usize) % n
    }
}

/// `letters` with `k` places turned into a key around them.
fn slip(letters: &[char], k: usize, rng: &mut Lcg) -> Vec<char> {
    let mut out = letters.to_vec();
    let mut places: Vec<usize> = (0..out.len()).collect();
    for _ in 0..k.min(out.len()) {
        let at = places.swap_remove(rng.below(places.len()));
        let keys = around(out[at]);
        if !keys.is_empty() {
            out[at] = keys[rng.below(keys.len())].0;
        }
    }
    out
}

fn laban_limit(n: usize) -> usize {
    let most = if n >= 7 { 3 } else { 2 };
    most.min(n.saturating_sub(1) / 2)
}

fn time(table: &Table, name: &str, calls: &[(Vec<char>, usize)]) {
    let mut samples = Vec::with_capacity(calls.len());
    let mut found = 0;
    for (letters, max_subs) in calls {
        let alts: Vec<Vec<(char, f64)>> = letters.iter().map(|&c| around(c)).collect();
        let start = Instant::now();
        let near = table.near_plain(letters, &alts, *max_subs);
        samples.push(start.elapsed());
        found += near.len();
    }
    report(name, &mut samples, found);
}

fn report(name: &str, samples: &mut [Duration], found: usize) {
    samples.sort();
    let at =
        |p: f64| samples[((samples.len() - 1) as f64 * p).round() as usize].as_secs_f64() * 1e3;
    println!(
        "{name}: {} calls, {found} forms; p50 {:.4} p95 {:.4} p99 {:.4} max {:.4} ms",
        samples.len(),
        at(0.5),
        at(0.95),
        at(0.99),
        at(1.0)
    );
}

fn main() {
    let args: Vec<String> = std::env::args().collect();
    let [_, table, text, long] = &args[..] else {
        eprintln!("usage: near_plain_latency TABLE TESTFILE LONGFILE");
        std::process::exit(2);
    };
    let table = Table::open(table).expect("table");
    let text = std::fs::read_to_string(text).expect("test file");
    let words: Vec<Vec<char>> = (text.split(|c: char| !c.is_alphabetic()))
        .filter(|w| !w.is_empty())
        .map(|w| unmarked(w).chars().collect())
        .filter(|w: &Vec<char>| w.iter().all(|c| c.is_ascii_lowercase()))
        .collect();
    let mut rng = Lcg(7);
    let slipped: Vec<Vec<char>> = (words.iter())
        .map(|w| slip(w, 1 + rng.below(3), &mut rng))
        .collect();
    let three: Vec<_> = slipped.iter().map(|w| (w.clone(), 3)).collect();
    let laban: Vec<_> = (slipped.iter())
        .map(|w| (w.clone(), laban_limit(w.len())))
        .collect();
    // Nine letters: words that long in LONGFILE, slipped in three places, then random letters.
    let long_text = std::fs::read_to_string(long).expect("long file");
    let mut nine: Vec<(Vec<char>, usize)> = (long_text.split(|c: char| !c.is_alphabetic()))
        .map(|w| unmarked(w).chars().collect::<Vec<char>>())
        .filter(|w| w.len() == 9 && w.iter().all(|c| c.is_ascii_lowercase()))
        .map(|w| (slip(&w, 3, &mut rng), 3))
        .collect();
    nine.truncate(4000);
    let real = nine.len();
    let letters: Vec<char> = ('a'..='z').collect();
    while nine.len() < 4000 {
        let w: Vec<char> = (0..9).map(|_| letters[rng.below(26)]).collect();
        nine.push((w, 3));
    }
    println!("9 letters: {real} from words, {} random", nine.len() - real);
    for _ in 0..2 {
        time(&table, "words, max_subs 3", &three);
        time(&table, "words, Laban limit", &laban);
        time(&table, "9 letters, max_subs 3", &nine);
    }
}
