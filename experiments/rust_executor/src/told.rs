//! What the person said about the world, kept for this chat: who did what, who
//! thinks what, and who owns what (ADR 0252). An answer always repeats what
//! was said, so it can be checked. What someone thinks is never a fact.
use crate::{
    phrase::{Word, any, bare},
    words::{Book, book},
};

#[derive(Clone, Debug, PartialEq, Eq)]
struct Told {
    words: Vec<Word>,
    /// As it is said back: "I" is "you".
    text: String,
    marks: Vec<String>,
    /// Who thinks or says so, if it is not the person.
    by: Option<String>,
    verb: usize,
}

#[derive(Clone, Debug, Default, PartialEq, Eq)]
pub(crate) struct Memory {
    all: Vec<Told>,
    person: Option<Vec<Word>>,
    thing: Option<Vec<Word>>,
}

const AUX: &[&str] = &["is", "are", "was", "were", "am", "has", "have", "had", "will", "would", "can", "could", "should", "might", "may", "must", "do", "does", "did", "won't", "doesn't", "isn't", "wasn't", "wouldn't", "couldn't", "aren't", "hasn't", "haven't", "hadn't", "weren't", "shouldn't"];
const SOMETIMES: &[&str] = &["never", "always", "often", "also", "just", "really", "still", "usually", "sometimes", "only", "recently", "then", "now", "finally", "already", "probably"];
const SMALL: &[&str] = &[
    "the", "a", "an", "of", "to", "in", "at", "on", "by", "for", "with", "from", "and", "or", "that", "this", "is", "are", "was", "were", "am", "be", "been", "do", "does", "did", "will", "would", "can", "could", "should", "who", "what",
    "where", "when", "which", "whose", "why", "how", "again", "my", "your", "i", "you", "me", "it", "its", "there", "then", "now", "so", "ok", "okay", "please", "really", "just", "about", "say", "said", "tell", "told", "remember", "know", ",", "?", "'s", "s", "well",
    "earlier", "before", "many", "much", "called", "call", "one", "if", "got", "kind", "sort", "up", "out", "not", "we", "us", "our", "mention", "mentioned", "remind", "thing", "person", "'",
];
const OWN: &[&str] = &["own", "belong", "have", "possess"];
const PASS: &[&str] = &["give", "sell", "lend", "hand", "loan", "donate"];
const GET: &[&str] = &["buy", "get", "take", "borrow", "inherit", "steal", "win", "find", "adopt", "receive", "keep"];
const PLACE: &[&str] = &["in", "at", "on", "near", "by", "under", "behind", "inside", "beside", "above", "below", "between", "next", "outside", "over", "across", "from", "to", "into", "upstairs", "downstairs"];
const MIND: &[&str] = &["think", "believe", "say", "claim", "reckon", "know", "suspect", "hope", "insist", "swear", "guess", "feel", "fear", "doubt", "want", "wish", "hate", "love", "like"];
/// What somebody says is what they think, as far as anyone is told.
const SPEAKS: &[&str] = &["think", "believe", "say", "claim", "reckon", "insist"];
const DETERMINERS: &[&str] = &["the", "a", "an", "my", "his", "her", "their", "our", "your", "this", "that", "these", "those", "some", "every", "no", "of", "in", "to", "for", "very", "and"];

fn lemma(w: &str) -> String {
    let w = w.trim_end_matches("'s");
    match w {
        "has" | "had" => return "have".into(),
        "thinks" | "thought" | "believes" | "believed" | "reckons" | "believe" | "reckon" => return "think".into(),
        "mine" => return "mine".into(),
        _ => {}
    }
    let Some(b) = book() else { return w.strip_suffix('s').filter(|s| s.len() > 2).unwrap_or(w).to_owned() };
    b.base(w, 'n').or_else(|| b.base(w, 'v')).or_else(|| b.base(w, 'a')).map_or_else(|| w.to_owned(), |x| if x == w { b.base(w, 'v').unwrap_or(x) } else { x })
}

fn lemmas(w: &str) -> Vec<String> {
    let w = w.trim_end_matches("'s");
    let mut out = vec![lemma(w)];
    if let Some(b) = book() {
        out.extend(['n', 'v', 'a'].iter().filter_map(|&p| b.base(w, p)));
    }
    out.push(w.to_owned());
    out.sort();
    out.dedup();
    out
}

/// Where the verb of a plain statement stands.
pub(crate) fn verb(w: &[Word]) -> Option<usize> {
    let b = book();
    (1..w.len()).find(|&i| {
        let (k, before) = (w[i].key.as_str(), w[i - 1].key.as_str());
        if before == "," || k == "," {
            return false;
        }
        if AUX.contains(&k) {
            return !DETERMINERS.contains(&before) || before == "that" || before == "this";
        }
        let Some(b) = b else { return false };
        let Some(base) = b.base(k, 'v') else { return false };
        let free = !DETERMINERS.contains(&before) && !PLACE.contains(&before);
        let plural = matches!(before, "i" | "you" | "we" | "they") || before.ends_with('s') && b.base(before, 'n').is_some_and(|n| n != before);
        let fuller = is_more_a_thing(b, k) && !(i == 1 || w[i - 1].shown.starts_with(char::is_uppercase)) && w.get(i + 1).is_some_and(|n| AUX.contains(&n.key.as_str()) || b.base(&n.key, 'v').is_some_and(|x| x != n.key));
        free && !fuller && (base != k || plural) && !(k.ends_with("ing") && !AUX.contains(&before)) && !(k.ends_with("ed") && w.get(i + 1).is_some_and(|n| b.base(&n.key, 'v').is_some_and(|x| x != n.key)))
    })
}

