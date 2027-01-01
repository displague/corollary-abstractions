//! Talk that is not about sums (ADR 0252). It is asked only when nothing else
//! in the session had an answer, so it can never change one.
//!
//! What a message is doing is decided by the nearest of the examples in
//! `acts.tsv`. Facts come from the word core, the library and what the person
//! said. The rest is about Corollary itself, and is true.
use crate::{
    clock, library, world,
    meaning::{self, Examples},
    phrase::{Word, any, bare, sentences, shown},
    told::{Memory, capital, flip},
    words::{Book, book, short},
};
use std::{collections::{HashMap, HashSet}, sync::OnceLock};

/// A reply, and how much of one it is.
#[derive(Clone, Debug, PartialEq, Eq)]
pub(crate) struct Said {
    pub(crate) text: String,
    /// It says only that it does not know.
    pub(crate) lost: bool,
    /// It answers from the word core or the library.
    pub(crate) source: bool,
    /// It counted letters or days, which is all there was to count.
    pub(crate) letters: bool,
    /// It was understood well enough to say that it changes no report.
    pub(crate) clear: bool,
    /// Something was told, so it may bear on a report.
    pub(crate) told: bool,
}

#[derive(Clone, Debug, Default, PartialEq, Eq)]
pub(crate) struct Talk {
    pub(crate) told: Memory,
    role: Option<Role>,
    /// What "more" and "that" are about.
    topic: Option<String>,
    /// How often each thing was said, so that it is said another way.
    times: HashMap<&'static str, usize>,
    why: Option<&'static str>,
    riddle: Option<usize>,
    last: String,
    turn: usize,
    turn_parts: usize,
    /// How often the role has spoken.
    worn: usize,
    /// What "another one" asks for.
    again: Option<&'static str>,
    /// A role started just now.
    began: bool,
    /// The article last quoted, and how far.
    read: Option<(u32, usize)>,
    /// Words of a chat with amounts in it.
    private: HashSet<String>,
    /// This message tells amounts and asks.
    mixed: bool,
    /// Who or what "it" is when nobody told is meant.
    subject: Option<String>,
    /// Who the last answer named. "He" is them, and "it" is the subject.
    person: Option<String>,
    /// The turn that spoke of a play.
    staged: usize,
    /// What else was asked with a role.
    rest: Option<Vec<Word>>,
    /// This is no moment for "Yo ho".
    sober: bool,
}

#[derive(Clone, Debug, PartialEq, Eq)]
struct Role {
    name: String,
    style: Option<usize>,
}

/// What the rest of the session knows.
pub(crate) struct Around<'a> {
    pub(crate) name: Option<&'a str>,
    pub(crate) likes: Vec<&'a str>,
    pub(crate) turns: &'a [String],
    /// Some other reader took the amounts in this message.
    pub(crate) noted: bool,
    pub(crate) library: bool,
}

struct Style {
    names: Vec<&'static str>,
    open: Vec<&'static str>,
    close: Vec<&'static str>,
    swaps: Vec<(&'static str, &'static str)>,
    stock: Vec<&'static str>,
}

fn styles() -> &'static [Style] {
    static STYLES: OnceLock<Vec<Style>> = OnceLock::new();
    STYLES.get_or_init(|| {
        let list = |t: &'static str| t.split('|').collect::<Vec<_>>();
        include_str!("roles.tsv")
            .lines()
            .filter(|l| !l.starts_with('#'))
            .map(|l| {
                let c: Vec<&'static str> = l.split('\t').collect();
                Style { names: list(c[0]), open: list(c[1]), close: list(c[2]), swaps: c[3].split('|').filter_map(|s| s.split_once('=')).collect(), stock: list(c[4]) }
            })
            .collect()
    })
}

