//! Puts the authored entries of `data/` into the program, so that it can say
//! what density is without reading files (ADR 0251).
#[path = "src/json.rs"]
mod json;
use json::Json;
use std::{env, fmt::Write, fs, path::Path};

fn main() {
    let data = Path::new("../../data");
    println!("cargo:rerun-if-changed=build.rs");
    println!("cargo:rerun-if-changed=src/json.rs");
    println!("cargo:rerun-if-changed=../../data");
    let mut names: Vec<_> = fs::read_dir(data)
        .expect("the corpus in data/")
        .map(|d| d.expect("data/").file_name().into_string().expect("a plain name"))
        // Ingested statements have no meaning written for a person.
        .filter(|n| n != "lean_workbook" && !n.starts_with("ingested_"))
        .collect();
    names.sort();
    let mut out = String::new();
    for name in names {
        let path = data.join(&name).join("nodes.json");
        let Ok(text) = fs::read_to_string(&path) else { continue };
        println!("cargo:rerun-if-changed={}", path.display());
        let nodes = Json::read(&text).unwrap_or_else(|e| panic!("{name}: {e}"));
        for n in nodes.get("statement_nodes").and_then(Json::list).expect("statement_nodes") {
            let at = |path: &[&str]| path.iter().try_fold(n, |n, k| n.get(k));
            let text = |path: &[&str]| at(path).and_then(Json::text).unwrap_or("").replace(['\t', '\n', '\r'], " ");
            let conditions: Vec<_> = at(&["semantic_interpretation", "regularity_conditions"])
                .and_then(Json::list)
                .unwrap_or(&[])
                .iter()
                .filter_map(Json::text)
                .collect();
            let symbols: Vec<_> = at(&["symbol_lexicon", "symbols"])
                .and_then(Json::list)
                .unwrap_or(&[])
                .iter()
                .filter_map(|s| Some(format!("{}|{}", s.get("symbol")?.text()?, s.get("description")?.text()?)))
                .collect();
            writeln!(
                out,
                "{name}\t{}\t{}\t{}\t{}\t{}\t{}",
                text(&["statement_id"]),
                text(&["title"]),
                text(&["semantic_interpretation", "statement_meaning"]),
                text(&["formal_statement", "canonical_ascii"]),
                conditions.join("; ").replace(['\t', '\n', '\r'], " "),
                symbols.join("||").replace(['\t', '\n', '\r'], " "),
            )
            .expect("text");
        }
    }
    let to = Path::new(&env::var("OUT_DIR").expect("cargo")).join("library.tsv");
    fs::write(to, out).expect("write the library");
}
