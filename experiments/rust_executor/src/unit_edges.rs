//! Adjacent grammatical links, using EWT train-only document counts.
//! One shared lexical table and three fitted 273-parameter heads.
use crate::grammar::EWT_TRAIN_PIN;
use std::{collections::BTreeMap, fmt::Write as _, fs, time::Instant};

const CORPUS_LEN: usize = EWT_TRAIN_PIN.bytes;
const CORPUS_HASH: u64 = EWT_TRAIN_PIN.fnv1a64;
// ADR 0177: SHA-256 916acf2f03c60c2a0a286785da311046567511b8f260b717e93f7183cdd98562.
const WEIGHTS_LEN: usize = 19_152;
const WEIGHTS_HASH: u64 = 0xd6a9dc0481f8b146;
const INSTALLED_WEIGHTS: &str = include_str!("../../unit_edge_weights.txt");
const SEEDS: [u64; 3] = [11, 23, 47];
const WIDTH: usize = 8;
const SIDE: usize = 16;
const DIM: usize = SIDE * 2;
const PARAMS: usize = WIDTH * (DIM + 2) + 1;

fn hash(data: &[u8]) -> u64 {
    data.iter().fold(0xcbf29ce484222325, |h, &b| {
        (h ^ u64::from(b)).wrapping_mul(0x100000001b3)
    })
}
fn pinned(corpus: &str) -> bool {
    corpus.len() == CORPUS_LEN && hash(corpus.as_bytes()) == CORPUS_HASH
}
#[derive(Clone, Copy)]
struct Token<'a> {
    id: usize,
    word: &'a str,
    pos: &'a str,
    head: usize,
    rel: &'a str,
}
fn noun(t: Token<'_>) -> bool {
    matches!(t.pos, "NOUN" | "PROPN")
}
fn alpha(s: &str) -> bool {
    !s.is_empty() && s.chars().all(char::is_alphabetic)
}

#[derive(Clone, Copy)]
struct Pair<'a> {
    left: &'a str,
    right: &'a str,
    positive: bool,
    hard: bool,
}

