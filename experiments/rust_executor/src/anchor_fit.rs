//! Paired supervision from the two original positive training splits.
//! No command-line input is read until all three weights match.
use super::*;

// Generate the two readings of the same training sentence. Splice only
// full contiguous number+item spans. The shared labels are unchanged.
fn joined(first: &Row, second: &Row, cc: &str, r: &Resources, lex: &Predicates) -> Vec<Row> {
    let bounds = |row: &Row| {
        let start = row.y.iter().position(|&k| k == 1)?;
        let end = row.y.iter().rposition(|&k| k == 2)? + 1;
        (end > start + 1 && row.y[start + 1..end].iter().all(|&k| k == 2)).then_some(start..end)
    };
    let (Some(a), Some(b)) = (bounds(first), bounds(second)) else {
        return vec![];
    };
    if first.ts[a.end - 1].key == second.ts[b.end - 1].key {
        return vec![];
    }
    let mut words = first.ts.iter().map(|t| t.key.as_str()).collect::<Vec<_>>();
    words.splice(
        a.end..a.end,
        std::iter::once(cc).chain(second.ts[b.clone()].iter().map(|t| t.key.as_str())),
    );
    let ts = tokenize(0, &words.join(" "));
    let mut y = first.y.clone();
    y.splice(a.end..a.end, std::iter::repeat_n(0, 1 + b.len()));
    assert_eq!(y.len(), ts.len());
    let mut other = y.clone();
    other[a.clone()].fill(0);
    other[a.end + 1..a.end + 1 + b.len()].copy_from_slice(&second.y[b]);
    [y, other]
        .into_iter()
        .map(|y| {
            let gold = decode(&ts, &y, false);
            assert!(gold.is_some());
            Row {
                ts: ts.clone(),
                x: features(&ts, false, r, lex),
                y,
                gold,
                query: false,
            }
        })
        .collect()
}

fn check(rows: &[Row], r: &Resources, lex: &Predicates) {
    // Columns: adjacent, original, varied, three anchored seeds and majority.
    // Each trit gives neither, exact local pair only, or full tuple.
    let mut totals = [[0usize; 3]; 7];
    let mut codes = vec![];
    let mut denied = [0usize; 7]; // rows, original, varied, three seeds, majority
    for row in rows {
        if row.gold.is_none() {
            denied[0] += 1;
            for (i, w) in [&ORIGINAL, &WEIGHTS].into_iter().enumerate() {
                denied[i + 1] += usize::from(
                    Grounding::score(&row.ts, &row.x, row.query, w)
                        .accepted
                        .is_some(),
                );
            }
            let proposals = Grounding::arguments(&row.ts, r, lex);
            for i in 0..3 {
                denied[i + 3] +=
                    usize::from(proposals.iter().any(|(_, g)| g.readings[i].is_some()));
            }
            denied[6] += usize::from(proposals.iter().any(|(_, g)| g.accepted.is_some()));
            continue;
        }
        let gold = row.gold.unwrap();
        if gold.number.is_none() {
            continue;
        }
        let at = row.y.iter().position(|&k| k == 1).unwrap();
        let mut code = String::new();
        let mut add = |i: usize, pair: bool, full: bool| {
            let k = if full { 2 } else { usize::from(pair) };
            totals[i][k] += 1;
            code.push(char::from(b'0' + k as u8));
        };
        add(0, row.ts.get(at + 1).map(|t| t.span) == gold.item, false);
        let pair = |y: &[u8]| {
            y.iter().enumerate().all(|(i, &v)| {
                matches!(v, 1 | 2) == matches!(row.y[i], 1 | 2)
                    && (!matches!(v, 1 | 2) || row.y[i] == v)
            })
        };
        let majority = |g: &Grounding| g.labels.iter().filter(|y| pair(y)).count() >= 2;
        for (i, weights) in [&ORIGINAL, &WEIGHTS].into_iter().enumerate() {
            let g = Grounding::score(&row.ts, &row.x, false, weights);
            add(i + 1, majority(&g), g.accepted == Some(gold));
        }
        let found = Grounding::arguments(&row.ts, r, lex);
        let candidate = found
            .iter()
            .find(|(s, _)| Some(*s) == gold.number)
            .map(|(_, g)| g);
        for i in 0..3 {
            add(
                i + 3,
                candidate.is_some_and(|g| pair(&g.labels[i])),
                candidate.and_then(|g| g.readings[i]) == Some(gold),
            );
        }
        add(
            6,
            candidate.is_some_and(majority),
            candidate.and_then(|g| g.accepted) == Some(gold),
        );
        codes.push(code);
    }
    println!("anchor-test {totals:?} {codes:?}");
    println!("anchor-denials {denied:?}");
}

#[test]
#[ignore = "needs the pinned EWT training file and v7 OEWN projection"]
fn rebuild_anchors() {
    let root = Path::new(env!("CARGO_MANIFEST_DIR"));
    let pin = crate::grammar::EWT_TRAIN_PIN;
    let raw = fs::read_to_string(root.join("../..").join(pin.source)).unwrap();
    let r = Resources::from_pinned_conllu(pin, &raw).unwrap();
    let lex = Predicates::load(&root.join("target/release/ordinary-senses-v7.tsv")).unwrap();
    let cc = r.cues.counted_pair.keys().next().unwrap();
    let mut examples = vec![];
    for split in SETS {
        let facts = split
            .lines()
            .filter(|line| line.starts_with("fact\t"))
            .map(|s| parse(s, &r, &lex))
            .collect::<Vec<_>>();
        let mut split = vec![];
        for row in facts {
            let extra = vary(&row, &r, &lex);
            split.push(row);
            split.extend(extra);
        }
        for i in 0..split.len() {
            examples.extend(joined(
                &split[i],
                &split[(i + 7) % split.len()],
                cc,
                &r,
                &lex,
            ));
        }
        examples.extend(split);
    }
    for row in &mut examples {
        focus(&mut row.x, row.y.iter().position(|&k| k == 1).unwrap());
    }
    let start = std::time::Instant::now();
    let trainset = examples.iter().collect::<Vec<_>>();
    let weights = SEEDS.map(|seed| train(&trainset, seed));
    println!(
        "anchor-fit {} {}us {:?}",
        trainset.len(),
        start.elapsed().as_micros(),
        r.cues.counted_pair
    );
    if let Some(path) = std::env::var_os("COROLLARY_WRITE_ANCHORS") {
        use std::io::Write;
        let mut out = fs::File::create_new(path).unwrap();
        writeln!(out,"// @generated by rebuild_anchors. Seeds 17, 43, 89.\n#[rustfmt::skip]\nconst ANCHORED:[Weights;3]=[").unwrap();
        for net in weights {
            writeln!(out, "    [").unwrap();
            for chunk in net.chunks(16) {
                writeln!(
                    out,
                    "        {},",
                    chunk
                        .iter()
                        .map(i16::to_string)
                        .collect::<Vec<_>>()
                        .join(", ")
                )
                .unwrap();
            }
            writeln!(out, "    ],").unwrap();
        }
        writeln!(out, "];").unwrap();
        return;
    }
    assert!(weights == ANCHORED, "changed anchored fit");
    if let Some(path) = std::env::var_os("COROLLARY_ANCHOR_EVAL") {
        let input = fs::read_to_string(path).unwrap();
        let rows = input
            .lines()
            .filter(|s| !s.is_empty())
            .map(|s| parse(s, &r, &lex))
            .collect::<Vec<_>>();
        check(&rows, &r, &lex);
    }
}
