//! ASCII subset of quantity_literals.parse and operation_reader._features.
//! Expect the three word readers to reproduce their prepared-input votes.

use super::{FEATURES, Model, Row, SLOTS, VOCAB, WIDTH, invalid};
use corollary_executor::corollary_calculate;
use std::collections::HashMap;
use std::fs;
use std::io::{self, BufRead, BufWriter, Read, Write};
use std::path::Path;

const LIMIT: usize = 1600;
const NUM: &str = "<num>";
type Vocabulary<'a> = HashMap<&'a str, usize>;

fn vocabulary(source: &str) -> io::Result<Vocabulary<'_>> {
    let mut vocab = Vocabulary::with_capacity(VOCAB - 2);
    for (offset, word) in source.lines().enumerate() {
        if offset >= VOCAB - 2 || word.is_empty() || vocab.insert(word, offset + 2).is_some() {
            return Err(invalid("invalid vocabulary entry"));
        }
    }
    if vocab.len() != VOCAB - 2 || vocab.get(NUM) != Some(&2) {
        return Err(invalid("unexpected vocabulary format"));
    }
    Ok(vocab)
}

// Python's ASCII subset of \s also includes the four information separators.
fn space(c: char) -> bool {
    matches!(c, ' ' | '\t'..='\r' | '\x1c'..='\x1f')
}

// Check the same compound-number exclusions as word_problem_pairs._UNSUPPORTED
// before punctuation can split one literal into several apparent mentions.
fn unsupported(raw: &str) -> bool {
    let digit = |c: char| c.is_ascii_digit();
    raw.char_indices().any(|(i, c)| {
        let rest = &raw[i + 1..];
        match c {
            '%' => true,
            '.' => rest.starts_with(digit),
            '/' => {
                raw[..i].trim_end_matches(space).ends_with(digit)
                    && rest.trim_start_matches(space).starts_with(digit)
            }
            '-' => {
                let tail = rest.trim_start_matches(space);
                tail.strip_prefix('$')
                    .unwrap_or(tail)
                    .trim_start_matches(space)
                    .starts_with(digit)
            }
            ',' => {
                raw[..i].ends_with(digit)
                    && rest.bytes().take_while(u8::is_ascii_digit).count() == 3
            }
            _ => false,
        }
    })
}

fn prepare(raw: &[u8], vocab: &Vocabulary<'_>) -> Option<(Row, [i64; SLOTS])> {
    if raw.len() > LIMIT || !raw.is_ascii() {
        return None;
    }
    let text = str::from_utf8(raw).ok()?.to_ascii_lowercase();
    if unsupported(&text) {
        return None;
    }
    let mut row = Row {
        ids: [0; WIDTH],
        features: [[0.; FEATURES]; WIDTH],
        pos: [0; SLOTS],
        addresses: [0; SLOTS],
        words: 0,
        mentions: 0,
    };
    let mut values = [0; SLOTS];
    let mut words = Vec::with_capacity(WIDTH);
    // Keep counts and the first adjacent mention by spelling, including
    // words that share the unknown embedding ID.
    let mut identity = HashMap::<&str, (usize, usize)>::new();
    for run in text.as_bytes().chunk_by(|a, b| {
        (a.is_ascii_alphabetic() && b.is_ascii_alphabetic())
            || (a.is_ascii_digit() && b.is_ascii_digit())
    }) {
        if !run[0].is_ascii_alphanumeric() {
            continue;
        }
        if words.len() == WIDTH {
            return None;
        }
        let token = str::from_utf8(run).ok()?;
        let word = if run[0].is_ascii_digit() || token == "dozen" {
            if row.mentions == SLOTS || run.len() > 8 {
                return None;
            }
            values[row.mentions] = if token == "dozen" {
                12
            } else {
                token.parse().ok()?
            };
            row.pos[row.mentions] = words.len();
            row.mentions += 1;
            NUM
        } else {
            let (count, first) = identity.entry(token).or_default();
            *count += 1;
            if words.last() == Some(&NUM) {
                if *first == 0 {
                    *first = row.mentions;
                }
                row.addresses[row.mentions - 1] = *first;
            }
            token
        };
        words.push(word);
    }
    if row.mentions < 2 {
        return None;
    }
    row.words = words.len();
    for (i, word) in words.into_iter().enumerate() {
        row.ids[i] = vocab.get(word).copied().unwrap_or(1);
        let (count, adjacent) = identity.get(word).copied().unwrap_or_default();
        row.features[i] = [
            i as f32 / row.words as f32,
            (row.words - i) as f32 / WIDTH as f32,
            f32::from(count > 1),
            f32::from(adjacent != 0),
        ];
    }
    Some((row, values))
}

