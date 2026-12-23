//! Read the predictions *after* the separate ranking process has exited.
//! This grader does not call the predictor or pass it any assessment keys.
use std::{collections::BTreeSet, fs, path::PathBuf};

fn read(name: &str) -> String {
    fs::read_to_string(
        PathBuf::from(env!("CARGO_MANIFEST_DIR"))
            .join("..")
            .join(name),
    )
    .unwrap()
}
fn words(s: &str) -> Vec<String> {
    let mut tokens: Vec<_> = s
        .split(|c: char| !c.is_alphabetic())
        .filter(|s| !s.is_empty())
        .map(str::to_lowercase)
        .collect();
    tokens.sort();
    tokens
}
fn read_key(name: &str) -> Vec<u8> {
    let l: Vec<_> = read(name)
        .lines()
        .map(|v| match v {
            "A" => b'A',
            "B" => b'B',
            "C" => b'C',
            _ => panic!("bad key"),
        })
        .collect();
    assert_eq!(l.len(), 24);
    l
}
#[test]
fn the_contrasts_preserve_the_promised_inputs() {
    let raw = read("report_priority/input.tsv");
    let rows: Vec<_> = raw
        .lines()
        .map(|l| {
            let (a, b) = l.split_once('\t').unwrap();
            assert!(!b.contains('\t') && !a.trim().is_empty() && !b.trim().is_empty() && a != b);
            [a, b]
        })
        .collect();
    assert_eq!(rows.len(), 24);
    let mut unique = BTreeSet::new();
    for mut r in rows.iter().copied() {
        r.sort();
        assert!(unique.insert(r));
    }
    let key = read_key("report_priority/author.txt");
    let other = read_key("report_priority/second.txt");
    assert_eq!(key, other, "unexpected change in the second reading");
    for (i, ps) in rows.chunks_exact(2).enumerate() {
        assert_ne!(key[i * 2], key[i * 2 + 1]);
        for j in 0..2 {
            let (a, b) = (ps[0][j], ps[1][j]);
            assert_eq!(words(a), words(b));
            if i >= 6 {
                let erase = |s: &str| {
                    s.chars()
                        .filter(|c| !c.is_ascii_digit())
                        .collect::<String>()
                };
                assert_eq!(erase(a), erase(b));
            } else {
                assert!(!a.chars().chain(b.chars()).any(|c| c.is_ascii_digit()));
            }
        }
    }
}

const METHODS: [&str; 5] = ["fixed", "shorter", "reader", "linear", "shuffled"];
fn grade(path: &str, key: &[u8], contrast: bool) -> String {
    let mut result = String::new();
    let raw = read(path);
    let mut rows = raw.lines();
    for (m, method) in METHODS.iter().enumerate() {
        let mut ranks = [[0usize; 24]; 2];
        let mut same = [0; 2];
        let mut delta = 0f64;
        let mut last = [[0.; 3]; 2];
        let mut previous = [""; 2];
        for (i, &label) in key.iter().enumerate() {
            for s in 0..2 {
                let line = rows.next().unwrap().split('\t').collect::<Vec<_>>();
                assert_eq!(line.len(), 7);
                assert_eq!(line[0], *method);
                assert_eq!(line[1], i.to_string());
                assert_eq!(line[2], s.to_string());
                let mut sorted = line[3].as_bytes().to_owned();
                sorted.sort();
                assert_eq!(sorted, b"ABC");
                let want = match (s, label) {
                    (1, b'A') => b'B',
                    (1, b'B') => b'A',
                    _ => label,
                };
                ranks[s][i] = 1 + line[3].bytes().position(|v| v == want).unwrap();
                if m >= 2 {
                    let p = [4, 5, 6].map(|k| line[k].parse::<f64>().unwrap());
                    assert!(p.iter().all(|v| (0.0..=1.).contains(v)));
                    assert!((p.iter().sum::<f64>() - 1.).abs() < 1e-8);
                    let mut labels = *b"ABC";
                    labels.sort_by(|&a, &b| {
                        p[(b - b'A') as usize].total_cmp(&p[(a - b'A') as usize])
                    });
                    assert_eq!(line[3].as_bytes(), labels);
                    if contrast && i % 2 == 1 {
                        for (v, w) in p.into_iter().zip(last[s]) {
                            delta = delta.max((v - w).abs());
                        }
                    }
                    if s == 1 {
                        assert_eq!(p, [last[0][1], last[0][0], last[0][2]])
                    }
                    last[s] = p;
                } else {
                    assert_eq!(&line[4..], &["-"; 3]);
                }
                if i % 2 == 1 && line[3] == previous[s] {
                    same[s] += 1
                }
                previous[s] = line[3];
            }
        }
        if contrast && m >= 2 {
            assert!(delta < 1e-8, "{method} max delta {delta:e}");
        }
        for s in 0..2 {
            let r = ranks[s];
            let hits = |k| r.iter().filter(|&&v| v <= k).count();
            let pairs = |k| {
                r.chunks_exact(2)
                    .filter(|pair| pair.iter().all(|&v| v <= k))
                    .count()
            };
            let p = if contrast {
                format!("{}\t{}\t{}", pairs(1), pairs(2), same[s])
            } else {
                "-\t-\t-".into()
            };
            result.push_str(&format!(
                "{method}\t{s}\t{}\t{}\t{:.5}\t{p}\n",
                hits(1),
                hits(2),
                r.iter().sum::<usize>() as f64 / 24.
            ));
        }
    }
    assert!(rows.next().is_none());
    result
}

