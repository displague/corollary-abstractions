//! Offline training and cross-author checks only. No external test
//! data enters the fit. Rebuild runs with the pinned EWT and OEWN.
use super::*;
use std::{fs, path::Path};
const SETS: [&str; 2] = [
    include_str!("../fixtures/warehouse.tsv"),
    include_str!("../fixtures/garden.tsv"),
];
const SEEDS: [u64; 3] = [17, 43, 89];

struct Row {
    ts: Vec<Token>,
    query: bool,
    y: Vec<u8>,
    x: Vec<Features>,
    gold: Option<BindingSpans>,
}

fn parse(line: &str, r: &Resources, lex: &Predicates) -> Row {
    let (label, marked) = line.split_once('\t').unwrap();
    let mut text = String::new();
    let mut key = 0;
    let mut roles = vec![];
    for c in marked.chars() {
        match c {
            '#' if key == 1 => key = 0,
            '#' | '[' | '{' | '<' => {
                assert_eq!(key, 0);
                key = match c {
                    '#' => 1,
                    '[' => 2,
                    '{' => 3,
                    _ => 4,
                }
            }
            ']' | '}' | '>' => {
                assert_eq!(
                    key,
                    match c {
                        ']' => 2,
                        '}' => 3,
                        _ => 4,
                    }
                );
                key = 0
            }
            _ => {
                text.push(c);
                roles.push(key)
            }
        }
    }
    assert_eq!(key, 0);
    let ts = tokenize(0, &text);
    let query = text.trim_end().ends_with('?');
    let y: Vec<_> = ts
        .iter()
        .map(|t| {
            let at = roles[t.span.start];
            assert!(roles[t.span.start..t.span.end].iter().all(|&k| k == at));
            if label == "deny" { 0 } else { at }
        })
        .collect();
    let gold = decode(&ts, &y, query);
    assert_eq!(gold.is_some(), label != "deny", "{line}");
    let x = features(&ts, query, r, lex);
    Row {
        ts,
        query,
        x,
        y,
        gold,
    }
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

fn train(rows: &[&Row], seed: u64) -> Weights {
    let mut rng = Rng(seed);
    let mut w = [0.0; SIZE];
    for a in &mut w {
        *a = (rng.next() % 201) as f64 * 0.002 - 0.2;
    }
    let mut examples = rows
        .iter()
        .flat_map(|row| row.x.iter().zip(&row.y))
        .map(|(x, &y)| (x.map(|a| f64::from(a) / Q as f64), usize::from(y)))
        .collect::<Vec<_>>();
    for epoch in 0..32 {
        for i in (1..examples.len()).rev() {
            examples.swap(i, rng.next() % (i + 1));
        }
        for (x, y) in &examples {
            let dot = |a: usize, v: &[f64]| {
                w[a + v.len()] + v.iter().zip(&w[a..]).map(|(s, t)| s * t).sum::<f64>()
            };
            let h = std::array::from_fn::<_, HIDDEN, _>(|k| dot(k * (INPUTS + 1), x).max(0.0));
            let scores = std::array::from_fn::<_, CLASSES, _>(|k| dot(BH + k * (HIDDEN + 1), &h));
            let max = scores.iter().copied().fold(f64::NEG_INFINITY, f64::max);
            let exp = scores.map(|x| (x - max).exp());
            let sum = exp.iter().sum::<f64>();
            let mut dh = [0.0; HIDDEN];
            for (k, e) in exp.into_iter().enumerate() {
                let g = (f64::from(k == *y) - e / sum) * (0.025 / (1. + epoch as f64 * 0.05));
                let a = BH + k * (HIDDEN + 1);
                for j in 0..HIDDEN {
                    dh[j] += g * w[a + j];
                    w[a + j] += g * h[j];
                }
                w[a + HIDDEN] += g;
            }
            for (k, g) in dh.into_iter().enumerate() {
                if h[k] == 0.0 {
                    continue;
                }
                let a = k * (INPUTS + 1);
                for (v, z) in w[a..].iter_mut().zip(x) {
                    *v += g * z;
                }
                w[a + INPUTS] += g;
            }
        }
    }
    w.map(|x| (x * Q as f64).round().clamp(-32767., 32767.) as i16)
}

// Same representations and supervision, no learned hidden layer.
fn nearest(train: &[&Row], x: &Features) -> u8 {
    *train
        .iter()
        .flat_map(|row| row.x.iter().zip(&row.y))
        .min_by_key(|(t, _)| {
            x.iter()
                .zip(t.iter())
                .map(|(&a, &b)| i64::from(a - b).pow(2))
                .sum::<i64>()
        })
        .unwrap()
        .1
}

fn evaluate(test: &[Row], train: &[&Row], weights: &[Weights; 3], name: &str) {
    let mut stats = [[0usize; 5]; 5]; // fact, query, wrong positive, missing, false support
    let mut raw = vec![];
    let mut counts = [0usize; 3];
    for row in test {
        let project = |labels: Vec<u8>| decode(&row.ts, &labels, row.query);
        let mut p = weights
            .each_ref()
            .map(|w| project(row.x.iter().map(|x| classify(x, w)).collect()))
            .to_vec();
        p.push(
            p.iter()
                .flatten()
                .find(|&a| p.iter().flatten().filter(|&b| a == b).count() >= 2)
                .copied(),
        );
        p.push(project(row.x.iter().map(|x| nearest(train, x)).collect()));
        let bucket = if row.gold.is_none() {
            2
        } else {
            usize::from(row.query)
        };
        counts[bucket] += 1;
        let mut outcomes = [0; 5];
        for (i, prediction) in p.iter().enumerate() {
            let col = match (row.gold, prediction) {
                (Some(a), Some(b)) if a == *b => bucket,
                (Some(_), Some(_)) => 2,
                (Some(_), None) => 3,
                (None, Some(_)) => 4,
                (None, None) => continue,
            };
            stats[i][col] += 1;
            outcomes[i] = col + 1;
        }
        raw.push(outcomes);
    }
    println!("binding-eval {name} {counts:?} {stats:?}");
    println!("binding-rows {name} {raw:?}");
}

// Vary phrase length only in the training split. Labels supply boundaries,
// never a list of words to drop during inference.
fn vary(row: &Row, r: &Resources, lex: &Predicates) -> Vec<Row> {
    let mut out = vec![];
    for mask in 1..4 {
        let keep = |i: usize| {
            let k = row.y[i];
            !((k == 2 && mask & 1 != 0 || k == 3 && mask & 2 != 0) && row.y.get(i + 1) == Some(&k))
        };
        let ts: Vec<_> = row
            .ts
            .iter()
            .enumerate()
            .filter(|(i, _)| keep(*i))
            .map(|(_, t)| t.clone())
            .collect();
        if row.gold.is_some() && (ts == row.ts || out.iter().any(|v: &Row| v.ts == ts)) {
            continue;
        }
        let y: Vec<_> = row
            .y
            .iter()
            .enumerate()
            .filter(|(i, _)| keep(*i))
            .map(|(_, k)| *k)
            .collect();
        let query = row.query;
        let gold = decode(&ts, &y, query);
        assert_eq!(gold.is_some(), row.gold.is_some());
        let x = features(&ts, query, r, lex);
        out.push(Row {
            ts,
            query,
            y,
            x,
            gold,
        });
    }
    out
}

#[test]
#[ignore = "needs the pinned EWT training file and v7 OEWN projection"]
fn rebuild_bindings() {
    let root = Path::new(env!("CARGO_MANIFEST_DIR"));
    let raw =
        fs::read_to_string(root.join("../../data_sources/archives/ewt/en_ewt-ud-train.conllu"))
            .unwrap();
    let r = Resources::from_pinned_conllu(crate::grammar::EWT_TRAIN_PIN, &raw).unwrap();
    let lex = Predicates::load(&root.join("target/release/ordinary-senses-v7.tsv")).unwrap();
    let read = |s: &str| {
        s.lines()
            .filter(|s| !s.trim().is_empty())
            .map(|s| parse(s, &r, &lex))
            .collect::<Vec<_>>()
    };
    let sets = SETS.map(read);
    let fit = |rows: &[&Row]| {
        let start = std::time::Instant::now();
        let weights = SEEDS.map(|s| train(rows, s));
        println!(
            "binding-fit {} {}us",
            rows.len(),
            start.elapsed().as_micros()
        );
        weights
    };
    for i in 0..2 {
        let source: Vec<_> = sets[1 - i].iter().collect();
        evaluate(&sets[i], &source, &fit(&source), ["warehouse", "garden"][i]);
    }
    let all: Vec<_> = sets.iter().flatten().collect();
    let baseline = fit(&all);
    assert!(baseline == ORIGINAL, "changed original fit");
    let extra = sets.each_ref().map(|s| {
        s.iter()
            .flat_map(|row| vary(row, &r, &lex))
            .collect::<Vec<_>>()
    });
    for i in 0..2 {
        let rows = sets[1 - i].iter().chain(&extra[1 - i]).collect::<Vec<_>>();
        evaluate(
            &sets[i],
            &rows,
            &fit(&rows),
            ["varied_warehouse", "varied_garden"][i],
        );
    }
    let expanded = all
        .iter()
        .copied()
        .chain(extra.iter().flatten())
        .collect::<Vec<_>>();
    let weights = fit(&expanded);
    if let Some(path) = std::env::var_os("COROLLARY_WRITE_GROUNDING") {
        let mut out = String::from(
            "// @generated by grounding_fit::rebuild_bindings. Seed order 17, 43, 89.\n#[rustfmt::skip]\nconst WEIGHTS:[Weights;3]=[\n",
        );
        for net in &weights {
            out.push_str("    [\n");
            for block in net.chunks(16) {
                let nums = block
                    .iter()
                    .map(|v| v.to_string())
                    .collect::<Vec<_>>()
                    .join(", ");
                out.push_str(&format!("        {nums},\n"));
            }
            out.push_str("    ],\n");
        }
        out.push_str("];\n");
        use std::io::Write;
        fs::File::create_new(path)
            .unwrap()
            .write_all(out.as_bytes())
            .unwrap();
        return;
    }
    assert!(weights == WEIGHTS, "weights differ from the registered fit");
    if let Some(path) = std::env::var_os("COROLLARY_BINDING_EVAL") {
        let extra = fs::read_to_string(path).unwrap();
        let holdout = read(&extra);
        evaluate(&holdout, &all, &baseline, "original_independent");
        evaluate(&holdout, &expanded, &weights, "independent");
    }
}

#[test]
fn discontinuity_and_unsupported_statements_never_make_a_tuple() {
    let ts = tokenize(0, "3 small cups occupy a shelf");
    assert!(decode(&ts, &[1, 2, 2, 4, 0, 3], false).is_some());
    assert!(decode(&ts, &[1, 2, 0, 4, 2, 3], false).is_none());
    assert!(decode(&ts, &[1, 2, 2, 4, 0, 3], true).is_none());
    assert!(decode(&ts, &[0; 6], false).is_none());
}

#[path = "anchor_fit.rs"]
mod anchor_fit;
