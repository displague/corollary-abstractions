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
            let all = |path: &[&str], of: &[&str]| {
                let list = at(path).and_then(Json::list).unwrap_or(&[]);
                let text = |n: &Json| of.iter().try_fold(n, |n, k| n.get(k)).and_then(Json::text).unwrap_or("").to_owned();
                list.iter().map(text).collect::<Vec<_>>().join("|").replace(['\t', '\n', '\r'], " ")
            };
            writeln!(
                out,
                "{name}\t{}\t{}\t{}\t{}\t{}\t{}\t{}\t{}\t{}\t{}\t{}\t{}",
                text(&["statement_id"]),
                text(&["title"]),
                text(&["semantic_interpretation", "statement_meaning"]),
                text(&["formal_statement", "canonical_ascii"]),
                conditions.join("; ").replace(['\t', '\n', '\r'], " "),
                symbols.join("||").replace(['\t', '\n', '\r'], " "),
                text(&["epistemic_status"]),
                all(&["verified_by"], &["system"]),
                all(&["verified_by"], &["reference"]),
                at(&["provenance"]).and_then(Json::list).and_then(|l| l.first()?.get("bibliographic_entry")?.text()).unwrap_or("").replace(['\t', '\n', '\r'], " "),
                all(&["inferential_links", "special_case_of"], &[]),
                all(&["inferential_links", "generalizes"], &[]),
            )
            .expect("text");
        }
    }
    let to = Path::new(&env::var("OUT_DIR").expect("cargo")).join("library.tsv");
    fs::write(to, out).expect("write the library");
    twins();
}

/// Which entries have one form, as `scripts/match_signatures.py` found them:
/// the strictest reading first.
fn twins() {
    let path = "../../reports/signature_matches.json";
    println!("cargo:rerun-if-changed={path}");
    let found = Json::read(&fs::read_to_string(path).expect("the matcher's report")).expect("JSON");
    let mut out = String::new();
    for (level, name) in [("same", "typed_twin_groups"), ("sign", "family_twin_groups_beyond_typed"), ("shape", "shape_twin_groups")] {
        for g in found.get(name).and_then(Json::list).expect("groups") {
            let ids: Vec<&str> = g
                .get("members")
                .and_then(Json::list)
                .unwrap_or(&[])
                .iter()
                .filter(|m| m.get("discipline").and_then(Json::text).is_some_and(|d| d != "lean_workbook" && !d.starts_with("ingested_")))
                .filter_map(|m| m.get("statement_id")?.text())
                .collect();
            if ids.len() > 1 {
                writeln!(out, "{level}\t{}\t{}", g.get("skeleton").and_then(Json::text).unwrap_or(""), ids.join("|")).expect("text");
            }
        }
    }
    fs::write(Path::new(&env::var("OUT_DIR").expect("cargo")).join("twins.tsv"), out).expect("write the twins");
}
