//! What the last reply took from the library, so that the next message can go
//! on about it: "the circle one", "has that been proved?", "what is it a
//! special case of?" and "where did you get that?" (ADR 0255).
//!
//! Each of these is read only if every word belongs to such a question, or
//! names an entry. Nothing here is guessed: the status, the proofs, the sources
//! and the links are the ones the entry was written with.
use crate::{
    library::{self, ASKING, Entry, OFFER, SORT, stem},
    phrase::{Word, sentences},
    session::{Kind, Reply},
};

#[derive(Default)]
pub(crate) struct Shelf {
    topic: Option<&'static Entry>,
    offered: Vec<&'static Entry>,
    made: Option<Made>,
    /// This reply goes on about the same entry.
    stays: bool,
}

/// How the last answer came about.
#[derive(Clone, Copy)]
enum Made {
    Sum,
    Reports,
    Lean,
    World,
}

/// Words that any of these questions may have.
const PLAIN: &[&str] = &[
    "is", "was", "are", "were", "am", "has", "have", "had", "been", "be", "being", "it", "that", "this", "these", "those", "they", "them", "the", "a", "an", "one", "law", "formula", "equation", "theorem", "identity", "rule", "result", "thing", "statement", "claim", "here", "ever", "actually", "really", "just", ",", "by", "anyone", "anybody", "someone", "somebody", "people", "we", "you", "can", "could", "do", "does", "did", "will", "would", "not", "and", "or", "so", "but", "then", "for", "of", "to", "in", "on", "at", "ok", "okay", "please", "tell", "me", "know", "known", "still", "always", "even", "though", "only", "already", "yet", "how", "what", "where", "who", "which", "any", "some", "there", "as", "with", "something", "anything", "else", "other", "also", "hey", "cool", "nice", "thanks", "wow", "hmm", "about", "if", "like", "kind", "sort", "exactly", "say", "much", "more", "than", "got", "get", "us", "really",
];

fn fits(words: &[Word], more: &[&str]) -> bool {
    words.iter().all(|w| PLAIN.contains(&w.key.as_str()) || more.contains(&w.key.as_str()))
}

const PROVED: &[&str] = &["proved", "proven", "proof", "proofs", "provable", "true", "truth", "certain", "certainty", "assumption", "assumptions", "assumed", "axiom", "guess", "fact", "facts", "verified", "guaranteed", "definition", "conjecture", "hypothesis", "checked", "established", "theory", "unproven", "unproved", "confirmed", "settled", "belief", "demonstrated", "shown"];
const PROVED_TOO: &[&str] = &["prove", "mathematically", "formally", "rigorously", "strictly", "technically", "experimentally", "everywhere", "hundred", "percent", "%", "100", "sure", "hold", "holds", "case", "scientists", "mathematicians", "believe", "think", "generally", "fully", "properly", "actual", "educated", "mathematical", "formal", "lean", "computer", "machine", "no", "yes", "taken", "granted", "given", "assume", "assuming", "accepted", "logically", "universally", "completely", "solid", "yeah", "right", "correct"];
const SPECIAL: &[&str] = &["special", "particular", "specific", "general", "broader", "bigger", "wider", "larger", "deeper", "generalize", "generalizes", "generalise", "generalises", "generalization", "generalisation", "generalizations", "generalisations", "generalized", "generalised", "instance", "specialization", "specialisation", "subset", "narrower", "simpler", "parent", "umbrella"];
const SPECIAL_TOO: &[&str] = &["case", "cases", "instances", "version", "versions", "form", "forms", "principle", "idea", "come", "comes", "came", "from", "follow", "follows", "derive", "derived", "derives", "part", "under", "fall", "falls", "belong", "belongs", "example", "examples", "itself", "behind", "into", "fit", "fits", "laws", "theorems", "formulas", "equations", "theory", "family", "main", "most", "sit", "sits", "give", "gives", "its", "have", "picture", "up", "down", "rules", "relate", "related", "list", "show", "concept", "reduce", "reduces", "no", "simply", "maybe", "perhaps", "out"];
const SOURCE: &[&str] = &["source", "sources", "cite", "cites", "cited", "citation", "citations", "reference", "references"];
const SOURCE_TOO: &[&str] = &["from", "come", "comes", "came", "find", "found", "learn", "learned", "learnt", "read", "hear", "heard", "look", "looked", "pull", "pulled", "up", "says", "said", "told", "according", "your", "information", "info", "answer", "fact", "book", "textbook", "website", "wikipedia", "paper", "originally", "give", "show", "check", "verify", "i", "no", "idea", "why", "should", "trust", "believe", "making", "make", "made", "knowledge", "data", "dictionary", "internet", "web", "online", "quote", "taken", "take", "took", "getting", "number", "numbers", "link", "my", "own"];