fn is_more_a_thing(b: &Book, k: &str) -> bool {
    b.senses(k, 'n').len() >= b.senses(k, 'v').len()
}

/// "I love my dog" said back is "you love your dog".
pub(crate) fn flip(words: &[Word]) -> String {
    let mut out = String::new();
    let last = words.len().saturating_sub(1);
    for (i, w) in words.iter().enumerate() {
        let before = if i > 0 { words[i - 1].key.as_str() } else { "" };
        let next = words.get(i + 1).map_or("", |w| w.key.as_str());
        let verb_next = AUX.contains(&next) || book().is_some_and(|b| b.base(next, 'v').is_some());
        let changed = match w.key.as_str() {
            "i" | "we" => "you",
            "me" | "us" => "you",
            "my" | "our" => "your",
            "mine" | "ours" => "yours",
            "myself" => "yourself",
            "am" => "are",
            "was" if before == "i" => "were",
            "you" if i == last || !verb_next => "me",
            "you" => "I",
            "your" => "my",
            "yours" => "mine",
            "are" if before == "you" => "am",
            _ => "",
        };
        let text = if changed.is_empty() {
            if i == 0 && COMMON.contains(&w.key.as_str()) { w.key.as_str() } else if w.shown.is_empty() { w.key.as_str() } else if w.shown.contains('\'') && next != "" && words.get(i + 1).is_some_and(|n| n.shown.is_empty()) { w.key.as_str() } else { w.shown.as_str() }
        } else {
            changed
        };
        if !out.is_empty() && text != "," && !text.starts_with('\'') {
            out.push(' ');
        }
        out.push_str(text);
    }
    out
}

const COMMON: &[&str] = &[
    "the", "my", "his", "her", "our", "their", "your", "a", "an", "it", "this", "that", "these", "those", "there", "some", "everyone", "everybody", "all", "most", "when", "if", "because", "one", "two", "both", "many", "every", "nobody", "people", "he", "she", "they", "we", "today",
    "yesterday", "tomorrow", "last", "next", "in", "on", "at", "to", "someone", "something", "nothing", "sometimes", "only", "no", "not", "after", "before", "since", "while", "work", "life", "another", "each", "maybe", "then", "now", "for", "as", "with", "from",
];

/// Starts that ask for something to be done, or only say thanks.
const NO_NEWS: &[&str] = &["thank", "thanks", "please", "prove", "show", "use", "tell", "give", "calculate", "compute", "explain", "describe", "define", "make", "let", "imagine", "pretend", "say", "write", "stop", "try", "answer", "listen", "look", "think", "guess", "remember", "forget", "consider", "suppose", "add", "multiply", "divide", "subtract", "convert", "find", "solve", "name", "list", "do", "be", "go", "talk", "play", "sing", "ask", "help", "shut", "come", "call", "if"];

pub(crate) fn colour(w: &str) -> bool {
    ["red", "orange", "yellow", "green", "blue", "purple", "pink", "brown", "black", "white", "grey", "gray", "silver", "gold", "golden", "beige", "turquoise", "ginger", "striped", "cream", "violet", "copper", "bronze", "navy", "maroon", "teal", "indigo", "crimson", "scarlet", "blonde", "blond"].contains(&w)
}

fn named(w: &Word, first: bool) -> bool {
    let up = w.shown.starts_with(char::is_uppercase) && w.key != "i";
    let common = ["the", "my", "his", "her", "our", "their", "your", "a", "an", "it", "this", "that", "he", "she", "they", "we", "you", "there", "what", "if", "when", "some", "every", "all", "no", "yes", "so", "and", "but"].contains(&w.key.as_str());
    up && !common && (!first || book().is_none_or(|b| b.base(&w.key, 'n').is_none_or(|n| n == w.key) && b.base(&w.key, 'v').is_none_or(|n| n == w.key)))
}

