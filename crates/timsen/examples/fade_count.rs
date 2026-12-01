//! What fading would take from a saved personal dictionary, in numbers only: no word is printed.
//!
//! usage: cargo run --release --example fade_count FILE [CAP ...]
//! FILE is a file `Personal::save` wrote; it is read and never written. The weight is the count of
//! learned words still counted: the counts of the one-word lines added up, run ends left out. For
//! each CAP (12500, 25000 and 50000 when none is given) the counts are halved until the weight is
//! CAP at most, and what is left is printed. Lines the table cannot take are not told apart here:
//! fading leaves them alone, so a file that holds some loses a little less than printed.

#[path = "shared/fade.rs"]
mod fade;

const CAPS: [u64; 3] = [12_500, 25_000, 50_000];

fn main() -> Result<(), Box<dyn std::error::Error>> {
    let args: Vec<String> = std::env::args().skip(1).collect();
    let Some((file, caps)) = args.split_first() else {
        return Err("usage: fade_count FILE [CAP ...]".into());
    };
    let caps: Vec<u64> = if caps.is_empty() {
        CAPS.to_vec()
    } else {
        caps.iter().map(|c| c.parse()).collect::<Result<_, _>>()?
    };
    let text = std::fs::read_to_string(file)?;
    let now = fade::size(&text)?;
    println!(
        "now: weight {}, {} lines, {} words",
        now.weight, now.lines, now.words
    );
    for cap in caps {
        let (faded, halvings) = fade::fade(text.clone(), cap)?;
        let left = fade::size(&faded)?;
        println!(
            "cap {cap}: halved {halvings} times; weight {}, {} lines, {} words; forgets {} of {} \
             words ({:.1}%)",
            left.weight,
            left.lines,
            left.words,
            now.words - left.words,
            now.words,
            100.0 * (now.words - left.words) as f64 / now.words.max(1) as f64
        );
    }
    Ok(())
}
