//! Research-only text rivals. The default pass has no role inputs.
#[path = "../lesson_controls.rs"]
mod controls;

use controls::{Guess, graph, predict};
use std::io::{self, BufRead};

fn render(output: Option<Guess>) -> String {
    output.map_or_else(
        || "-".to_owned(),
        |g| format!("{},{},{},{}", g.amount, g.output, g.divisor, g.unit),
    )
}

fn main() -> io::Result<()> {
    let args: Vec<String> = std::env::args().skip(1).collect();
    let supplied = match args.as_slice() {
        [] => false,
        [arg] if arg == "names" => true,
        _ => return Err(io::Error::other("expected raw text, or names")),
    };
    for line in io::stdin().lock().lines() {
        let line = line?;
        let fields = line.split('\t').collect::<Vec<_>>();
        let offset = if supplied { 3 } else { 0 };
        if !(offset + 5..=offset + 6).contains(&fields.len())
            || fields
                .iter()
                .any(|f| f.is_empty() || f.chars().count() > 1600)
        {
            return Err(io::Error::other("invalid trial input"));
        }
        let turns = &fields[offset..];
        if supplied {
            let [_, _, position, nearest] = predict(turns, [fields[0], fields[1]], fields[2]);
            println!("{}\t{}", render(position), render(nearest));
        } else {
            let [first, last, _, _] = predict(turns, ["", ""], "");
            println!(
                "{}\t{}\t{}",
                render(first),
                render(last),
                render(graph(turns))
            );
        }
    }
    Ok(())
}