impl Memory {
    /// "All cats are mammals and Tom is a cat. Is Tom a mammal?" Only from what
    /// was said, and only when it was said of all.
    pub(crate) fn follows(&self, given: &[Word], question: &[Word]) -> Option<String> {
        let b = book()?;
        let one = |w: &[Word]| {
            let w = bare(w, &["a", "an", "the", "all", "every", "each", "any"], &["?", "also", "too", "then"]);
            Some(b.base(&w.last()?.key, 'n').unwrap_or_else(|| w.last().map(|w| w.key.clone()).unwrap_or_default()))
        };
        // (this, is that, or is not)
        let mut known: Vec<(String, String, bool)> = vec![];
        let mut add = |w: &[Word]| {
            let w = bare(w, &["and", "if", "suppose", "but", "that", "so", "say", "given"], &[]);
            if let Some(f) = any(&["no * is|are ?a|an *"], w) {
                known.extend(one(f[0]).zip(one(f[1])).map(|(x, y)| (x, y, false)));
            } else if let Some(f) = any(&["all|every|each|any * is|are ?a|an *", "* is a|an *", "* are *"], w).filter(|f| f[0].len() <= 3 && f[1].len() <= 3 && !f[0].iter().any(|w| matches!(w.key.as_str(), "some" | "most" | "many" | "few" | "not"))) {
                let not = f[1][0].key == "not";
                known.extend(one(f[0]).zip(one(f[1])).map(|(x, y)| (x, y, !not)));
            }
        };
        given.split(|w| matches!(w.key.as_str(), "," | "and")).filter(|p| !p.is_empty()).for_each(&mut add);
        self.all.iter().for_each(|t| add(&t.words));
        let all = question.first().is_some_and(|w| w.key == "are") || question.iter().any(|w| w.key == "all");
        let f = any(&["is|are ?all|every * a|an *", "are ?all * *", "is|are * *"], question)?;
        let (from, to) = (one(f[0])?, one(f[1])?);
        if f[0].len() > 3 || f[1].len() > 3 || !known.iter().any(|k| k.0 == from) || !known.iter().any(|k| k.1 == to || k.0 == to) {
            return None;
        }
        let mut reached = vec![from.clone()];
        let mut at = 0;
        while at < reached.len() {
            let here = reached[at].clone();
            for k in known.iter().filter(|k| k.0 == here && k.2) {
                if !reached.contains(&k.1) {
                    reached.push(k.1.clone());
                }
            }
            at += 1;
        }
        let never = known.iter().any(|k| !k.2 && (reached.contains(&k.0) && k.1 == to || k.1 != to && reached.contains(&k.1) && k.0 == to));
        // "Is Tom a cat?" is only what was said, and not what follows.
        if given.is_empty() && !never && known.iter().any(|k| k.0 == from && k.1 == to) {
            return None;
        }
        Some(if never {
            "No. What you said rules that out.".into()
        } else if reached.contains(&to) {
            format!("Yes. That follows: {}.", reached.iter().take_while(|r| **r != to).chain([&to]).map(String::as_str).collect::<Vec<_>>().join(", so "))
        } else if all {
            "That doesn't follow from what you said. It may be true of some, and you haven't said so of all.".into()
        } else {
            "That doesn't follow from what you said. It may still be true.".into()
        })
    }

    pub(crate) fn is_empty(&self) -> bool {
        self.all.is_empty()
    }
    pub(crate) fn every(&self) -> impl DoubleEndedIterator<Item = &str> {
        self.all.iter().map(|t| t.text.as_str())
    }

    /// "She" is whoever was last spoken of.
    fn resolved(&self, words: &[Word]) -> Vec<Word> {
        let mut out = vec![];
        // "Max lost his drumsticks" is about Max's.
        let own_subject = words.first().is_some_and(|w| w.shown.starts_with(char::is_uppercase) && named(w, true) || w.key == "my");
        for (i, w) in words.iter().enumerate() {
            let end = words.get(i + 1).is_none_or(|n| matches!(n.key.as_str(), "," | "?" | "a" | "an" | "the" | "to" | "in" | "at" | "on" | "and"));
            let (who, own) = match w.key.as_str() {
                "he" | "she" | "him" => (&self.person, false),
                "his" | "her" if own_subject && !end => (&None, false),
                "his" => (&self.person, true),
                "her" => (&self.person, !end),
                "hers" => (&self.person, true),
                "it" if i == 0 || end => (&self.thing, false),
                "its" => (&self.thing, true),
                _ => (&None, false),
            };
            match who {
                Some(who) => {
                    let mut who = who.clone();
                    if own && let Some(l) = who.last_mut() {
                        l.key = format!("{}'s", l.key);
                        l.shown = format!("{}'s", l.shown);
                    }
                    out.extend(who);
                }
                None => out.push(w.clone()),
            }
        }
        out
    }

