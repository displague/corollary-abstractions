//! Replay the same raw dialogue against fixed component ablations.
//! One raw user message per line, reset between dialogues. No answer key.
use corollary_executor::v1::{
    grammar::EWT_TRAIN_PIN as PIN,
    language::Resources,
    session::{PairCheck, Policy, Predicates, Session},
};
use std::{fs, io, path::Path};

fn main() -> Result<(), String> {
    let text = fs::read_to_string(PIN.source).map_err(|e| e.to_string())?;
    let r = Resources::from_pinned_conllu(PIN, &text).map_err(|e| format!("{e:?}"))?;
    let projection =
        Path::new(env!("CARGO_MANIFEST_DIR")).join("target/release/ordinary-senses-v8.tsv");
    let policies = [
        Policy::Before,
        Policy::RateOnly,
        Policy::RequestOnly,
        Policy::Structural,
        Policy::Joint,
    ];
    let mut lexicons = policies
        .into_iter()
        .map(|p| Predicates::load(&projection).map(|l| l.with_policy(p)))
        .collect::<Result<Vec<_>, _>>()?;
    let mut labels = policies
        .into_iter()
        .map(|p| format!("{p:?}"))
        .collect::<Vec<_>>();
    for mode in [
        PairCheck::Advisory,
        PairCheck::NoReview,
        PairCheck::ExactUnit,
        PairCheck::BeforeClaims,
        PairCheck::WholeFrame,
    ] {
        lexicons.push(Predicates::load(&projection)?.with_pair_check(mode));
        labels.push(format!("{mode:?}"));
    }
    let mut sessions = lexicons
        .iter()
        .map(|l| Session::new(&r, l))
        .collect::<Vec<_>>();
    for line in io::stdin().lines() {
        let raw = line.map_err(|e| e.to_string())?;
        let mut replies = Vec::new();
        for (p, session) in labels.iter().zip(&mut sessions) {
            replies.push(format!(r#""{p}":{}"#, session.reply(&raw)?.json()));
        }
        println!("{{{}}}", replies.join(","));
    }
    Ok(())
}
