use corollary_executor::{corollary_calculate, corollary_transition};
use std::hint::black_box;
use std::time::Instant;

fn main() {
    for round in 0..=5 {
        let mut sum = 0_i64;
        let start = Instant::now();
        for i in 0..100_000_i64 {
            let (op, a, b) = black_box((i % 4, 12 * (1 + i % 32), 3));
            let (tag, old, payload) = black_box((i % 3, 7, i % 32));
            sum += corollary_calculate(op, a, b);
            sum += corollary_transition(tag, old, payload);
        }
        let checksum = black_box(sum);
        let elapsed_ns = start.elapsed().as_nanos();
        assert_eq!(checksum, 27_383_339);
        if round != 0 {
            println!("round={round} elapsed_ns={elapsed_ns} checksum={checksum}");
        }
    }
}
