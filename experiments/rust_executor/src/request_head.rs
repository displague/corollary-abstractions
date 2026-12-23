//! A delexicalized neural proposal for interrogatively modified noun heads.
//! Grammatical supervision is drawn solely from pinned EWT training rows.
//! The candidate's spelling is deliberately absent from the feature vector.
use std::collections::BTreeMap;

const OFFSETS: [isize; 6] = [-4, -3, -2, -1, 1, 2];
const INPUTS: usize = OFFSETS.len() * 3;
const HIDDEN: usize = 4;
const SCALE: i64 = 4096;
const SIZE: usize = HIDDEN * (INPUTS + 1) + HIDDEN + 1;
// Quantized Q12 ReLU networks, seeds 17, 43 and 89. Built by the ignored test.
const WEIGHTS: [[i16; SIZE]; 3] = [
    [
        1368, -2599, -1556, 5927, -4453, -855, 1268, 233, -5285, 9556, 1069, -6907, -776, -483,
        -554, 1497, -1037, -1079, 901, -2753, 2224, -1167, -2797, -1161, -2192, -2702, 1245, -2451,
        -3812, 76, -470, 142, -88, -2453, -1323, -3785, -2669, 1656, -3738, -862, -416, -4734,
        -1633, 1524, -7947, -418, 3314, -16314, 833, -651, 1573, 1723, 3083, 1426, -1746, 2283,
        3063, 2113, -2260, 3519, 5742, 1627, -1159, 3056, 3899, 1977, 1202, -5360, 1046, -46, -66,
        4031, -125, 4849, -3554, -2024, 4997, -6285, -7885, -8688, 1929,
    ],
    [
        -2202, -700, 661, -3167, -876, 1712, -10439, 2683, 3756, -20108, 279, -131, 1517, 1176,
        2243, 347, -717, 164, 1501, 3897, -1013, -2419, 2816, -5203, -3694, 4810, 459, -4082,
        10812, 1515, -5363, -615, -477, -3253, 1965, -3963, -117, 1126, -2495, 1943, -3043, -3202,
        -1418, -2147, -2275, -1551, -1100, -5977, 1031, -905, 164, 604, -3342, -3179, -3421, 69,
        1109, -2106, 36, -546, -708, 614, 1939, 268, -573, 1155, 814, -70, 315, -310, -58, -1269,
        -379, -643, -329, 67, -7619, 6433, -6989, 2849, -1249,
    ],
    [
        1227, -702, 199, -298, 212, 1051, 15, 432, 723, -235, 196, 232, 320, 17, 1602, -254, 1728,
        180, -723, -4045, -830, -2821, -5991, -503, 2324, -11069, -343, 5219, -23877, 1980, -2690,
        1348, 1603, 1699, -1121, -1199, 1425, 2343, -2852, 1694, 5941, -1939, -1493, -2504, -2894,
        1884, 1571, -15025, -4178, 4062, 543, 1019, 2168, 656, -1400, -467, 1203, -91, -117, 120,
        214, -333, 420, 529, 184, 96, -377, -11, -237, -385, 213, 217, 192, -3, -305, -382, -2527,
        -10318, -7245, -443, 4076,
    ],
];

#[derive(Default)]
struct Usage {
    seen: u32,
    interrogative: u32,
    adjectival: u32,
    nominal: u32,
    line: Option<usize>,
}

#[derive(Default)]
pub(crate) struct Reader {
    words: BTreeMap<String, Usage>,
}

#[cfg(test)]
struct Row<'a> {
    id: usize,
    form: &'a str,
    nominal: bool,
    adjective: bool,
    interrogative: bool,
    head: usize,
    relation: &'a str,
}