impl Shelf {
    /// The answer, if the message is one of these questions about the last reply
    /// or about an entry it names. `because` is where the last answer of the
    /// conversation came from.
    pub(crate) fn hear(&mut self, raw: &str, because: Option<&str>) -> Option<String> {
        if raw.chars().count() > 160 {
            return None;
        }
        let words: Vec<Word> = sentences(raw).into_iter().flat_map(|(w, _)| w).filter(|w| w.key != "\"").collect();
        if words.is_empty() || words.len() > 22 {
            return None;
        }
        if let Some(text) = self.pick(&words) {
            return Some(text);
        }
        let has = |list: &[&str]| words.iter().any(|w| list.contains(&w.key.as_str()));
        let is = |k: &str| has(&[k]);
        let pointed = has(&["it", "that", "this", "these", "those", "they", "them"]);
        let special = has(SPECIAL) && (!has(&["special", "particular", "specific"]) || has(&["case", "cases", "instance", "version", "versions", "form", "forms"]));
        let told = is("who") && has(&["says", "said", "told"]);
        let got = is("where") && has(&["from", "get", "got", "find", "found", "learn", "learned", "learnt", "read", "hear", "heard", "come", "comes", "came", "look", "looked", "pull", "pulled", "getting"]) && (is("you") || has(&["that", "this"]) || self.topic.is_some() && pointed);
        let know = is("how") && is("you") && is("know") && words.len() < 8;
        let making = is("you") && is("making") && is("up");
        let source = has(SOURCE) || told || got || know || making || is("according");
        if special && let Some((e, _)) = self.about(&words, &[SPECIAL, SPECIAL_TOO], true) {
            self.keep(e);
            return Some(special_case(e, has(&["cases", "versions", "examples", "instances", "narrower"])));
        }
        if source && let Some((e, _)) = self.about(&words, &[SOURCE, SOURCE_TOO], has(SOURCE) || is("come") || is("comes")) {
            self.keep(e);
            return Some(from(e));
        }
        if source && fits(&words, &[SOURCE, SOURCE_TOO].concat()) && (!is("i") || is("you")) && self.topic.is_none() {
            self.stays = true;
            if let Some(why) = because {
                return Some(why.to_owned());
            }
            let text = match self.made {
                Some(Made::Sum) => "I worked it out myself, with exact arithmetic. I didn't look it up.",
                Some(Made::Reports) => "I worked it out from what you told me in this chat. I didn't look it up.",
                Some(Made::World) => "It's from Simple English Wikipedia, as it stood in November 2023. I can't check it.",
                Some(Made::Lean) => "Lean told me. It's a program on this computer that checks proofs step by step.",
                None => {
                    self.stays = false;
                    return None;
                }
            };
            return Some(text.to_owned());
        }
        // "Can you prove it?" asks for the same.
        let proved = has(PROVED) || is("prove") && pointed;
        if proved && !is("not") | pointed && let Some((e, _)) = self.about(&words, &[PROVED, PROVED_TOO], !is("prove")) {
            self.keep(e);
            return Some(standing(e));
        }
        None
    }

    fn keep(&mut self, e: &'static Entry) {
        self.topic = Some(e);
        self.stays = true;
    }

    /// The entry it is about: the last one, or the one named by the words that
    /// do not belong to the question. The flag says that it was named.
    fn about(&self, words: &[Word], own: &[&[&str]], names: bool) -> Option<(&'static Entry, bool)> {
        let own = own.concat();
        if fits(words, &own) {
            return self.topic.map(|e| (e, false));
        }
        if !names {
            return None;
        }
        let other = |w: &Word| !fits(std::slice::from_ref(w), &own);
        let (from, to) = (words.iter().position(other)?, words.iter().rposition(other)?);
        // "The law of large numbers" begins with words of the question.
        (0..=from).filter(|&a| from - a <= 2).rev().flat_map(|a| (to + 1..=words.len().min(to + 3)).map(move |b| (a, b))).find_map(|(a, b)| {
            let name = words[a..b].iter().map(|w| w.key.as_str()).collect::<Vec<_>>().join(" ");
            library::only(&name).map(|e| (e, true))
        })
    }