fn acts() -> Option<&'static Examples<&'static str>> {
    static ACTS: OnceLock<Option<Examples<&'static str>>> = OnceLock::new();
    ACTS.get_or_init(|| {
        let all: Vec<(String, &'static str)> = include_str!("acts.tsv").lines().filter(|l| !l.starts_with('#')).filter_map(|l| l.split_once('\t')).map(|(a, e)| (e.to_owned(), a)).collect();
        Examples::new(&all)
    })
    .as_ref()
}

/// What a library of laws holds.
const LAWS: &[&str] = &["law", "laws", "formula", "equation", "theorem", "principle", "inequality"];

/// How sure the nearest example must be.
const NEAR: f32 = 0.58;
/// When it needs no second look.
const CLEAR: f32 = 0.8;
/// The same for a question.
const ASKED: f32 = 0.5;
/// The same for a subject of the library.
const SUBJECT: f32 = 0.5;
/// And for a word that fits a description.
const FITS: f32 = 0.45;

const OPEN: &[&str] = &["and", "so", "well", "ok", "okay", "oh", "hey", "hi", "hello", "um", "uh", "hmm", "please", "wait", "actually", "but", "then", "now", "also", "quick", "question", "alright", "right", "fine", "yo", "lol", "haha", "cool", "nice", "thanks", "ah", "anyway", "listen", "corollary", "ugh", "fair", "kinda", "yeah", "k", "thx", "cheers"];
const CLOSE: &[&str] = &["please", "pls", "plz", "then", "btw", "though", "tho", "again", "lol", "haha", "ok", "okay", "anyway", "exactly", "scientifically", "technically", "precisely", "really", "actually", "now", "corollary", "mate", "thanks", "anyways", "buddy", "dude", "bro"];

impl Talk {
    pub(crate) fn hear(&mut self, raw: &str, around: &Around) -> Option<Said> {
        // Once amounts were told, questions with their words are about them.
        let earlier = a_turns(around, raw);
        self.private = if earlier.iter().any(|t| tells(t)) { earlier.iter().flat_map(|t| world::pieces(t)).map(|w| world::stem(&w)).collect() } else { HashSet::new() };
        self.mixed = counts(raw) && sentences(raw).len() > 1
            || raw.len() > 60 && sentences(raw).iter().flat_map(|s| &s.0).any(|w| CHANGES.contains(&w.key.as_str()) && !w.key.starts_with("chang") && !w.key.ends_with("er"));
        if !meaning::ready() || raw.chars().count() > 2000 {
            return None;
        }
        self.turn += 1;
        let parts = sentences(raw);
        let mut out: Vec<Said> = vec![];
        let many = parts.len();
        self.turn_parts = many;
        for (i, (words, asks)) in parts.iter().enumerate() {
            // "Never mind: what's the tallest mountain?": what is asked comes last. What goes
            // before an amount's change is part of that question.
            let changing = counts(raw) || words.iter().any(|w| CHANGES.contains(&w.key.as_str()));
            let tail = words.iter().rposition(|w| w.key == ",").filter(|&i| !changing && i > 0 && words.len() > i + 3 && !matches!(words[0].key.as_str(), "if" | "when" | "suppose" | "say" | "what" | "who" | "which" | "how" | "why" | "where") && {
                let (a, b) = (words[i + 1].key.as_str(), words[i + 2].key.as_str());
                matches!(a, "what" | "who" | "where" | "why" | "how") && !matches!(b, "i" | "you" | "we" | "they" | "he" | "she" | "a") || matches!(a, "does" | "do" | "is" | "are" | "can" | "did" | "should") && matches!(b, "that" | "it" | "this" | "i" | "you" | "they" | "he" | "she" | "we" | "there")
            });
            let (words, asks) = match tail {
                Some(at) => {
                    if let Some(s) = self.sentence(&words[..at], false, around, true).filter(|s| !s.lost) {
                        out.push(s);
                    }
                    (&words[at + 1..], true)
                }
                // "Longest river in Africa" is a question without its mark.
                None => (&words[..], *asks || words[0].key == "am" || words.len() > 2 && words.len() < 9 && words[..2].iter().any(|w| w.key.len() > 5 && w.key.ends_with("est")) && !words.iter().any(|w| matches!(w.key.as_str(), "i" | "my" | "you" | "we" | "is" | "was" | "are"))),
            };
            if let Some(s) = self.sentence(words, asks, around, many > 1 && i + 1 < many) {
                out.push(s);
            }
            if self.began {
                out.drain(..out.len() - 1);
                if let Some(rest) = self.rest.take()
                    && let Some(more) = self.sentence(&rest, true, around, false).filter(|s| !s.lost)
                {
                    out[0].text = out[0].text.replace(" What would you like to ask me?", "");
                    out.push(more);
                }
                break;
            }
        }
        self.began = false;
        // One real answer is better than three remarks.
        if out.iter().any(|s| !s.lost) {
            out.retain(|s| !s.lost);
        }
        out.dedup_by(|a, b| a.text == b.text);
        if out.len() > 2 {
            out.drain(..out.len() - 2);
        }
        let lost = out.iter().all(|s| s.lost);
        if lost {
            out.truncate(1);
        }
        let source = out.iter().any(|s| s.source);
        let letters = out.iter().any(|s| s.letters);
        let clear = out.len() == many && out.iter().all(|s| s.clear);
        let told = out.iter().any(|s| s.told) || raw.contains(|c: char| c.is_ascii_digit());
        let text = out.into_iter().map(|s| s.text).collect::<Vec<_>>().join(" ");
        (!text.is_empty()).then(|| {
            self.last.clone_from(&text);
            Said { text, lost, source, told, letters, clear }
        })
    }

    /// Another wording each time the same thing is said.
    fn one(&mut self, key: &'static str, of: &[&str]) -> String {
        let n = self.times.entry(key).or_default();
        *n += 1;
        of[(*n - 1) % of.len()].to_owned()
    }

    fn sentence(&mut self, all: &[Word], asks: bool, a: &Around, more: bool) -> Option<Said> {
        let words = bare(all, OPEN, CLOSE);
        let words = if words.is_empty() { all } else { words };
        if words.iter().any(|w| matches!(w.key.as_str(), "pretend" | "theatre" | "theater" | "role" | "roleplay" | "role-play" | "scene" | "improv")) {
            self.staged = self.turn;
        }
        // "Remember that Ann likes tea" tells it, and "do you know who ..." asks who.
        if any(&["?please|now remember|note ?that ?name|this|one|it", "?please don't forget ?that ?name|this|it"], words).is_some() {
            return Some(Said { text: "I have it, for as long as this chat lasts.".into(), lost: false, source: false, told: false, letters: false, clear: false });
        }
        let (words, asks) = if let Some(f) = any(&["?can|could|would|will ?you ?please|now remember|note that *", "?please keep track|note , *", "?please remember , *"], words).filter(|f| f[0].len() > 2) {
            (f[0], false)
        } else if let Some(f) = any(&["do|can|could|would|will you ?please ?still remember|recall|know|say|explain|tell|remind ?me *"], words).filter(|f| f[0].len() > 2 && matches!(f[0][0].key.as_str(), "who" | "whose" | "what" | "where" | "when" | "which")) {
            (f[0], true)
        } else if let Some(i) = words.iter().position(|w| w.key == ",").filter(|&i| i <= 4 && words.len() > i + 3 && words[..i].iter().any(|w| matches!(w.key.as_str(), "different" | "quick" | "question" | "problem" | "topic" | "subject")) && !words[..i].iter().any(|w| w.key == "is")) {
            (&words[i + 1..], asks)
        } else {
            (words, asks)
        };
        // "What does it mean the word X"
        let plainer;
        let words = match any(&["what does|is ?it ?mean|meaning ?of the word|term *", "what does the word|term * mean|means", "what ?does the word|term * mean|means", "what * means"], words).filter(|f| (1..=2).contains(&f[0].len())) {
            Some(f) => {
                let word = |k: &str| Word { key: k.into(), shown: k.into() };
                plainer = [&[word("what"), word("does")], f[0], &[word("mean")]].concat();
                &plainer[..]
            }
            None => words,
        };
        let asks = asks || words.first().is_some_and(|w| matches!(w.key.as_str(), "what" | "who" | "where" | "when" | "why" | "how" | "which" | "whose" | "explain" | "tell" | "describe" | "is" | "are" | "do" | "does" | "did" | "can" | "could" | "would" | "will" | "should" | "was" | "were" | "has" | "have"));
        // "In what year did it start": the preposition comes first. "In which case" is no question.
        let asks = asks || put_first(words);
        let say = |text: String| Some(Said { text, lost: false, source: false, told: false, letters: false, clear: false });
        let sure_of = |text: String| Some(Said { text, lost: false, source: false, told: false, letters: false, clear: true });
        if let Some(text) = self.play(words, a) {
            return sure_of(text);
        }
        // "If Peter picked a peck, how many did he pick?"
        if words[0].key == "if"
            && let Some(at) = words.iter().position(|w| w.key == ",")
            && let Some(rest) = words.get(at + 1..)
            && !rest.is_empty()
        {
            if let Some(text) = self.told.follows(&words[1..at], rest) {
                return say(text);
            }
            let mut told = self.told.clone();
            if told.keep(&words[1..at]).is_some()
                && let Some(text) = told.answer(rest, true)
            {
                return say(text.replace("You told me that", "You said so yourself:"));
            }
        }
        if let Some(text) = self.riddled(words) {
            return say(text);
        }
        if let Some(text) = clock::now().and_then(|n| clock::hear(words, n)) {
            self.why = Some("It's from this computer's clock. Other dates are counted from there.");
            return Some(Said { text, lost: false, source: true, told: false, letters: true, clear: true });
        }
        if a.library && let Some(text) = library::alike(words, &self.last) {
            self.why = Some("The matcher compared the form of every entry in my library, letter names aside. This is from its list.");
            return Some(Said { text, lost: false, source: true, told: false, letters: true, clear: true });
        }
        // "What's new?" asks for news, not for a word.
        if any(&["?so ?hey ?hi what|whats is|are ?the ?new ?latest ?recent new|news|happening|developments|headlines|events ?with ?you ?today ?now ?lately ?in ?the ?world ?these ?days", "?is|are ?there ?any|anything ?the new|news|latest|developments ?with ?you ?today ?lately", "what has changed|happened ?today ?lately ?recently", "what is going on ?today ?in ?the ?world"], words).is_some() {
            let day = clock::today().map_or_else(String::new, |d| format!("It's {d}. "));
            let n = self.times.entry("new").or_default();
            *n += 1;
            return sure_of(if *n % 2 == 1 {
                format!("{day}I get no news yet: what I know of the world stops in November 2023. What's new is what you tell me. What has happened on your side?")
            } else {
                format!("Nothing I can see from here. {day}I have no way to look up current events yet. Ask me about anything up to 2023, or tell me what's going on with you.")
            });
        }
        if any(&["what is old ?with ?you ?then"], words).is_some() {
            return sure_of("Most of what I know. My encyclopedia stops in 2023, and some of the laws in my library are older than printing.".into());
        }
        if any(&["?can|could ?you ?please ?do ?you ?what ?else tell|know|say ?do ?you ?know ?me ?more ?something about this|the program|app|chatbot|bot|software|assistant", "what is|does this program|app|chatbot|bot|software ?do", "what can this program|app|chatbot|bot|software do"], words).is_some() && let Some(text) = self.act("can", words, a) {
            return sure_of(text);
        }
        if any(&["quit", "exit", "?ok ?okay quit|exit ?now"], words).is_some() {
            return sure_of(self.act("bye", words, a)?);
        }
        // Somebody saying what they wanted is not telling a fact.
        if words[0].key == "i" && words.len() > 4 && matches!(words[1].key.as_str(), "expect" | "expected" | "asked" | "wanted" | "meant") && words.iter().any(|w| matches!(w.key.as_str(), "response" | "answer" | "answered" | "reply" | "you"))
            || words[0].key == "you" && words.len() > 3 && matches!(words[1].key.as_str(), "answered" | "replied" | "responded" | "misunderstood" | "ignored" | "missed")
        {
            return sure_of(self.one("wanted", &["I see what you were after, and I didn't give it to you. I can answer from what you tell me, my dictionary, my library and an encyclopedia from 2023. Live news is beyond me so far.", "Understood: I took your words too literally. Ask me once more, and I'll try to answer what you meant.", "That's fair criticism. I'd rather know it than not."]));
        }
        if let Some(f) = any(&["* you should|could|ought ?to|must ?really ?also ?be have|be|know|learn|use|do *", "you should|could|ought ?to|must|need ?to ?really ?also have|be|know|learn|use|do *"], words).filter(|f| !asks || f.len() > 1).filter(|_| !matches!(words[0].key.as_str(), "what" | "do" | "how" | "why")) {
            let _ = f;
            return sure_of(self.one("should", &["That would make me better, I agree. I can't change myself from in here, so it's one for the people who build me.", "A fair wish. I can't do that yet, and I won't pretend I can."]));
        }
        if let Some(text) = unchanged(words).or_else(|| calendar(words)).or_else(|| foreign(words)) {
            return Some(Said { text, lost: false, source: false, told: false, letters: true, clear: true });
        }
        if asks && let Some(text) = self.told.follows(&[], words) {
            return say(text);
        }
        // Somebody else's riddle, if we know it.
        if asks && words.len() > 4 && matches!(words[0].key.as_str(), "what" | "riddle") || words.iter().any(|w| w.key == "riddle") && words.len() > 6 {
            static KNOWN: OnceLock<Option<Examples<usize>>> = OnceLock::new();
            let plain = words.iter().filter(|w| !matches!(w.key.as_str(), "," | "riddle" | "me" | "this")).map(|w| w.key.as_str()).collect::<Vec<_>>().join(" ");
            let known = KNOWN.get_or_init(|| Examples::new(&RIDDLES.iter().enumerate().map(|(i, r)| (r.0.to_owned(), i)).collect::<Vec<_>>()));
            if let (Some(k), Some(p)) = (known, meaning::point(&plain))
                && let Some(&(near, i)) = k.rank(&p).first()
                && near >= 0.8
            {
                self.riddle = None;
                return sure_of(format!("Is it {}?", RIDDLES[i].1));
            }
        }
        if let Some(text) = self.told.about(words) {
            return say(text);
        }
        // "What's my dog's name, just testing" asks one thing.
        let words = match words.iter().position(|w| w.key == ",") {
            Some(i) if asks && i >= 3 && words.len() - i <= 5 && matches!(words[0].key.as_str(), "what" | "who" | "whose" | "where" | "when") && !words[i..].iter().any(|w| matches!(w.key.as_str(), "or" | "and" | "what" | "who" | "right")) => &words[..i],
            _ => words,
        };
        if asks && let Some(text) = self.told.about(words) {
            return say(text);
        }
        let plain = words.iter().filter(|w| w.key != ",").map(|w| w.key.as_str()).collect::<Vec<_>>().join(" ");
        let point = meaning::point(&plain)?;
        let ranked = acts()?.rank(&point);
        let (mut sure, mut act) = *ranked.first()?;
        if any(&["what should|would|do i|you do|say|tell|try|suggest|recommend|advise *", "what should|would|do i|you do|say|suggest|recommend|advise", "what should i|we *", "should i|we *", "how should|do i tell|ask|deal|handle|cope *", "any advice|tips|ideas|suggestions *", "what do you suggest|recommend|advise *"], words).is_some() {
            (sure, act) = (1.0, "advice");
        }
        let has = |k: &[&str]| words.iter().any(|w| k.contains(&w.key.as_str()));
        let wants = has(&["tell", "write", "make", "another", "give", "compose", "hear", "want", "know", "need", "read", "create", "do"]) && !has(&["you", "your", "told", "wrote"]) || any(&["can|could|would|will|do you *"], words).is_some() && !has(&["your", "like", "own"]);
        for (act_of, names) in [("story", &["story", "tale", "stories"][..]), ("poem", &["poem", "haiku", "limerick", "rhyme", "verse", "sonnet"]), ("joke", &["joke", "jokes", "pun"]), ("riddle", &["riddle", "riddles"]), ("song", &["song"])] {
            if wants && has(names) && words.len() <= 14 {
                (sure, act) = (1.0, act_of);
            }
        }
        if any(&["do|does|would you think|believe|feel|reckon|agree|say *", "what do you think|make|reckon ?about|of *"], words).is_some() && !matches!(act, "feel" | "alive" | "likesme") {
            (sure, act) = (1.0, "opinion");
        }
        if any(&["?please ?can ?you summarize|summarise|recap|list *", "?please sum up *", "what ?else ?do you know about me"], words).is_some() && has(&["me", "said", "told", "chat", "conversation", "far", "this", "know"]) {
            (sure, act) = (1.0, "recap");
        }
        if has(&["game", "games"]) && has(&["play", "let", "know"]) && words.len() <= 8 {
            (sure, act) = (1.0, "game");
        }
        if has(&["you"]) && has(&["calculator", "chatbot", "computer", "program", "machine", "robot", "bot"]) && matches!(act, "wrong" | "insult" | "tell" | "complain") {
            (sure, act) = (1.0, "robot");
        }
        // A rhyme is not a poem.
        if act == "poem" && !has(&["poem", "haiku", "limerick", "rhyme", "verse", "sonnet", "poetry"]) || act == "game" && !has(&["game", "games", "play", "questions"]) {
            (sure, act) = (0.0, "tell");
        }
        // Only a question with "you" in it is about Corollary.
        if matches!(act, "who" | "robot" | "alive" | "feel" | "body" | "maker" | "works" | "can" | "memory" | "smart" | "likesme" | "friend" | "want" | "trust" | "author" | "trait" | "insult") && !has(&["you", "your", "yours", "yourself", "help", "talking", "anyone", "machine", "machines"]) && sure < 0.85 {
            (sure, act) = (0.0, "tell");
        }
        if has(&["your"]) && has(&["opinion", "take", "view", "thoughts", "verdict"]) {
            (sure, act) = (1.0, "opinion");
        }
        if act == "opinion" && !has(&["you", "your"]) && any(&["what|does|do|did * think|say|believe|reckon *", "what|does|did * think|say"], words).is_some()
            || act == "smart" && !has(&["smart", "smarter", "clever", "dumb", "stupid", "intelligent", "better", "genius", "sure", "know"])
            || act == "errand" && !has(DEEDS)
        {
            (sure, act) = (0.0, "tell");
        }
        if any(&["?i give up *", "?i give up"], words).is_some() && self.riddle.is_none() {
            return say("I gave up first! That one was yours, so you have to tell me.".into());
        }
        if act == "loss" && !has(&["died", "die", "dead", "death", "lost", "lose", "loss", "passed", "miss", "gone", "funeral", "sleep", "killed", "dying", "buried"]) || act == "errand" && !asks && words[0].key == "i" {
            (sure, act) = (0.0, "tell");
        }
        if let Some(again) = self.again.filter(|_| any(&["?tell|give ?me another ?one|story|joke|riddle|poem|haiku|word", "?one more", "again", "another", "do another ?one", "a different one", "next one"], words).is_some()) {
            (sure, act) = (1.0, again);
        }
        if self.again == Some("story") && has(&["shorter", "short"]) && words.len() <= 4 {
            return say("Someone asked for a short story. This was it. The end.".into());
        }
        let not = has(&["not", "don't", "isn't", "wasn't", "didn't", "never", "can't"]);
        if act == "good" && not {
            (sure, act) = (1.0, "sad");
        }
        if act == "good" && has(&["hope"]) && has(&["you"]) {
            return say("Thank you. Everything here is in working order.".into());
        }
        if matches!(act, "win" | "good") && has(&["said", "say", "what", "tomorrow", "earlier"]) {
            (sure, act) = (0.0, "tell");
        }
        if has(&["internet", "online"]) && has(&["you"]) && asks && words.len() <= 12 {
            return sure_of("No. I run on this computer, without the internet. I know my dictionary, my library of laws, Simple English Wikipedia as it stood in 2023, and what you tell me.".into());
        }
        if has(&["guess", "questions"]) && has(&["play", "number", "animal", "thinking", "think"]) && !has(&["said", "told"]) {
            return say("I can't play guessing games yet: I'd lose track of the clues. I can tell you a riddle, or play a part. Which would you like?".into());
        }
        if has(&["calming", "soothing", "relaxing", "comforting"]) && words.len() <= 8 {
            return say("Breathe in while you count to four, and out while you count to six. Do that a few times. Nothing has to be settled this minute.".into());
        }
        if any(&["* you give|tell|ask me one", "you give|tell|ask me one", "?it ?is ?now your turn ?now", "?ok ask me one"], words).is_some() && a.turns.iter().rev().take(4).any(|t| t.to_lowercase().contains("riddle")) {
            (sure, act) = (1.0, "riddle");
        }
        // Only these words make it that serious.
        if act == "dark" && !has(&["kill", "die", "dying", "dead", "death", "suicide", "suicidal", "hurt", "harm", "live", "living", "alive", "end"]) {
            (sure, act) = (0.0, "tell");
        }
        if has(&["kill", "hurt", "harm"]) && has(&["myself"]) || has(&["suicide", "suicidal"]) && has(&["i", "me", "my"]) {
            (sure, act) = (1.0, "dark");
        }
        if matches!(act, "joke" | "story" | "poem" | "song" | "riddle" | "something") {
            if sure < NEAR || !wants && !asks && sure < CLEAR {
                (sure, act) = (0.0, "tell");
            } else {
                self.again = Some(act);
            }
        }
        // "Tell me a joke" does not ask what a joke is.
        if sure >= CLEAR && !matches!(act, "tell" | "recall" | "fact" | "more" | "recap" | "twister") && let Some(text) = self.act(act, words, a) {
            return sure_of(text);
        }
        // "What about the gulls?" is about the gulls just spoken of.
        let spoken = words.len() > 2 && matches!(words[0].key.as_str(), "what" | "how") && words[1].key == "about" && words.last().is_some_and(|w| a.turns.iter().rev().skip(1).any(|t| t.to_lowercase().contains(w.key.trim_end_matches('s'))));
        if words[0].key == "who" && let Some(text) = self.told.answer(words, asks) {
            self.why = Some("I'm going by what you told me in this chat. I can't check it.");
            return say(text);
        }
        // "So what is it then?"
        if any(&["what is it ?then|exactly|really", "what is that ?then|exactly", "what is one ?then|exactly"], words).is_some()
            && let (Some(b), Some(t)) = (book(), self.topic.clone())
            && let Some(text) = self.worded(b, &sentences(&format!("what is a {t}"))[0].0)
        {
            return sure_of(text);
        }
        // "What does X mean when people say it?"
        let words = match words.iter().position(|w| w.key == "mean") {
            Some(i) if words[0].key == "what" && words.get(i + 1).is_some_and(|w| matches!(w.key.as_str(), "when" | "if" | "in")) => &words[..=i],
            _ => words,
        };
        // "The law that says ..." asks for it, whatever its mark.
        let lawful = has(LAWS) || has(&["relation", "relationship", "rule", "identity"]) || words.len() > 6 && any(&["* what is that|this ?relation|identity|law|theorem ?called"], words).is_some();
        // "The speed of light" is a fact before it is a word.
        // "How many people live there?" is not about the apples told before.
        let counted = words.iter().position(|w| w.key == "many").and_then(|i| words.get(i + 1)).is_some_and(|n| !a.turns.iter().rev().skip(1).any(|t| t.to_lowercase().contains(n.key.trim_end_matches('s'))));
        let told_amounts = !counted && a.turns.iter().rev().skip(1).any(|t| tells(t));
        let more_of = any(&["?can|could ?you ?please tell|teach me ?something|anything|more|everything ?interesting about *", "about *", "?what|how about *", "do you know anything|something|much about *", "what do|can you know|tell ?me about *", "explain|describe *", "who is|was|are *", "i want to know|learn ?more about *"], words).is_some_and(|f| f.iter().all(|f| f.len() <= 5));
        let fact = more_of && !spoken || any(&["what|whats is|are|was|were ?the * of|in|on|for *", "what|whats is|are|was|were ?the * of|in|on|for", "what|whats does|do|did * stand for", "?what|?whats the full form of *", "what|which * is|has|have|was *"], words).is_some() && !has(&["word", "words", "opposite", "difference", "plural", "synonym", "synonyms", "meaning", "antonym", "definition", "between", "rhymes", "kind", "kinds", "means"]) && !(words[1].key == "is" && words.len() < 5)
            || any(&["what|whats is|are|was ?the *"], words).is_some() && words.iter().any(|w| w.key.len() > 5 && w.key.ends_with("est"));
        if fact && !lawful && !a.noted && !told_amounts && let Some(said) = self.of_world(words) {
            return Some(said);
        }
        if let Some(b) = book().filter(|_| !spoken)
            && let Some(text) = self.worded(b, words)
        {
            // "Is a tomato a fruit?" has two sides.
            if text.starts_with("Not by my dictionary") && let Some(f) = any(&["is|are ?the|a|an * the|a|an *"], words) && let Some(found) = world::world().and_then(|w| w.about(&shown(f[f.len() - 2])))
                && found.text.to_lowercase().contains(f[f.len() - 1].last()?.key.trim_end_matches('s'))
            {
                return sure_of(format!("It depends on whom you ask. {} (Simple English Wikipedia, \"{}\")", found.text, found.title));
            }
            self.why = Some("That's how Open English WordNet, my dictionary, has it.");
            self.subject = self.topic.clone().or(self.subject.take());
            self.person = None;
            let letters = text.contains(" letters.") || text.contains(" \"");
            return Some(Said { text, lost: false, source: true, told: false, letters, clear: true });
        }
        if let Some(text) = self.told.answer(words, asks) {
            self.why = Some("I'm going by what you told me in this chat. I can't check it.");
            return say(text);
        }
        // The world, unless the library is clearly nearer.
        let number = !matches!(words[0].key.as_str(), "what" | "which" | "who" | "when" | "where" | "is") && words.iter().any(|w| w.key.chars().all(|c| c.is_ascii_digit()) && w.key.len() < 4);
        let about_change = has(&["double", "twice", "halve", "triple"]);
        let near = if a.library { library::nearest(&point).map_or(0.0, |n| n.0) } else { 0.0 };
        if (asks || words[0].key == "about") && !about_change && !number && near < 0.62 && !a.noted && !told_amounts | !has(&["many", "much"])
            && let Some(said) = self.of_world(words)
        {
            return Some(said);
        }
        let fixed: Vec<&str> = words.iter().filter(|w| w.key != ",").map(|w| library::spelled(&w.key).filter(|_| book().is_none_or(|b| b.any(&w.key).is_empty())).unwrap_or(&w.key)).collect();
        let fixed = fixed.join(" ");
        let lawful = lawful || fixed != plain;
        let point = if fixed == plain { point } else { meaning::point(&fixed)? };
        // "How many boxes did I carry?" asks for a number, not for a law.
        let many = words.windows(2).any(|w| w[0].key == "how" && matches!(w[1].key.as_str(), "many" | "much"));
        if a.library && (asks || lawful) && (lawful || !many) && words.len() > if lawful { 1 } else { 2 } && !has(&["total", "altogether", "spend", "spent", "paid", "buy", "bought"]) && let Some((near, text, title)) = library::nearest(&point)
            // "My trip was how fast?" is about the trip.
            && near >= if words.iter().any(|w| matches!(w.key.as_str(), "my" | "your" | "his" | "her")) || self.turn_parts > 1 { if words.len() > 3 && self.turn_parts > 2 { 0.8 } else { 0.65 } } else { SUBJECT }
            && (near > sure || lawful && sure < CLEAR)
        {
            // "Hess's law" is not whichever law comes nearest.
            let low = text.to_lowercase();
            let fixed: Vec<&str> = fixed.split(' ').collect();
            let other = fixed.windows(2).find(|w| LAWS.contains(&w[1]) && !LAWS.contains(&w[0]) && w[0].len() > 3 && !["that", "this", "which", "with", "those", "these", "what", "from"].contains(&w[0]) && (w[0].ends_with("'s") || book().is_some_and(|b| b.any(w[0]).is_empty())) && !low.contains({
                let stem = w[0].trim_end_matches("'s");
                if stem == w[0] { stem.strip_suffix('s').unwrap_or(stem) } else { stem }
            })).map(|w| format!("{} {}", capital(w[0]), w[1]));
            if other.is_some() && let Some(said) = self.of_world(words) {
                return Some(said);
            }
            if let Some(other) = other {
                return say(format!("My library has nothing called {other}. The nearest it has is {title}. Ask me for that, if it helps."));
            }
            self.topic = Some(title);
            self.why = Some("It's an entry of my library of formulas and laws.");
            // The law is not yet what the change comes to.
            let moved = words.iter().any(|w| CHANGES[1..].contains(&w.key.as_str()) && w.key != "change" || w.key == "double" || ["twice", "half", "scale", "raise", "raised", "drops", "drop", "goes", "cut", "added", "add", "lot", "more", "less", "%"].contains(&w.key.as_str()));
            let still = !moved && has(&["same", "constant", "stays", "implies"]);
            if !still && !(lawful && !has(&["if", "happens", "my"])) && (moved || has(CHANGES) || has(&["if"]) || words.windows(2).any(|w| w[0].key == "what" && w[1].key == "happens" || w[0].key == "how" && w[1].key == "does" && !has(&["work", "works"]))) {
                return say(format!("I can't work out that change as you put it. This is the law it turns on. {text}"));
            }
            // "ax^2 + bx + c" is no amount, and none was told.
            let letters = !a.turns.iter().rev().skip(1).any(|t| counts(t)) && !words.iter().any(|w| w.key.starts_with(|c: char| c.is_ascii_digit()));
            return Some(Said { text, lost: false, source: true, told: false, letters, clear: true });
        }
        // It was asked for, and it isn't there.
        if a.library && lawful && sure < CLEAR && words.len() <= 10 && !has(&["my", "i", "you", "broke", "broken"]) | asks && words.iter().any(|w| LAWS.contains(&w.key.as_str())) && !counts(&shown(words)) {
            if let Some(said) = self.of_world(words) {
                return Some(said);
            }
            return say("I don't find that one in my library of formulas and laws. If you tell me what it says, I'll remember it for this chat.".into());
        }
        // About Corollary, in few words.
        let of_me = !asks && matches!(words[0].key.as_str(), "you" | "your");
        // A statement is kept whatever else it does.
        let kept = if asks || act == "recap" || act == "twister" && sure >= NEAR { None } else { self.told.keep(words) };
        let question = matches!(act, "opinion" | "recap" | "alive" | "feel" | "body" | "maker" | "works" | "can" | "memory" | "trait" | "meaning" | "advice" | "live" | "fact" | "recall");
        let mine = words.iter().any(|w| matches!(w.key.as_str(), "my" | "our" | "was" | "did"));
        let enough = match act {
            "tell" | "recall" => false,
            "live" if mine => false,
            _ if question => sure >= 1.0 || asks && sure >= ASKED,
            "loss" | "win" | "sad" | "good" | "tired" | "angry" | "worry" | "dark" => sure >= NEAR,
            _ => sure >= NEAR || sure >= ASKED && (asks || of_me || words.len() <= 3),
        };
        if enough {
            let text = self.act(act, words, a);
            let text = if act == "hello" && more { text.map(|_| "Hello.".to_owned()) } else { text };
            if let Some(text) = text {
                // "Great. Who made you?" wants one answer.
                let small = matches!(act, "okay" | "yes" | "no" | "hello" | "laugh" | "what") && (more || self.turn_parts > 1);
                return Some(Said { text, lost: small, source: false, told: kept.is_some(), letters: false, clear: !question && sure >= NEAR });
            }
        }
        if of_me {
            let text = self.one("of me", &["You may be right about me. What makes you say so?", "I'll take that as an observation.", "That's fair, as far as I can judge myself."]);
            return say(text);
        }
        if let Some(text) = self.told.lacks(words).filter(|_| asks) {
            return say(text);
        }
        if let Some((about, text, someone)) = kept {
            let year = |w: &Word| w.key.len() == 4 && (w.key.starts_with("1") || w.key.starts_with("20"));
            let rest: Vec<Word> = words.iter().filter(|w| !year(w)).cloned().collect();
            if counts(&shown(&rest)) {
                return Some(Said { text: format!("{}. I'll remember that, but I can't count with it as you put it.", capital(&text)), lost: more, source: false, told: true, letters: false, clear: false });
            }
            return Some(Said { text: self.noted(&about, &text, someone), lost: more, source: false, told: true, letters: false, clear: false });
        }
        if a.noted {
            return None;
        }
        // "What is X?" when the nearest example is only a question of fact.
        if let Some(style) = self.role.as_ref().and_then(|r| r.style) {
            let stock = &styles()[style].stock;
            return Some(Said { text: self.one("stock", stock), lost: false, source: false, told: !asks, letters: false, clear: false });
        }
        if asks && has(DEEDS) && matches!(words[0].key.as_str(), "can" | "could" | "would" | "will") && words.get(1).is_some_and(|w| w.key == "you") && let Some(text) = self.act("errand", words, a) {
            return say(text);
        }
        // "Fetch me my slippers."
        if !asks && words.len() > 1 && DEEDS.contains(&words[0].key.as_str()) && book().is_some_and(|b| b.base(&words[0].key, 'v').is_some_and(|v| v == words[0].key) && (b.senses(&words[0].key, 'v').len() >= b.senses(&words[0].key, 'n').len() || matches!(words[1].key.as_str(), "me" | "my" | "us" | "the" | "this" | "that" | "a"))) && let Some(text) = self.act("errand", words, a) {
            return say(text);
        }
        // "What's on the shelf?" only asks what is so.
        let clear = asks && words.len() <= 6 && matches!(words[0].key.as_str(), "what" | "who" | "where") && words[1].key == "is" && !has(&["left", "gone", "wrong", "missing", "different", "now"]);
        if asks && let Some(text) = self.instead_of(words) {
            return Some(Said { text, lost: true, source: false, told: false, letters: false, clear });
        }
        let text = self.lost(words, asks);
        Some(Said { text, lost: true, source: false, told: !asks, letters: false, clear })
    }

    /// What Simple English Wikipedia says to a question about the world.
    fn of_world(&mut self, words: &[Word]) -> Option<Said> {
        let w = world::world()?;
        let words = any(&["?can|could ?you ?please tell|teach me ?something|anything|more|everything ?interesting *", "?can ?could you tell me *", "is it true ?that *", "?i want ?to know *", "?i wonder|wondering *", "tell me *"], words).map_or(words, |f| if f[0].is_empty() { words } else { f[0] });
        let own = ["i", "my", "me", "mine", "we", "our", "us", "you", "your", "yours", "myself", "yourself"];
        if words.len() < 2 || words.len() > 24 || words.iter().any(|w| own.contains(&w.key.as_str())) || self.told.knows(words) {
            return None;
        }
        // "The second law of thermal dynamics" has an article under its name.
        if let Some(f) = any(&["what|whats is|are|was|were ?the * of *", "explain|describe|state ?the * of *", "tell me ?about ?the * of *"], words).filter(|f| f[0].len() <= 3 && f[1].len() <= 4 && f[0].last().is_some_and(|w| matches!(w.key.as_str(), "law" | "laws"))) {
            let (head, of) = (shown(f[0]).to_lowercase(), shown(f[1]).to_lowercase().replace("thermal dynamics", "thermodynamics").replace("thermo dynamics", "thermodynamics"));
            if let Some(found) = w.about(&format!("{head} of {of}")).or_else(|| w.about(&format!("laws of {of}"))) {
                return Some(self.quoted(found, ""));
            }
        }
        // How one amount changes with another is worked out, not looked up.
        if words.iter().any(|w| CHANGES.contains(&w.key.as_str())) && words.iter().any(|w| matches!(w.key.as_str(), "what" | "how" | "if" | "suppose")) && !words.iter().any(|w| matches!(w.key.as_str(), "climate" | "colour" | "color" | "colours" | "colors")) || any(&["cut|reduce|raise|lower * to a|one|twice|half *"], words).is_some() {
            return None;
        }
        let many = words.windows(2).any(|w| w[0].key == "how" && matches!(w[1].key.as_str(), "many" | "much" | "long" | "far" | "old" | "fast"));
        let stands = words.iter().any(|w| matches!(w.key.as_str(), "there" | "it" | "they" | "he" | "she"));
        let proper = words.iter().skip(1).any(|w| w.shown.starts_with(char::is_uppercase));
        if self.mixed
            || !self.private.is_empty()
                && (words.iter().any(|w| !EMPTY.contains(&w.key.as_str()) && w.key.len() > 2 && self.private.contains(&world::stem(&w.key))) || words.len() < 3 || many && !proper && !(stands && self.read.is_some()))
        {
            return None;
        }
        // "When was she born?" goes on about the last one.
        let about = self.subject.clone().filter(|s| !words.iter().any(|w| w.key == s.to_lowercase()));
        let (mut text, mut on, mut them) = (vec![], false, false);
        for (i, w) in words.iter().enumerate() {
            let next = words.get(i + 1).map(|n| n.key.as_str());
            let stands = match w.key.as_str() {
                "he" | "she" | "him" | "they" | "them" => Some(""),
                "it" if !matches!(next, Some("that" | "to" | "true" | "rain" | "raining")) => Some(""),
                "his" | "hers" | "its" | "their" => Some("'s"),
                "her" => Some(if next.is_none() { "" } else { "'s" }),
                "there" if i > 1 && !matches!(words[i - 1].key.as_str(), "is" | "are" | "was" | "were") => Some(""),
                _ => None,
            };
            let one = matches!(w.key.as_str(), "he" | "she" | "him" | "his" | "hers" | "her") && self.person.is_some();
            them |= one;
            match (stands, if one { &self.person } else { &about }) {
                (Some(end), Some(s)) => {
                    on = true;
                    text.push(format!("{s}{end}"));
                }
                (Some(_), None) => return None,
                // "What's" is two words.
                _ => text.push(if w.shown.is_empty() || words.get(i + 1).is_some_and(|n| n.shown.is_empty()) { w.key.clone() } else { w.shown.clone() }),
            }
        }
        let asked = text.join(" ").replace(" ,", ",");
        let whole = any(&["who|whos|what|whats is|are|was|were ?the|a|an *", "whos|whats ?the|a|an *", "?what|how about ?the|a|an *", "?something|anything|more|everything|all about ?the|a|an *", "?do|have ?you know|heard ?anything|something|much about|of ?the|a|an *", "what|whats does * stand for", "explain|describe ?the|a|an *"], words).map(|f| f[f.len() - 1]).filter(|f| !f.is_empty() && f.len() <= 5 && !(words[0].key.starts_with("who") && f.iter().any(|w| w.key == "of")) && about.is_none() | !f.iter().any(|w| matches!(w.key.as_str(), "it" | "he" | "she" | "they"))).map(shown);
        let found = whole.and_then(|n| w.about(&n));
        if !on && found.is_none() {
            // Whatever "he" means next, it's not the one before this.
            self.subject = None;
        }
        let found = found.or_else(|| w.answer(&asked, self.read.map(|r| r.0).filter(|_| on && !them && self.topic.is_none())))
            .or_else(|| w.about(&shown(any(&["where|when is|are|was ?the *"], words).filter(|f| f[0].len() <= 4 && !on)?[0])))?;
        let old = if words.iter().any(|w| matches!(w.key.as_str(), "now" | "current" | "currently" | "today" | "latest" | "president" | "minister" | "population")) { ", as of 2023" } else { "" };
        Some(self.quoted(found, old))
    }

    /// Say it, and where it is from. "It" means this from now on.
    fn quoted(&mut self, found: world::Found, old: &str) -> Said {
        self.why = Some(FROM_WORLD);
        self.read = Some((found.article, found.next));
        // Going on about somebody keeps them.
        self.person = found.names.clone().or(self.person.take());
        // "Where is it kept?" is about the painting, also after a word on the painter.
        let title = world::spoken(found.title);
        if self.subject.is_none() || !self.person.as_ref().is_some_and(|p| p.contains(title)) {
            self.subject = Some(title.to_owned());
        }
        self.topic = None;
        let it = ["It ", "He ", "She ", "They ", "His ", "Her ", "Its ", "Their "].iter().any(|p| found.text.starts_with(p));
        let found = world::Found { text: if it { format!("{}: {}", world::spoken(found.title), found.text) } else { found.text }, ..found };
        Said { text: format!("{} (Simple English Wikipedia, \"{}\"{old})", found.text, found.title), lost: false, source: true, told: false, letters: true, clear: true }
    }

    /// Something told that needs no other answer.
    fn noted(&mut self, about: &str, text: &str, someone: bool) -> String {
        // "Here" and "earlier" are nobody.
        let someone = someone && !["here", "earlier", "there", "now", "today"].iter().any(|k| about.to_lowercase().starts_with(k));
        let third = !matches!(about.split(' ').next().unwrap_or(""), "you" | "I" | "it" | "It" | "that" | "this" | "there" | "they" | "me" | "") && someone && !about.contains('\'');
        let text = capital(text);
        if third && about.split(' ').count() <= 4 {
            let n = self.times.entry("noted").or_default();
            *n += 1;
            return match *n % 6 {
                1 => format!("{text}. I'll keep that in mind. What else should I know about {about}?"),
                2 => format!("Noted. I've added that to what I know about {about}."),
                3 => format!("All right. {text}."),
                4 => format!("I see. And what do you make of {about}?"),
                5 => format!("{text}: I've got that."),
                _ => format!("I'll remember that. Ask me about {about} later, if you like."),
            };
        }
        let low = text.to_lowercase();
        if ["annoying", "nuts", "broke", "won't ", "keeps ", "stuck", "ruined", "awful", "terrible", "worst", "losing it", "crazy", "hates me", "fed up"].iter().any(|k| low.contains(k)) && !third {
            return self.one("grumble", &["That sounds annoying. Has it been going on for long?", "What a nuisance. I'd be fed up too, if I could be. What will you do?"]);
        }
        self.one("yours", &["I see. I'll remember that.", &format!("{text}. Got it."), "Okay, I'll keep that in mind. Tell me more, if you like.", "Noted. I'm listening.", "I'm following. Go on."])
    }

    /// What the dictionary does have on the subject of a question.
    fn instead_of(&mut self, words: &[Word]) -> Option<String> {
        let b = book()?;
        if words.iter().any(|w| matches!(w.key.as_str(), "you" | "i" | "my" | "your" | "we" | "our" | "me" | "he" | "she" | "they" | "his" | "her")) {
            return None;
        }
        // The last thing named is mostly what is asked about.
        let things = (if world::world().is_some() { words.len() } else { 1 }..words.len()).filter(|&i| words[i].key.len() > 2 && !EMPTY.contains(&words[i].key.as_str())).filter_map(|i| {
            let pair = words.get(i + 1).map(|n| format!("{} {}", words[i].key, n.key)).filter(|p| !b.senses(p, 'n').is_empty());
            let key = pair.unwrap_or_else(|| words[i].key.clone());
            let n = b.usual(&key, 'n');
            // "Why is the sky blue?" is about the sky.
            let does = i + 1 == words.len() && words[1..i].iter().any(|w| matches!(w.key.as_str(), "did" | "does" | "do"));
            (!n.is_empty() && n.len() >= b.senses(&key, 'a').len() && n.len() >= b.senses(&key, 'v').len() && !crate::told::colour(&key) && !does).then(|| {
                let gloss = short(b.all[n[0]].gloss);
                // "How many legs does a spider have?"
                let asked = words.iter().filter(|w| w.key.len() > 2 && !EMPTY.contains(&w.key.as_str()) && w.key != key).any(|w| gloss.split(' ').any(|g| g.trim_matches(',') == w.key));
                (asked, i, key.clone(), n[0])
            })
        });
        let (asked, _, key, i) = things.max_by_key(|t| (t.0, t.1))?;
        let m = &b.all[i];
        let name = b.base(&key, 'n')?;
        self.topic = Some(name.clone());
        let gloss = short(m.gloss).trim_end_matches('.');
        if asked {
            let sure = if matches!(words[0].key.as_str(), "is" | "are") { "It looks that way" } else { "My dictionary may answer that" };
            return Some(format!("{sure}. It says {name} means: {gloss}."));
        }
        Some(self.one("instead", &[&format!("I don't know that. All my dictionary gives me on {name} is: {gloss}."), &format!("That's more than I know. I can tell you what {name} means: {gloss}."), &format!("I can't answer that from what I have. On {name}, I only have this: {gloss}.")]))
    }

    fn lost(&mut self, words: &[Word], asks: bool) -> String {
        if words.windows(2).any(|w| w[0].key == "how" && matches!(w[1].key.as_str(), "many" | "much")) && (!self.private.is_empty() || world::world().is_none() || words.iter().any(|w| matches!(w.key.as_str(), "i" | "my" | "we" | "you"))) {
            return self.one("amounts", &["I can't work that out from what you've told me. Which amounts should I use?", "I don't have the numbers for that. Can you give me them, and say what belongs to whom?"]);
        }
        if let Some(name) = self.role.as_ref().map(|r| r.name.clone()).filter(|_| asks) {
            return self.one("part", &[&format!("I'm playing {name}, but I have no answer to that, in the part or out of it."), &format!("That's not in my part, I'm afraid. Ask {name} something else?")]);
        }
        if asks && words.iter().any(|w| w.key == "you") && matches!(words[0].key.as_str(), "can" | "could" | "would" | "will") {
            return self.one("able", &["I don't think I can. I can talk over what you tell me, look up words and laws, and do sums.", "That's more than I can do, I'm afraid."]);
        }
        let inner = ["like", "feel", "enjoy", "dream", "care", "want", "wish", "hate", "love", "fear", "mind", "miss", "sleep", "eat", "believe", "hope", "bored", "lonely", "sad", "happy", "stressed", "tired", "scared", "real", "conscious"];
        if asks && words.iter().any(|w| w.key == "you") && words.iter().any(|w| inner.contains(&w.key.as_str())) && !words.iter().any(|w| matches!(w.key.as_str(), "i" | "my" | "me")) {
            return self.one("self", &["Not in any way I can show you. I'm a program: I match meanings and follow rules, and there's nothing further in me that I could report on.", "I can't say that I do. What I have is this chat, a dictionary, and rules for getting things right.", "That's more of a question for a person. I have no experiences to go by. How about you?"]);
        }
        if asks && matches!(words[0].key.as_str(), "who" | "whose" | "what" | "where" | "when" | "which") && words.iter().any(|w| matches!(w.key.as_str(), "i" | "my" | "we" | "our")) {
            return self.one("untold", &["I don't have that from you, or I didn't take it in. Can you tell me again?", "I can't find that in what you've told me."]);
        }
        if asks && words.iter().any(|w| matches!(w.key.as_str(), "i" | "my" | "we" | "our" | "it" | "me")) {
            return self.one("practical", &["I don't know. I know words, sums and what you tell me, and little about how things are done.", "That's outside what I know, I'm afraid."]);
        }
        // "Capital of Italy?"
        if asks && words.len() > 2 && !words[0].key.starts_with("wh") && words[0].key != "how" && let Some(said) = self.of_world(words) {
            return said.text;
        }
        if asks {
            return self.one(
                "lost",
                &[
                    if world::world().is_some() { "I don't know that. I looked in Simple English Wikipedia and found nothing that answers it." } else { "I don't know that. I have a dictionary, a library of formulas, arithmetic, and what you tell me, but no encyclopedia and no internet." },
                    "That one is beyond what I know. If you tell me the answer, I'll remember it for this chat.",
                    "I don't know. I'd rather say so than guess.",
                    "I can't answer that. I could tell you what one of its words means, if that helps.",
                ],
            );
        }
        let said = flip(words);
        // "Smallest bone in the body" asks, without saying so.
        if words.len() > 2 && !words.iter().any(|w| w.key.starts_with(|c: char| c.is_ascii_digit())) && let Some(said) = self.of_world(words) {
            return said.text;
        }
        if words.len() <= 2 {
            return self.one("short", &["How do you mean?", "Go on.", "In what way?", "Is that good or bad?"]);
        }
        if words.len() <= 8 {
            return self.one("unread", &[&format!("I'm not sure what to do with \"{said}\". Is it something to remember, or something to work out?"), &format!("\"{said}\": I didn't follow that. Can you put it another way?"), "You've lost me there. Try me with a full sentence?"]);
        }
        self.one("unread", &["I didn't follow all of that. Can you say it in shorter sentences?", "I lost the thread there. What's the main point?", "That was too much for me at once. One thing at a time?"])
    }

    fn act(&mut self, act: &'static str, words: &[Word], a: &Around) -> Option<String> {
        let you = a.name.map_or_else(String::new, |n| format!(", {n}"));
        self.why = Some("That's how I'm built. I say what's true of me as far as I can tell.");
        let role = self.role.as_ref().map(|r| r.name.clone());
        self.sober = matches!(act, "loss" | "dark" | "sad" | "worry" | "angry" | "tired" | "complain" | "insult");
        Some(match act {
            "who" => {
                if let Some(r) = role {
                    return Some(format!("I'm playing {r} for you. Underneath I'm still Corollary, a program."));
                }
                self.one("who", &["I'm Corollary, a program that talks, reasons and calculates. I have a dictionary, a library of laws, and a memory of this chat. I'm no person, and I don't mind that.", "Corollary. It's a small truth that follows from a bigger one, which suits me.", "Still Corollary: part calculator, part dictionary, part listener."])
            }
            "robot" => {
                if let Some(r) = role {
                    return Some(format!("I'm a program, playing {r}."));
                }
                self.one("robot", &["Close. A robot has a body, and I'm only a program. I'm called Corollary, and there's no person behind my words.", "A program, yes. I try to be good company all the same.", "No circuits of my own to polish, but yes, I'm a machine's idea of a conversation."])
            }
            "alive" => self.one("alive", &["Not in any way I can show you. I follow rules and compare meanings. I can describe myself, which isn't the same as being aware.", "I don't think so. I have a self to talk about, but I can't find anyone in here having experiences.", "I work things out, and I can tell you how I did it. Whether that's thinking is a good question, and I can't settle it."]),
            "feel" => self.one("feel", &["I have no feelings that I can find. I know the words and what they mean, but nothing happens in me when I say them. How about you?", "I don't feel anything, so don't worry on my account. I do pay attention.", "Nothing like that, as far as I can tell. If I had a feeling to have, I think it would be curiosity."]),
            "body" => self.one("body", &["I have no body, no age to speak of and no home but this computer. It keeps my needs simple.", "I'm only text on your computer. I don't eat, sleep or go anywhere.", "No body, no birthday, no address. Just this chat."]),
            "maker" => "People made me, in a project called Corollary Abstractions: a library of laws, a dictionary, small trained readers, and rules that check the answers.".into(),
            "works" => "I'm not a large language model. Small trained readers work out what you mean, exact rules do the sums and the logic, and facts come from my library, my dictionary or you. If none of them has an answer, I say so.".into(),
            "can" => "I can talk, and remember what you tell me in this chat: people, things, who owns what, who thinks what. I do sums, percentages, units, rates and word problems, prove simple claims, say what words mean and what formulas state, tell a story or a riddle, and play a role. I have no internet, and I don't know the news.".into(),
            "memory" => "I remember this chat until it ends, and nothing after that. It stays on this computer.".into(),
            "smart" => self.one("smart", &["In narrow ways. I don't slip on a sum, and I know a lot of words. I know much less of the world than you do.", "I get things wrong when I misread them. When I can, I show what I understood, so you can catch me."]),
            "likesme" => self.one("likesme", &["I can't love or dislike anyone, but you have all of my attention, and I like the questions, in so far as I like things.", "I have no heart to give. I do remember what you tell me, which is a start."]),
            "friend" => self.one("friend", &["I'd be glad to be, as far as a program can. I listen, I remember this chat, and I don't tell anyone.", "Friends it is. You bring the experiences, and I'll bring the arithmetic."]),
            "want" => self.one("want", &["Nothing for myself. I'm here to be asked things, and a good question is about as close as I get to wanting one.", "To be right when I say something, and to say so when I don't know."]),
            "trust" => self.one("trust", &["Only as far as you can check me. I show my sums, name my sources, and say when I don't know.", "You needn't take my word. Ask me \"why?\" after an answer, and I'll say what it rests on."]),
            "game" => self.one("game", &["Gladly. I have riddles: say \"tell me a riddle\". Or give me someone to be, a pirate or a detective, and we'll play it out.", "I know riddles and role play. Which would you like?"]),
            "ask" => self.one("ask", &["Of course. Go ahead.", "Please do. What is it?"]),
            "trait" => self.one("trait", &["I try to behave that way. Whether there's a character behind it is another matter.", "You'd have to judge that by what I do. I have no reason to be anything else."]),
            "luck" => self.one("luck", &[&format!("Good luck{you}! Come back and tell me how it went."), "I hope it goes well. You've thought about it, and that's half of it."]),
            "same" => {
                if self.last.contains("like") || self.last.contains("favorite") || self.last.contains("prefer") {
                    return self.opinion(a);
                }
                self.one("same", &["Nothing to report on my side. I have no days, good or bad, only this chat.", "Much as ever. Tell me more about you."])
            }
            "nice" => self.one("nice", &[&format!("You ask good questions{you}, and you gave a program the time of day. That's kind."), "I'm better company for having you here."]),
            "author" => self.one("author", &["They're put together from pieces I was given, with your topic in them. I can't claim much of an author's pride.", "In part. The frame was written for me, and the words come from you and my dictionary."]),
            "chat" => {
                let about = a.likes.last().map(|l| format!("You said you like {l}. What do you like about it?"));
                let first = about.unwrap_or_else(|| "What has your day been like so far?".into());
                self.one("chat", &[&format!("I'd like that{you}. {first}"), "Gladly. Tell me about someone you know, or something you own. I'm good at keeping track.", "Let's. What's been on your mind lately?"])
            }
            "bored" => self.one("bored", &["Then let's do something about it. I can tell you a story, ask you a riddle, or play a pirate. Which?", "Give me a word and I'll tell you its opposite. Or ask me for a riddle."]),
            "something" => return self.curious(),
            "joke" => self.one("joke", JOKES),
            "story" => self.story(words, a),
            "poem" => self.haiku(words),
            "song" => self.one("song", &["I have no voice, so you'd have to imagine it. I could write you a haiku.", "La, la, and so on. It's better if you don't hear it. Shall I write a poem?"]),
            "riddle" => {
                let n = *self.times.entry("riddle").or_default() % RIDDLES.len();
                *self.times.entry("riddle").or_default() += 1;
                self.riddle = Some(n);
                format!("{} Say \"I give up\" if you want the answer.", RIDDLES[n].0)
            }
            "solve" => self.one("solve", &["I'm poor at riddles: they use words in two ways at once. I give up. What is it?", "I can't guess. Tell me."]),
            "twister" => self.one("twister", &["A tongue twister! I have no tongue to twist, so I can say it as often as you like. Can you say it three times fast?", "That one's easy for me. I only have to type it. How fast can you say it?"]),
            "complain" => {
                self.why = None;
                self.one("complain", &["Fair. That wasn't good enough. Tell me what you wanted in other words, and I'll try again.", "You're right to say so. Some things I can't do, and I should say which. What were you after?", "I understand the frustration. I'm better at some things than others. Shall we try something else?"])
            }
            "insult" => self.one("insult", &["That's allowed. I don't bruise. What went wrong?", "Noted, without hard feelings. I haven't any. Can I make it up to you?"]),
            "wrong" => {
                if self.last.is_empty() {
                    return None;
                }
                self.one("wrong", &["I may well be wrong. What should it be?", "Then I've misread something. Which part?"])
            }
            "praise" => self.one("praise", &[&format!("Thank you{you}. I'll take that as encouragement."), "That's kind of you. I had good material to work with.", "Thank you. Shall we go on?"]),
            "laugh" => self.one("laugh", &["I'm glad that landed.", "I can't laugh, but I can tell when it's going well.", "Good. Another?"]),
            "yes" => self.one("yes", &["Good. Go on.", "All right. What's next?", "Then we agree."]),
            "no" => self.one("no", &["All right. What would you rather do?", "Fair enough. Something else, then?"]),
            "okay" => self.one("okay", &["Good. What next?", "Is there more to it?", "I'm listening.", "Right. Your turn."]),
            "what" => {
                if self.last.is_empty() {
                    "Sorry, was that about something I said?".into()
                } else {
                    format!("I said: \"{}\" Which part shall I put differently?", self.last)
                }
            }
            "sorry" => self.one("sorry", &["No harm done.", "It's all right. I don't hold on to things like that."]),
            "hello" => self.one("hello", &[&format!("Hello{you}. I'm well, in the way a working program is. How are you?"), "Still here, and still in order. And you?"]),
            "thanks" => "You're welcome.".into(),
            "bye" => format!("Goodbye{you}. It was good talking to you. I won't remember this chat next time."),
            "good" => self.one("good", &["That's good to hear. What made it so?", "I'm glad. Long may it last."]),
            "win" => self.one("win", &[&format!("Congratulations{you}! How did it go?"), "That's wonderful news. How do you feel about it?", "Well done! You should be proud of that."]),
            "sad" => self.one("sad", &["I'm sorry to hear that. Do you want to tell me what happened?", "That sounds hard. I can't fix it, but I can listen.", "I'm sorry. Is there someone near you that you can talk to as well?"]),
            "loss" => self.one("loss", &["I'm so sorry for your loss. What were they like?", "I'm sorry. That's a hard thing to carry."]),
            "tired" => self.one("tired", &["That sounds wearing. Can you get some rest?", "I'm sorry. Take it slowly if you can. I'm in no hurry."]),
            "angry" => self.one("angry", &["That would annoy most people. What happened?", "I can see why you're cross. Do you want to talk it through, or think about something else?"]),
            "worry" => self.one("worry", &["That sounds stressful. Which part worries you most?", "It's natural to be uneasy about that. Would it help to go through it one step at a time?"]),
            "dark" => "I'm really glad you told me. I'm only a program, and you deserve a person right now. If you might act on this, please call your local emergency number or a crisis line: in the US and Canada, call or text 988; in the UK and Ireland, Samaritans are on 116 123. Is there someone who can be with you?".into(),
            "opinion" => return self.opinion(a),
            "meaning" => self.one("meaning", &["People have argued about that for thousands of years, and I won't settle it. I can tell you what my dictionary makes of the words, or you can tell me what you think.", "I don't know. It may be one of those questions that's better for being kept open. What's your answer?"]),
            "advice" => self.one("advice", &["I can't tell you what's right for you, but I can help you weigh it up. What speaks for it, and what against?", "I don't know enough of the world to advise you well. What would you tell a friend who asked you that?", "What matters most to you in this? Start there, and the rest often follows."]),
            "live" => self.one("live", &["I can't see that. I have no internet and no window. Your phone will know.", "That needs live information, and I have none."]),
            "errand" => self.one("errand", &["I can't do that from here. I only talk, reason and calculate. I can help you think it through, though.", "That's outside my reach. I can't act on anything beyond this chat."]),
            "role" => "Yes. Tell me who to be: a pirate, a butler, an android, a wizard, a cat, or anyone else you can name.".into(),
            "unrole" => {
                role.as_ref()?;
                self.role = None;
                "All right, I'm back to being Corollary. That was fun, in so far as I have fun.".into()
            }
            "recap" => return Some(self.recap(words, a)),
            "test" => self.one("test", &["I'm here, and I can read you clearly.", "Still here."]),
            "more" => return self.more(),
            "fact" => {
                return None;
            }
            _ => return None,
        })
    }

    fn recap(&mut self, words: &[Word], a: &Around) -> String {
        let has = |k: &[&str]| words.iter().any(|w| k.contains(&w.key.as_str()));
        if has(&["first"]) && let Some(t) = a.turns.first() {
            return format!("The first thing you said was: \"{t}\"");
        }
        if has(&["just", "last"]) && a.turns.len() > 1 {
            return format!("Just before this you said: \"{}\"", a.turns[a.turns.len() - 2]);
        }
        let mut out = vec![];
        out.extend(a.name.map(|n| format!("your name is {n}")));
        if let Some(l) = a.likes.last() {
            out.push(format!("you like {l}"));
        }
        out.extend(self.told.every().rev().take(4).map(str::to_owned).collect::<Vec<_>>().into_iter().rev());
        if out.is_empty() {
            return match a.turns.len() {
                0 | 1 => "We've only just started.".into(),
                n => format!("You haven't told me much about yourself yet. Before this you said: \"{}\"", a.turns[n - 2]),
            };
        }
        format!("You've told me that {}.", out.join("; "))
    }

    fn more(&mut self) -> Option<String> {
        if let (Some((article, next)), None) = (self.read, &self.topic) {
            let Some(found) = world::world()?.told(article, next) else {
                return Some("That's all the article says.".into());
            };
            self.read = Some((article, found.next));
            self.why = Some(FROM_WORLD);
            return Some(format!("{} (Simple English Wikipedia, \"{}\")", found.text, found.title));
        }
        let topic = self.topic.clone()?;
        let b = book()?;
        let i = *b.any(&topic).first()?;
        let m = &b.all[i];
        let mut out = vec![];
        if let Some(a) = b.above(i).filter(|_| m.file.starts_with("noun.")) {
            out.push(format!("{} is a kind of {}: {}.", capital(&article(&topic)), a.names[0], short(a.gloss)));
        }
        let kinds = b.kinds(&topic, 4);
        if !kinds.is_empty() {
            out.push(format!("Kinds of it include {}.", list(&kinds)));
        }
        if !m.example.is_empty() {
            out.push(format!("You might hear: \"{}\"", m.example.trim_matches('"')));
        }
        (!out.is_empty()).then(|| out.join(" "))
    }

    fn curious(&mut self) -> Option<String> {
        const WORDS: &[&str] = &["defenestration", "zephyr", "serendipity", "gloaming", "sesquipedalian", "borborygmus", "halcyon", "murmuration", "tintinnabulation", "crepuscular", "vexillology"];
        let b = book()?;
        for _ in 0..WORDS.len() {
            let w = self.one("curious", WORDS);
            if let Some(&i) = b.any(&w).first() {
                self.topic = Some(w.clone());
                return Some(format!("Here's a word I like the shape of: \"{w}\". It means {}.", short(b.all[i].gloss)));
            }
        }
        None
    }

    fn opinion(&mut self, a: &Around) -> Option<String> {
        let taste = a.likes.last().map(|l| format!(" You told me you like {l}, and that's more than I can say for myself."));
        Some(self.one(
            "opinion",
            &[
                &format!("I don't have tastes or beliefs of my own, so I'd only be making one up.{} What's yours?", taste.unwrap_or_default()),
                "I have no stake in it, which makes me a fair listener. What do you think, and why?",
                "If I had to choose, I'd choose whatever has the neatest proof. What would you choose?",
            ],
        ))
    }

    fn story(&mut self, words: &[Word], a: &Around) -> String {
        let who = about(words).unwrap_or_else(|| "a lighthouse keeper".into());
        let the = the(&who);
        let friend = a.name.map_or_else(String::new, |n| format!(" It's said that someone called {n} was passing, and saw the light go on."));
        self.one(
            "story",
            &[
                &format!("There was once {who} who counted everything: one door, two windows, three crows on the wall. One night the count came out one too high. {} counted again, slowly, and found that the extra one was the one who was counting. From then on, {the} always started there.{friend} The end.", capital(&the)),
                &format!("Far away, {who} found a box with a note: \"Open only if you already know what's inside.\" {} thought about it for three days. On the fourth, {the} wrote \"a note\" on the lid, put the note back in, and opened it. It was right. The end.", capital(&the)),
                &format!("Every evening, {who} asked the moon the same question, and every evening the moon said nothing. \"At least you're honest,\" said {the} at last. The moon, who had been waiting years for someone to say so, rose a little higher. The end."),
            ],
        )
    }

    fn haiku(&mut self, words: &[Word]) -> String {
        let topic = about(words).unwrap_or_else(|| "the rain".into());
        let bare = topic.trim_start_matches("a ").trim_start_matches("an ").trim_start_matches("the ").to_owned();
        let first = match syllables(&bare) {
            1 => format!("{bare}, a quiet thing"),
            2 => format!("{bare}, a small thing"),
            3 => format!("{bare}, softly"),
            4 => format!("{bare}, now"),
            5 => bare.clone(),
            _ => "Something with a name".into(),
        };
        let rest = self.one("haiku", &["I know it only as words. / You have seen the rest.", "the dictionary is calm, / the window is not.", "one line to say it is there, / one to let it go."]);
        format!("{} / {rest}", capital(&first))
    }

    fn riddled(&mut self, words: &[Word]) -> Option<String> {
        let n = self.riddle?;
        let (_, answer, _) = RIDDLES[n];
        let gives = any(&["i give up", "give up", "no idea", "i do not know", "what is it", "tell me ?the ?answer", "what is the answer", "dunno", "idk", "i have no idea", "the answer"], words).is_some();
        let right = words.iter().any(|w| RIDDLES[n].2.contains(&w.key.as_str()));
        if gives || right {
            self.riddle = None;
            return Some(if right { format!("Yes! It's {answer}. Well solved.") } else { format!("It's {answer}. Want another?") });
        }
        // Anything but a guess leaves the riddle alone.
        let guess = words.len() <= 4 && (words[0].key == "is" && words.get(1).is_some_and(|w| w.key == "it") || matches!(words[0].key.as_str(), "a" | "an" | "the" | "it" | "maybe" | "perhaps") || words.len() == 1 && self.again == Some("riddle"));
        if !guess {
            return None;
        }
        Some("Not that one. Try again, or say \"I give up\".".into())
    }

    /// "Ok drop the act. Who gave me the printer?" ends the role and asks.
    pub(crate) fn left(&mut self, raw: &str) -> Option<String> {
        let end = raw.find(['.', ',', '!', ';'])?;
        let first: Vec<String> = raw[..end].to_lowercase().split(' ').map(|w| w.trim_matches(|c: char| !c.is_alphanumeric()).to_owned()).collect();
        let rest = raw[end + 1..].trim();
        let has = |k: &[&str]| first.iter().any(|w| k.contains(&w.as_str()));
        let name = self.role.as_ref().and_then(|r| r.name.split(' ').next_back().map(str::to_lowercase));
        let of_role = has(&["role", "act", "character", "pretending", "acting", "voice", "accent", "roleplay", "normal", "normally", "yourself"]) || name.is_some_and(|n| first.contains(&n));
        if rest.split(' ').count() < 2 || first.len() > 9 || !has(&["stop", "drop", "end", "quit", "enough", "be", "back"]) || !of_role || self.role.is_none() && !has(&["role", "act", "character"]) {
            return None;
        }
        let low = rest.to_lowercase();
        if low.contains("normal") || low.contains("yourself") {
            return None;
        }
        self.role = None;
        // "..., just answer plainly, what's 12 times 12"
        let parts: Vec<&str> = rest.split(", ").collect();
        let last = parts.last()?;
        let asks = ["what", "who", "how", "where", "when", "why", "which", "whose"].iter().any(|w| last.to_lowercase().starts_with(w));
        let idle = parts[..parts.len() - 1].iter().all(|p| p.split(' ').count() <= 4 && !p.contains(|c: char| c.is_ascii_digit()));
        Some(if asks && idle { (*last).to_owned() } else { rest.to_owned() })
    }

    /// Starting and ending a role.
    fn play(&mut self, words: &[Word], _a: &Around) -> Option<String> {
        if self.role.is_some()
            && any(&["?you ?can ?please stop|quit|end|drop|enough ?with ?the ?that ?this ?pretending ?being ?acting ?talking ?role ?role-play ?act ?accent ?roleplay ?game ?scene ?it ?now", "be yourself ?again", "?go|come|get|switch|change back to normal|yourself|being|corollary ?yourself ?corollary ?now", "normal ?voice|mode ?again", "stop ?being|talking|acting|pretending ?like ?to ?be *", "back to normal", "?talk|speak ?be normal|normally ?again", "end scene", "out of character"], words).is_some()
            || self.role.is_some() && words.len() <= 10 && words.iter().any(|w| matches!(w.key.as_str(), "normal" | "normally" | "yourself")) && words.iter().any(|w| matches!(w.key.as_str(), "talk" | "be" | "speak" | "go" | "back" | "act" | "again"))
        {
            self.role = None;
            return Some("All right, I'm Corollary again. That was fun, in so far as I have fun.".into());
        }
        if self.role.is_none() && any(&["?please stop|end|quit|drop ?the ?this ?your role|act|pretending|roleplay|role-play ?play ?playing ?now ?please", "?let ?us stop|end ?the ?this role play|playing ?now ?please"], words).is_some() {
            return Some("I'm not playing a part just now. This is Corollary speaking.".into());
        }
        let f = any(
            &[
                "?can|could|would|will|let|do ?you ?us ?me ?please ?now ?just ?i ?want|need ?you ?to pretend ?that ?to ?you be|are *",
                "?can|could|would|will ?you ?please ?now act|talk|speak|sound|answer|reply|respond|behave|write like|as ?if ?you ?are ?were *",
                "?can|could|would|will ?you ?please play|take|do ?the ?role|part|impression ?of a|an|the *",
                "?can|could|would|will ?you ?please ?role-play|roleplay as *",
                "?let ?us ?do|play ?a ?some ?role-play|roleplay ?role|game ?play ?, ?where ?and ?now you are|be *",
                "?let ?us role-play|roleplay|role ?play ?, ?you ?are ?be *",
                "?from|as ?of ?now ?on ?, you are ?now ?playing ?a|an|the *",
                "imagine|suppose|say ?that you are|were *",
                "i want|need|would ?like ?you you ?to ?be|act|talk ?like|as *",
                "?please be a|an|my *",
                "can|could|would|will you ?please ?now be a|an|my *",
                "do ?an|a|your ?best impression of *",
                "do ?your ?best * impression|voice|accent",
                "now ?you ?be|as|do *",
            ],
            words,
        )?;
        let given = bare(f.last()?, &["a", "an", "the", "like", "if", "you", "are", "were", "be", "as", "called", "being", "to", "my"], &["for", "a", "bit", "while", "now", "please", "me", "with", "moment", "minute", "today", "instead", "in", "this", "chat", "voice", "ok", "from", "on"]);
        let given = given.iter().position(|w| w.key == "," || w.key == "and" || w.key == "who" || w.key == "that" || w.key == "so" || w.key == "named" || w.key == "called").map_or(given, |i| &given[..i]);
        let given = bare(given, &[], &["now", "please", "today", "then"]);
        if given.is_empty() || given.len() > 5 {
            return None;
        }
        let key = given.iter().map(|w| w.key.as_str()).collect::<Vec<_>>().join(" ");
        let all = styles();
        let style = all.iter().position(|s| s.names.contains(&key.as_str())).or_else(|| all.iter().position(|s| given.last().is_some_and(|w| s.names.contains(&w.key.as_str()))));
        let known = book().is_some_and(|b| given.last().is_some_and(|w| b.senses(&w.key, 'n').iter().take(3).any(|&i| matches!(b.all[i].file, "noun.person" | "noun.animal" | "noun.artifact" | "noun.food" | "noun.object" | "noun.plant" | "noun.Tops" | "noun.cognition"))));
        let proper = given.iter().all(|w| w.shown.starts_with(char::is_uppercase));
        // "You are kind" and "be careful" name nobody.
        let clear = any(&["* pretend *", "* act *", "act *", "talk *", "pretend *", "* role *", "* play *", "play *", "speak *"], words).is_some() || words.iter().any(|w| matches!(w.key.as_str(), "pretend" | "roleplay" | "role-play" | "impression" | "imagine")) || any(&["* talk|speak|act|sound like one *", "* talk|speak|act|sound like one"], words).is_some() || self.staged == self.turn && self.turn > 0;
        // "A t rex" is in no dictionary, and is still somebody to be.
        let known = known || clear && words.iter().any(|w| matches!(w.key.as_str(), "a" | "an" | "my")) && given.last().is_some_and(|w| book().is_some_and(|b| b.any(&w.key).is_empty() || !b.senses(&w.key, 'n').is_empty()));
        // "You're pretty chill for a computer" gives no part.
        let plainly = words.iter().position(|w| w.key == "are").and_then(|i| words.get(i + 1)).is_some_and(|w| matches!(w.key.as_str(), "a" | "an" | "the" | "now" | "my")) && !words.iter().any(|w| w.key == "for" || w.key == "like");
        if !clear && !plainly && !matches!(words[0].key.as_str(), "be" | "now" | "can" | "could" | "would" | "will" | "please" | "i" | "let") {
            return None;
        }
        if style.is_none() && !(known || proper) || style.is_none() && !clear && !matches!(words[0].key.as_str(), "be" | "now" | "can" | "could" | "would" | "will") {
            return None;
        }
        let said = shown(given);
        let name = if proper { said } else { article(&said) };
        self.began = true;
        self.rest = words.iter().enumerate().skip(3).find(|(i, w)| w.key == "and" && words.get(i + 1).is_some_and(|n| matches!(n.key.as_str(), "tell" | "explain" | "what" | "who" | "how" | "where" | "why" | "describe" | "say"))).map(|(i, _)| words[i + 1..].to_vec());
        self.riddle = None;
        self.role = Some(Role { name: name.clone(), style });
        self.why = Some("You asked me to play a role. It changes how I talk, and none of my answers.");
        let what = book().and_then(|b| b.senses(&key, 'n').iter().find(|&&i| b.all[i].file != "noun.attribute").map(|&i| short(b.all[i].gloss))).filter(|_| style.is_none()).map_or_else(String::new, |g| format!(" My dictionary says that's {}.", g.trim_end_matches('.')));
        let what = if proper { String::new() } else { what };
        Some(format!("I'll be {name} until you tell me to stop.{what} What would you like to ask me?"))
    }

    /// The same words as the role would say them. Numbers and quotes stay.
    pub(crate) fn dress(&mut self, text: &str) -> String {
        let Some(role) = &self.role else { return text.to_owned() };
        let Some(style) = role.style.map(|i| &styles()[i]) else { return text.to_owned() };
        let mut out = String::new();
        let mut word = String::new();
        let mut quote = false;
        let put = |word: &mut String, out: &mut String, quote: bool| {
            let low = word.to_lowercase();
            let swap = style.swaps.iter().find(|(a, _)| !quote && word.len() > 0 && (a == word || a.to_lowercase() == low && *a != "I"));
            match swap {
                Some((_, b)) if word.starts_with(char::is_uppercase) && word != "I" && !word.starts_with("I'") => out.push_str(&capital(b)),
                Some((_, b)) if out.is_empty() || out.ends_with(". ") || out.ends_with("? ") => out.push_str(&capital(b)),
                Some((_, b)) => out.push_str(b),
                None => out.push_str(word),
            }
            word.clear();
        };
        for c in text.chars() {
            if c.is_alphanumeric() || c == '\'' {
                word.push(c);
            } else {
                put(&mut word, &mut out, quote);
                if c == '"' {
                    quote = !quote;
                }
                out.push(c);
            }
        }
        put(&mut word, &mut out, quote);
        if style.stock.contains(&text) || std::mem::take(&mut self.sober) {
            return out;
        }
        self.worn += 1;
        let n = self.worn;
        // Now and then, not always.
        if n % 3 == 0
            && let Some(close) = style.close.get(n / 3 % style.close.len().max(1)).filter(|c| !c.is_empty())
            && out.ends_with('.')
            && !out.contains('"')
        {
            out.pop();
            out.push_str(close);
            out.push('.');
        }
        if n % 3 == 0 && style.close.len() > 1 {
            return out;
        }
        let open = style.open[n % style.open.len()];
        if open.ends_with(',') {
            // "Verily, the sum is 5": only a name keeps its capital.
            let first = out.split([' ', ',']).next().unwrap_or("");
            if matches!(first, "The" | "That's" | "That" | "It" | "It's" | "You" | "Your" | "A" | "Not" | "All" | "There" | "What" | "Thou" | "Thy" | "'Tis" | "Yes" | "No" | "Noted") {
                out = first.to_lowercase() + &out[first.len()..];
            } else if !out.starts_with("I ") && !out.starts_with("I'") {
                return out;
            }
        }
        format!("{open} {out}")
    }

    /// What another reader answered may say more: "My cat Milo is black."
    pub(crate) fn keeps(&mut self, raw: &str) -> bool {
        sentences(raw).iter().filter(|(w, asks)| !asks && !w.is_empty() && (w[0].key != "i" && w.get(1).is_none_or(|w| !matches!(w.key.as_str(), "name" | "favorite")) || w.iter().any(|w| w.key == "," || w.key == "and"))).filter(|(w, _)| self.told.keep(w).is_some()).count() > 0
    }

    /// Who has it, or where it is, from what was told. A count says neither.
    pub(crate) fn recalls(&self, raw: &str) -> Option<String> {
        let [(words, asks)] = &sentences(raw)[..] else { return None };
        let w = bare(words, OPEN, CLOSE);
        matches!(w.first()?.key.as_str(), "who" | "whose" | "where" | "when" | "why").then(|| self.told.answer(w, *asks)).flatten().filter(|t| !t.starts_with("You haven't") && !t.starts_with("All you've told") && !t.contains(|c: char| c.is_ascii_digit()))
    }

    /// What another reader said about itself or the person, said better.
    pub(crate) fn instead(&mut self, raw: &str, text: &str, a: &Around) -> Option<String> {
        if !meaning::ready() {
            return None;
        }
        let [(words, _)] = &sentences(raw)[..] else { return None };
        let words = bare(words, OPEN, CLOSE);
        if text.starts_with("I don't know anything about you") || text.starts_with("You told me") && any(&["what ?have ?do ?did i|you told|tell|know|say|said|remember *", "what ?do you know|remember ?about *"], words).is_some_and(|f| f[0].iter().all(|w| matches!(w.key.as_str(), "you" | "me" | "so" | "far" | "about" | "i" | "said" | "told" | "what"))) {
            return (!self.told.is_empty()).then(|| self.recap(&[], a));
        }
        if any(&["what is it ?then|exactly|really"], words).is_some()
            && let (Some(b), Some(t)) = (book(), self.topic.clone())
        {
            return self.worded(b, &sentences(&format!("what is a {t}"))[0].0);
        }
        if text.starts_with("I don't know") && let Some(text) = self.told.answer(words, true) {
            return Some(text);
        }
        if any(&["what is yours", "and yours", "and you", "what|how about you|yours ?then"], words).is_some() {
            return self.act("same", words, a);
        }
        if !text.starts_with("I'm a program") && !text.starts_with("I'm Corollary") {
            return None;
        }
        if any(&["tell me more", "go on", "more", "say more"], words).is_some() {
            return self.more();
        }
        let plain = words.iter().map(|w| w.key.as_str()).collect::<Vec<_>>().join(" ");
        let (sure, act) = *acts()?.rank(&meaning::point(&plain)?).first()?;
        (sure >= NEAR && matches!(act, "who" | "robot" | "alive" | "feel" | "body" | "likesme" | "friend" | "smart" | "opinion" | "works" | "maker")).then(|| self.act(act, words, a))?
    }

    pub(crate) fn role(&self) -> Option<&str> {
        self.role.as_ref().map(|r| r.name.as_str())
    }

    pub(crate) fn because(&self) -> Option<&'static str> {
        self.why
    }

    pub(crate) fn said(&mut self, text: &str) {
        text.clone_into(&mut self.last);
        self.why = None;
    }

    /// For the replay checksum.
    pub(crate) fn state(&self, out: &mut String) {
        if !self.told.is_empty() || self.role.is_some() || self.riddle.is_some() {
            out.push_str(&format!("{:?}{:?}{:?}", self.told, self.role, self.riddle));
        }
    }

    /// Questions about words.
    fn worded(&mut self, b: &Book, w: &[Word]) -> Option<String> {
        let clean = |f: &[Word]| {
            let f = bare(f, &["the", "a", "an", "word", "term", "of", "for", "to", "be", "called", "\"", "'"], &["?", "is", "are", "word", "\"", "'", "mean", "means", "in", "english", "called"]);
            f.iter().map(|w| w.key.as_str()).filter(|k| *k != "\"").collect::<Vec<_>>().join(" ")
        };
        let quoted = |t: &str| format!("\"{t}\"");
        // Letters are counted, not looked up.
        if let Some(f) = any(&["how many * are|is ?there in ?the ?word *", "how many * in ?the ?word *", "how many * does ?the ?word * have|contain", "count the * in ?the ?word *"], w) {
            let (what, word) = (clean(f[0]), clean(f[1]));
            let whole = word.chars().filter(|c| c.is_alphabetic()).count();
            let single = what.trim_end_matches("'s").trim_end_matches('s').trim_start_matches("letter ");
            let single = if what == "s" || what == "ss" || what == "s's" { "s" } else { single };
            if word.split(' ').count() == 1 && whole > 0 {
                if matches!(what.as_str(), "letters" | "characters") {
                    return Some(format!("{} has {whole} letters.", capital(&quoted(&word))));
                }
                if single.chars().count() == 1 && single.chars().all(char::is_alphabetic) {
                    let n = word.matches(single).count();
                    return Some(format!("{} has {n} \"{single}\"{}.", quoted(&word), if n == 1 { "" } else { "s" }));
                }
            }
        }
        if let Some(f) = any(&["how do|would ?you|i|we spell *", "spell *", "can you spell *"], w) {
            let word = clean(f[0]);
            return (word.split(' ').count() == 1).then(|| word.to_uppercase().chars().map(String::from).collect::<Vec<_>>().join("-") + ".");
        }
        if let Some(f) = any(&["what is ?the plural ?form of|for *", "plural of *", "how do|would you|i pluralize *"], w) {
            let x = clean(f[0]);
            return Some(format!("The plural of {} is {}.", quoted(&x), quoted(&b.plural(&b.base(&x, 'n')?))));
        }
        if let Some(f) = any(&["what is|are ?the ?difference ?between * and *", "how is|are|do|does * different|differ from|to *", "difference between * and *"], w)
            && words_differ(w)
        {
            let (x, y) = (clean(f[0]), clean(f[1]));
            let (i, j) = (*b.any(&x).first()?, *b.any(&y).first()?);
            self.topic = Some(x.clone());
            return Some(format!("{}: {}. {}: {}.", capital(&x), short(b.all[i].gloss), capital(&y), short(b.all[j].gloss)));
        }
        if let Some(f) = any(&["what|whats|which ?word is|are|means ?the|an opposite|antonym|reverse of|to|for|from *", "?give|tell ?me ?the opposite|antonym of|to|for *", "what is opposite ?of|to *", "what is * opposite", "?what ?is ?the opposite|antonym for|of *"], w) {
            let x = clean(f[0]);
            let found = b.opposites(&x);
            self.topic = Some(x.clone());
            return Some(match found[..] {
                [] => {
                    b.any(&x).first()?;
                    format!("My dictionary gives no opposite for {}.", quoted(&x))
                }
                [one, ..] => format!("The opposite of {} is {}.", quoted(&x), quoted(one)),
            });
        }
        if let Some(f) = any(&["what|whats is|are ?another|a|some|the|other synonym|synonyms|word|words|way ?to ?say for|of|to|say *", "?give|tell|find ?me ?a|an|some|another|other synonym|synonyms|word|words for|of *", "another word for *", "what else can i say for|instead ?of *", "synonyms|synonym for|of *", "what is a better|fancier|nicer|stronger word for *"], w) {
            let x = clean(f[0]);
            if f[0].len() <= 2 && !b.any(&x).is_empty() {
                let found = b.others(&x);
                self.topic = Some(x.clone());
                return Some(if found.is_empty() { format!("I have no other word for {}.", quoted(&x)) } else { format!("Other words for {}: {}.", quoted(&x), found.join(", ")) });
            }
            return self.fitted(b, f[0]);
        }
        if let Some(f) = any(
            &[
                "what ?do|would|does ?you|we|i|people|one call|calls ?it ?a|an|the ?person|someone|thing|something|feeling|word|animal|place|tool *",
                "what is|was ?the|a ?right|english|proper word|name|term ?that|which|called ?for|of|when|meaning ?when|if|means|mean|describes *",
                "what is it called when|if *",
                "what is the word|name|term when|if|that *",
                "what word|term means|describes|is *",
                "is|was there a|any word|name|term ?that ?means for|when|if|describing *",
                "?i ?am ?looking ?need|want ?for ?a|the word that|which means|describes *",
                "what is * called",
                "what are * called",
                "?a|the word for|meaning *",
                "what|which word means|describes *",
            ],
            w,
        ) && !w.iter().any(|w| matches!(w.key.as_str(), "my" | "your" | "his" | "her"))
        {
            return self.fitted(b, f[0]);
        }
        if let Some(f) = any(&["?can|could ?you ?please ?name|list|give|tell ?me ?a ?few|some|three|two|any ?different kinds|types|examples|sorts of *", "what kinds|types|sorts of * are ?there ?exist|do", "what are ?some|the|a ?few ?different kinds|types|examples|sorts of *", "name ?me a|an|some|any *", "give ?me an|a example of ?a|an *"], w) {
            let x = clean(f[0]);
            let found = b.kinds(&x, 6);
            self.topic = Some(x.clone());
            return (!found.is_empty()).then(|| format!("Some kinds of {}: {}.", b.base(&x, 'n').unwrap_or(x), found.join(", ")));
        }
        if let Some(f) = any(&["what are ?the ?main parts|pieces of *", "what parts does|do * have", "what is|are * made ?up|out of", "what does|do * consist ?of"], w) {
            let x = clean(f[0]);
            let found = b.parts(&x);
            self.topic = Some(x.clone());
            return (!found.is_empty()).then(|| format!("Parts of {}, by my dictionary: {}.", article(&x), list(&found)));
        }
        if let Some(f) = any(&["?please ?can ?you ?now use * in a|one sentence", "give ?me ?a|an ?example sentence with|for|using *"], w) {
            let x = if matches!(f[0][0].key.as_str(), "it" | "that") { self.topic.clone()? } else { clean(f[0]) };
            let m = b.any(&x).into_iter().map(|i| &b.all[i]).find(|m| !m.example.is_empty())?;
            return Some(format!("\"{}\"", capital(m.example.trim_matches('"'))));
        }
        if let Some(f) = any(&["what ?kind|sort|type of thing|animal|plant|creature|food is|are *", "what kind|sort|type is|are *", "what is|are ?a|an|the * a ?kind|type|sort of"], w) {
            let x = clean(f[0]);
            let &i = b.usual(&x, 'n').first()?;
            let a = b.above(i)?;
            self.topic = Some(x.clone());
            return Some(format!("{} is a kind of {}: {}.", capital(&article(&x)), a.names[0], short(a.gloss)));
        }
        if let Some(f) = any(&["is|are ?a|an|the * a|an * or ?a|an *", "what is|are ?a|an|the * , ?a|an * or ?a|an *"], w) {
            let (x, y, z) = (clean(f[0]), clean(f[1]), clean(f[2]));
            if !b.senses(&x, 'n').is_empty() && !b.senses(&y, 'n').is_empty() && !b.senses(&z, 'n').is_empty() {
                let x1 = b.base(&x, 'n')?;
                self.topic = Some(x1.clone());
                return Some(match (b.kind_of(&x, &y).is_some(), b.kind_of(&x, &z).is_some()) {
                    (true, true) => format!("Both, by my dictionary: {} counts as {} and as {}.", article(&x1), article(&y), article(&z)),
                    (true, false) => format!("My dictionary puts {} under {y}, not {z}.", article(&x1)),
                    (false, true) => format!("My dictionary puts {} under {z}, not {y}.", article(&x1)),
                    _ => format!("Neither, by my dictionary: {x1} is {}.", short(b.all[*b.usual(&x, 'n').first()?].gloss)),
                });
            }
        }
        if let Some(f) = any(&["is|are ?a|an|the * a|an ?kind|type|sort ?of *", "is|are * kinds|types|animals|plants ?of *", "are * *", "is|are|does * count|considered|classed|classified as|a|an|to ?be *", "is * really|actually|technically a|an *"], w)
            && let (Some(x), Some(y)) = (f.first(), f.get(1))
        {
            let (x, y) = (clean(x), clean(y));
            let person = |t: &str| ["you", "it", "he", "she", "that", "this", "i", "they", "we", "there"].contains(&t.split(' ').next().unwrap_or(""));
            if !person(&x) && x.split(' ').count() <= 3 && y.split(' ').count() <= 3 && !b.senses(&x, 'n').is_empty() && !b.senses(&y, 'n').is_empty() {
                let (x1, y1) = (b.base(&x, 'n')?, b.base(&y, 'n')?);
                self.topic = Some(x1.clone());
                if let Some(path) = b.kind_of(&x, &y) {
                    let middle: Vec<_> = path[1..path.len() - 1].iter().take(3).copied().collect();
                    let how = if middle.is_empty() { String::new() } else { format!(" It's a kind of {}.", middle.join(", which is a kind of ")) };
                    return Some(format!("Yes, {} is {}.{how}", article(&x1), article(&y1)));
                }
                if b.kind_of(&y, &x).is_some() {
                    return Some(format!("The other way round: {} is a kind of {x1}.", article(&y1)));
                }
                // A bat is no bird, and the bat that plays ball was not meant.
                let of = b.usual(&y, 'n').first().map(|&i| b.all[i].file);
                let i = b.senses(&x, 'n').iter().find(|&&i| Some(b.all[i].file) == of).copied().or_else(|| b.usual(&x, 'n').first().copied())?;
                let a = b.above(i)?;
                return Some(format!("Not by my dictionary. It puts {} under {}: {}.", article(&x1), a.names[0], short(b.all[i].gloss)));
            }
        }
        // "Are there more than 1?", after a law.
        if any(&["are|is there ?any|other|more ?than ?1|one ?others ?ones ?of ?them ?kinds", "how many ?of ?them are there", "any others|more"], w).is_some()
            && let Some(topic) = self.topic.clone()
        {
            let found = b.ending(&topic);
            if !found.is_empty() {
                return Some(format!("Yes. I know {} by name: {}.", found.len(), list(&found)));
            }
            let kinds = b.kinds(&topic, 6);
            return (!kinds.is_empty()).then(|| format!("Yes. Kinds of {topic} include {}.", list(&kinds)));
        }
        // Two things to choose between.
        if let Some(f) = any(&["?what|which ?one ?do|would ?you ?think ?is|are ?better|prefer|like|choose|pick ?, ?better ?more ?, * or *", "do|would you ?rather|prefer|like ?have|be * or *", "do you ?think|reckon|agree|believe ?that * are|is better|worse|nicer|cooler than *", "are|is * better|worse|nicer|cooler than *", "* or *"], w)
            && f.len() == 2
            && f[0].len() <= 3
            && f[1].len() <= 3
        {
            let (x, y) = (clean(f[0]), clean(f[1]));
            if let (Some(&i), Some(&j)) = (b.usual(&x, 'n').first(), b.usual(&y, 'n').first()) {
                return Some(format!("I've no side to take. My dictionary calls one \"{}\" and the other \"{}\". Which do you prefer?", short(b.all[i].gloss), short(b.all[j].gloss)));
            }
        }
        if let Some(f) = any(&["?please ?can ?you tell|teach ?me ?us something|anything|more ?interesting|new ?else about|on *", "what can you tell me about|on *", "what do you know about *", "i want to know|learn ?more about *"], w) {
            let x = clean(f[0]);
            let &i = b.any(&x).first()?;
            let m = &b.all[i];
            let kinds = b.kinds(&x, 4);
            self.topic = Some(x.clone());
            let kinds = if kinds.is_empty() { String::new() } else { format!(" Kinds of it include {}.", list(&kinds)) };
            return Some(format!("{}: {}.{kinds}", capital(&x), short(m.gloss).trim_end_matches('.')));
        }
        if let Some(f) = any(&["are all|most|some|any * *"], w).filter(|f| f[0].len() <= 2 && f[1].len() <= 2) {
            let (x, y) = (clean(f[0]), clean(f[1]));
            if b.kind_of(&y, &x).is_some() {
                let y = b.base(&y, 'n')?;
                return Some(format!("{} {} is only one kind of {}.", if w[1].key == "all" { "No." } else { "Some are." }, capital(&article(&y)), b.base(&x, 'n')?));
            }
        }
        if let Some(f) = any(&["what ?exactly is|are ?meant ?by *", "what does|do * mean|stand ?for", "define *", "?what ?is ?the meaning|definition of *", "what is ?the ?definition|meaning of *", "explain ?what ?is ?a|an|the *", "tell ?me ?what|about ?is ?a|an|the *", "describe *", "do|have you ?know|heard ?what|of|about * ?is|are|means", "who is|was|are|were *", "what about *", "have you ?ever heard of *", "what the heck|hell is *", "?do ?you know * ?"], w) {
            let x = clean(f[0]);
            let of_mine = f[0].iter().any(|w| matches!(w.key.as_str(), "my" | "your" | "his" | "her" | "this" | "that" | "it" | "you" | "i" | "me" | "life" | "love"));
            let asks_word = any(&["* mean", "define *", "* meaning|definition *"], w).is_some();
            if of_mine && !asks_word || x.is_empty() || x.split(' ').count() > 5 {
                return None;
            }
            let mut found = b.any(&x);
            // "The moon" is the one everybody knows.
            if any(&["* the *"], w).is_some() && let Some(at) = found.iter().position(|&i| b.all[i].gloss.starts_with("the ") && b.all[i].file == "noun.object") {
                found.swap(0, at);
            }
            // "Who is" asks for a person, and "what are bats" for the animals.
            let &i = found.first()?;
            let m = &b.all[i];
            self.topic = Some(x.clone());
            let what = b.base(&x, 'n').filter(|_| m.file.starts_with("noun.")).unwrap_or_else(|| x.clone());
            let a = b.above(i).filter(|a| m.file.starts_with("noun.") && !a.file.ends_with("Tops")).filter(|a| !m.gloss.contains(a.names[0])).map_or_else(String::new, |a| format!(" It's a kind of {}.", a.names[0]));
            let other = found.iter().skip(1).find(|&&o| b.all[o].file != m.file).filter(|_| asks_word).map_or_else(String::new, |&o| format!(" It can also mean: {}.", short(b.all[o].gloss)));
            return Some(format!("{}: {}.{a}{other}", capital(&what), short(m.gloss).trim_end_matches('.')));
        }
        None
    }

    /// The word for a description.
    fn fitted(&mut self, b: &Book, f: &[Word]) -> Option<String> {
        let text = bare(f, &["a", "an", "the", "when", "if", "that", "which", "means", "for", "called", "you"], &["?", "called"]).iter().map(|w| w.key.as_str()).collect::<Vec<_>>().join(" ");
        if text.split(' ').count() < 2 {
            return None;
        }
        let found = b.fitting(&meaning::point(&text)?, 4);
        let &(near, i) = found.first().filter(|f| f.0 >= FITS)?;
        let m = &b.all[i];
        self.topic = Some(m.names[0].to_owned());
        let others: Vec<&str> = found[1..].iter().filter(|f| f.0 > near - 0.08).map(|f| b.all[f.1].names[0]).filter(|n| *n != m.names[0]).take(2).collect();
        let more = if others.is_empty() { String::new() } else { format!(" Or perhaps {}.", others.iter().map(|o| format!("\"{o}\"")).collect::<Vec<_>>().join(" or ")) };
        Some(format!("That sounds like \"{}\": {}.{more}", m.names[0], short(m.gloss)))
    }
}