    /// Keep a statement. Gives who or what it is about, and what was kept.
    pub(crate) fn keep(&mut self, words: &[Word]) -> Option<(String, String, bool)> {
        // "Yes, it lives in the sea" answers something, and "it" is unknown here.
        if words.len() > 1 && matches!(words[0].key.as_str(), "yes" | "no" | "yeah" | "nope") && words[1..].iter().take(2).any(|w| w.key == "it") {
            return None;
        }
        let words = bare(words, &["and", "so", "well", "oh", "ok", "okay", "also", "but", "btw", "hey", "hi", "actually", "anyway", "yeah", "yes", "no", "guess", "lol", "fyi"], &["lol", "haha", "btw", "though", "tho", "too", "anyway"]);
        if !(3..=80).contains(&words.len()) || NO_NEWS.contains(&words[0].key.as_str()) || words[0].key == "mine's" || matches!(words[0].key.as_str(), "you" | "your") || words[0].key == "i" && words[1].key == "mean" {
            return None;
        }
        if any(&["my ?first|last|full name is *", "i have ?got a|another|one ?quick|last question *", "i have ?got a|another|one ?quick|last question"], words).is_some() {
            return None;
        }
        // "The red key opens the garage and the blue key opens the shed."
        for i in 3..words.len().saturating_sub(2) {
            if matches!(words[i].key.as_str(), "and" | "but" | ",") {
                let rest = &words[i + 1..];
                let rest = if words[i].key == "," && matches!(rest[0].key.as_str(), "and" | "but" | "so") { &rest[1..] } else { rest };
                let whole = |w: &[Word]| w.len() > 2 && verb(w).is_some_and(|v| v > 0 && v < 5) && book().is_none_or(|b| b.base(&w[0].key, 'v').is_none_or(|v| v == w[0].key && b.senses(&w[0].key, 'n').len() > 0) || named(&w[0], true));
                if whole(&words[..i]) && whole(rest) && !words[..i].iter().any(|w| matches!(w.key.as_str(), "if" | "that" | "because" | "when")) {
                    let first = self.keep(&words[..i]);
                    let second = self.keep(rest);
                    let text = flip(&self.resolved(words));
                    return match (first, second) {
                        (Some(a), _) => Some((a.0, text, a.2)),
                        (None, Some(b)) => Some((b.0, text, b.2)),
                        _ => None,
                    };
                }
            }
        }
        let words = self.resolved(words);
        let verb = verb(&words)?;
        let held = any(&["* MIND ?that *".replace("MIND", "thinks|believes|says|said|thought|claims|claimed|reckons|suspects|insists|insisted|swears|swore|guesses|believed").as_str(), "* told me ?that *", "* is|was sure|certain|convinced ?that *"], &words);
        let by = held.as_ref().filter(|f| f[0].len() <= 5 && f[1].len() > 1 && !matches!(f[0][0].key.as_str(), "i" | "you")).map(|f| flip(f[0]));
        let mut subject = &words[..verb];
        while subject.len() > 1 && SOMETIMES.contains(&subject[subject.len() - 1].key.as_str()) {
            subject = &subject[..subject.len() - 1];
        }
        let mut someone = false;
        if subject.len() <= 6 {
            let is_person = subject.iter().enumerate().any(|(i, w)| named(w, i == 0))
                || subject.len() == 1 && book().is_some_and(|b| b.base(&subject[0].key, 'n').is_none_or(|n| n == subject[0].key)) && !["i", "you", "he", "she", "him", "mine", "yours", "who", "what", "it", "we", "they", "this", "that", "there", "everyone", "everything", "something", "nothing"].contains(&subject[0].key.as_str())
                || subject.iter().any(|w| PEOPLE.contains(&w.key.as_str()))
                || subject.last().and_then(|w| Some(book()?.all[*book()?.senses(&w.key, 'n').first()?].file)).is_some_and(|f| f == "noun.person");
            someone = is_person;
            if is_person {
                self.person = Some(subject.to_vec());
            } else if !matches!(subject[0].key.as_str(), "i" | "you" | "it" | "we" | "they" | "this" | "that" | "there") {
                self.thing = Some(subject.to_vec());
            }
            let object: Vec<Word> = words[verb + 1..].iter().take_while(|w| !PLACE.contains(&w.key.as_str()) && w.key != "," && w.key != "and" && w.key != "called" && w.key != "named").cloned().collect();
            let object = timeless(&object).to_vec();
            if (2..=5).contains(&object.len()) && DETERMINERS[..10].contains(&object[0].key.as_str()) && (is_person || subject[0].key == "i") {
                let mut object = object;
                if matches!(object[0].key.as_str(), "a" | "an") {
                    object[0] = Word { key: "the".into(), shown: "the".into() };
                }
                self.thing = Some(object);
            }
        }
        // "I've been thinking about my grandma's garden. Her name was Rosa."
        if !someone && let Some(i) = (1..words.len()).find(|&i| PEOPLE.contains(&words[i].key.trim_end_matches("'s")) && matches!(words[i - 1].key.as_str(), "my" | "our" | "his" | "her")) {
            let who = words[i].key.trim_end_matches("'s").to_owned();
            self.person = Some(vec![words[i - 1].clone(), Word { key: who.clone(), shown: who }]);
        }
        let text = flip(&words);
        let mut marks: Vec<String> = words.iter().filter(|w| w.key != ",").flat_map(|w| lemmas(&w.key)).collect();
        if words.iter().any(|w| w.key.ends_with("'s") || w.key == "my") {
            marks.push("have".into());
        }
        marks.sort();
        marks.dedup();
        self.all.retain(|t| t.text != text);
        if self.all.len() >= 200 {
            self.all.remove(0);
        }
        // "Yesterday I went" is about me.
        while subject.len() > 1 && (WHEN.contains(&subject[0].key.as_str()) || matches!(subject[0].key.as_str(), "," | "once" | "then")) {
            subject = &subject[1..];
        }
        let about = flip(subject);
        self.all.push(Told { words, text: text.clone(), marks, by, verb });
        Some((about, text, someone))
    }