// Numeric row IDs are the only valid endpoints of basic UD dependencies.
#[cfg(test)]
fn sentence_rows(text: &str, mut visit: impl FnMut(&[Row<'_>])) {
    let mut rows = Vec::new();
    for line in text.lines() {
        if line.trim().is_empty() {
            visit(&rows);
            rows.clear();
            continue;
        }
        if line.starts_with('#') {
            continue;
        }
        let fields: Vec<_> = line.split('\t').collect();
        if fields.len() != 10 {
            continue;
        }
        let (Ok(id), Ok(head)) = (fields[0].parse(), fields[6].parse()) else {
            continue;
        };
        rows.push(Row {
            id,
            form: fields[1],
            nominal: matches!(fields[3], "NOUN" | "PROPN"),
            adjective: fields[3] == "ADJ",
            interrogative: fields[5].split('|').any(|f| f == "PronType=Int"),
            head,
            relation: fields[7],
        });
    }
    visit(&rows);
}

// Use alphanumeric token chunks so punctuation is treated as in runtime input.
fn chunks(form: &str) -> impl Iterator<Item = String> + '_ {
    form.split(|c: char| !c.is_alphanumeric())
        .filter(|word| !word.is_empty())
        .map(str::to_lowercase)
}

impl Reader {
    /// Share the existing dependency pass over the verified training
    /// source. Fitting and reading development labels are test-only.
    pub(crate) fn observe(&mut self, fields: &[&str], line: usize) {
        for key in chunks(fields[1]) {
            let usage = self.words.entry(key).or_default();
            usage.seen += 1;
            if fields[5].split('|').any(|f| f == "PronType=Int") {
                usage.interrogative += 1;
                usage.line.get_or_insert(line);
            }
            usage.adjectival += u32::from(fields[3] == "ADJ" && fields[7] == "amod");
            usage.nominal += u32::from(matches!(fields[3], "NOUN" | "PROPN"));
        }
    }
    #[cfg(test)]
    fn index(text: &str) -> Self {
        crate::scope_cues::Cues::train(text).reader
    }

    /// A direct training occurrence of the interrogative feature, in UD lines.
    pub(crate) fn cue(&self, key: &str) -> Option<usize> {
        self.words.get(key)?.line
    }

    fn features(&self, keys: &[&str], i: usize) -> [i16; INPUTS] {
        let mut features = [0; INPUTS];
        for (offset, values) in OFFSETS.iter().zip(features.chunks_exact_mut(3)) {
            let Some(key) = i.checked_add_signed(*offset).and_then(|j| keys.get(j)) else {
                continue;
            };
            let Some(usage) = self.words.get(*key) else {
                continue;
            };
            // Q12 frequencies, with two neutral pseudo-observations.
            for (out, count) in
                values
                    .iter_mut()
                    .zip([usage.interrogative, usage.adjectival, usage.nominal])
            {
                *out = (i64::from(count) * SCALE / i64::from(usage.seen + 2)) as i16;
            }
        }
        features
    }

    /// Three signed logits. A positive score favors this candidate, not a write.
    pub(crate) fn scores(&self, keys: &[&str], i: usize) -> [i16; 3] {
        if i >= keys.len() {
            return [i16::MIN; 3];
        }
        let x = self.features(keys, i);
        WEIGHTS.map(|w| predict(&w, &x))
    }
}

fn predict(w: &[i16; SIZE], x: &[i16; INPUTS]) -> i16 {
    let hidden = (0..HIDDEN).map(|h| {
        let offset = h * (INPUTS + 1);
        let activation = x
            .iter()
            .zip(&w[offset..])
            .map(|(&a, &b)| i64::from(a) * i64::from(b))
            .sum::<i64>()
            / SCALE
            + i64::from(w[offset + INPUTS]);
        activation.max(0)
    });
    let offset = HIDDEN * (INPUTS + 1);
    let output = hidden
        .zip(&w[offset..])
        .map(|(a, &b)| a * i64::from(b))
        .sum::<i64>()
        / SCALE
        + i64::from(w[SIZE - 1]);
    output.clamp(i64::from(i16::MIN), i64::from(i16::MAX)) as i16
}

#[cfg(test)]
mod tests {
    use super::*;
    use std::{path::PathBuf, time::Instant};

    #[derive(Clone)]
    struct Example {
        x: [i16; INPUTS],
        target: bool,
        sentence: usize,
        after_cue: bool,
    }

    fn examples(reader: &Reader, text: &str) -> Vec<Example> {
        let mut result = Vec::new();
        let mut sentence = 0;
        sentence_rows(text, |rows| {
            sentence += 1;
            let mut keys = Vec::new();
            let mut candidates = Vec::new();
            for row in rows {
                let parts: Vec<_> = chunks(row.form).collect();
                if row.nominal && parts.len() == 1 {
                    let target = rows.iter().any(|cue| {
                        cue.interrogative
                            && (cue.head == row.id
                                || cue.relation == "advmod"
                                    && rows.iter().any(|adj| {
                                        adj.id == cue.head
                                            && adj.head == row.id
                                            && adj.adjective
                                            && adj.relation == "amod"
                                    }))
                    });
                    candidates.push((keys.len(), target));
                }
                keys.extend(parts);
            }
            let keys: Vec<_> = keys.iter().map(String::as_str).collect();
            for (position, target) in candidates {
                result.push(Example {
                    x: reader.features(&keys, position),
                    target,
                    sentence,
                    after_cue: keys[..position].iter().any(|key| reader.cue(key).is_some()),
                });
            }
        });
        result
    }

    struct Rng(u64);
    impl Rng {
        fn next(&mut self) -> usize {
            self.0 ^= self.0 << 13;
            self.0 ^= self.0 >> 7;
            self.0 ^= self.0 << 17;
            (self.0 >> 32) as usize
        }
    }

    fn fit(examples: &[Example], seed: u64) -> [i16; SIZE] {
        let mut rng = Rng(seed);
        let mut w = [0.0; SIZE];
        for value in &mut w {
            *value = (rng.next() % 101) as f64 / 500.0 - 0.1;
        }
        let positives: Vec<_> = examples.iter().filter(|ex| ex.target).collect();
        let negatives: Vec<_> = examples.iter().filter(|ex| !ex.target).collect();
        let tied: Vec<_> = negatives
            .iter()
            .copied()
            .filter(|ex| positives.iter().any(|pos| pos.sentence == ex.sentence))
            .collect();
        assert!(!positives.is_empty() && !tied.is_empty());
        // Include same-sentence competitors explicitly, as well as broad negatives.
        for _ in 0..80 {
            let mut batch = Vec::with_capacity(5 * positives.len());
            for &positive in &positives {
                batch.push(positive);
                batch.push(tied[rng.next() % tied.len()]);
                batch.push(tied[rng.next() % tied.len()]);
                batch.push(negatives[rng.next() % negatives.len()]);
                batch.push(negatives[rng.next() % negatives.len()]);
            }
            for i in (1..batch.len()).rev() {
                batch.swap(i, rng.next() % (i + 1));
            }
            for example in batch {
                let x = example.x.map(|v| f64::from(v) / SCALE as f64);
                let hidden = std::array::from_fn::<_, HIDDEN, _>(|h| {
                    let offset = h * (INPUTS + 1);
                    (x.iter().zip(&w[offset..]).map(|(a, b)| a * b).sum::<f64>()
                        + w[offset + INPUTS])
                        .max(0.0)
                });
                let offset = HIDDEN * (INPUTS + 1);
                let output = hidden
                    .iter()
                    .zip(&w[offset..])
                    .map(|(a, b)| a * b)
                    .sum::<f64>()
                    + w[SIZE - 1];
                let sign = if example.target { 1.0 } else { -1.0 };
                // Ordinary hinge-loss SGD; no transcendental functions.
                if sign * output < 1.0 {
                    let step = 0.025 * sign;
                    for (h, activation) in hidden.into_iter().enumerate() {
                        if activation == 0.0 {
                            continue;
                        }
                        let delta = step * w[offset + h];
                        let start = h * (INPUTS + 1);
                        for (j, input) in x.iter().enumerate() {
                            w[start + j] += delta * input;
                        }
                        w[start + INPUTS] += delta;
                        w[offset + h] += step * activation;
                    }
                    w[SIZE - 1] += step;
                }
            }
        }
        w.map(|v| {
            (v * SCALE as f64)
                .round()
                .clamp(i16::MIN as f64, i16::MAX as f64) as i16
        })
    }

    fn evaluate(examples: &[Example], name: &str, mut selected: impl FnMut(&Example) -> bool) {
        let mut hits = 0;
        let mut wrong = 0;
        let mut missed = 0;
        for example in examples {
            match (selected(example), example.target) {
                (true, true) => hits += 1,
                (true, false) => wrong += 1,
                (false, true) => missed += 1,
                _ => (),
            }
        }
        println!(
            "{name}: hits={hits}, wrong={wrong}, missed={missed}, precision={:.4}",
            hits as f64 / (hits + wrong).max(1) as f64
        );
    }

    #[test]
    fn lexical_evidence_and_candidate_invariance() {
        let sample = "1\tAlpha\ta\tDET\t_\tPronType=Int\t2\tdet\t_\t_\n2\tBravo\tb\tNOUN\t_\t_\t0\troot\t_\t_\n";
        let reader = Reader::index(sample);
        assert_eq!(reader.cue("alpha"), Some(1));
        assert_eq!(reader.cue("bravo"), None);
        assert_eq!(
            reader.scores(&["alpha", "bravo"], 1),
            reader.scores(&["alpha", "nonce"], 1)
        );
        let examples = examples(&reader, sample);
        assert_eq!(examples.len(), 1);
        assert!(examples[0].target);
    }

    /// Supply the directory containing the two independently SHA-256-verified
    /// manifest archives. Run `cargo test --release rebuild -- --ignored --nocapture`.
    #[test]
    #[ignore = "offline EWT fit and dev evaluation against manifest archives"]
    fn rebuild() {
        let directory = PathBuf::from(
            std::env::var_os("COROLLARY_REQUEST_HEAD_ARCHIVES").expect("EWT archive directory"),
        );
        fn pinned(directory: &std::path::Path, filename: &str, bytes: usize, hash: u64) -> String {
            let data = std::fs::read_to_string(directory.join(filename)).unwrap();
            assert_eq!(data.len(), bytes);
            let actual = data.bytes().fold(0xcbf29ce484222325u64, |h, b| {
                (h ^ u64::from(b)).wrapping_mul(0x100000001b3)
            });
            assert_eq!(actual, hash, "{filename}");
            data
        }
        let train = pinned(
            &directory,
            "en_ewt-ud-train.conllu",
            15_040_965,
            0x6a3ba6513df416bf,
        );
        let dev = pinned(
            &directory,
            "en_ewt-ud-dev.conllu",
            1_899_904,
            0xca23bcf11f25a320,
        );
        let start = Instant::now();
        let reader = Reader::index(&train);
        println!("index time {:?}", start.elapsed());
        let training = examples(&reader, &train);
        let development = examples(&reader, &dev);
        println!(
            "train candidates={} pos={}, dev candidates={} pos={}",
            training.len(),
            training.iter().filter(|ex| ex.target).count(),
            development.len(),
            development.iter().filter(|ex| ex.target).count()
        );
        let start = Instant::now();
        let rebuilt = [17, 43, 89].map(|seed| fit(&training, seed));
        println!("fit time {:?}", start.elapsed());
        let mut previous = None;
        evaluate(&development, "first noun", |ex| {
            let first = previous != Some(ex.sentence);
            previous = Some(ex.sentence);
            first
        });
        let mut previous = None;
        evaluate(&development, "first noun after cue", |ex| {
            if !ex.after_cue || previous == Some(ex.sentence) {
                return false;
            }
            previous = Some(ex.sentence);
            true
        });
        let start = Instant::now();
        for (seed, w) in [17, 43, 89].iter().zip(&rebuilt) {
            evaluate(&development, &seed.to_string(), |ex| predict(w, &ex.x) > 0);
        }
        evaluate(&development, "unanimous", |ex| {
            rebuilt.iter().all(|w| predict(w, &ex.x) > 0)
        });
        println!("dev four score passes {:?}", start.elapsed());
        assert_eq!(rebuilt, WEIGHTS);
    }
}