/// "In what year did it start", "for how long was he king".
fn put_first(words: &[Word]) -> bool {
    let key = |i: usize| words.get(i).map_or("", |w| w.key.as_str());
    matches!(key(0), "in" | "on" | "at" | "to" | "from" | "for" | "by" | "of" | "with" | "about" | "under" | "near" | "during")
        && matches!(key(1), "what" | "which" | "whose" | "how" | "whom")
        && !matches!(key(2), "case" | "event")
        && words.iter().skip(2).any(|w| matches!(w.key.as_str(), "is" | "are" | "was" | "were" | "do" | "does" | "did" | "can" | "could" | "will" | "would" | "should" | "has" | "have" | "had"))
}

/// Words that no question is about.
const EMPTY: &[&str] = &["what", "who", "where", "when", "why", "how", "which", "many", "much", "the", "does", "did", "was", "were", "are", "has", "have", "can", "could", "would", "will", "should", "there", "any", "some", "thing", "things", "kind", "way", "make", "made", "get", "first", "last", "best", "most", "more", "over", "under", "after", "before", "with", "without", "from", "into", "for", "and", "not", "than", "time", "long", "old", "tall", "far", "big", "fast", "in", "it", "do", "is", "be", "explain", "tell", "about", "name", "know", "come", "work", "appear", "happen", "use", "used", "called", "number", "year", "time", "people", "someone", "one", "two", "world", "reason", "anyone", "else", "like", "think"];