pub(super) fn run(directory: &Path) -> io::Result<()> {
    let source = fs::read_to_string(directory.join("vocab.txt"))?;
    let vocab = vocabulary(&source)?;
    let mut models = Vec::with_capacity(3);
    for seed in [11, 23, 47] {
        let path = directory.join(format!("words-{seed}.bin"));
        models.push(Model::read(&fs::read(path)?)?);
    }

    let mut input = io::stdin().lock();
    let mut output = BufWriter::new(io::stdout().lock());
    let mut line = Vec::with_capacity(LIMIT + 2);
    loop {
        line.clear();
        if input
            .by_ref()
            .take((LIMIT + 2) as u64)
            .read_until(b'\n', &mut line)?
            == 0
        {
            return Ok(());
        }
        if line.pop() != Some(b'\n') {
            // Discard the rest of a long line without allocating for it.
            input.skip_until(b'\n')?;
            writeln!(output, "unsupported")?;
        } else if let Some((row, values)) =
            prepare(line.strip_suffix(b"\r").unwrap_or(&line), &vocab)
        {
            for (vote, model) in models.iter().enumerate() {
                if vote > 0 {
                    write!(output, " | ")?;
                }
                let (op, i, j) = model.predict(&row)?;
                let value = corollary_calculate(op as i64, values[i], values[j]);
                write!(output, "{op} {i} {j} ")?;
                if value == i64::MIN {
                    write!(output, "invalid")?;
                } else {
                    write!(output, "{value}")?;
                }
            }
            writeln!(output)?;
        } else {
            writeln!(output, "unsupported")?;
        }
        output.flush()?;
    }
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn masking_preserves_unknown_word_identity_and_adjacency() {
        let vocab = Vocabulary::from([(NUM, 2), ("and", 3)]);
        let (row, values) = prepare(
            b"Florp, 007GLIPPET + Dozen glippet, 9 florp. 1 2 florp AND",
            &vocab,
        )
        .unwrap();
        assert_eq!(&values[..5], &[7, 12, 9, 1, 2]);
        assert_eq!(&row.pos[..5], &[1, 3, 5, 7, 8]);
        assert_eq!(&row.addresses[..5], &[1, 1, 3, 0, 3]);
        assert_eq!(&row.ids[..12], &[1, 2, 1, 2, 1, 2, 1, 2, 2, 1, 3, 0]);
        assert_eq!(row.features[0], [0., 11. / 128., 1., 1.]);
        assert_eq!(row.features[1], [1. / 11., 10. / 128., 0., 0.]);
        assert_eq!(row.features[10], [10. / 11., 1. / 128., 0., 0.]);
        assert_eq!(row.features[11], [0.; FEATURES]);
    }

    #[test]
    fn reject_unsupported_quantities_before_tokenizing() {
        let vocab = Vocabulary::from([(NUM, 2)]);
        for bad in [
            "5.1 and 4",
            "1 /.2 3",
            ".2 3",
            "1 \t/ \x0b2",
            "- $ 3 and 4",
            "-1 9",
            "2,000 and 3",
            "4% of 10",
            "1 café 2",
            "1 ½ of 4",
            "000000001 and 2",
            "one dozen",
            "no quantities",
            "1 2 3 4 5 6 7 8 9 10 11",
        ] {
            assert!(prepare(bad.as_bytes(), &vocab).is_none(), "{bad:?}");
        }
        for good in [
            "0 99999999",
            "1,23",
            "1,2345",
            "1 or/and 2",
            "1 2 3 4 5 6 7 8 9 10",
        ] {
            assert!(prepare(good.as_bytes(), &vocab).is_some(), "{good:?}");
        }
        assert!(prepare(b"1 2\xff", &vocab).is_none());
        let full = format!("1 2{}", " a".repeat(126));
        assert!(prepare(full.as_bytes(), &vocab).is_some());
        assert!(prepare(format!("{full} x").as_bytes(), &vocab).is_none());
        let long = format!("1 2{}", " ".repeat(1597));
        assert!(prepare(long.as_bytes(), &vocab).is_some());
        assert!(prepare(format!("{long} ").as_bytes(), &vocab).is_none());
    }

    #[test]
    fn vocabulary_supports_unicode_and_rejects_bad_id_maps() {
        let mut source = String::from("<num>\ncafé\n");
        for i in 4..VOCAB {
            source.push_str(&format!("token{i}\n"));
        }
        assert_eq!(vocabulary(&source).unwrap()["café"], 3);
        assert!(vocabulary(&source.replace("café", "<num>")).is_err());
        assert!(vocabulary(&source.replace("<num>", "missing")).is_err());
        assert!(vocabulary("<num>\n").is_err());
    }
}
