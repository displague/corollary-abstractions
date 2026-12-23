//! Independent client. Two columns of text in, ranked plans out. No evaluation keys.
use corollary_executor::v1::{
    agenda::{Priority, Reading, rank},
    relation_inputs::Span,
    reports::Report,
    source_scope::{Linear, Reader},
};
use std::{fs, path::PathBuf, time::Instant};
fn main() {
    let args: Vec<_> = std::env::args_os().skip(1).collect();
    assert_eq!(args.len(), 2, "CHECKPOINT_DIR RECORDS.tsv");
    let path = PathBuf::from(&args[0]);
    let load =
        |kind: &str, seed| fs::read_to_string(path.join(format!("{kind}-{seed}.txt"))).unwrap();
    let seeds = [11, 23, 47];
    let neural = seeds.map(|s| Reader::load(&load("reader", s)).unwrap());
    let shuffled = seeds.map(|s| Reader::load(&load("shuffled", s)).unwrap());
    let linear = seeds.map(|s| Linear::load(&load("linear", s)).unwrap());
    let rows = fs::read_to_string(&args[1]).unwrap();
    for method in ["fixed", "shorter", "reader", "linear", "shuffled"] {
        let mut ns = Vec::new();
        for (i, line) in rows.lines().enumerate() {
            let (a, b) = line.split_once('\t').unwrap();
            assert!(!b.contains('\t'));
            for (swap, texts) in [[a, b], [b, a]].into_iter().enumerate() {
                let reports = [0, 1].map(|turn| Report {
                    source: Span {
                        turn,
                        start: 0,
                        end: texts[turn].chars().count(),
                    },
                    lot: turn,
                });
                let priority = match method {
                    "fixed" => Priority::Fixed,
                    "shorter" => Priority::Shorter,
                    "reader" => Priority::Neural(&neural),
                    "linear" => Priority::Linear(&linear),
                    "shuffled" => Priority::Neural(&shuffled),
                    _ => unreachable!(),
                };
                let t = Instant::now();
                let plans = rank(&texts, reports, priority).unwrap();
                ns.push(t.elapsed().as_nanos());
                let mut scores = ["-".to_owned(), "-".to_owned(), "-".to_owned()];
                let order: String = plans
                    .iter()
                    .map(|p| {
                        let j = match p.reading {
                            Reading::First => 0,
                            Reading::Second => 1,
                            Reading::Both => 2,
                        };
                        if let Some(s) = p.score {
                            scores[j] = s.to_string()
                        }
                        ['A', 'B', 'C'][j]
                    })
                    .collect();
                println!("{method}\t{i}\t{swap}\t{order}\t{}", scores.join("\t"));
            }
        }
        ns.sort_unstable();
        eprintln!(
            "{method} rows {} rank_ns p50 {} p95 {}",
            ns.len(),
            ns[ns.len() / 2],
            ns[ns.len() * 95 / 100]
        );
    }
}
