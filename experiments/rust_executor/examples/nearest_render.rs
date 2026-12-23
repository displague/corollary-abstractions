//! Shadow of the v0.6 rendering control. One ordered UTF-8 line per item.
use corollary_executor::v1::retrieval::nearest;
use std::{env, fs, time::Instant};

fn main() {
    let args: Vec<_> = env::args_os().skip(1).collect();
    assert_eq!(args.len(), 2, "POOL TARGETS");
    let source = fs::read_to_string(&args[0]).unwrap();
    let targets = fs::read_to_string(&args[1]).unwrap();
    let pool: Vec<_> = source.lines().collect();
    let t = Instant::now();
    let mut n = 0;
    let mut hits = 0;
    let mut total = 0.0;
    let mut correction = 0.0;
    for q in targets.lines() {
        let (id, d) = nearest(q, &pool).expect("empty source pool");
        let denominator = q.chars().count().max(pool[id].chars().count()).max(1);
        // Compensated sum of nonnegative per-row similarities. Straight addition
        // differed from the recorded Python 3.13 mean by two ulps.
        let x = 1.0 - d as f64 / denominator as f64;
        let next = total + x;
        correction += if total >= x {
            (total - next) + x
        } else {
            (x - next) + total
        };
        total = next;
        hits += usize::from(d == 0);
        n += 1;
        println!("{id}\t{d}");
    }
    assert!(n > 0);
    println!("summary\t{n}\t{hits}\t{}", (total + correction) / n as f64);
    eprintln!("queries_us {}", t.elapsed().as_micros());
}
