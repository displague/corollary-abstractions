//! Offline scoring only. The only labels available here are training labels.
use corollary_executor::v1::source_scope::{Features, Linear, Reader, fit};
use std::{fs, io::Write, path::Path, time::Instant};
const SEEDS: [u64; 3] = [11, 23, 47];
type Scores = [f64; 3];
fn main() {
    let start = Instant::now();
    let args: Vec<_> = std::env::args().skip(1).collect();
    assert!(
        matches!(&args[..],[mode,_,_] if mode=="fit"||mode=="predict"),
        "fit TRAIN NEW_DIRECTORY | predict DIRECTORY INPUT"
    );
    let save = args[0] == "fit";
    let dir = Path::new(&args[if save { 2 } else { 1 }]);
    let train = if save {
        Path::new(&args[1]).to_owned()
    } else {
        dir.join("train.tsv")
    };
    let raw = fs::read_to_string(train).unwrap();
    let data: Vec<_> = raw
        .lines()
        .map(|line| {
            let mut row = line.split('\t');
            let field = row.next().unwrap();
            let label = ["A", "B", "C"].iter().position(|&v| v == field).unwrap();
            let pair = Features::pair(row.next().unwrap(), row.next().unwrap()).unwrap();
            assert!(row.next().is_none());
            (pair, label)
        })
        .collect();
    for j in 0..3 {
        assert_eq!(data.iter().filter(|(_, l)| *l == j).count(), 30)
    }
    if save {
        fs::create_dir(dir).unwrap();
        fs::write(dir.join("train.tsv"), raw).unwrap();
        for seed in SEEDS {
            let (n, l) = fit(&data, seed, false).unwrap();
            let (s, _) = fit(&data, seed, true).unwrap();
            for (name, text) in [
                ("linear", l.checkpoint()),
                ("reader", n.checkpoint()),
                ("shuffled", s.checkpoint()),
            ] {
                fs::write(dir.join(format!("{name}-{seed}.txt")), text).unwrap()
            }
        }
        eprintln!("fit_us {}", start.elapsed().as_micros());
        return;
    }
    let models = SEEDS.map(|seed| {
        let read = |name: &str| fs::read_to_string(dir.join(format!("{name}-{seed}.txt"))).unwrap();
        (
            Reader::load(&read("reader")).unwrap(),
            Reader::load(&read("shuffled")).unwrap(),
            Linear::load(&read("linear")).unwrap(),
        )
    });
    let reverse = data
        .iter()
        .map(|(x, l)| (x.reverse(), [1, 0, 2][*l]))
        .collect::<Vec<_>>();
    let one_hot = |j: usize| std::array::from_fn(|i| if i == j { 1. } else { 0. });
    let mean = |p: [Scores; 3]| std::array::from_fn(|i| (p[0][i] + p[1][i] + p[2][i]) / 3.);
    let mut us = Vec::new();
    let mut stdout = std::io::BufWriter::new(std::io::stdout().lock());
    for (i, line) in fs::read_to_string(&args[2]).unwrap().lines().enumerate() {
        let (a, b) = line.split_once('\t').unwrap();
        assert!(!b.contains('\t'));
        let now = Instant::now();
        let x = Features::pair(a, b).unwrap();
        let primary = models.each_ref().map(|(n, _, _)| n.scores(&x));
        let prediction: Scores = mean(primary);
        us.push(now.elapsed().as_nanos());
        let mut emit = |name: &str, p: Scores| {
            writeln!(stdout, "{name}\t{i}\t{}\t{}\t{}", p[0], p[1], p[2]).unwrap()
        };
        emit("reader", prediction);
        for (seed, p) in SEEDS.into_iter().zip(primary) {
            emit(&format!("reader-{seed}"), p);
        }
        emit(
            "shuffled",
            mean(models.each_ref().map(|(_, s, _)| s.scores(&x))),
        );
        emit(
            "linear",
            mean(models.each_ref().map(|(_, _, l)| l.scores(&x))),
        );
        let nearest = data
            .iter()
            .chain(&reverse)
            .map(|(y, k)| (x.similarity(y), *k))
            .max_by(|a, b| a.0.total_cmp(&b.0))
            .unwrap()
            .1;
        emit("nearest", one_hot(nearest));
        emit("first", one_hot(0));
        emit("last", one_hot(1));
        emit("ask", one_hot(2));
    }
    stdout.flush().unwrap();
    us.sort_unstable();
    eprintln!(
        "rows {} primary_ns p50 {} p95 {} all_us {}",
        us.len(),
        us[us.len() / 2],
        us[us.len() * 95 / 100],
        start.elapsed().as_micros()
    );
}