    /// The answer that something told gives. None if nothing told fits.
    pub(crate) fn answer(&self, words: &[Word], asks: bool) -> Option<String> {
        let words = bare(words, &["and", "so", "well", "oh", "ok", "okay", "but", "hey", "hi", "then", "wait", "now", "also", "right"], &["again", "then", "now", "please", "btw", "though"]);
        let inner = any(&["do|can you ?still remember|recall|know|tell ?me *", "?can|could|would|will ?you ?please remind|tell me ?again *", "remember *", "quick question *", "who was it ?that *"], words).map(|f| f[0]);
        // "Who did I say used to keep it?", "which of my girls is the nurse?"
        let (rest, head) = (inner.unwrap_or(words), |w: &str| Word { key: w.into(), shown: w.into() });
        let simpler = if let Some(f) = any(&["who|what|where|when did i say|tell|mention ?you ?that *"], rest).filter(|f| f[0].len() > 2) {
            [&rest[..1], f[0]].concat()
        } else if let Some(f) = any(&["which ?one of my|our|the|them|those|these * is *", "which ?one of them|those|these|us ?all is *"], rest) {
            [&[head("who"), head("is")], f[f.len() - 1]].concat()
        } else {
            rest.to_vec()
        };
        let simpler = match simpler.windows(2).position(|w| w[0].key == "used" && w[1].key == "to") {
            Some(i) => [&simpler[..i], &simpler[i + 2..]].concat(),
            None => simpler,
        };
        let q = self.resolved(&simpler);
        let first = q.first()?.key.as_str();
        // "My sister lives where?"
        let wh = q.iter().find(|w| matches!(w.key.as_str(), "who" | "what" | "where" | "when" | "which" | "whose" | "how" | "why")).map(|w| w.key.as_str());
        let yes = wh.is_none() && (AUX.contains(&first) || asks);
        let starts = matches!(first, "who" | "what" | "where" | "when" | "which" | "whose" | "how" | "why");
        if !(asks || starts || inner.is_some() && wh.is_some()) || self.all.is_empty() || q.len() > 25 {
            return None;
        }
        if any(&["what is|are|does a|an *", "what does * mean", "what is|are *"], &q).is_some_and(|f| f[0].len() == 1 && !named(&f[0][0], false) && !matches!(f[0][0].key.as_str(), "mine")) {
            return None;
        }
        // "My phone is in the bag. The bag is in the car. Is my phone in the car?"
        if let Some(f) = any(&["is|are * in|inside|on|under|at|within *"], &q) {
            let last = |w: &[Word]| w.last().map(|w| lemmas(&w.key));
            let (mut from, to) = (last(f[0])?, last(f[1])?);
            let mut path = vec![];
            while path.len() < 6 {
                let Some((t, i)) = self.all.iter().rev().find_map(|t| {
                    let i = (t.verb + 1..t.words.len()).find(|&i| PLACE.contains(&t.words[i].key.as_str()))?;
                    (matches!(t.words[t.verb].key.as_str(), "is" | "are") && !path.contains(&t.text.as_str()) && lemmas(&t.words[t.verb.saturating_sub(1)].key).iter().any(|l| from.contains(l))).then_some((t, i))
                }) else { break };
                path.push(t.text.as_str());
                from = lemmas(&timeless(&t.words[i..]).last()?.key);
                if from.iter().any(|l| to.contains(l)) {
                    if path.len() > 1 {
                        return Some(format!("Yes. You told me that {}.", path.join(", and that ")));
                    }
                    break;
                }
            }
        }
        let amount = any(&["* how many *", "how many *", "how much *", "* how much *"], &q).is_some();
        let mut asked: Vec<(&Word, Vec<String>)> = q.iter().filter(|w| !SMALL.contains(&w.key.as_str())).map(|w| (w, lemmas(&w.key))).collect();
        asked.retain(|(w, l)| !WHEN.contains(&w.key.as_str()) || self.all.iter().any(|t| l.iter().any(|x| t.marks.contains(x))));
        let must = any(&["* have|has|had to *"], &q).is_some();
        let owns = !must && wh == Some("whose") || !must && asked.iter().any(|(_, l)| l.iter().any(|x| OWN.contains(&x.as_str())));
        if owns {
            asked.retain(|(_, l)| !l.iter().any(|x| OWN.contains(&x.as_str())));
        }
        // "What would you say to Karen?" is not about what was told.
        if asked.is_empty() || q.iter().any(|w| matches!(w.key.as_str(), "you" | "your") || w.key == "should" && !q.iter().any(|w| matches!(w.key.as_str(), "say" | "said" | "think" | "thinks" | "tell" | "told" | "reckon" | "suggest"))) {
            return None;
        }
        if let Some(text) = self.name_of(&q) {
            return Some(text);
        }
        if let Some(text) = self.job_of(&q) {
            return Some(text);
        }
        let happened = asked.iter().any(|(_, l)| l.iter().any(|x| x == "happen"));
        let hue = asked.iter().any(|(w, _)| w.key == "color");
        asked.retain(|(w, l)| w.key != "color" && !l.iter().any(|x| x == "happen"));
        if asked.is_empty() {
            return None;
        }
        let fits = |t: &Told, l: &[String]| l.iter().any(|x| t.marks.contains(x) || SPEAKS.contains(&x.as_str()) && t.marks.iter().any(|m| SPEAKS.contains(&m.as_str())));
        // "My" and "your" make a question about somebody's own.
        let whole = |t: &&Told| asked.iter().all(|(_, l)| fits(t, l)) && (!hue || t.words.iter().any(|w| colour(&w.key))) && (!owns || t.marks.iter().any(|m| OWN.iter().chain(PASS).chain(GET).any(|o| o == m)) || t.words.iter().any(|w| matches!(w.key.as_str(), "mine" | "yours")));
        // "What animals did we have?" is answered by a cow.
        if asked.len() > 1 || any(&["what|which * do|did *"], &q).is_some() {
            let kind = q.iter().position(|w| matches!(w.key.as_str(), "what" | "which")).and_then(|i| q.get(i + 1)).filter(|w| !SMALL.contains(&w.key.as_str())).map(|w| w.key.clone());
            if let (Some(kind), Some(b)) = (kind, book())
                && !self.all.iter().any(|t| whole(&t))
                && b.base(&kind, 'n').is_some()
            {
                let rest: Vec<_> = asked.iter().filter(|(w, _)| w.key != kind).collect();
                for t in self.all.iter().rev().filter(|t| rest.iter().all(|(_, l)| fits(t, l)) && (!rest.is_empty() || owns)) {
                    let found: Vec<&str> = t.words.iter().filter(|w| !SMALL.contains(&w.key.as_str()) && b.base(&w.key, 'n').is_some() && b.kind_of(&w.key, &kind).is_some()).map(|w| w.shown.as_str()).collect();
                    if !found.is_empty() {
                        return Some(format!("{}. You told me that {}.", capital(&found.join(" and ")), t.text));
                    }
                }
            }
        }
        let timed = |t: &&Told| wh != Some("when") || t.words.iter().any(|w| WHEN.contains(&w.key.as_str()));
        if let Some(t) = self.all.iter().rev().find(|t| whole(t) && timed(t)).or_else(|| self.all.iter().rev().find(whole)) {
            if amount && t.words.iter().any(|w| w.key.chars().any(|c| c.is_ascii_digit()) || ["two", "three", "four", "five", "six", "seven", "eight", "nine", "ten", "dozen"].contains(&w.key.as_str())) {
                return None;
            }
            let not = |w: &[Word]| w.iter().any(|w| matches!(w.key.as_str(), "not" | "never" | "no" | "won't" | "doesn't" | "wasn't" | "isn't" | "hasn't"));
            let minds = asked.iter().any(|(_, l)| l.iter().any(|x| MIND.contains(&x.as_str()) || x == "think"));
            if yes {
                return Some(match &t.by {
                    Some(by) if !minds => format!("{} thinks so, or so you told me: {}. I can't tell whether it's true.", capital(by), t.text),
                    _ if not(&t.words) != not(&q) => format!("No. You told me that {}.", t.text),
                    _ => format!("Yes. You told me that {}.", t.text),
                });
            }
            let short = match wh {
                _ if owns => owner(t),
                _ if happened => None,
                _ if hue => t.words.iter().find(|w| colour(&w.key)).map(|w| w.key.clone()),
                Some("who") if (1..q.len()).any(|i| matches!(q[i].key.as_str(), "did" | "do" | "does") && q.get(i + 1).is_some_and(|w| !matches!(w.key.as_str(), "the" | "a" | "an" | "all" | "most") || i + 3 < q.len())) => whom(t, &q),
                Some("when") => (0..t.words.len()).rev().find(|&i| WHEN.contains(&t.words[i].key.as_str())).map(|i| {
                    let from = if i > 0 && ["on", "in", "last", "next", "every", "this", "at"].contains(&t.words[i - 1].key.as_str()) { i - 1 } else { i };
                    flip(&t.words[from..=i])
                }),
                Some("who") => {
                    let after = asked.iter().all(|(_, l)| t.words[t.verb..].iter().any(|w| lemmas(&w.key).iter().any(|x| l.contains(x))));
                    after.then(|| flip(&t.words[..t.verb]))
                }
                Some("where") => (1..t.words.len()).rev().find(|&i| i > t.verb.saturating_sub(1) && PLACE.contains(&t.words[i].key.as_str())).map(|i| {
                    let end = (i + 1..t.words.len()).find(|&j| matches!(t.words[j].key.as_str(), "with" | "," | "because")).unwrap_or(t.words.len());
                    let from = (i.saturating_sub(4)..i).find(|&j| j > t.verb && PLACE.contains(&t.words[j].key.as_str())).filter(|_| t.words[i].key != "with").unwrap_or(i);
                    flip(timeless(&t.words[from..end]))
                }),
                Some("how") if amount => measure(t, &q),
                Some("what" | "which") if t.by.is_none() => {
                    let before = asked.iter().all(|(_, l)| t.words[..=(t.verb + 1).min(t.words.len() - 1)].iter().any(|w| lemmas(&w.key).iter().any(|x| l.contains(x))));
                    let from = t.verb + 1;
                    let mind = lemmas(&t.words[t.verb].key).iter().any(|l| MIND.contains(&l.as_str()) || matches!(l.as_str(), "need" | "plan" | "try"));
                    let end = (from..t.words.len()).find(|&i| i > from && !mind && PLACE.contains(&t.words[i].key.as_str()) || matches!(t.words[i].key.as_str(), "," | "but" | "because")).unwrap_or(t.words.len());
                    (before && from < end && !AUX[..5].contains(&t.words[t.verb].key.as_str()) && !AUX[8..].contains(&t.words[t.verb].key.as_str())).then(|| flip(&t.words[from..end]))
                }
                _ => None,
            };
            if amount && short.is_none() {
                return None;
            }
            if matches!(wh, Some("why")) && !t.words.iter().any(|w| matches!(w.key.as_str(), "because" | "since" | "so" | "cause")) {
                return Some(format!("You didn't say why. You only told me that {}.", t.text));
            }
            if wh == Some("when") && !t.words.iter().any(|w| WHEN.contains(&w.key.as_str()) || w.key.chars().any(|c| c.is_ascii_digit())) {
                return Some(format!("You didn't say when. You only told me that {}.", t.text));
            }
            return Some(match short.filter(|s| !s.is_empty()) {
                Some(s) => format!("{}. You told me that {}.", capital(&s), t.text),
                None => format!("You told me that {}.", t.text),
            });
        }
        None
    }

