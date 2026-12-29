//! Delexicalized proposals of direct nominal-to-verb object arcs.
//! The independent evidence pass learns coarse POS distributions from EWT train.
//! These hypotheses require structural and semantic corroboration.
use std::collections::BTreeMap;

const TAGS: usize = 11;
const INPUTS: usize = 9 * TAGS + 8;
const HIDDEN: usize = 8;
const SCALE: i64 = 4096;
const SIZE: usize = HIDDEN * (INPUTS + 1) + HIDDEN + 1;
include!("object_arc_weights.rs");

#[derive(Default)]
struct Usage {
    seen: u32,
    tags: [u32; TAGS],
}

#[derive(Default)]
pub(crate) struct Reader {
    words: BTreeMap<String, Usage>,
}

fn tag(pos: &str) -> Option<usize> {
    Some(match pos {
        "VERB" => 0,
        "AUX" => 1,
        "NOUN" | "PROPN" => 2,
        "PRON" => 3,
        "DET" => 4,
        "NUM" => 5,
        "ADP" => 6,
        "ADJ" => 7,
        "ADV" => 8,
        "CCONJ" | "SCONJ" => 9,
        "PART" => 10,
        _ => return None,
    })
}

fn chunks(form: &str) -> impl Iterator<Item = String> + '_ {
    form.split(|c: char| !c.is_alphanumeric())
        .filter(|word| !word.is_empty())
        .map(str::to_lowercase)
}

impl Reader {
    pub(crate) fn observe(&mut self, fields: &[&str]) {
        for key in chunks(fields[1]) {
            let usage = self.words.entry(key).or_default();
            usage.seen += 1;
            if let Some(k) = tag(fields[3]) {
                usage.tags[k] += 1;
            }
        }
    }

    fn distribution(&self, key: &str) -> [i16; TAGS] {
        self.words.get(key).map_or([0; TAGS], |usage| {
            usage
                .tags
                .map(|count| (i64::from(count) * SCALE / i64::from(usage.seen + 2)) as i16)
        })
    }

    fn features(&self, keys: &[&str], verb: usize, object: usize) -> [i16; INPUTS] {
        let mut x = [0; INPUTS];
        // Neighborhoods around both endpoints, then averages and maxima along
        // the open interval. No token identity or dependency label is used.
        for ((position, offset), dest) in [
            (verb, -1),
            (verb, 0),
            (verb, 1),
            (object, -2),
            (object, -1),
            (object, 0),
            (object, 1),
        ]
        .into_iter()
        .zip(x.chunks_exact_mut(TAGS))
        {
            if let Some(key) = position
                .checked_add_signed(offset)
                .and_then(|i| keys.get(i))
            {
                dest.copy_from_slice(&self.distribution(key));
            }
        }
        let low = verb.min(object);
        let high = verb.max(object);
        let mut sum = [0i64; TAGS];
        for key in &keys[low + 1..high] {
            for (i, value) in self.distribution(key).into_iter().enumerate() {
                sum[i] += i64::from(value);
                x[8 * TAGS + i] = x[8 * TAGS + i].max(value);
            }
        }
        for (i, value) in sum.into_iter().enumerate() {
            x[7 * TAGS + i] = (value / (high - low - 1).max(1) as i64) as i16;
        }
        let distance = high - low;
        let bin = match distance {
            1 => 0,
            2 => 1,
            3 => 2,
            _ => 3,
        };
        x[9 * TAGS + bin + if verb > object { 4 } else { 0 }] = SCALE as i16;
        x
    }

    /// Independent signed Q12 logits for a candidate (verb, object) pair.
    pub(crate) fn scores(&self, keys: &[&str], verb: usize, object: usize) -> [i16; 3] {
        if verb >= keys.len() || object >= keys.len() || verb == object {
            return [i16::MIN; 3];
        }
        let x = self.features(keys, verb, object);
        WEIGHTS.each_ref().map(|w| predict(w, &x))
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
    output.clamp(i16::MIN as i64, i16::MAX as i64) as i16
}

#[cfg(test)]
mod tests {
    use super::*;
    use std::{
        path::{Path, PathBuf},
        time::Instant,
    };

    struct Example {
        x: [i16; INPUTS],
        target: bool,
        nearest: bool,
        preceding: bool,
        objectless: bool,
        sentence: usize,
    }
    #[derive(Default)]
    struct Dataset {
        pairs: Vec<Example>,
        gold: usize,
        sentences: usize,
        without_object: usize,
    }

    fn rows(text: &str, mut visit: impl FnMut(&[Vec<&str>])) {
        let mut sentence = Vec::new();
        for line in text.lines() {
            if line.trim().is_empty() {
                if !sentence.is_empty() {
                    visit(&sentence);
                    sentence.clear();
                }
            } else if !line.starts_with('#') {
                let fields: Vec<_> = line.split('\t').collect();
                if fields.len() == 10
                    && fields[0].parse::<usize>().is_ok()
                    && fields[6].parse::<usize>().is_ok()
                {
                    sentence.push(fields);
                }
            }
        }
        if !sentence.is_empty() {
            visit(&sentence);
        }
    }