    /// One of the entries that were offered.
    fn pick(&mut self, words: &[Word]) -> Option<String> {
        if self.offered.is_empty() {
            return None;
        }
        let said = |list: &[&str]| words.iter().any(|w| list.contains(&w.key.as_str()));
        const OFF: &[&str] = &["never", "nevermind", "none", "neither", "forget", "cancel", "skip", "nothing", "nah", "nope", "no"];
        const OFF_TOO: &[&str] = &["mind", "matter", "thanks", "thank", "i", "leave", "want", "need", "looking", "was", "after"];
        if said(OFF) && fits(words, &[OFF, OFF_TOO].concat()) {
            self.offered.clear();
            self.stays = true;
            return Some("All right, none of them.".into());
        }
        const FILL: &[&str] = &["i", "mean", "meant", "want", "wanted", "need", "pick", "choose", "option", "number", "give", "show", "let's", "go", "give", "yes", "yeah", "um", "uh", "er", "sorry", "oh", "guess", "think", "was", "entry", "from", "list", "my", "your", "version", "probably", "maybe", "talking", "asking", "ones", "interested", "hear", "see", "take", "i'll", "choice", "no", "looking"];
        let left: Vec<&str> = words.iter().map(|w| w.key.as_str()).filter(|k| !PLAIN.contains(k) && !FILL.contains(k) && !SORT.contains(k)).collect();
        // By name. Words that only ask are left out, unless a title has them.
        let key = |k: &str| {
            let k = library::spelled(k).unwrap_or(k);
            match k {
                "round" | "circular" | "circles" => "circle".into(),
                "ball" | "spherical" => "sphere".into(),
                "triangular" => "triangle".into(),
                "rectangular" => "rectangle".into(),
                "box" => "prism".to_owned(),
                _ => stem(k),
            }
        };
        let titled = |e: &Entry, k: &str| e.key.contains(k) || e.title.to_lowercase().split(|c: char| !c.is_alphanumeric()).any(|t| stem(t) == k);
        let want: Vec<String> = left.iter().map(|k| key(k)).filter(|k| !ASKING.contains(&k.as_str()) || self.offered.iter().any(|e| titled(e, k))).collect();
        let found: Vec<&'static Entry> = self.offered.iter().copied().filter(|e| !want.is_empty() && want.iter().all(|k| titled(e, k))).collect();
        let found = match found.len() {
            0 => {
                let count = self.offered.len();
                let place = |k: &str| match k {
                    "first" | "1st" | "1" => Some(0),
                    "second" | "2nd" | "2" | "two" => Some(1),
                    "third" | "3rd" | "3" | "three" => Some(2),
                    "fourth" | "4th" | "4" | "four" => Some(3),
                    "fifth" | "5th" | "5" | "five" => Some(4),
                    "sixth" | "6th" | "6" | "six" => Some(5),
                    "last" | "final" => Some(count - 1),
                    "middle" if count % 2 == 1 => Some(count / 2),
                    _ => None,
                };
                let said: Vec<usize> = words.iter().filter_map(|w| place(&w.key)).collect();
                let rest = left.iter().all(|k| place(k).is_some());
                match said[..] {
                    [at] if rest => {
                        // "The second to last one."
                        let back = words.iter().any(|w| w.key == "last") && at != count - 1;
                        vec![*self.offered.get(if back { count.checked_sub(at + 1)? } else { at })?]
                    }
                    [at, end] if rest && end == count - 1 => vec![*self.offered.get(count.checked_sub(at + 1)?)?],
                    [] if left.iter().all(|k| matches!(*k, "all" | "both" | "every" | "each" | "everything")) && !left.is_empty() => {
                        self.stays = true;
                        let all: Vec<String> = self.offered.iter().map(|e| e.brief()).collect();
                        return Some(format!("Here they are: {}.", all.join("; ")));
                    }
                    [] if left.iter().all(|k| matches!(*k, "whichever" | "whatever" | "either" | "care" | "matter" | "simplest" | "pick")) && left.iter().any(|k| matches!(*k, "whichever" | "whatever" | "either")) => vec![self.offered[0]],
                    _ => return None,
                }
            }
            1 => found,
            _ => {
                // The title that holds nothing else, or a shorter list.
                let whole: Vec<_> = found.iter().copied().filter(|e| e.key.len() == want.len()).collect();
                if whole.len() == 1 { whole } else { found }
            }
        };
        Some(library::choice(&found).1)
    }