    /// "What was my grandfather's job?"
    fn job_of(&self, q: &[Word]) -> Option<String> {
        let f = any(&["what is|was * job|profession|occupation|trade", "what does|did * do for a living|job|work", "what kind|sort of work|job does|did * do|have"], q)?;
        let want = lemmas(&f[0].last()?.key);
        let b = book()?;
        self.all.iter().rev().find_map(|t| {
            let w = &t.words;
            let who = w[..t.verb].iter().any(|w| lemmas(&w.key).iter().any(|l| want.contains(l)));
            let is = matches!(w[t.verb].key.as_str(), "is" | "was" | "am") && w.get(t.verb + 1).is_some_and(|w| matches!(w.key.as_str(), "a" | "an"));
            let end = (t.verb + 1..w.len()).find(|&i| PLACE.contains(&w[i].key.as_str()) || matches!(w[i].key.as_str(), "," | "and" | "who")).unwrap_or(w.len());
            let job = is && b.senses(&w[end - 1].key, 'n').iter().take(2).any(|&i| b.all[i].file == "noun.person");
            (who && job).then(|| format!("{}. You told me that {}.", capital(&flip(&w[t.verb + 1..end])), t.text))
        })
    }

    /// Everything told about one person or thing.
    pub(crate) fn about(&self, words: &[Word]) -> Option<String> {
        let f = any(&["what ?else do|can you know|tell|remember|say ?me about|of *", "?can|could ?you ?please tell me ?more|again|everything|something about *", "what have i told|said ?you about *", "who is|was *", "what about *", "what did i say|tell ?you about *", "remind me ?about|of|who *", "do you know|remember ?who *", "describe *"], words)?;
        if let Some(text) = self.name_of(words) {
            return Some(text);
        }
        let q = self.resolved(f[0]);
        let own = q.iter().any(|w| w.key == "my");
        let who = q.iter().rev().find(|w| named(w, false) || own && !matches!(w.key.as_str(), "my" | "is"))?;
        let want = lemmas(&who.key);
        let all: Vec<&str> = self.all.iter().filter(|t| want.iter().any(|x| t.marks.contains(x))).map(|t| t.text.as_str()).collect();
        let all = &all[all.len().saturating_sub(4)..];
        match all {
            [] => None,
            [one] => Some(format!("You told me that {one}.")),
            [most @ .., last] => Some(format!("You told me that {}, and that {last}.", most.join(", that "))),
        }
    }