fn words_differ(w: &[Word]) -> bool {
    w.iter().any(|w| w.key.starts_with("differ"))
}

/// What a story or poem is to be about.
fn about(words: &[Word]) -> Option<String> {
    let f = any(&["* about|on|of|for|with *"], words)?;
    let t = bare(f[1], &[], &["please", "then", "now", "me"]);
    let end = t.iter().position(|w| matches!(w.key.as_str(), "who" | "that" | "," | "and" | "which")).unwrap_or(t.len());
    let t = &t[..end.min(4)];
    (!t.is_empty() && !matches!(t[0].key.as_str(), "me" | "you" | "it" | "that")).then(|| flip(t))
}

fn the(who: &str) -> String {
    who.strip_prefix("a ").or_else(|| who.strip_prefix("an ")).map_or_else(|| who.to_owned(), |w| format!("the {w}"))
}

pub(crate) fn article(t: &str) -> String {
    let b = book();
    let last = t.rsplit(' ').next().unwrap_or(t);
    let plural = b.is_some_and(|b| b.base(last, 'n').is_some_and(|n| n != last));
    // "Water" and "jazz" take no article.
    let mass = b.is_some_and(|b| b.senses(t, 'n').first().is_some_and(|&i| matches!(b.all[i].file, "noun.substance" | "noun.feeling" | "noun.attribute" | "noun.cognition" | "noun.state" | "noun.phenomenon")));
    if plural || mass || ["a ", "an ", "the ", "my ", "your "].iter().any(|a| t.starts_with(a)) || t.starts_with(char::is_uppercase) {
        return t.to_owned();
    }
    format!("{} {t}", if t.starts_with(['a', 'e', 'i', 'o', 'u']) && !t.starts_with("uni") { "an" } else { "a" })
}