#[derive(Default, Clone, Copy)]
struct Counts {
    total: usize,
    noun: usize,
    adj: usize,
    verb: usize,
    proper: usize,
    left_total: usize,
    right_total: usize,
    left_pos: usize,
    right_pos: usize,
}
type Lexicon = BTreeMap<String, Counts>;
struct Data<'a> {
    lex: Lexicon,
    train: Vec<Pair<'a>>,
    test: Vec<Pair<'a>>,
}
fn parse(corpus: &str, keep_rows: bool) -> Option<Data<'_>> {
    if !pinned(corpus) {
        return None;
    }
    let mut data = Data {
        lex: Lexicon::new(),
        train: vec![],
        test: vec![],
    };
    let mut tokens: Vec<Token<'_>> = vec![];
    let mut heldout = None;
    for line in corpus.lines().chain(std::iter::once("")) {
        if let Some(id) = line.strip_prefix("# newdoc id = ") {
            if !tokens.is_empty() || id.is_empty() {
                return None;
            }
            heldout = Some(hash(id.as_bytes()) % 5 == 0);
        } else if line.is_empty() {
            if tokens.is_empty() {
                continue;
            }
            let test = heldout?;
            if test && !keep_rows {
                tokens.clear();
                continue;
            }
            if !test {
                for &t in &tokens {
                    let entry = data.lex.entry(t.word.to_lowercase()).or_default();
                    entry.total += 1;
                    entry.noun += usize::from(noun(t));
                    entry.adj += usize::from(t.pos == "ADJ");
                    entry.verb += usize::from(matches!(t.pos, "VERB" | "AUX"));
                    entry.proper += usize::from(t.pos == "PROPN");
                }
            }
            for window in tokens.windows(2) {
                let (l, r) = (window[0], window[1]);
                if r.id != l.id + 1 || !alpha(l.word) || !alpha(r.word) {
                    continue;
                }
                let positive = l.head == r.id && matches!(l.rel, "amod" | "compound") && noun(r);
                if !test {
                    let left = data.lex.get_mut(&l.word.to_lowercase())?;
                    left.left_total += 1;
                    left.left_pos += usize::from(positive);
                    let right = data.lex.get_mut(&r.word.to_lowercase())?;
                    right.right_total += 1;
                    right.right_pos += usize::from(positive);
                }
                if keep_rows {
                    let pair = Pair {
                        left: l.word,
                        right: r.word,
                        positive,
                        hard: !positive && noun(r) && (noun(l) || l.pos == "ADJ"),
                    };
                    if test {
                        data.test.push(pair);
                    } else {
                        data.train.push(pair);
                    }
                }
            }
            tokens.clear();
        } else if !line.starts_with('#') {
            let f: Vec<_> = line.split('\t').collect();
            if f.len() != 10 {
                return None;
            }
            if let Ok(id) = f[0].parse() {
                tokens.push(Token {
                    id,
                    word: f[1],
                    pos: f[3],
                    head: f[6].parse().ok()?,
                    rel: f[7].split(':').next()?,
                });
            }
        }
    }
    Some(data)
}
fn smoothed(hits: usize, total: usize, prior: f64) -> f64 {
    (hits as f64 + 8.0 * prior) / (total as f64 + 8.0)
}
fn side(word: &str, c: Counts, prior: f64) -> [f64; SIDE] {
    let w = word.to_lowercase();
    let yes = |b: bool| if b { 1.0 } else { 0.0 };
    [
        smoothed(c.noun, c.total, 0.25),
        smoothed(c.adj, c.total, 0.08),
        smoothed(c.verb, c.total, 0.18),
        smoothed(c.proper, c.total, 0.06),
        smoothed(c.left_pos, c.left_total, prior),
        smoothed(c.right_pos, c.right_total, prior),
        (c.total as f64 + 1.0).ln().min(10.0) / 10.0,
        (word.chars().count() as f64 / 12.0).min(1.0),
        yes(word.chars().next().is_some_and(char::is_uppercase)),
        yes(word.chars().all(char::is_uppercase)),
        yes(w.ends_with("s")),
        yes(w.ends_with("ing")),
        yes(w.ends_with("ed")),
        yes(w.ends_with("ly")),
        yes(w.ends_with("al")),
        yes(w.ends_with("ion")),
    ]
}
fn counts(lex: &Lexicon, word: &str) -> Counts {
    lex.get(&word.to_lowercase()).copied().unwrap_or_default()
}
fn features(lex: &Lexicon, prior: f64, left: &str, right: &str) -> [f64; DIM] {
    let mut result = [0.0; DIM];
    result[..SIDE].copy_from_slice(&side(left, counts(lex, left), prior));
    result[SIDE..].copy_from_slice(&side(right, counts(lex, right), prior));
    result
}
fn prior(data: &Data<'_>) -> f64 {
    let hits: usize = data.lex.values().map(|c| c.left_pos).sum();
    let total: usize = data.lex.values().map(|c| c.left_total).sum();
    hits as f64 / total as f64
}
fn logit(p: f64) -> f64 {
    (p / (1.0 - p)).ln()
}
fn sigmoid(z: f64) -> f64 {
    1.0 / (1.0 + (-z).exp())
}
fn cheap(x: &[f64; DIM], prior: f64) -> f64 {
    sigmoid(logit(x[4]) + logit(x[SIDE + 5]) - logit(prior))
}

struct Rng(u64);
impl Rng {
    fn next(&mut self) -> u64 {
        self.0 ^= self.0 << 13;
        self.0 ^= self.0 >> 7;
        self.0 ^= self.0 << 17;
        self.0
    }
    fn rand(&mut self) -> f64 {
        (self.next() >> 11) as f64 / ((1u64 << 53) as f64)
    }
}
#[derive(Clone)]
struct Model {
    p: [f64; PARAMS],
}
impl Model {
    fn new(rng: &mut Rng) -> Self {
        Self {
            p: std::array::from_fn(|_| (rng.rand() - 0.5) * 0.4),
        }
    }
    fn forward(&self, x: &[f64; DIM]) -> ([f64; WIDTH], f64) {
        let hidden = std::array::from_fn(|h| {
            let offset = h * (DIM + 2);
            let sum = x
                .iter()
                .zip(&self.p[offset..offset + DIM])
                .map(|(a, b)| a * b)
                .sum::<f64>();
            (sum + self.p[offset + DIM]).tanh()
        });
        let z = hidden
            .iter()
            .enumerate()
            .map(|(h, v)| v * self.p[h * (DIM + 2) + DIM + 1])
            .sum::<f64>()
            + self.p[PARAMS - 1];
        (hidden, sigmoid(z))
    }
    fn predict(&self, x: &[f64; DIM]) -> f64 {
        self.forward(x).1
    }
    fn update(&mut self, x: &[f64; DIM], gold: bool) {
        let (hidden, output) = self.forward(x);
        let err = output - if gold { 1.0 } else { 0.0 };
        let rate = 0.03;
        for (h, &v) in hidden.iter().enumerate() {
            let offset = h * (DIM + 2);
            let delta = err * self.p[offset + DIM + 1] * (1.0 - v * v);
            for (j, &f) in x.iter().enumerate() {
                self.p[offset + j] -= rate * delta * f;
            }
            self.p[offset + DIM] -= rate * delta;
            self.p[offset + DIM + 1] -= rate * err * v;
        }
        self.p[PARAMS - 1] -= rate * err;
    }
}
fn train(rows: &[([f64; DIM], bool)], seed: u64) -> Model {
    let mut rng = Rng(seed);
    let mut model = Model::new(&mut rng);
    let mut order: Vec<_> = (0..rows.len()).collect();
    for _ in 0..8 {
        for i in (1..order.len()).rev() {
            let j = (rng.next() % (i + 1) as u64) as usize;
            order.swap(i, j);
        }
        for i in order.iter().copied() {
            model.update(&rows[i].0, rows[i].1);
        }
    }
    model
}