    /// "What's my cat called?" and "who is my sister?"
    fn name_of(&self, q: &[Word]) -> Option<String> {
        let f = any(&["what is|was * name", "what is|was * called|named", "what is|was ?the name of *", "what do|did i call|name *", "who is|was my|the|our|his|her *"], q)?;
        let what = bare(f[0], &["my", "the", "our", "i", "say", "said"], &[]);
        let want = lemmas(&what.last()?.key);
        self.all.iter().rev().find_map(|t| {
            let w = &t.words;
            let i = (0..w.len()).find(|&i| lemmas(&w[i].key).iter().any(|l| want.contains(l)))?;
            let i = if w.get(i + 1).is_some_and(|w| w.key == "name") { i + 1 } else { i };
            let after = if w.get(i + 1).is_some_and(|w| matches!(w.key.as_str(), "is" | "was")) { i + 2 } else { i + 1 };
            let after = if w.get(after).is_some_and(|w| matches!(w.key.as_str(), "called" | "named" | ",")) { after + 1 } else { after };
            let name = w.get(after).filter(|w| w.shown.starts_with(char::is_uppercase) && w.key != "i")?;
            Some(format!("{}. You told me that {}.", name.shown.trim_end_matches("'s"), t.text))
        })
    }

    /// Something is known about them, and not this.
    /// Is this about somebody I was told of?
    pub(crate) fn knows(&self, q: &[Word]) -> bool {
        q.iter().any(|w| self.all.iter().any(|t| t.words.iter().enumerate().any(|(i, x)| x.key.trim_end_matches("'s") == w.key.trim_end_matches("'s") && named(x, i == 0) && x.shown.starts_with(char::is_uppercase))))
    }

    pub(crate) fn lacks(&self, words: &[Word]) -> Option<String> {
        let words = bare(words, &["and", "so", "well", "oh", "ok", "okay", "but", "then", "wait", "now", "also", "right"], &["again", "then", "now", "please"]);
        if words.iter().any(|w| matches!(w.key.as_str(), "you" | "your")) {
            return None;
        }
        let amount = any(&["* how many|much *", "how many|much *"], words).is_some();
        let own = words.iter().any(|w| matches!(w.key.as_str(), "my" | "our"));
        let q = self.resolved(words);
        let asked: Vec<(&Word, Vec<String>)> = q.iter().filter(|w| !SMALL.contains(&w.key.as_str())).map(|w| (w, lemmas(&w.key))).collect();
        let fits = |t: &Told, l: &[String]| l.iter().any(|x| t.marks.contains(x) || SPEAKS.contains(&x.as_str()) && t.marks.iter().any(|m| SPEAKS.contains(&m.as_str())));
        // "What does my car need?" is about the car.
        let mine = q.iter().position(|w| matches!(w.key.as_str(), "my" | "our")).and_then(|i| q.get(i + 1));
        let first = asked.iter().find(|(w, l)| mine.is_some_and(|m| m == *w) && self.all.iter().any(|t| fits(t, l)));
        let first = first.filter(|(w, _)| named(w, false) || PEOPLE.contains(&w.key.as_str()) || book().is_some_and(|b| !b.senses(&w.key, 'n').is_empty() && b.base(&w.key, 'v').is_none_or(|v| v == w.key)));
        let who = first.or_else(|| asked.iter().find(|(w, l)| (named(w, false) || own && !OWN.contains(&l[0].as_str()) && is_more(&w.key) || PEOPLE.contains(&w.key.as_str())) && self.all.iter().any(|t| fits(t, l))))?;
        let mut about: Vec<(usize, usize, &str)> = self.all.iter().enumerate().filter(|(_, t)| fits(t, &who.1)).map(|(i, t)| (asked.iter().filter(|(_, l)| fits(t, l)).count(), i, t.text.as_str())).collect();
        about.sort_by(|a, b| b.cmp(a));
        about.truncate(2);
        about.sort_by_key(|a| a.1);
        let facts = about.iter().map(|a| a.2).collect::<Vec<_>>().join(", and that ");
        if facts.is_empty() {
            return None;
        }
        if amount {
            return None;
        }
        let name = who.0.shown.trim_end_matches("'s");
        Some(format!("All you've told me about {} is that {facts}.", if PEOPLE.contains(&who.0.key.as_str()) || own && !named(who.0, false) { format!("your {name}") } else { name.to_owned() }))
    }
}