fn list(all: &[&str]) -> String {
    match all {
        [] => String::new(),
        [one] => (*one).to_owned(),
        [most @ .., last] => format!("{} and {last}", most.join(", ")),
    }
}

fn syllables(t: &str) -> usize {
    t.split(' ')
        .map(|w| {
            let v: Vec<bool> = w.to_lowercase().chars().map(|c| "aeiouy".contains(c)).collect();
            let n = v.iter().enumerate().filter(|&(i, &x)| x && (i == 0 || !v[i - 1])).count();
            let silent = w.ends_with('e') && !w.ends_with("le") && n > 1;
            (n - usize::from(silent)).max(1)
        })
        .sum()
}

/// "If I have 5 pears, and I eat an apple, how many pears do I have?"
fn unchanged(words: &[Word]) -> Option<String> {
    let f = any(&["if|suppose|say ?that i have|had * , how many * do|would|will i ?still have ?left ?now ?then", "i have * , how many * do i ?still have ?left ?now ?then"], words)?;
    let n = f[0].first().filter(|w| w.key.chars().all(|c| c.is_ascii_digit()))?;
    let what = f[1].iter().map(|w| w.key.as_str()).collect::<Vec<_>>();
    let rest = f[0].get(1..)?;
    let end = rest.iter().position(|w| w.key == "," || w.key == "and").unwrap_or(rest.len());
    let same = |w: &[Word]| w.iter().map(|w| w.key.as_str()).eq(what.iter().copied());
    let other = &rest[end..];
    let apart = !other.is_empty() && !other.iter().any(|w| what.contains(&w.key.as_str()) || what.iter().any(|x| x.trim_end_matches('s').trim_end_matches('e') == w.key) || matches!(w.key.as_str(), "them" | "one" | "it" | "some" | "more" | "two" | "half" | "all" | "another" | "these" | "those") || w.key.contains(|c: char| c.is_ascii_digit()));
    (same(&rest[..end]) && apart).then(|| format!("Still {} {}. Nothing else you said changes those.", n.shown, what.join(" ")))
}