#[test]
fn independent_rank_grades() {
    let mut summary =
        String::from("panel\tmethod\tswap\ttop1\ttop2\tmean_rank\tpair1\tpair2\tsame_order\n");
    for (panel, key, path) in [
        (
            "author",
            "report_priority/author.txt",
            "report_priority/plans.tsv",
        ),
        (
            "second",
            "report_priority/second.txt",
            "report_priority/plans.tsv",
        ),
        (
            "opened",
            "authority/fresh-author.txt",
            "report_priority/opened.tsv",
        ),
    ] {
        let result = grade(path, &read_key(key), panel != "opened");
        for line in result.lines() {
            summary.push_str(&format!("{panel}\t{line}\n"));
        }
    }
    assert_eq!(
        read("report_priority/grades.tsv").replace("\r\n", "\n"),
        summary
    );
}

// Differential replay is separate from grade(). There is no evaluation key here.
#[test]
fn ordered_token_addresses_distinguish_what_the_readers_collapse() {
    use corollary_executor::v1::{
        agenda::{Priority, Reading, rank},
        relation_inputs::{Span, tokenize},
        reports::Report,
        source_scope::{Linear, Reader},
    };
    let seeds = [11, 23, 47];
    let readers = |kind: &str| {
        seeds.map(|s| Reader::load(&read(&format!("authority/{kind}-{s}.txt"))).unwrap())
    };
    let neural = readers("reader");
    let shuffled = readers("shuffled");
    let linear = seeds.map(|s| Linear::load(&read(&format!("authority/linear-{s}.txt"))).unwrap());
    for (input, plans) in [
        ("report_priority/input.tsv", "plans"),
        ("authority/fresh-original.tsv", "opened"),
    ] {
        let raw = read(input);
        let saved = read(&format!("report_priority/{plans}.tsv"));
        let mut rows = saved.lines();
        assert_eq!(raw.lines().count(), 24);
        for method in METHODS {
            let mut previous = None;
            for (i, line) in raw.lines().enumerate() {
                let (a, b) = line.split_once('\t').unwrap();
                if plans == "plans" && method == "fixed" {
                    let pair = [a, b].map(|s| {
                        tokenize(0, s)
                            .into_iter()
                            .map(|t| {
                                assert_eq!(t.span.text(&[s]).unwrap().to_lowercase(), t.key);
                                t.key
                            })
                            .collect::<Vec<_>>()
                    });
                    if i % 2 == 1 {
                        assert_ne!(previous.as_ref(), Some(&pair));
                    }
                    previous = Some(pair);
                }
                for h in [[a, b], [b, a]] {
                    let reports = [0, 1].map(|turn| Report {
                        source: Span {
                            turn,
                            start: 0,
                            end: h[turn].chars().count(),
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
                    let order = rank(&h, reports, priority).unwrap();
                    let line = rows.next().unwrap().split('\t').collect::<Vec<_>>();
                    for (j, p) in order.iter().enumerate() {
                        assert_eq!(p.reports, reports);
                        let k = match p.reading {
                            Reading::First => 0,
                            Reading::Second => 1,
                            Reading::Both => 2,
                        };
                        assert_eq!(line[3].as_bytes()[j], b"ABC"[k]);
                        if let Some(x) = p.score {
                            assert!((x - line[4 + k].parse::<f64>().unwrap()).abs() < 1e-8)
                        } else {
                            assert_eq!(line[4 + k], "-");
                        }
                    }
                }
            }
        }
        assert!(rows.next().is_none());
    }
}