    /// The reply that was given.
    pub(crate) fn said(&mut self, reply: &Reply) {
        if std::mem::take(&mut self.stays) {
            return;
        }
        let text = &reply.text;
        if let Some(list) = text.split_once(OFFER).and_then(|(_, r)| r.split_once(". Which one?")) {
            *self = Self { offered: list.0.split("; ").filter_map(library::by_title).collect(), ..Self::default() };
            return;
        }
        // A list stands while nothing else was said about it.
        if reply.kind == Kind::Defer {
            self.topic = None;
            self.made = None;
            return;
        }
        let law = reply.scaling.as_ref().and_then(|s| library::by_id(s.law_id()));
        let made = if text.contains("(Simple English Wikipedia,") {
            Some(Made::World)
        } else if reply.proof.is_some() {
            Some(Made::Lean)
        } else if reply.tally.is_some() || reply.counting.is_some() || reply.rates.is_some() || reply.story.is_some() || reply.observations.is_some() {
            Some(Made::Reports)
        } else if reply.expression.is_some() || reply.carried.is_some() {
            Some(Made::Sum)
        } else {
            None
        };
        *self = Self { topic: law.or_else(|| library::shown(text)), made: made.filter(|_| reply.kind == Kind::Answer), ..Self::default() };
    }

    /// For the replay checksum.
    pub(crate) fn state(&self, out: &mut String) {
        for e in self.topic.iter().chain(&self.offered) {
            out.push_str(e.id);
        }
    }
}

fn special_case(e: &Entry, cases: bool) -> String {
    let list = |v: &[&'static Entry]| v.iter().map(|e| e.brief()).collect::<Vec<_>>().join("; ");
    let (wider, narrower) = (e.wider(), e.narrower());
    let name = &e.title;
    let mut text = if wider.is_empty() {
        format!("My library records nothing more general than {name}. That means nobody has entered one, and not that there is none.")
    } else {
        format!("{name} is a special case of this: {}.", list(&wider))
    };
    if narrower.is_empty() && cases {
        text.push_str(&format!(" It records no special cases of {name} itself."));
    } else if !narrower.is_empty() {
        text.push_str(&format!(" Special cases of {name} itself: {}.", list(&narrower)));
    }
    format!("{text} [{}]", e.id)
}

fn from(e: &Entry) -> String {
    let book = e.source.trim_end_matches('.');
    let book = if book.is_empty() { "It names no source.".to_owned() } else { format!("It cites: {book}.") };
    format!("{} is an entry of my own library of formulas and laws. {book} [{}]", e.title, e.id)
}

fn standing(e: &Entry) -> String {
    let by = |system: &str| e.checks.iter().filter(|c| c.0.starts_with(system)).map(|c| c.1).collect::<Vec<_>>().join(", ");
    let (lean, tests) = (by("lean"), by("python"));
    let name = &e.title;
    let none = "I hold no proof of it that a machine has checked";
    let text = if !lean.is_empty() {
        format!("Yes. {name} has a proof that Lean, a proof checker, accepted: {lean}.")
    } else if !tests.is_empty() {
        format!("{name} was tested by running it, and passed: {tests}. That's not a proof.")
    } else {
        match e.status {
            "empirical" => format!("No, and it can't be proved by reasoning alone. {name} rests on measurements, and holds where its conditions do."),
            "assumed" => format!("No. {name} is an assumption or a model: it's taken as given, and not derived from anything."),
            "asymptotic" => format!("{name} holds more and more closely as the sample grows. It's derived for that limit, and {none}."),
            "derived" => format!("My library has {name} as derived: it follows from other results. But {none}."),
            _ => format!("My library has {name} as a matter of definitions and mathematics, and not of measurement. But {none}."),
        }
    };
    let text = if e.conditions().is_empty() { text } else { format!("{text} It assumes: {}.", e.conditions()) };
    format!("{text} [{}]", e.id)
}
