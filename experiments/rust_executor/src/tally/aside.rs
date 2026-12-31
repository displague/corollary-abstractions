//! Which messages have to do with each other (ADR 0247).
use super::*;

/// These reach back to several things said before.
const BACK: &[&str] = &["them", "those", "these", "they", "ones", "rest", "others", "all", "everything", "half"];

struct Said<'a> {
    reader: Reader<'a>,
    words: Vec<Token>,
}

fn said<'a>(text: &str, r: &'a Resources, lex: &'a Predicates) -> Said<'a> {
    let mut reader = Reader {
        r,
        lex,
        turn: 0,
        raw: text.chars().collect(),
        describing: BTreeMap::new(),
        roles: BTreeMap::new(),
        particles: BTreeMap::new(),
    };
    let words: Vec<Token> = tokenize(0, text).into_iter().filter(|t| t.word || t.digit).collect();
    reader.weigh(&words);
    reader.describe(&words);
    Said { reader, words }
}

/// "Amber" answers a choice. It is not a question.
pub(crate) fn asks(text: &str) -> bool {
    text.contains('?') || tokenize(0, text).iter().any(|t| matches!(t.key.as_str(), "how" | "what" | "who" | "where" | "which"))
}

/// Both name the same thing.
pub(crate) fn share(a: &str, b: &str, r: &Resources, lex: &Predicates) -> bool {
    let (a, b) = (said(a, r, lex), said(b, r, lex));
    let nouns = |s: &Said| s.words.iter().filter(|t| s.reader.class(t) == Some(Upos::Noun)).cloned().collect::<Vec<_>>();
    let others = nouns(&b);
    nouns(&a).iter().any(|x| others.iter().any(|y| a.reader.same_item(&x.key, y)))
}

/// A message answered from amounts of its own, that names nothing said in
/// `before`: "A baker makes 12 rolls and sells 5 of them. How many are left?"
pub(crate) fn apart(text: &str, uses: &[String], before: &[&str], r: &Resources, lex: &Predicates) -> bool {
    let Said { reader, words } = said(text, r, lex);
    let value = |t: &Token| lex.numbers.lookup(&t.key).map_or_else(|| t.key.clone(), |n| n.0.to_string());
    let back = words.iter().position(|t| BACK.contains(&t.key.as_str()));
    let noun = |t: &Token| reader.class(t) == Some(Upos::Noun);
    // "Tom took 4 of them": of what was reported.
    let own = back.is_none_or(|at| words[..at].windows(2).any(|w| w[0].digit && noun(&w[1])));
    let one_kind = |a: &str, b: &str| reader.belongs(a, b) == Belongs::Yes || reader.belongs(b, a) == Belongs::Yes;
    own && !uses.is_empty()
        && uses.iter().all(|u| words.iter().any(|t| value(t) == *u))
        && !before.iter().any(|b| {
            let other = said(b, r, lex);
            other.words.iter().filter(|t| other.reader.class(t) == Some(Upos::Noun)).any(|x| {
                words.iter().any(|t| reader.same_item(&x.key, t) || noun(t) && one_kind(&x.key, &t.key))
            })
        })
}