    fn examples(reader: &Reader, text: &str) -> Dataset {
        let mut dataset = Dataset::default();
        rows(text, |rows| {
            dataset.sentences += 1;
            let mut words = Vec::new();
            let mut positions = BTreeMap::new();
            for row in rows {
                let parts: Vec<_> = chunks(row[1]).collect();
                // Every basic grammatical object is counted, including ones
                // whose endpoints cannot be aligned to a single raw token.
                if parts.len() == 1 {
                    positions.insert(row[0], words.len());
                }
                words.extend(parts);
            }
            let gold: Vec<_> = rows
                .iter()
                .filter(|row| {
                    row[7] == "obj"
                        && matches!(row[3], "NOUN" | "PROPN" | "PRON")
                        && rows
                            .iter()
                            .any(|verb| verb[0] == row[6] && verb[3] == "VERB")
                })
                .collect();
            dataset.gold += gold.len();
            dataset.without_object += usize::from(gold.is_empty());
            let links: Vec<_> = gold
                .iter()
                .filter_map(|row| Some((*positions.get(row[6])?, *positions.get(row[0])?)))
                .collect();
            let keys: Vec<_> = words.iter().map(String::as_str).collect();
            let mut verbs = Vec::new();
            let mut objects = Vec::new();
            // Candidate eligibility from train distributions only; unknown
            // words may be nominals. Use the same pool for both baselines.
            for (i, key) in keys.iter().enumerate() {
                let distribution = reader.distribution(key);
                let maximum = *distribution.iter().max().unwrap();
                if maximum > 0 && distribution[0] >= maximum {
                    verbs.push(i);
                }
                if distribution[2].max(distribution[3]) >= maximum {
                    objects.push(i);
                }
            }
            for object in objects {
                let closest = verbs
                    .iter()
                    .copied()
                    .filter(|&v| v != object)
                    .min_by_key(|&v| v.abs_diff(object));
                let preceding = verbs
                    .iter()
                    .copied()
                    .filter(|&v| v < object)
                    .next_back()
                    .or(closest);
                for &verb in &verbs {
                    if verb == object {
                        continue;
                    }
                    dataset.pairs.push(Example {
                        x: reader.features(&keys, verb, object),
                        target: links.contains(&(verb, object)),
                        nearest: Some(verb) == closest,
                        preceding: Some(verb) == preceding,
                        objectless: gold.is_empty(),
                        sentence: dataset.sentences,
                    });
                }
            }
        });
        dataset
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

    fn fit(data: &Dataset, seed: u64) -> [i16; SIZE] {
        let mut rng = Rng(seed);
        let mut w = [0.0; SIZE];
        for value in &mut w {
            *value = (rng.next() % 101) as f64 / 500.0 - 0.1;
        }
        let positives: Vec<_> = data.pairs.iter().filter(|ex| ex.target).collect();
        let negatives: Vec<_> = data.pairs.iter().filter(|ex| !ex.target).collect();
        let nearest: Vec<_> = negatives
            .iter()
            .copied()
            .filter(|ex| ex.nearest || ex.preceding)
            .collect();
        // Hinge-loss SGD with one hard and two broad negative pairs per positive.
        // Fixed epochs and seeds; no development-driven tuning.
        for _ in 0..12 {
            let mut batch = Vec::with_capacity(positives.len() * 4);
            for &positive in &positives {
                batch.push(positive);
                batch.push(nearest[rng.next() % nearest.len()]);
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
                if sign * output < 1.0 {
                    let step = 0.0125 * sign;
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

    fn evaluate(data: &Dataset, name: &str, selected: impl Fn(&Example) -> bool) {
        let mut hits = 0;
        let mut wrong = 0;
        let mut objectless_errors = 0;
        let mut objectless_sentences = std::collections::BTreeSet::new();
        for ex in data.pairs.iter().filter(|ex| selected(ex)) {
            if ex.target {
                hits += 1;
            } else {
                wrong += 1;
                objectless_errors += usize::from(ex.objectless);
                if ex.objectless {
                    objectless_sentences.insert(ex.sentence);
                }
            }
        }
        println!(
            "{name}: hits={hits}, wrong={wrong}, missed={}, precision={:.4}, recall={:.4}, false_links_without_object={objectless_errors}, objectless_sentences_with_errors={}/{}",
            data.gold - hits,
            hits as f64 / (hits + wrong).max(1) as f64,
            hits as f64 / data.gold as f64,
            objectless_sentences.len(),
            data.without_object
        );
    }

    fn pinned(directory: &Path, filename: &str, bytes: usize, hash: u64) -> String {
        let data = std::fs::read_to_string(directory.join(filename)).unwrap();
        assert_eq!(data.len(), bytes);
        assert_eq!(
            data.bytes().fold(0xcbf29ce484222325u64, |h, b| {
                (h ^ u64::from(b)).wrapping_mul(0x100000001b3)
            }),
            hash,
            "{filename}"
        );
        data
    }

    #[test]
    fn invalid_endpoints_and_dependency_invariance() {
        let sample = |relation: &str| {
            format!(
                "1\tAlpha\ta\tVERB\t_\t_\t0\troot\t_\t_\n2\tBravo\tb\tNOUN\t_\t_\t1\t{relation}\t_\t_\n"
            )
        };
        let a = crate::scope_cues::Cues::train(&sample("obj")).arcs;
        let b = crate::scope_cues::Cues::train(&sample("nsubj")).arcs;
        let keys = ["alpha", "bravo"];
        assert_eq!(a.scores(&keys, 0, 1), b.scores(&keys, 0, 1));
        assert_eq!(a.scores(&keys, 0, 0), [i16::MIN; 3]);
        assert_eq!(a.scores(&keys, 0, 2), [i16::MIN; 3]);
    }

    /// Supply the directory containing the independently SHA-256-verified EWT
    /// manifest archives. All gold labels in evaluation are held-out dev only.
    #[test]
    #[ignore = "offline train-only fit and held-out EWT arc evaluation"]
    fn rebuild() {
        let directory = PathBuf::from(
            std::env::var_os("COROLLARY_REQUEST_HEAD_ARCHIVES").expect("EWT archive directory"),
        );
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
        let reader = crate::scope_cues::Cues::train(&train).arcs;
        println!("shared index time {:?}", start.elapsed());
        println!(
            "index keys={}, count payload bytes={}, frozen bytes={}",
            reader.words.len(),
            reader.words.len() * std::mem::size_of::<Usage>(),
            std::mem::size_of_val(&WEIGHTS)
        );
        let start = Instant::now();
        let training = examples(&reader, &train);
        let development = examples(&reader, &dev);
        println!(
            "candidate generation and feature encoding {:?}",
            start.elapsed()
        );
        for (name, data) in [("train", &training), ("dev", &development)] {
            println!(
                "{name}: sentences={} without_object={} gold={} reachable={} candidates={}",
                data.sentences,
                data.without_object,
                data.gold,
                data.pairs.iter().filter(|ex| ex.target).count(),
                data.pairs.len()
            );
        }
        let start = Instant::now();
        let rebuilt = [17, 43, 89].map(|seed| fit(&training, seed));
        println!("fit time {:?}", start.elapsed());
        evaluate(&development, "nearest", |ex| ex.nearest);
        evaluate(&development, "preceding or nearest", |ex| ex.preceding);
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

    /// ADR 0228. The same three seeds, fitted on one treebank or three.
    #[test]
    #[ignore = "needs the added treebanks in data_sources/archives/ud"]
    fn more_treebanks() {
        let root = concat!(env!("CARGO_MANIFEST_DIR"), "/../../data_sources/archives/");
        let open = |f: &str| std::fs::read_to_string(format!("{root}{f}")).unwrap();
        let ewt = open("ewt/en_ewt-ud-train.conllu");
        let all = [
            &ewt[..],
            &open("ud/en_atis-ud-train.conllu"),
            &open("ud/en_eslspok-ud-train.conllu"),
        ]
        .join("\n");
        for (name, text) in [("EWT alone", &ewt), ("all three", &all)] {
            let reader = crate::scope_cues::Cues::train(text).arcs;
            let data = examples(&reader, text);
            let fitted = [17, 43, 89].map(|seed| fit(&data, seed));
            for file in [
                "ewt/en_ewt-ud-dev.conllu",
                "ud/en_atis-ud-dev.conllu",
                "ud/en_eslspok-ud-dev.conllu",
                "ud/en_pud-ud-test.conllu",
            ] {
                let held = examples(&reader, &open(file));
                for (seed, w) in [17, 43, 89].iter().zip(&fitted) {
                    evaluate(&held, &format!("{name} {file} seed {seed}"), |ex| {
                        predict(w, &ex.x) > 0
                    });
                }
                evaluate(&held, &format!("{name} {file} unanimous"), |ex| {
                    fitted.iter().all(|w| predict(w, &ex.x) > 0)
                });
            }
            if let Some(out) =
                std::env::var_os("COROLLARY_ARCS_OUT").filter(|_| name == "all three")
            {
                let text = format!("const WEIGHTS: [[i16; SIZE]; 3] = {fitted:?};\n");
                std::fs::write(out, text).unwrap();
            }
        }
    }
}
