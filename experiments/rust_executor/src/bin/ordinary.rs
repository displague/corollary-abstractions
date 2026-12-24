//! Direct line client of the same library used by ordinary chat and HTTP.
use corollary_executor::v1::{
    grammar::EWT_TRAIN_PIN as PIN,
    language::Resources,
    session::{Predicates, Session},
};
use std::{fs, io};

fn main() -> Result<(), String> {
    let text = fs::read_to_string(PIN.source).map_err(|e| e.to_string())?;
    let resources = Resources::from_pinned_conllu(PIN, &text).map_err(|e| format!("{e:?}"))?;
    let projection = std::env::current_exe()
        .map_err(|e| e.to_string())?
        .with_file_name("ordinary-senses-v7.tsv");
    let predicates = Predicates::load(&projection)?;
    let mut session = Session::new(&resources, &predicates);
    for line in io::stdin().lines() {
        let raw = line.map_err(|e| e.to_string())?;
        println!("{}", session.reply(&raw)?.json());
    }
    Ok(())
}