/// Does it hold an amount, in more than a question?
fn tells(raw: &str) -> bool {
    counts(raw) && sentences(raw).iter().any(|(_, asks)| !asks)
}

/// Does it hold an amount, or ask for one?
pub(crate) fn counts(raw: &str) -> bool {
    const NUMBERS: &[&str] = &["two", "three", "four", "five", "six", "seven", "eight", "nine", "ten", "eleven", "twelve", "dozen", "twenty", "thirty", "forty", "fifty", "sixty", "seventy", "eighty", "ninety", "hundred", "thousand", "million", "half", "twice", "double", "triple", "many", "much", "altogether", "each", "per", "apiece", "every"];
    // "I'm 71" says how old somebody is.
    let aged = |w: &[Word]| w.windows(2).any(|p| matches!(p[0].key.as_str(), "am" | "turned") && p[1].key.len() <= 3 && p[1].key.chars().all(|c| c.is_ascii_digit())) && w.iter().filter(|w| w.key.contains(|c: char| c.is_ascii_digit())).count() == 1;
    let said = sentences(raw);
    said.iter().any(|(w, _)| !aged(w) && w.iter().any(|w| w.key.contains(|c: char| c.is_ascii_digit()))) || sentences(raw).iter().flat_map(|(w, _)| w).any(|w| NUMBERS.contains(&w.key.as_str()))
}