fn serialize(models: &[Model; 3]) -> String {
    let mut s = format!("edge177-v1 {:016x}", CORPUS_HASH);
    for (seed, model) in SEEDS.iter().zip(models) {
        write!(&mut s, " {seed}").unwrap();
        for p in model.p {
            write!(&mut s, " {:.17e}", p).unwrap();
        }
    }
    s
}
fn deserialize(weights: &str) -> Option<[Model; 3]> {
    if weights.lines().count() != 1 {
        return None;
    }
    let mut fields = weights.split_ascii_whitespace();
    if fields.next()? != "edge177-v1" || fields.next()? != format!("{CORPUS_HASH:016x}") {
        return None;
    }
    let mut models = std::array::from_fn(|_| Model { p: [0.0; PARAMS] });
    for (seed, model) in SEEDS.iter().zip(&mut models) {
        if fields.next()?.parse::<u64>().ok()? != *seed {
            return None;
        }
        for p in &mut model.p {
            *p = fields.next()?.parse::<f64>().ok()?;
            if !p.is_finite() || p.abs() > 1e3 {
                return None;
            }
        }
    }
    if fields.next().is_some() {
        return None;
    }
    Some(models)
}

fn pinned_weights(weights: &str) -> Option<&str> {
    let line = weights
        .strip_suffix("\r\n")
        .or_else(|| weights.strip_suffix('\n'))
        .unwrap_or(weights);
    (line.len() == WEIGHTS_LEN && hash(line.as_bytes()) == WEIGHTS_HASH).then_some(line)
}

pub struct EdgeReader {
    lex: Lexicon,
    prior: f64,
    models: [Model; 3],
}
impl EdgeReader {
    /// Use the installed ADR 0177 model with the pinned EWT training archive.
    /// No fitting, example storage or dialogue text is involved.
    pub(crate) fn installed(corpus: &str) -> Option<Self> {
        Self::frozen(corpus, pinned_weights(INSTALLED_WEIGHTS)?)
    }

    pub fn frozen(corpus: &str, weights: &str) -> Option<Self> {
        let models = deserialize(weights)?;
        let data = parse(corpus, false)?;
        let prior = prior(&data);
        Some(Self {
            lex: data.lex,
            prior,
            models,
        })
    }
    pub fn baseline(&self, left: &str, right: &str) -> f64 {
        if !alpha(left) || !alpha(right) {
            return 0.0;
        }
        cheap(&features(&self.lex, self.prior, left, right), self.prior)
    }
    pub fn predict(&self, left: &str, right: &str) -> [f64; 3] {
        if !alpha(left) || !alpha(right) {
            return [0.0; 3];
        }
        let x = features(&self.lex, self.prior, left, right);
        self.models.each_ref().map(|m| m.predict(&x))
    }
}