fn is_more(k: &str) -> bool {
    book().is_none_or(|b| is_more_a_thing(b, k) && !b.senses(k, 'n').is_empty())
}

const WHEN: &[&str] = &["today", "yesterday", "tomorrow", "tonight", "monday", "tuesday", "wednesday", "thursday", "friday", "saturday", "sunday", "morning", "evening", "night", "week", "month", "year", "ago", "summer", "winter", "spring", "autumn", "noon", "weekend", "january", "february", "march", "april", "june", "july", "august", "september", "october", "november", "december", "after", "before", "every", "last", "next"];
const PEOPLE: &[&str] = &["sister", "brother", "mother", "father", "mum", "mom", "dad", "wife", "husband", "son", "daughter", "friend", "boss", "neighbour", "neighbor", "cousin", "uncle", "aunt", "grandma", "grandpa", "teacher", "partner", "girlfriend", "boyfriend", "roommate", "flatmate", "colleague", "nephew", "niece", "grandfather", "grandmother", "parents", "kids", "children", "son-in-law", "stepfather", "stepmother", "girl", "boy", "man", "woman", "gran", "nan", "landlord", "coworker"];

pub(crate) fn capital(t: &str) -> String {
    let mut c = t.chars();
    c.next().map_or_else(String::new, |f| f.to_uppercase().chain(c).collect())
}

/// Without when it was.
fn timeless(mut w: &[Word]) -> &[Word] {
    while let Some((l, rest)) = w.split_last()
        && !rest.is_empty()
        && (WHEN.contains(&l.key.as_str()) || ["on", "in", "at", "this", "the", "now", ","].contains(&l.key.as_str()))
    {
        w = rest;
    }
    w
}

/// "Who did I go with?"
fn whom(t: &Told, q: &[Word]) -> Option<String> {
    let w = &t.words;
    let stop = |from: usize| (from + 1..w.len()).find(|&i| PLACE.contains(&w[i].key.as_str()) || matches!(w[i].key.as_str(), "," | "with" | "for" | "and" | "but" | "a" | "the")).unwrap_or(w.len());
    let last = q.last()?.key.as_str();
    let from = if ["with", "to", "for", "from", "by", "about"].contains(&last) { w.iter().rposition(|w| w.key == last)? + 1 } else { t.verb + 1 };
    (from < w.len()).then(|| flip(timeless(&w[from..stop(from)])))
}

/// Who has it after this.
fn owner(t: &Told) -> Option<String> {
    let w = &t.words;
    let has = |list: &[&str]| w.iter().position(|w| lemmas(&w.key).iter().any(|l| list.contains(&l.as_str())));
    if let Some(f) = any(&["* belongs|belonged to *", "* is|are owned by *"], w) {
        return Some(flip(timeless(f[1])));
    }
    if let Some(i) = has(PASS) {
        if let Some(to) = w[i..].iter().position(|w| w.key == "to") {
            return Some(flip(timeless(&w[i + to + 1..])));
        }
        // "Nadia gave Omar the bike."
        let end = w[i + 1..].iter().position(|w| DETERMINERS.contains(&w.key.as_str()))?;
        return (end > 0).then(|| flip(&w[i + 1..i + 1 + end]));
    }
    if let Some(s) = w.iter().position(|w| w.key.ends_with("'s") || w.key == "mine") {
        let s = &w[s];
        return Some(if s.key == "mine" { "you".into() } else { s.shown.trim_end_matches("'s").trim_end_matches("’s").to_owned() });
    }
    has(OWN).or_else(|| has(GET)).map(|_| flip(&w[..t.verb]))
}

/// "A peck", for how many pickled peppers.
fn measure(t: &Told, q: &[Word]) -> Option<String> {
    let at = q.iter().position(|w| matches!(w.key.as_str(), "many" | "much"))?;
    let what = lemmas(&q.get(at + 1)?.key);
    let of = (t.verb + 1..t.words.len()).find(|&i| t.words[i].key == "of")?;
    let from = (t.verb + 1..of).rev().find(|&i| matches!(t.words[i].key.as_str(), "a" | "an" | "the" | "some"))?;
    t.words[of..].iter().any(|w| lemmas(&w.key).iter().any(|l| what.contains(l))).then(|| flip(&t.words[from..of]))
}

#[cfg(test)]
mod tests {
    use super::*;
    use crate::phrase::sentences;

    #[test]
    fn what_was_said_is_turned_round() {
        for (said, back) in [("I love my dog", "you love your dog"), ("I'm late", "you are late"), ("you are my friend", "I am your friend"), ("we told you", "you told me")] {
            assert_eq!(flip(&sentences(said)[0].0), back);
        }
    }
}