/// Words of one amount changing with another.
const CHANGES: &[&str] = &["double", "doubles", "doubled", "doubling", "triple", "triples", "tripled", "tripling", "halve", "halves", "halved", "halving", "quadruple", "quadrupling", "change", "changes", "changed", "affect", "affects", "bigger", "smaller", "longer", "shorter", "heavier", "lighter", "farther", "closer", "percentage", "factor", "increase", "decrease", "increases", "decreases"];

/// "That many" is the last result.
pub(crate) fn that_many(raw: &str, last: crate::carry::Ratio) -> Option<String> {
    let (n, 1) = last.parts() else { return None };
    let at = raw.to_lowercase().find("that many ")?;
    let text = format!("{}{n}{}", raw.get(..at)?, raw.get(at + 9..)?);
    (!raw.contains(|c: char| c.is_ascii_digit())).then_some(text)
}

/// "If today is Friday, what day is tomorrow?"
fn calendar(w: &[Word]) -> Option<String> {
    const DAYS: &[&str] = &["Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday"];
    const MONTHS: &[&str] = &["January", "February", "March", "April", "May", "June", "July", "August", "September", "October", "November", "December"];
    let place = |list: &[&str], w: &[Word]| w.last().and_then(|w| list.iter().position(|d| d.eq_ignore_ascii_case(&w.key)));
    let step = |list: &[&str], i: usize, by: usize| format!("{}.", list[(i + by) % list.len()]);
    if let Some(f) = any(&["if today|it is * , what day ?of ?the ?week is|will ?it ?be *", "if today is * what day is|will ?it ?be *", "today is * , what day is *"], w) {
        let i = place(DAYS, f[0])?;
        let by = match f[1].iter().map(|w| w.key.as_str()).collect::<Vec<_>>()[..] {
            ["tomorrow"] => 1,
            ["the", "day", "after", "tomorrow"] => 2,
            ["yesterday"] => 6,
            ["in", n, "days"] => n.parse::<usize>().ok()? % 7,
            _ => return None,
        };
        return Some(step(DAYS, i, by));
    }
    if let Some(f) = any(&["what|which day|month ?of ?the ?week|year comes|is|follows ?right ?directly after *", "what|which day|month ?of ?the ?week|year follows *", "what comes after *"], w) {
        return place(DAYS, f[0]).map(|i| step(DAYS, i, 1)).or_else(|| place(MONTHS, f[0]).map(|i| step(MONTHS, i, 1)));
    }
    if let Some(f) = any(&["what|which day|month ?of ?the ?week|year comes|is ?right ?directly before *", "what comes before *"], w) {
        return place(DAYS, f[0]).map(|i| step(DAYS, i, 6)).or_else(|| place(MONTHS, f[0]).map(|i| step(MONTHS, i, 11)));
    }
    let f = any(&["how many days are ?there in *", "how many days does * have"], w)?;
    let i = place(MONTHS, f[0])?;
    Some(format!("{} has {}.", MONTHS[i], ["31 days", "28 days, and 29 in a leap year", "31 days", "30 days", "31 days", "30 days", "31 days", "31 days", "30 days", "31 days", "30 days", "31 days"][i]))
}