#[derive(Default)]
struct Metrics {
    n: usize,
    tp: usize,
    fp: usize,
    tn: usize,
    fn_n: usize,
    hard_n: usize,
    hard_fp: usize,
    brier: f64,
    bins: [(usize, f64, usize); 10],
}
fn ratio(a: usize, b: usize) -> f64 {
    if b == 0 { 0.0 } else { a as f64 / b as f64 }
}
impl Metrics {
    fn add(&mut self, p: f64, row: Pair<'_>) {
        self.n += 1;
        let guess = p >= 0.5;
        match (guess, row.positive) {
            (true, true) => self.tp += 1,
            (true, false) => self.fp += 1,
            (false, true) => self.fn_n += 1,
            (false, false) => self.tn += 1,
        }
        if row.hard {
            self.hard_n += 1;
            self.hard_fp += usize::from(guess);
        }
        self.brier += (p - f64::from(row.positive)).powi(2);
        let bin = &mut self.bins[((p * 10.0) as usize).min(9)];
        bin.0 += 1;
        bin.1 += p;
        bin.2 += usize::from(row.positive);
    }
    fn output(&self, label: &str) {
        let ece = self
            .bins
            .iter()
            .map(|&(_, p, g)| (p - g as f64).abs())
            .sum::<f64>()
            / self.n as f64;
        println!(
            "{label} n={} tp={} fp={} tn={} fn={} accuracy={:.6} precision={:.6} recall={:.6} brier={:.6} ece={:.6} hard_fp={}/{} ({:.6})",
            self.n,
            self.tp,
            self.fp,
            self.tn,
            self.fn_n,
            ratio(self.tp + self.tn, self.n),
            ratio(self.tp, self.tp + self.fp),
            ratio(self.tp, self.tp + self.fn_n),
            self.brier / self.n as f64,
            ece,
            self.hard_fp,
            self.hard_n,
            ratio(self.hard_fp, self.hard_n)
        );
        print!("{label} bins n:mean_p:observed=");
        for &(n, p, g) in &self.bins {
            if n > 0 {
                print!(" {n}:{:.4}:{:.4}", p / n as f64, ratio(g, n));
            } else {
                print!(" 0:-:-");
            }
        }
        println!();
    }
}
fn evaluate(data: &Data<'_>, reader: &EdgeReader, original: Option<&[Model; 3]>) {
    let mut metric: [Metrics; 5] = std::array::from_fn(|_| Metrics::default());
    let mut unknown: [Metrics; 5] = std::array::from_fn(|_| Metrics::default());
    let mut disagreements = 0;
    let mut pairwise = [0; 3];
    let mut swap = [[0.0; 2]; 3];
    let mut positives = 0;
    let mut swap_decreases = [0; 3];
    let start = Instant::now();
    for &row in &data.test {
        let x = features(&data.lex, reader.prior, row.left, row.right);
        let p = reader.predict(row.left, row.right);
        if let Some(models) = original {
            for (m, &v) in models.iter().zip(&p) {
                assert_eq!(m.predict(&x).to_bits(), v.to_bits());
            }
        }
        let d = p.map(|v| v >= 0.5);
        disagreements += usize::from(d[0] != d[1] || d[1] != d[2]);
        for (index, (i, j)) in [(0, 1), (0, 2), (1, 2)].into_iter().enumerate() {
            pairwise[index] += usize::from(d[i] != d[j]);
        }
        let unseen =
            counts(&data.lex, row.left).total == 0 || counts(&data.lex, row.right).total == 0;
        for (i, prob) in [1.0, cheap(&x, reader.prior), p[0], p[1], p[2]]
            .into_iter()
            .enumerate()
        {
            metric[i].add(prob, row);
            if unseen {
                unknown[i].add(prob, row);
            }
        }
        if row.positive {
            positives += 1;
            let reverse = reader.predict(row.right, row.left);
            for i in 0..3 {
                swap[i][0] += p[i];
                swap[i][1] += reverse[i];
                swap_decreases[i] += usize::from(p[i] > reverse[i]);
            }
        }
    }
    for (i, label) in ["adjacency", "cheap", "seed11", "seed23", "seed47"]
        .into_iter()
        .enumerate()
    {
        metric[i].output(label);
        if unknown[i].n > 0 {
            unknown[i].output(&format!("unseen-{label}"));
        }
    }
    println!(
        "disagreements={disagreements}/{} pairwise={pairwise:?}",
        data.test.len()
    );
    for (i, seed) in SEEDS.into_iter().enumerate() {
        println!(
            "swap seed={seed} forward={:.6} reversed={:.6} decreases={}/{}",
            swap[i][0] / positives as f64,
            swap[i][1] / positives as f64,
            swap_decreases[i],
            positives
        );
    }
    println!("validation_elapsed_ms={}", start.elapsed().as_millis());
}
pub fn study(args: &[String]) {
    assert_eq!(
        args.len(),
        3,
        "usage: lesson_reasoning train-edges|check-edges corpus weights"
    );
    let corpus = fs::read_to_string(&args[1]).unwrap();
    let data = parse(&corpus, true).expect("pinned corpus required");
    let base = prior(&data);
    println!(
        "train_rows={} train_positive={} heldout_rows={} heldout_positive={} lexical_entries={}",
        data.train.len(),
        data.train.iter().filter(|x| x.positive).count(),
        data.test.len(),
        data.test.iter().filter(|x| x.positive).count(),
        data.lex.len()
    );
    let original = if args[0] == "train-edges" {
        let rows: Vec<_> = data
            .train
            .iter()
            .map(|r| (features(&data.lex, base, r.left, r.right), r.positive))
            .collect();
        let start = Instant::now();
        let models = SEEDS.map(|seed| train(&rows, seed));
        println!("training_elapsed_ms={}", start.elapsed().as_millis());
        use std::io::Write;
        let mut file = fs::File::create_new(&args[2]).expect("use an absent checkpoint path");
        writeln!(file, "{}", serialize(&models)).unwrap();
        Some(models)
    } else {
        assert_eq!(args[0], "check-edges");
        None
    };
    let weights = fs::read_to_string(&args[2]).unwrap();
    let reader = EdgeReader::frozen(&corpus, &weights).expect("frozen reader");
    assert!(EdgeReader::frozen(&corpus[..corpus.len() - 1], &weights).is_none());
    assert!(EdgeReader::frozen(&corpus, &format!("{weights} NaN")).is_none());
    let mut fields: Vec<_> = weights.split_ascii_whitespace().collect();
    fields[3] = "NaN";
    assert!(EdgeReader::frozen(&corpus, &fields.join(" ")).is_none());
    assert_eq!(reader.predict("!", "word"), [0.0; 3]);
    println!("pin, extra field, nonfinite and nonalphabetic controls passed");
    evaluate(&data, &reader, original.as_ref());
    if original.is_some() {
        println!("frozen weights roundtrip bitwise passed for every heldout pair");
    }
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn installed_weight_pin_checks_the_exact_line() {
        let line = pinned_weights(INSTALLED_WEIGHTS).unwrap();
        assert_eq!(pinned_weights(&format!("{line}\n")), Some(line));
        assert_eq!(pinned_weights(&format!("{line}\r\n")), Some(line));
        assert!(pinned_weights(&format!("{line}\n\n")).is_none());
        assert!(pinned_weights(&format!("{line} ")).is_none());
        assert!(pinned_weights(&format!("!{}", &line[1..])).is_none());
        assert!(deserialize(line).is_some());
    }

    /// Supply the independently SHA-256-verified EWT archive directory.
    #[test]
    #[ignore = "offline EWT held-out parity against manifest archive"]
    fn installed_edge_parity() {
        let archive = std::path::PathBuf::from(
            std::env::var_os("COROLLARY_REQUEST_HEAD_ARCHIVES").expect("EWT archive directory"),
        );
        let corpus = fs::read_to_string(archive.join("en_ewt-ud-train.conllu")).unwrap();
        let data = parse(&corpus, true).unwrap();
        let frozen = EdgeReader::frozen(&corpus, INSTALLED_WEIGHTS).unwrap();
        let installed = EdgeReader::installed(&corpus).unwrap();
        let original_prior =
            data.train.iter().filter(|x| x.positive).count() as f64 / data.train.len() as f64;
        assert_eq!(installed.prior.to_bits(), original_prior.to_bits());
        assert_eq!(data.test.len(), 29_461);
        assert_eq!(data.test.iter().filter(|x| x.positive).count(), 2_434);
        let original_models = deserialize(INSTALLED_WEIGHTS).unwrap();
        for row in &data.test {
            let x = features(&data.lex, original_prior, row.left, row.right);
            let baseline = cheap(&x, original_prior).to_bits();
            let scores = original_models.each_ref().map(|m| m.predict(&x).to_bits());
            for reader in [&frozen, &installed] {
                assert_eq!(reader.baseline(row.left, row.right).to_bits(), baseline);
                assert_eq!(
                    reader.predict(row.left, row.right).map(f64::to_bits),
                    scores
                );
            }
        }
        let inference = parse(&corpus, false).unwrap();
        assert!(inference.train.is_empty() && inference.test.is_empty());
        assert!(EdgeReader::installed(&corpus[..corpus.len() - 1]).is_none());
        let corrupted = format!("!{}", &corpus[1..]);
        assert!(EdgeReader::installed(&corrupted).is_none());
    }
}
