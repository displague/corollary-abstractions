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
        .with_file_name("ordinary-senses-v9.tsv");
    let predicates = Predicates::load(&projection)?;
    // With --compare each line is followed by what every skill offered.
    let compare = std::env::args().any(|a| a == "--compare");
    let mut session = Session::new(&resources, &predicates);
    if compare {
        session = session.comparing();
    }
    for line in io::stdin().lines() {
        let raw = line.map_err(|e| e.to_string())?;
        println!("{}", session.reply(&raw)?.json());
        if compare {
            let offers: Vec<_> = session.proposals().iter().map(|p| p.json()).collect();
            println!("[{}]", offers.join(","));
        }
    }
    Ok(())
}
