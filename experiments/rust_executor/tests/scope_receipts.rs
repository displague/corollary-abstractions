//! Add integrity checks around the frozen independent grader. This is
//! intentionally outside the reader and never part of a prediction process.
use corollary_executor::v1::source_scope::{Features, Linear, Reader};
use std::collections::BTreeSet;
use std::path::PathBuf;

fn asset(name: &str) -> String {
    std::fs::read_to_string(
        PathBuf::from(env!("CARGO_MANIFEST_DIR"))
            .join("../authority")
            .join(name),
    )
    .unwrap()
    .replace("\r\n", "\n")
}

#[allow(dead_code)]
mod independent {
    include!("../../authority/grade.rs");

    pub(super) fn check(
        pairs: &str,
        key: &str,
        predictions: &str,
        expected: &str,
        n: usize,
    ) -> BTreeMap<String, Vec<[f64; 3]>> {
        let labels = read_inputs(pairs, key).unwrap();
        assert_eq!(labels.len(), 2 * n);
        let methods = read_predictions(predictions, labels.len()).unwrap();
        assert_eq!(
            methods.keys().map(String::as_str).collect::<Vec<_>>(),
            [
                "ask",
                "first",
                "last",
                "linear",
                "nearest",
                "reader",
                "reader-11",
                "reader-23",
                "reader-47",
                "shuffled"
            ]
        );
        let mut output = format!("{HEADER}\n");
        for (name, probs) in &methods {
            output.push_str(&grade(&labels, probs).format(name));
            output.push('\n');
        }
        assert_eq!(output, expected);
        methods
    }
}
fn unique(s: &str) -> [String; 2] {
    let (a, b) = s.split_once('\t').unwrap();
    assert!(!b.contains('\t'));
    let mut pair = [a.trim().to_lowercase(), b.trim().to_lowercase()];
    assert_ne!(pair[0], pair[1]);
    pair.sort();
    pair
}
fn close(x: [f64; 3], y: [f64; 3]) {
    for i in 0..3 {
        assert!((x[i] - y[i]).abs() < 1e-8, "{x:?} {y:?}")
    }
}
#[test]
fn two_complete_trials_reproduce_from_the_frozen_checkpoints() {
    let mut seen = BTreeSet::new();
    let train = asset("train.tsv");
    for l in train.lines() {
        assert!(seen.insert(unique(l.split_once('\t').unwrap().1)))
    }
    assert_eq!(seen.len(), 90);
    let readers = [11, 23, 47].map(|seed| {
        let get = |kind: &str| asset(&format!("{kind}-{seed}.txt"));
        (
            seed,
            Reader::load(&get("reader")).unwrap(),
            Linear::load(&get("linear")).unwrap(),
            Reader::load(&get("shuffled")).unwrap(),
        )
    });
    for (name, n, key) in [("opened", 10, "opened"), ("fresh", 24, "fresh-author-all")] {
        let pairs = asset(&format!("{name}.tsv"));
        let labels = asset(&format!("{key}.txt"));
        let pred = asset(&format!("{name}-predictions.tsv"));
        let methods = independent::check(
            &pairs,
            &labels,
            &pred,
            &asset(&format!("{key}-scores.tsv")),
            n,
        );
        if name == "fresh" {
            let second = asset("fresh-second-all.txt");
            independent::check(
                &pairs,
                &second,
                &pred,
                &asset("fresh-second-all-scores.tsv"),
                n,
            );
            assert_eq!(labels, second);
            for (file, expanded) in [
                ("fresh-original.tsv", &pairs),
                ("fresh-author.txt", &labels),
                ("fresh-second.txt", &second),
            ] {
                assert_eq!(
                    asset(file).lines().collect::<Vec<_>>(),
                    expanded.lines().take(n).collect::<Vec<_>>()
                );
            }
        }
        for (i, row) in pairs.lines().enumerate() {
            if i < n {
                assert!(seen.insert(unique(row)))
            }
            let (a, b) = row.split_once('\t').unwrap();
            let x = Features::pair(a, b).unwrap();
            let mut sums = [[0.; 3]; 3];
            for (seed, r, l, s) in &readers {
                let p = r.scores(&x);
                close(methods[&format!("reader-{seed}")][i], p);
                for (total, probs) in sums.iter_mut().zip([p, l.scores(&x), s.scores(&x)]) {
                    for j in 0..3 {
                        total[j] += probs[j] / 3.
                    }
                }
            }
            for (label, total) in ["reader", "linear", "shuffled"].into_iter().zip(sums) {
                close(methods[label][i], total)
            }
        }
    }
    assert_eq!(seen.len(), 124);
}