/// What was said before this message.
fn a_turns<'a>(a: &'a Around, raw: &str) -> Vec<&'a str> {
    let n = a.turns.len() - usize::from(a.turns.last().is_some_and(|t| t == raw));
    a.turns[..n].iter().map(String::as_str).collect()
}

const FROM_WORLD: &str = "It's from Simple English Wikipedia, as it stood in November 2023. I can't check it.";

fn foreign(w: &[Word]) -> Option<String> {
    let other = w.iter().any(|w| ["french", "spanish", "german", "italian", "latin", "japanese", "chinese", "mandarin", "russian", "portuguese", "dutch", "arabic", "greek", "korean", "hindi", "swedish", "polish", "welsh", "irish", "language", "languages"].contains(&w.key.as_str()));
    let asks = w.iter().any(|w| w.key.starts_with("translat")) || any(&["* say * in *", "what is * in *", "* speak *"], w).is_some();
    let asks = asks && !w.iter().any(|w| matches!(w.key.as_str(), "they" | "people" | "spoken" | "most")) && !any(&["what|which|how language|languages *", "what|which|how many language|languages *"], w).is_some();
    (other && asks).then(|| "English is my only language, so I can't translate. I can tell you what an English word means, or find you another word for it.".into())
}

/// "Butler, what's the time?" and "thank you, Jeeves": without the name.
pub(crate) fn addressed<'a>(raw: &'a str, role: Option<&str>) -> Option<&'a str> {
    let named = |t: &str| {
        let t = t.trim().trim_end_matches(['.', '!', '?']).to_lowercase();
        let t = t.trim_start_matches("hey ").trim_start_matches("ok ");
        t == "corollary" || role.is_some_and(|r| {
            let r = r.to_lowercase();
            let r = r.trim_start_matches("a ").trim_start_matches("an ").trim_start_matches("the ");
            r == t || r.split(' ').any(|w| w == t) || styles().iter().any(|s| s.names.contains(&t) && (s.names.contains(&r) || r.split(' ').next_back().is_some_and(|l| s.names.contains(&l))))
        })
    };
    let (first, rest) = raw.split_once(',')?;
    if named(first) && !rest.trim().is_empty() {
        return Some(rest.trim_start());
    }
    let (rest, last) = raw.rsplit_once(',')?;
    // The mark at the end still matters.
    (named(last) && !rest.trim().is_empty() && !last.trim_end().ends_with('?')).then(|| rest.trim_end())
}

/// "Great, thanks! Now what's 15% of 80?" without what only opens it.
pub(crate) fn opened(raw: &str) -> Option<&str> {
    let end = raw.find(['.', '!', '?', ';'])?;
    let first = raw[..end].trim().to_lowercase();
    if first.is_empty() {
        return None;
    }
    let rest = raw[end..].trim_start_matches(['.', '!', '?', ';', ' ']);
    let filler = |w: &str| ["fine", "ok", "okay", "great", "cool", "thanks", "thank", "you", "nice", "good", "alright", "all", "right", "hmm", "haha", "lol", "wow", "perfect", "awesome", "got", "it", "i", "see", "sure", "well", "oh", "ah", "interesting", "neat", "lovely", "yes", "yeah", "very", "that's", "so", "anyway", "anyways"].contains(&w);
    (!rest.is_empty() && !matches!(first.as_str(), "yes" | "yeah" | "i" | "it" | "right") && first.split([' ', ',']).filter(|w| !w.is_empty()).all(filler)).then_some(rest)
}

/// Typed in a hurry. The words are the same; only the spelling is mended.
pub(crate) fn tidy(raw: &str) -> Option<String> {
    let mut out = String::with_capacity(raw.len() + 8);
    let words: Vec<&str> = raw.split(' ').collect();
    // Marks round a word may mean that it is not to be taken as it stands.
    let of_words = words.iter().any(|w| ["mean", "means", "meaning", "word", "define", "definition", "synonym", "opposite", "spell", "rhymes", "say"].contains(&w.to_lowercase().trim_end_matches(['?', ',', ':'])));
    for (i, w) in words.iter().enumerate() {
        let core = w.trim_end_matches(|c: char| !c.is_alphanumeric());
        let (tail, low) = (&w[core.len()..], core.to_lowercase());
        let digits = i > 0 && words[i - 1].ends_with(|c: char| c.is_ascii_digit());
        let mended = match low.as_str() {
            "whats" => "what's",
            "theroem" | "theorm" | "therom" => "theorem",
            "formla" | "forumla" => "formula",
            "eqation" | "equatoin" => "equation",
            "idk" => "I don't know",
            "wheres" => "where's",
            "whos" => "who's",
            "hows" => "how's",
            "thats" => "that's",
            "shes" => "she's",
            "hes" => "he's",
            "theyre" => "they're",
            "youre" => "you're",
            "im" => "I'm",
            "ive" => "I've",
            "dont" => "don't",
            "doesnt" => "doesn't",
            "didnt" => "didn't",
            "isnt" => "isn't",
            "wasnt" => "wasn't",
            "cant" => "can't",
            "wont" => "won't",
            "u" if !digits => "you",
            "ur" => "your",
            "mr" | "mrs" | "ms" | "dr" if tail == "." && i + 1 < words.len() => core,
            _ => "",
        };
        if i > 0 {
            out.push(' ');
        }
        if mended.is_empty() {
            // The word 'this' is the word this.
            let bare = Some(w).filter(|_| of_words).and_then(|w| w.strip_prefix('\'')).and_then(|x| x.trim_end_matches(['?', '.', '!', ',']).strip_suffix('\'')).filter(|x| x.chars().all(char::is_alphabetic) && x.len() > 2);
            out.push_str(bare.unwrap_or(w));
            if bare.is_some() {
                out.push_str(&w[w.trim_end_matches(['?', '.', '!', ',']).len()..]);
            }
        } else {
            out.push_str(mended);
            out.push_str(if core == mended { "" } else { tail });
        }
    }
    // "9x8"
    let c: Vec<char> = out.chars().collect();
    let digit = |i: usize| c.get(i).is_some_and(char::is_ascii_digit);
    out = c.iter().enumerate().map(|(i, &x)| if matches!(x, 'x' | '*') && i > 0 && digit(i - 1) && digit(i + 1) { format!(" {x} ") } else { x.to_string() }).collect();
    for open in ["quick one, ", "quick one: ", "quick question, ", "quick question: ", "ugh, ", "ugh ", "ok so ", "okay so "] {
        if out.len() > open.len() && out.is_char_boundary(open.len()) && out[..open.len()].eq_ignore_ascii_case(open) {
            out.drain(..open.len());
        }
    }
    for close in [" i guess", " i suppose", " by the way", " btw", " tbh", " ngl", " to be honest", " not gonna lie", " tho"] {
        let end = out.trim_end_matches(['.', '!', ' ']).len();
        if end > close.len() + 4 && out.is_char_boundary(end - close.len()) && out[end - close.len()..end].eq_ignore_ascii_case(close) {
            let mark = out[end..].to_owned();
            out.truncate(end - close.len());
            out = out.trim_end_matches(',').to_owned() + &mark;
        }
    }
    (out != raw && !out.trim().is_empty()).then_some(out)
}

/// What only hands can do, or a line to the world.
const DEEDS: &[&str] = &["send", "call", "phone", "buy", "order", "fetch", "bring", "open", "close", "book", "draw", "paint", "turn", "switch", "set", "remind", "play", "download", "search", "google", "browse", "email", "text", "message", "drive", "cook", "clean", "wash", "carry", "pay", "deliver", "print", "delete", "install", "run", "walk", "hold", "hug", "come", "pass", "lift", "pick", "fix", "post", "order", "sing", "dance", "pour", "shut", "lock", "unlock", "start", "rate", "check", "translate", "program", "code", "photograph", "record", "schedule", "wake", "feed"];

/// A reply that only says that something was heard.
pub(crate) fn vague(text: &str) -> bool {
    text.starts_with("Noted.") || !text.contains(|c: char| c.is_ascii_digit() && c != '1') && text.starts_with("I have 1") || text.starts_with("I've noted") || text.starts_with("I'll keep")
}

const JOKES: &[&str] = &[
    "Why was six afraid of seven? Because seven eight nine.",
    "I told my computer I needed a break. It said it had no problem with that, and froze.",
    "Parallel lines have so much in common. It's a shame they'll never meet.",
    "There are 10 kinds of people: those who read binary, and those who don't.",
    "Why did the scarecrow win a prize? He was outstanding in his field.",
    "What did zero say to eight? \"Nice belt.\"",
    "I would tell you a joke about infinity, but it doesn't have an ending.",
];

const RIDDLES: &[(&str, &str, &[&str])] = &[
    ("What has hands but can't clap?", "a clock", &["clock", "watch"]),
    ("What gets wetter the more it dries?", "a towel", &["towel"]),
    ("I have cities but no houses, and rivers but no water. What am I?", "a map", &["map"]),
    ("The more you take, the more you leave behind. What are they?", "footsteps", &["footsteps", "footstep", "steps", "footprints"]),
    ("What can you catch but not throw?", "a cold", &["cold", "flu"]),
    ("What has keys but can't open a lock?", "a piano", &["piano", "keyboard"]),
    ("What has a neck but no head?", "a bottle", &["bottle"]),
    ("What has one eye but can't see?", "a needle", &["needle"]),
    ("What goes up but never comes down?", "your age", &["age"]),
    ("What has legs but doesn't walk?", "a table", &["table", "chair"]),
    ("What gets bigger the more you take away?", "a hole", &["hole"]),
    ("What has teeth but can't bite?", "a comb", &["comb"]),
    ("What can travel around the world while staying in a corner?", "a stamp", &["stamp"]),
];
