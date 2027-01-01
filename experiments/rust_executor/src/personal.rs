//! What people say about themselves, and what they ask about Corollary
//! (ADR 0248). Kept for this chat only. A number is never a personal fact.
use crate::{
    grammar::Upos,
    phrase::{Word, any, bare, sentences, shown},
    session::Kind,
    skills::Heard,
    standalone::asks_why,
};

const OPEN: &[&str] = &[
    "and", "so", "well", "ok", "okay", "please", "actually", "oh", "also", "btw", "fyi", "sorry", "hmm", "um", "but",
    "yeah", "yes", "lol", "yo", "sup", "q", "correction", "ah", "ahh", "ugh", "wait", "listen", "look", "morning", "evening", "no", "wait", "now", "then", "oops", "haha", "alright", "corollary", "quick", "question", "hey",
    "hi", "hello", "anyway", "anyways", "thanks", "right", "cool", "great", "nah", "nope", "still",
];
const CLOSE: &[&str] = &["personally", "honestly", 
    "again", "please", "now", "then", "btw", "though", "tho", "anyway", "still", "lol", "haha", "right", "by", "the",
    "way", "exactly", "actually", "corollary", "too", "thanks", "anymore", "already", "here", "instead", "ok", "okay",
    "yet", "remember", "remind",
];
const NOT_A_NAME: &[&str] = &[
    "happy", "sad", "angry", "tired", "excited", "okay", "ok", "fine", "good", "great", "ready", "lost", "here", "sorry",
    "unknown", "anonymous", "new", "reading", "running", "no", "yes", "thanks", "hello", "actually", "hi", "bye", "back",
    "a", "an", "the", "at", "in", "on", "and", "or", "but", "when", "whenever", "before", "after", "again", "now",
    "later", "soon", "today", "tonight", "tomorrow", "please", "something", "anything", "none", "private", "secret",
    "not", "never", "if", "unless", "maybe", "rather", "than", "bike", "train", "bus", "car", "plane", "boat", "taxi",
    "tram", "bicycle", "subway", "foot", "hungry", "bored", "sure", "done", "serious", "kidding", "home", "late", "sick",
    "you", "your", "my", "me", "it", "that", "this", "what", "who", "is", "are", "will", "can", "do", "so", "really",
    "very", "just", "also", "with", "from", "for", "of", "to", "i", "we", "they", "he", "she", "up", "out", "off",
    "important", "none", "nothing", "asking", "trying", "going", "wondering", "curious", "confused", "looking", "busy",
    "monday", "tuesday", "wednesday", "thursday", "friday", "saturday", "sunday", "collect", "cab", "human", "english",
    "stuck", "learning", "thinking", "glad", "interested", "afraid", "certain", "correct", "wrong", "right", "impressed",
];

#[derive(Clone, Debug, PartialEq, Eq)]
struct Fact {
    /// "favorite color", "dog name", "live".
    about: String,
    value: String,
    said: String,
}

#[derive(Clone, Debug, PartialEq, Eq)]
struct Taste {
    likes: bool,
    thing: String,
}

#[derive(Clone, Debug, Default)]
pub(crate) struct Personal {
    name: Option<String>,
    /// The name came from a bare "I'm Sam".
    guessed: bool,
    /// The last message was about the name, so "Sam, not Pam" is too.
    naming: bool,
    /// What the message before this one added.
    latest: Option<Latest>,
    /// A message that may have taken something back.
    doubt: Option<String>,
    facts: Vec<Fact>,
    tastes: Vec<Taste>,
    /// For a message that is only partly about the person.
    half: Option<String>,
    /// "Why?" is about one of these replies.
    told: bool,
}

#[derive(Clone, Debug, PartialEq, Eq)]
enum Latest {
    Name,
    Taste(String),
    Fact(String),
}

struct Said {
    text: String,
    asks: bool,
    /// Drops out when something more useful was said.
    small: bool,
}

fn says(text: impl Into<String>) -> Option<Said> {
    Some(Said { text: text.into(), asks: false, small: false })
}
fn tells(text: impl Into<String>) -> Option<Said> {
    Some(Said { text: text.into(), asks: true, small: false })
}
fn small(text: impl Into<String>) -> Option<Said> {
    Some(Said { text: text.into(), asks: false, small: true })
}

fn singular(word: &str) -> &str {
    word.strip_suffix('s').filter(|w| w.len() > 2 && !w.ends_with('s')).unwrap_or(word)
}

/// "my dog's" and "dogs" are about the dog.
fn subject(words: &[Word]) -> String {
    words
        .iter()
        .filter(|w| !matches!(w.key.as_str(), "," | "?" | "my" | "the" | "really" | "all-time" | "all" | "time" | "own" | "current" | "absolute"))
        .map(|w| singular(w.key.trim_end_matches("'s")))
        .collect::<Vec<_>>()
        .join(" ")
}

/// Numbers are somebody else's business, and "it" says nothing by itself.
fn plain(words: &[Word], most: usize) -> bool {
    !words.is_empty()
        && words.len() <= most
        && words.iter().all(|w| {
            w.key.chars().all(|c| c.is_alphabetic() || matches!(c, '\'' | '-' | ',' | '&'))
                && !matches!(
                    w.key.as_str(),
                    "if" | "unless" | "but" | "i" | "my" | "not" | "who" | "because" | "when" | "how" | "what" | "maybe"
                        | "is" | "are" | "was" | "am" | "you" | "your" | "one" | "two" | "three" | "four" | "five" | "six"
                        | "seven" | "eight" | "nine" | "ten" | "dozen" | "half" | "twice" | "hundred" | "will" | "would"
                )
        })
        && !(words.len() == 1 && matches!(words[0].key.as_str(), "it" | "that" | "this" | "them" | "those" | "these" | "so" | "both"))
}

fn name(words: &[Word]) -> Option<String> {
    // "My name is really long."
    let stressed = words.first().is_some_and(|w| w.key == "really") && !words.last().is_some_and(|w| w.shown.starts_with(char::is_uppercase));
    if stressed {
        return None;
    }
    let words = bare(words, &["actually", "just", "really"], CLOSE);
    let words = any(&["* for short", "* from now on", "* from today", "* not *", "* and not *"], words).map_or(words, |f| f[0]);
    let words = bare(words, &[], CLOSE);
    let fine = (1..=3).contains(&words.len())
        && words.iter().all(|w| {
            w.key.chars().all(|c| c.is_alphabetic() || matches!(c, '\'' | '-')) && !NOT_A_NAME.contains(&w.key.as_str())
        })
        && (words.len() == 1 || words.iter().all(|w| w.shown.starts_with(char::is_uppercase) || matches!(w.key.as_str(), "de" | "van" | "von" | "la")));
    let text = shown(words);
    (fine && text.chars().count() <= 60).then_some(text)
}

fn titled(name: &str) -> String {
    let mut c = name.chars();
    c.next().map_or_else(String::new, |f| f.to_uppercase().chain(c).collect())
}

impl Personal {
    /// A reply if the whole message is personal. Otherwise what it says is
    /// kept, and everyone else reads the message.
    pub(crate) fn hear(&mut self, m: &Heard) -> Option<(Kind, String)> {
        self.half = None;
        let told = std::mem::take(&mut self.told);
        if asks_why(m.command) && told {
            self.told = true;
            return Some((Kind::Answer, "I'm going by what you told me in this chat. I can't check it.".into()));
        }
        let before = self.clone();
        let naming = std::mem::take(&mut self.naming);
        let latest = self.latest.take();
        self.latest = latest.clone();
        let (mut said, mut left, mut introduced) = (vec![], false, false);
        for (words, asks) in sentences(m.raw) {
            match self.sentence(m, &words, asks, naming) {
                Some(more) => {
                    if more.iter().any(|s| !s.asks && !s.small) {
                        self.doubt = None;
                    }
                    said.extend(more);
                }
                None => {
                    left = true;
                    // "Call me Tobias, nobody uses my full name."
                    if !asks && let Some(s) = self.opening(m, &words, naming) {
                        introduced |= self.guessed && !before.guessed;
                        said.push(s);
                    } else if !self.empty() && words.iter().any(|w| matches!(w.key.as_str(), "forget" | "delete" | "erase" | "correction" | "mistake" | "scratch" | "ignore" | "wrong" | "mistyped" | "typo" | "actually" | "changed")) && !words.iter().any(|w| w.key.contains(|c: char| c.is_ascii_digit())) {
                        self.doubt = Some(shown(&words));
                    }
                }
            }
        }
        if said.iter().any(|s: &Said| !s.small) {
            said.retain(|s| !s.small);
        } else {
            said.truncate(1);
        }
        said.dedup_by(|a, b| a.text == b.text);
        let text = said.iter().map(|s| s.text.as_str()).collect::<Vec<_>>().join(" ");
        // "Forget that" is about the last thing said, and questions add nothing.
        if left && self.latest == latest {
            self.latest = None;
        }
        if said.is_empty() {
            return None;
        }
        if left {
            // A bare "I'm ..." inside something longer is no introduction.
            if self.guessed && !before.guessed && !introduced {
                (self.name, self.guessed) = (before.name, before.guessed);
            }
            self.half = said.iter().any(|s| !s.small).then_some(text);
            return None;
        }
        self.told = true;
        if said.iter().any(|s| s.asks && s.text.starts_with("You ") || s.text.starts_with("Yes. ") || s.text.starts_with("No. "))
            && let Some(doubt) = self.doubt.take()
        {
            return Some((Kind::Clarify, format!("{text} After that you said \"{doubt}\", which I couldn't read. Is it still right?")));
        }
        Some((if said.iter().any(|s| s.asks) { Kind::Answer } else { Kind::Observe }, text))
    }

    fn any_favorite(&self) -> Option<String> {
        let f = self.facts.iter().rev().find(|f| f.about == "favorite thing")?;
        Some(format!("You said \"{}.\"", f.said))
    }

    /// "Which fruit did I say I love?" in any order of these words.
    fn taste_asked(&self, w: &[Word]) -> Option<Said> {
        const KNOWN: &[&str] = &[
            "what", "which", "who", "one", "ones", "thing", "things", "something", "kind", "kinds", "type", "sort", "of", "do", "did", "i", "say", "said", "tell", "told", "you", "that", "it", "is", "was", "to", "a", "the", "my", "really", "most", "best", "more",
            "like", "love", "enjoy", "prefer", "hate", "dislike", "not", "can", "stand", "now", "still", "again", "am", "into", "fond", "about", "and", "name", "mention", "mentioned", "liked", "loved", "hated", "disliked", "enjoying", "liking", "doing", "eating", "in", "general", "?",
        ];
        let has = |k: &[&str]| w.iter().any(|w| k.contains(&w.key.as_str()));
        let other = w.iter().filter(|w| !KNOWN.contains(&w.key.as_str())).collect::<Vec<_>>();
        if w.len() > 14 || other.len() > 3 || !(w.first().is_some_and(|w| matches!(w.key.as_str(), "what" | "which" | "who" | "name")) || has(&["what", "which"])) || any(&["my ?first name *"], w).is_some() || !has(&["i"]) || other.iter().any(|w| !w.key.chars().all(char::is_alphabetic) || matches!(w.key.as_str(), "many" | "much" | "if" | "when" | "buy" | "have" | "should" | "would" | "your" | "she" | "he" | "they" | "we")) {
            return None;
        }
        let hates = has(&["hate", "dislike", "hated", "disliked"]) || has(&["not"]) && has(&["like", "love", "enjoy", "stand"]);
        if !hates && !has(&["like", "love", "enjoy", "prefer", "liked", "loved", "into", "fond"]) {
            return None;
        }
        let known = self.listed(!hates).or_else(|| if hates { None } else { self.facts.iter().rev().find(|f| f.about.contains("favorite")).map(|f| format!("You said \"{}.\"", f.said)) });
        tells(known.unwrap_or_else(|| if hates { "I don't know what you don't like yet.".into() } else { "I don't know what you like yet.".into() }))
    }

    pub(crate) fn called(&self) -> Option<&str> {
        self.name.as_deref()
    }

    pub(crate) fn liked(&self) -> Vec<&str> {
        self.tastes.iter().filter(|t| t.likes).map(|t| t.thing.as_str()).collect()
    }

    /// For the replay checksum.
    pub(crate) fn state(&self, out: &mut String) {
        if self.name.is_some() || !self.facts.is_empty() || !self.tastes.is_empty() {
            out.push_str(&format!("{:?}{:?}{:?}{:?}", self.name, self.guessed, self.facts, self.tastes));
        }
    }

    /// What the person was told about the part that was read.
    pub(crate) fn half(&self) -> Option<&str> {
        self.half.as_deref()
    }

    fn empty(&self) -> bool {
        self.name.is_none() && self.facts.is_empty() && self.tastes.is_empty()
    }

    /// The start of a sentence that goes on about something else.
    fn opening(&mut self, m: &Heard, words: &[Word], naming: bool) -> Option<Said> {
        for (i, w) in words.iter().enumerate().skip(1) {
            if matches!(w.key.as_str(), "," | "but" | "because" | "cause" | "cuz" | "and" | "so") {
                let before = self.clone();
                let part = bare(&words[..i], OPEN, CLOSE);
                if !part.is_empty()
                    && let Some(s) = self.statement(m, part, naming, false)
                    && (w.key != "and" || before.name == self.name)
                {
                    return Some(Said { small: false, ..s });
                }
                *self = before;
            }
        }
        None
    }

    fn take_back(&mut self) -> Option<Said> {
        match self.latest.take()? {
            Latest::Name => {
                (self.name, self.guessed) = (None, false);
                says("I've cleared your name from this chat.")
            }
            Latest::Taste(thing) => {
                self.tastes.retain(|t| t.thing != thing);
                says(format!("I've forgotten what you said about {thing}."))
            }
            Latest::Fact(about) => {
                self.facts.retain(|f| f.about != about);
                says("I've cleared that from this chat.")
            }
        }
    }

    fn sentence(&mut self, m: &Heard, words: &[Word], asks: bool, naming: bool) -> Option<Vec<Said>> {
        // "I live in Oslo and work as a nurse": "I" is said once.
        if words.first().is_some_and(|w| w.key == "i") {
            for i in 2..words.len().saturating_sub(1) {
                if words[i].key == "and" && VERBS.contains(&words[i + 1].key.as_str()) {
                    let before = self.clone();
                    let rest = [&words[..1], &words[i + 1..]].concat();
                    if let Some(first) = self.clause(m, &words[..i], asks, naming)
                        && let Some(rest) = self.sentence(m, &rest, asks, self.naming)
                    {
                        return Some(std::iter::once(first).chain(rest).collect());
                    }
                    *self = before;
                }
            }
        }
        if let Some(s) = self.clause(m, words, asks, naming) {
            return Some(vec![s]);
        }
        // "My name is Sam and I love pizza": both halves, or nothing.
        for (i, w) in words.iter().enumerate().skip(1) {
            if matches!(w.key.as_str(), "," | "and" | "but" | "so") && i + 1 < words.len() {
                let before = self.clone();
                if let Some(first) = self.clause(m, &words[..i], asks, naming)
                    && let Some(rest) = self.sentence(m, &words[i + 1..], asks, self.naming)
                {
                    return Some(std::iter::once(first).chain(rest).collect());
                }
                *self = before;
            }
        }
        None
    }

    fn clause(&mut self, m: &Heard, all: &[Word], asks: bool, naming: bool) -> Option<Said> {
        if let Some(s) = self.greeting(all) {
            return Some(s);
        }
        let words = bare(all, OPEN, CLOSE);
        if words.is_empty() {
            return small("Okay.");
        }
        if let Some(s) = self.question(m, words, asks) {
            return Some(s);
        }
        if let Some(s) = itself(words, asks) {
            return Some(s);
        }
        if asks && any(&["can|could|would|will you call me *"], words).is_none() {
            return None;
        }
        self.statement(m, words, naming, !words.is_empty() && words[0].key != all[0].key)
    }

    fn greeting(&self, words: &[Word]) -> Option<Said> {
        let you = self.name.as_ref().map_or_else(String::new, |n| format!(", {n}"));
        let words = bare(words, &["oh", "well", "ok", "okay", "cool", "great", "and"], &["corollary", "there", "again", "everyone", "friend", "buddy", "all", "lol"]);
        if any(&["hi|hey|hello|hiya|yo|howdy|heya|greetings|sup", "good morning|afternoon|evening|day", "morning", "hi|hey|hello hi|hey|hello"], words).is_some() {
            return small(format!("Hi{you}. What's on your mind?"));
        }
        if any(&["?hi|hey|hello ?, how are you ?doing|today|feeling ?today", "?hi|hey|hello ?, how is it going ?today", "?hi|hey|hello ?, how is your day ?going|been ?so ?far", "what is up", "?hey ?, what is up", "how do you do"], words).is_some() {
            return small("I'm ready. What would you like to work on?");
        }
        if any(&["thanks|thx|ty|cheers ?a ?lot|bunch|million|so|very ?much ?for ?that|your|the ?help", "?ok|okay ?, thank you ?so|very ?much ?for ?that|your|the ?help", "thank you a lot", "?many thanks ?so much", "that was|is ?really|very|so helpful", "that|it|this ?really helped|helps ?me ?a ?lot", "thanks|thank ?you ?so ?much ?, that|it|this ?really helped|helps ?me ?a ?lot|ton", "thanks|thank ?you ?so ?much for * ", "much appreciated", "you have been ?very|so|really ?a ?big|great helpful|help",  "i appreciate it|that"], words).is_some() {
            return small("You're welcome.");
        }
        if any(&["bye ?bye|now ?for ?now|today", "that is|will be all ?for ?now|today", "i am off ?now ?, ?bye", "have a good|nice|great ?rest ?of ?your one|day|evening|night|weekend", "catch you later", "until next time|tomorrow", "good bye", "goodbye ?for ?now", "good night", "goodnight", "see you ?later|soon|tomorrow|around", "talk to you later|soon|tomorrow", "take care", "gotta go", "i have to go ?now", "later"], words).is_some() {
            return small(format!("Bye{you}. I won't remember this chat next time."));
        }
        any(&["?it|it's ?is nice|great|good|pleased to ?finally meet you", "nice|great meeting you"], words)?;
        small("Nice to meet you too.")
    }

    fn named(&self) -> String {
        match &self.name {
            Some(n) if self.guessed => format!("You said you're {n}, so I take that to be your name."),
            Some(n) => format!("You told me your name is {n}."),
            None => "I don't know your name yet. What should I call you?".into(),
        }
    }

    fn listed(&self, likes: bool) -> Option<String> {
        let things: Vec<_> = self.tastes.iter().filter(|t| t.likes == likes).map(|t| t.thing.as_str()).collect();
        let (last, rest) = things.split_last()?;
        let joined = if rest.is_empty() { (*last).to_owned() } else { format!("{} and {last}", rest.join(", ")) };
        Some(format!("You told me you {} {joined}.", if likes { "like" } else { "don't like" }))
    }

    /// The fact whose subject shares its last word with the question, and every
    /// other word of the question.
    fn about(&self, about: &str) -> Option<&Fact> {
        let asked: Vec<&str> = about.split(' ').filter(|w| !matches!(*w, "name" | "favorite")).collect();
        let favorite = about.contains("favorite");
        self.facts.iter().rev().find(|f| {
            let known: Vec<&str> = f.about.split(' ').collect();
            favorite == known.contains(&"favorite") && !asked.is_empty() && asked.iter().all(|w| known.contains(w))
        })
    }

    fn summary(&self) -> Option<String> {
        let mut out = vec![];
        if self.name.is_some() {
            out.push(self.named());
        }
        out.extend(self.listed(true));
        out.extend(self.listed(false));
        out.extend(self.facts.iter().map(|f| format!("You said \"{}.\"", f.said)));
        (!out.is_empty()).then(|| out.join(" "))
    }

    fn question(&mut self, m: &Heard, words: &[Word], _asks: bool) -> Option<Said> {
        // "Do you remember what my name is?" asks "what is my name?"
        let inner = any(
            &[
                "do|did|can you ?still|even remember|recall|know|guess|catch *",
                "can|could|would|will you ?please tell|remind|show me ?of|about *",
                "tell|remind me ?of|about *",
                "you ?still remember|know *",
                "i forgot *",
                "what did i say ?that *",
                "what did i tell you *",
                "have i told you *",
            ],
            words,
        )
        .map(|f| f[0]);
        let bared = inner.map(|w| bare(w, &[], CLOSE));
        let (inner, w) = (inner.is_some(), bared.unwrap_or(words));
        if any(
            &[
                "what is|was my ?first|own|actual|real name", "what my ?first|own name is|was", "who am i", "who i am", "what am i called", "what i am called", "my name i mean", "mine ?i ?mean", "what is it ?my ?name", "which name did i give|tell ?you", "what name did i ?just ?last give|tell|say|use ?you", "who you are talking|speaking|chatting to|with", "who are you talking|speaking|chatting to|with", "what name should|do|will you use|call ?for ?me", "what name do you have ?for ?me", "what is my name ?now ?supposed ?to ?be", "what my name is", "my name ?now",
                "what should|do|did|will|would you call me", "what you call me", "what to call me", "what name did i give|tell|say ?you",
                "what did i say|tell ?you my name is|was", "what did we decide to call me", "what we decided to call me", "say my name",
                "what name do i go by", "what do i go by", "what do people call me",
                "what do i like|want|prefer to be called", "what i like|want|prefer to be called",
            ],
            w,
        )
        .is_some()
            || inner && any(&["my ?first name", "my name is|was"], w).is_some()
            || any(&["my name", "my name is what"], words).is_some()
        {
            self.naming = true;
            return tells(self.named());
        }
        if let Some(f) = any(&["is my name *", "am i *"], w)
            && let Some(asked) = name(f[0])
            && (w[0].key == "is" || asked.starts_with(char::is_uppercase))
        {
            return tells(match &self.name {
                Some(n) if n.eq_ignore_ascii_case(&asked) => format!("Yes. {}", self.named()),
                Some(_) => format!("No. {}", self.named()),
                None => self.named(),
            });
        }
        if any(&["what is my name backwards|backward|reversed", "can|could|would you ?please spell|say|write my name backwards|backward", "spell|say|write my name backwards|backward"], words).is_some() {
            self.naming = true;
            return tells(match &self.name {
                Some(n) => format!("{n} backwards is {}.", titled(&n.to_lowercase().chars().rev().collect::<String>())),
                None => self.named(),
            });
        }
        if any(&["?how do|did|would you|i spell my name", "how is my name spelled|spelt", "can|could|would you ?please spell my name", "spell my name"], words).is_some() {
            self.naming = true;
            return tells(match &self.name {
                Some(n) if n.is_ascii() && n.chars().all(char::is_alphabetic) => {
                    let letters: Vec<_> = n.to_uppercase().chars().map(String::from).collect();
                    format!("{n}, spelled {}.", letters.join("-"))
                }
                Some(n) => format!("I have it as {n}."),
                None => self.named(),
            });
        }
        if any(
            &[
                "what do you ?already|actually know|remember|have ?about|on ?me ?so ?far", "what have i told you ?about ?me|myself ?so ?far",
                "what did i tell you ?about ?me|myself", "what have you learned ?about ?me ?so ?far", "everything about me", "anything about me",
                "what you know|remember about me", "me", "what i told you about me|myself",
            ],
            w,
        )
        .is_some()
            && (w.len() > 1 || inner)
        {
            return tells(self.summary().unwrap_or_else(|| "I don't know anything about you yet.".into()));
        }
        // Tastes.
        if any(&["what|which ?things|stuff|food|foods|else do i ?really like|love|enjoy|prefer ?to ?eat|do|drink|read|play|watch ?best|most|more", "what i ?said ?i ?really like|love|enjoy|prefer", "what am i into|fond ?of", "what are|is my preferences|tastes|likes|hobbies|interests|hobby", "my preferences|tastes|likes|hobbies|interests"], w).is_some() {
            let liked = self.listed(true).or_else(|| {
                let f = self.facts.iter().rev().find(|f| f.about.contains("favorite"))?;
                Some(format!("You said \"{}.\"", f.said))
            });
            return tells(liked.unwrap_or_else(|| "I don't know what you like yet.".into()));
        }
        if any(&["what ?things|stuff|food|foods do i ?really hate|dislike", "what|which ?things|stuff|food|foods do i not ?really like|enjoy|eat", "what i ?really hate|dislike", "what i do not ?really like", "what|which ?things|stuff|food|foods do not i ?really like|enjoy", "what can i not stand", "what do i can not stand", "what do i hate|dislike ?the ?most"], w).is_some() {
            return tells(self.listed(false).unwrap_or_else(|| "I don't know what you don't like yet.".into()));
        }
        if let Some(f) = any(&["do i ?still|even|actually|really like|love|enjoy *", "if i like|love|enjoy *", "whether i like|love|enjoy *", "am i into *", "am i a ?big fan of *", "do i hate|dislike *", "do i not like *"], w) {
            let hates = w.iter().any(|x| matches!(x.key.as_str(), "hate" | "dislike" | "not"));
            let thing = subject(f[0]);
            let known = self.tastes.iter().rev().find(|t| {
                let words: Vec<_> = t.thing.to_lowercase().split(' ').map(|w| singular(w.trim_matches(',')).to_owned()).collect();
                thing.split(' ').all(|w| words.iter().any(|x| x == w))
            });
            return tells(match known {
                Some(t) => format!(
                    "{}. You told me you {} {}.",
                    if t.likes == hates { "No" } else { "Yes" },
                    if t.likes { "like" } else { "don't like" },
                    t.thing
                ),
                None => format!("I don't know whether you like {}.", shown(f[0])),
            });
        }
        if let Some(f) = any(&["what|which|who is|are|was my ?number ?one ?all|absolute ?time ?all-time favorite *", "what|which|who my ?all ?time ?all-time favorite * is|are|was", "what|which *  is|are my favorite", "what|which * is my favorite", "my ?all-time favorite *", "what * do i like|love|prefer ?best|most|the ?most|best", "which * do i like|love|prefer ?best|most|the ?most|best", "what kind|type|sort|kinds|types|sorts of * do i ?really like|love|enjoy|prefer", "what * i like|love|prefer ?best|most"], w)
            && plain(f[0], 4)
        {
            let what = subject(f[0]);
            if let Some(f) = self.about(&format!("favorite {what}")) {
                return tells(format!("You told me your {} is {}.", f.about, f.value));
            }
            let favorite = w.iter().any(|x| x.key == "favorite");
            let liked = self.listed(true).filter(|_| !favorite);
            let unknown = format!("I don't know your favorite {}.", shown(f[0]));
            return tells(liked.unwrap_or_else(|| self.listed(true).or_else(|| self.any_favorite()).map_or(unknown.clone(), |l| format!("{unknown} {l}"))));
        }
        if let Some(s) = self.taste_asked(w) {
            return Some(s);
        }
        // "Where do I live?"
        if let Some(verb) = ABOUT.iter().find(|(_, _, asked)| any(asked, w).is_some()) {
            let found = self.facts.iter().rev().find(|f| f.about == verb.0).map(|f| f.said.clone());
            return tells(found.map_or_else(
                || "I don't know that yet.".to_owned(),
                |said| format!("You said \"{said}.\""),
            ));
        }
        // "What's my dog's name?" and "what is my cat called?"
        let f = any(&["what|who|where|when is|are|was my * ?called|named", "what|who my * is|are ?called|named", "what did i name|call my *", "what did i say my * is|was ?called|named", "what is the name of my *", "the name of my *", "my * name"], w)?;
        if !plain(f[0], 4) {
            return None;
        }
        let what = subject(f[0]);
        if let Some(f) = self.about(&what) {
            return tells(format!("You said \"{}.\"", f.said));
        }
        // It was mentioned, but not in a way that was read.
        let mentioned = m.turns[..m.turn].iter().any(|t| t.to_lowercase().split(|c: char| !c.is_alphanumeric()).any(|x| what.split(' ').any(|w| w != "name" && singular(x) == w)));
        if mentioned {
            return None;
        }
        // "What is my total?" is not a question about the person.
        (inner || what.ends_with("name") || w.last().is_some_and(|w| matches!(w.key.as_str(), "called" | "named")) || RELATED.iter().any(|r| what.split(' ').any(|w| w == *r)))
            .then(|| tells(format!("I don't know about your {} yet.", shown(f[0]))))?
    }

    fn keep(&mut self, about: String, value: String, said: &[Word]) -> Option<Said> {
        let said = bare(said, &["and", "so", "but", "also"], &["btw", "too"]);
        let mut text = shown(said);
        if text.starts_with("i ") || text.starts_with("i'") || text.starts_with("my ") {
            text = titled(&text);
        }
        self.facts.retain(|f| f.about != about);
        if self.facts.len() >= 12 {
            self.facts.remove(0);
        }
        self.latest = Some(Latest::Fact(about.clone()));
        self.facts.push(Fact { about, value, said: text });
        says("Okay, I'll remember that in this chat.")
    }

    fn call(&mut self, n: String) -> Option<Said> {
        let changed = self.name.as_ref().is_some_and(|old| *old != n);
        self.naming = true;
        self.guessed = false;
        self.latest = Some(Latest::Name);
        self.name = Some(n.clone());
        says(if changed { format!("Okay, I'll call you {n} from now on in this chat.") } else { format!("Hi, {n}. I'll call you that in this chat.") })
    }

    fn statement(&mut self, m: &Heard, w: &[Word], naming: bool, opened: bool) -> Option<Said> {
        if any(&["?you ?can|should|could forget|delete|erase everything|all|anything ?that ?you ?know|remember|have ?about ?me", "forget|delete|erase all|everything ?that i ?have said|told ?you ?about ?me|myself", "forget ?about me", "forget who i am", "delete my data|information|details", "forget ?all my details|data|information"], w).is_some() {
            *self = Self::default();
            return says("I've cleared what you told me about yourself from this chat. Amounts you told me are still here.");
        }
        if let Some(f) = any(&["?you ?can|should forget|delete|erase|drop my *", "forget what|that i said|told ?you ?about my *", "do not remember my *", "forget what my * is"], w) {
            let what = subject(f[0]);
            return says(match what.as_str() {
                "name" => {
                    self.name = None;
                    self.guessed = false;
                    "I've cleared your name from this chat.".to_owned()
                }
                "preference" | "taste" | "like" | "hobby" | "hobbie" => {
                    self.tastes.clear();
                    self.facts.retain(|f| !f.about.contains("favorite"));
                    "I've cleared your preferences from this chat.".into()
                }
                "job" | "role" | "work" => {
                    self.facts.retain(|f| f.about != "work");
                    "I've cleared your role and work details from this chat.".into()
                }
                _ => {
                    self.about(&what)?;
                    while let Some(about) = self.about(&what).map(|f| f.about.clone()) {
                        self.facts.retain(|f| f.about != about);
                    }
                    format!("I've cleared your {} from this chat.", shown(f[0]))
                }
            });
        }
        if let Some(f) = any(&["forget ?that i ?really like|love|hate|enjoy|said *", "forget about *"], w) {
            let what = subject(f[0]);
            let before = self.tastes.len();
            self.tastes.retain(|t| !t.thing.to_lowercase().contains(&what));
            return (self.tastes.len() < before).then(|| says("I've cleared that from this chat."))?;
        }
        if any(&["forget|scratch|ignore|disregard|delete|erase that|it|this", "forget i said ?that|it|anything", "never mind ?that", "forget what i ?just said", "take that back", "i take that back", "forget ?about that|it"], w).is_some() {
            return self.take_back();
        }
        if let Some(f) = any(&["forget ?everything|all|anything what|that i ?ever said|told|mentioned ?you about ?my *", "forget everything|anything about ?my *", "i do not want you to know|remember|keep my *", "please do not use|keep|store my *"], w) {
            let what = subject(f[0]);
            if what == "name" {
                (self.name, self.guessed) = (None, false);
                return says("I've cleared your name from this chat.");
            }
            let count = self.tastes.len() + self.facts.len();
            self.tastes.retain(|t| !t.thing.to_lowercase().split(' ').any(|x| what.split(' ').any(|w| singular(x) == w)));
            self.facts.retain(|f| !f.about.split(' ').chain(f.value.to_lowercase().split(' ')).any(|x| what.split(' ').any(|w| singular(x) == w)));
            return (self.tastes.len() + self.facts.len() < count).then(|| says(format!("I've forgotten what you said about {}.", shown(f[0]))))?;
        }
        // "No, it's autumn really", just after "My favorite season is summer."
        if let Some(Latest::Fact(about)) = self.latest.clone()
            && let Some(f) = any(&["it is ?actually|really *", "i meant ?to ?say *", "i mean *", "make ?it|that *", "it should be *", "that should be *", "it is *  now", "change ?it|that to *", "it is * ?, not *", "* ?, not *"], bare(w, &[], &["really", "now", "actually"]))
            && plain(f[0], 4)
            && let Some(fact) = self.facts.iter_mut().find(|f| f.about == about)
            && about.contains("favorite")
        {
            fact.value = shown(f[0]);
            fact.said = format!("my {about} is {}", fact.value);
            let text = format!("Okay, I'll remember that your {about} is {}.", fact.value);
            return says(text);
        }
        // "It's Priya not Prija", before any name was given.
        if let Some(f) = any(&["it|that is * ?, not *", "my name is * ?, not *", "i am * ?, not *"], w)
            && let (Some(n), Some(old)) = (name(f[0]), name(f[1]))
            && self.name.is_none()
            && n.starts_with(char::is_uppercase)
            && n.chars().next() == old.chars().next()
            && f[0].len() == 1
        {
            return self.call(n);
        }
        // "It's Samir, not Sam."
        if let Some(f) = any(&["it|that is * ?, not *", "it|that should be * ?, not *", "my name is * ?, not *", "i am * ?, not *", "* ?, not *"], w)
            && self.name.is_some()
            && name(f[1]) == self.name
            && let Some(n) = name(f[0])
        {
            return self.call(n);
        }
        // Names.
        if let Some(f) = any(&["my ?real|actual|full|first name is not * ?, ?but ?it is *", "i am not * ?, ?but i am *", "it is not * ?, ?but it is *", "not * ?, it is *", "not * ?, *"], w)
            && let Some(n) = name(f[1])
            && (naming || w[0].key == "my" || self.name.is_some() && name(f[0]) == self.name)
        {
            return self.call(n);
        }
        if let Some(f) = any(
            &[
                "my ?real|actual|full|first|own|preferred name is *", "the name is *", "name is *", "?you|u ?can|could|should|may ?just|please ?also call me *",
                "can|could|would|will you ?please|just call me *", "i prefer ?to ?be ?called *", "i would like|prefer|love ?you ?to ?be call|called ?me *", "i want you to call me *", "i want to be called *",
                "?most everyone|everybody|people|friends|folks|family ?just calls|call me *", "my friends|family|mates|coworkers|teammates|mom|mum|dad|wife|husband ?all ?just call|calls me *", "everyone|everybody ?at ?home|work|school ?just calls me *", "my names *", "the name's *", "* is my ?first|real|full ?name", "* is what everyone|everybody|people|they|friends call|calls me", "you are talking|speaking|chatting to|with *", "it is * ?, in case you forgot", "people|everyone know|knows me as *", "you can use *",
                "my nickname is *", "i am called *", "they call me *", "i am known as *", "change my name to *", "i changed my name to *", "i am going by *", "i go by *",
            ],
            w,
        ) && let Some(n) = name(f[0])
            && (any(&["* go|going by *"], w).is_none() || f[0][0].shown.starts_with(char::is_uppercase))
        {
            return self.call(n);
        }
        if naming || self.name.is_some() && opened {
            let typo = any(&["i mistyped|misspelled ?that|it|my ?name", "?that|it ?is|was ?a typo", "i meant"], w).is_some();
            if typo {
                self.naming = true;
                return small("What should it be?");
            }
            if let Some(f) = any(&["i meant *", "?it|that is *", "?it|that should be *", "make|change that|it ?to *", "let us go with *", "call me *", "*"], w)
                && let Some(n) = name(f[0])
                && (naming || w[0].key == "i")
                && n.starts_with(char::is_uppercase)
                && f[0].len() == 1
            {
                return self.call(n);
            }
        }
        // "I'm Sam." A mood or a trade is no name.
        if let Some(f) = any(&["i am *", "this is *", "* here"], w)
            && let Some(n) = name(f[0])
            && f[0].len() <= 2
        {
            let seen = m.resources.usage(&token(&n)).tags;
            let common = seen.is_some_and(|e| e.tags().keys().any(|t| *t != Upos::Propn));
            let proper = n.starts_with(char::is_uppercase);
            let here = w[w.len() - 1].key == "here";
            if proper && (!common || seen.is_some_and(|e| e.tags().contains_key(&Upos::Propn))) || (w[0].key == "i" || here && f[0].len() == 1) && !common && !ends_like_a_mood(&n) {
                let n = titled(&n);
                self.naming = true;
                self.guessed = true;
                self.latest = Some(Latest::Name);
                self.name = Some(n.clone());
                return small(format!("Hi, {n}. I'll call you that in this chat. Tell me if that isn't your name."));
            }
        }
        // Tastes.
        for (likes, patterns) in [
            (false, &["i do not ?really|even ?like|enjoy|love|care *", "i ?really hate|dislike|despise|loathe|detest *", "i ?really can not ?really stand|bear *", "i am not ?really ?much ?a ?big|huge|great fan of *", "i am not ?really|much ?that into|keen *", "i am not ?really|much fond of *", "i never liked *", "i no longer like *"] as &[&str]),
            (true, &["i ?really|also|still|just|do ?do|really like|love|enjoy|prefer|adore *", "i am ?really|a ?a ?big|huge|massive fan of *", "i am ?really|super into *", "i am ?really fond of *", "i ?really love|like to *"]),
        ] {
            let Some(f) = any(patterns, w) else { continue };
            // "I like tea, not coffee."
            if likes && let Some(f) = any(&["* ?, ?but ?and not *", "* ?, but i do not ?really like *", "* more|better than *", "* over *"], f[0])
                && plain(f[0], 4)
                && plain(f[1], 4)
            {
                let (yes, no) = (shown(f[0]), shown(f[1]));
                self.tastes.retain(|t| t.thing != yes && t.thing != no);
                self.tastes.push(Taste { likes: true, thing: yes.clone() });
                let more = w.iter().any(|w| matches!(w.key.as_str(), "more" | "better" | "over"));
                if !more {
                    self.tastes.push(Taste { likes: false, thing: no.clone() });
                }
                self.latest = Some(Latest::Taste(yes.clone()));
                return says(format!("I'll remember that you like {yes}{}.", if more { format!(" more than {no}") } else { format!(", not {no}") }));
            }
            let mut thing = bare(f[0], &["to"], CLOSE);
            if let Some(at) = thing.iter().position(|w| w.key == ",").filter(|&i| any(&["for the record", "to be honest", "if i am honest", "i must say|admit", "as you know"], &thing[i + 1..]).is_some()) {
                thing = &thing[..at];
            }
            // "I hate it": nothing says what.
            if matches!(thing, [w] if matches!(w.key.as_str(), "it" | "that" | "this" | "them" | "those" | "these")) {
                return None;
            }
            if thing.first().is_some_and(|w| matches!(w.key.as_str(), "for" | "like" | "enjoy")) {
                thing = &thing[1..];
            }
            if !plain(thing, 9) {
                return None;
            }
            let text = shown(thing);
            let same = text.to_lowercase();
            self.tastes.retain(|t| t.thing.to_lowercase() != same);
            if self.tastes.len() >= 12 {
                self.tastes.remove(0);
            }
            self.latest = Some(Latest::Taste(text.clone()));
            self.tastes.push(Taste { likes, thing: text.clone() });
            return says(format!("I'll remember that you {} {text}.", if likes { "like" } else { "don't like" }));
        }
        if let Some(f) = any(&["?my ?new ?all|absolute ?time ?all-time favorite * is|are|was|would|has ?probably|now|be|always|been ?def ?been *", "my ?all-time favorite is *"], w) {
            let (what, value) = if f.len() == 2 { (subject(f[0]), f[1]) } else { ("thing".into(), f[0]) };
            return self.favorite(what, value, w);
        }
        if let Some(f) = any(&["* is|are ?def|probably|still my ?all|absolute ?time ?all-time favorite *", "* is|are my favorite"], w) {
            let what = f.get(1).map_or_else(|| "thing".into(), |f| subject(f));
            return self.favorite(what, f[0], w);
        }
        for (about, told, _) in ABOUT {
            if let Some(f) = any(told, w) {
                // "I work 8 hours a day" is a rate.
                let vague = any(&["i am a|an *"], w).is_some()
                    && (f[0].len() > 5 || f[0].iter().any(|w| NO_TRADE.contains(&w.key.as_str())));
                let value = f.last().copied().unwrap_or(f[0]);
                return (!vague && plain(value, 8)).then(|| self.keep((*about).into(), shown(value), w))?;
            }
        }
        // "I have two cats named Milo and Juno" is also an amount.
        if let Some(f) = any(&["i ?also have|own|got two|three|four|five|2|3|4|5 * called|named *"], w)
            && RELATED.iter().any(|r| subject(f[0]) == *r)
            && plain(f[1], 6)
        {
            self.keep(subject(f[0]), shown(f[1]), w);
            return None;
        }
        // "My dog's name is Rex", "I have a cat called Tom".
        if let Some(f) = any(&["my * is|are ?called|named *", "i ?also have|own|got a|an ?pet *  called|named *", "i ?also have|own|got a|an ?pet * called|named *", "i ?also have|own|got a|an ?pet * whose name is *", "the name of my * is *", "i named my * *", "i call my * *"], w) {
            let what = subject(f[0]);
            if what == "name" {
                return None;
            }
            let related = what.split(' ').any(|w| w == "name" || RELATED.contains(&w))
                || w.iter().any(|w| matches!(w.key.as_str(), "called" | "named"));
            let reported = m.turns[..m.turn].iter().any(|t| {
                t.chars().any(|c| c.is_ascii_digit())
                    && what.split(' ').any(|x| t.to_lowercase().split(|c: char| !c.is_alphanumeric()).any(|y| singular(y) == x))
            });
            let dated = what.contains("birthday") && f[1].len() <= 5;
            // "My sister is flying in" is news, not who she is.
            let called = w.iter().any(|w| matches!(w.key.as_str(), "name" | "called" | "named" | "name's"));
            let person = PEOPLE.contains(&what.split(' ').next_back().unwrap_or_default());
            if !called && person && !(f[1][0].shown.starts_with(char::is_uppercase) || matches!(f[1][0].key.as_str(), "a" | "an")) {
                return None;
            }
            return (related && !reported && plain(f[0], 4) && (dated || plain(f[1], 6))).then(|| self.keep(what, shown(f[1]), w))?;
        }
        None
    }

    fn favorite(&mut self, what: String, value: &[Word], said: &[Word]) -> Option<Said> {
        let value = bare(value, &["now", "actually", "probably", "def", "always", "been"], CLOSE);
        if !plain(value, 8) || what.split(' ').count() > 4 {
            return None;
        }
        let (text, about) = (shown(value), format!("favorite {what}"));
        self.keep(about.clone(), text.clone(), said);
        says(format!("I'll remember that your {about} is {text}."))
    }
}

/// What someone has, rather than what they report.
const RELATED: &[&str] = &[
    "dog", "cat", "pet", "fish", "hamster", "rabbit", "bunny", "parrot", "bird", "horse", "turtle", "puppy", "kitten",
    "snake", "lizard", "wife", "husband", "partner", "girlfriend", "boyfriend", "sister", "brother", "mother", "mom",
    "mum", "father", "dad", "son", "daughter", "friend", "teacher", "boss", "hometown", "city", "country", "job",
    "profession", "occupation", "major", "birthday", "hobby", "school", "nickname", "surname", "pronoun", "language",
    "instrument", "sport", "band", "grandma", "grandpa", "kid", "baby", "cousin", "aunt", "uncle", "roommate", "doctor",
];

const VERBS: &[&str] = &["live", "work", "study", "play", "like", "love", "hate", "enjoy", "speak", "drive", "do", "am", "teach", "prefer", "have", "go", "dislike", "really", "also"];

const PEOPLE: &[&str] = &[
    "dog", "cat", "pet", "fish", "hamster", "rabbit", "bunny", "parrot", "bird", "horse", "turtle", "puppy", "kitten",
    "snake", "lizard", "wife", "husband", "partner", "girlfriend", "boyfriend", "sister", "brother", "mother", "mom",
    "mum", "father", "dad", "son", "daughter", "friend", "teacher", "boss", "band", "grandma", "grandpa", "kid", "baby",
    "cousin", "aunt", "uncle", "roommate", "doctor",
];

/// "I'm a bit lost", "I'm an hour late".
const NO_TRADE: &[&str] = &[
    "bit", "little", "lot", "few", "couple", "and", "for", "from", "of", "on", "at", "with", "that", "can", "per", "daily",
    "mile", "page", "minute", "hour", "day", "week", "mess", "wreck", "fan",
];

type About = (&'static str, &'static [&'static str], &'static [&'static str]);
const ABOUT: &[About] = &[
    ("live", &["i ?currently|now live|stay in|on|near|at|by *", "i ?just|recently|now moved to *", "i used to live in * ?, ?but ?then ?i ?have ?now|recently moved|relocated to *", "i used to live in * ?, ?but ?now ?i ?now live in *", "i do not live in * anymore ?, i live in *", "i am based|living in *"], &["where do i ?currently live|stay", "where am i based|living", "where i live", "what city|town|country|state|place do i live in", "which city|town|country|state do i live in", "what is my city|hometown|country"]),
    ("from", &["i am ?originally from *", "i come from *", "i grew up in *", "i was born in *"], &["where am i ?originally from", "where do i come from", "where i am from", "where did i grow up", "where was i born", "what country am i from"]),
    ("work", &["i ?currently work as|at|in|for *", "i am a|an *", "my job|profession|occupation is *", "i earn my living as *", "i am ?currently working as|at *", "i teach *", "i do * for a living", "i run|own a|an *", "i am ?currently studying to|be ?be *"], &["what do i do", "what do i do for ?a|my living|work|job", "what i do ?for ?a ?living|work", "what is|was my job|occupation|profession|role|career|work", "where do i work", "what kind|sort|type of work|job do i do|have", "what my job is", "where i work", "what am i", "what do i teach", "what do i work as|in"]),
    ("study", &["i ?am ?currently study|studying *", "i go to *", "i major|majored in *", "my major is *"], &["what do|am i study|studying", "what is my major", "where do i go to school", "what school do i go to"]),
    ("play", &["i play ?the *"], &["what ?instrument|sport|game|position do i play", "which ?instrument|sport|game do i play"]),
    ("speak", &["i speak *"], &["what|which language|languages do i speak"]),
    ("drive", &["i drive a|an *"], &["what ?car ?kind|type|sort ?of ?car do i drive"]),
];

fn token(word: &str) -> crate::relation_inputs::Token {
    crate::relation_inputs::tokenize(0, word).into_iter().next().unwrap_or_else(|| crate::relation_inputs::tokenize(0, "x").remove(0))
}

fn ends_like_a_mood(n: &str) -> bool {
    let n = n.to_lowercase();
    n.ends_with("ing") || n.ends_with("ed") || n.len() < 3
}

const WHO: &str = "I'm Corollary. I keep track of what you tell me in this chat, and I work things out exactly.";
const ABLE: &str = "I can keep track of amounts you tell me and answer questions about them, work out word problems and rates, \
calculate exactly, carry on from a result, say how a change affects a formula, check a claim in logic or algebra, and remember \
what you tell me about yourself in this chat. For example: \"I have 9 lemons and 4 limes. How many limes do I have?\", \"12 * (3 + 4)\", \
then \"times 30\", \"If the radius doubles, what happens to the area of a circle?\", or \"Prove that the sum of two even numbers is even.\"";

/// Questions about Corollary.
fn itself(w: &[Word], _asks: bool) -> Option<Said> {
    let has = |p: &[&str]| any(p, w).is_some();
    if has(&["who|what ?exactly are you ?exactly", "what is your name", "do you have a name", "what can|do|should|shall|could i call you", "tell me ?something|more|a|bit ?about ?yourself", "tell me ?a ?little|bit about yourself|you", "introduce yourself", "your name", "who am i talking|speaking|chatting to|with", "who made|built|created you"]) {
        return tells(WHO);
    }
    if has(&["help", "?i need help", "what can|do|could you ?actually|even do ?for ?me", "what can|could|should|do i ask ?you ?about", "how can|could|do you help ?me", "what are you good at|for", "what are your capabilities|skills|features|abilities", "what do you do", "can|could|would|will you ?please help ?me ?out ?with ?something|this|a|some|my ?maths|math|homework|thing|problem|question|problems|questions", "what are you able to do", "what are you ?for", "what is your purpose|job", "what can i do ?here ?with ?you", "what should i say|type", "can you do maths|math|algebra", "are you good at maths|math", "are you able to help ?me", "how do|does you|this|it work", "what kind|sort|type|kinds|sorts|types of things|questions can you do|answer ?do", "what ?else are you able to do", "what ?else can you help ?me ?with", "how do i use you|this", "show me what you can do", "what can we do"]) {
        return tells(ABLE);
    }
    if has(&["are you ?a|an ?real|actual human|person|robot|bot|ai|machine|computer|program|alive|conscious|sentient|llm|chatbot|real ?or ?a|an ?human|person|robot|bot|ai|machine|computer", "are you ?really|just ?a|an ai|bot|robot|human", "do you have feelings|emotions|a|any ?body|family|feelings", "how old are you", "where do you live", "where are you ?from", "what|which model are you ?using|running", "are you chatgpt|gpt|claude|gemini|siri|alexa"]) {
        return tells("I'm a program. I run on this computer, with exact calculation, a proof checker and small readers trained for this project. I have no body or feelings, and I can misread what you write.");
    }
    if has(&["what|which|who is|are your favorite *", "do you have ?a|any favorite *", "what * do you like|prefer ?best|most", "do you ?really|even like|love|enjoy|hate *", "what do you like ?to ?do", "what about you|yours", "how about you", "and you", "you", "which ?one do you like|prefer ?best|more"]) {
        return tells("I don't have tastes of my own. Tell me yours and I'll remember it in this chat.");
    }
    if has(&["pick|choose|select one ?for ?me", "pick|choose ?for me", "you pick|choose|decide", "just pick|choose ?one|something|any", "surprise me", "pick|choose something|any|whatever"]) {
        return tells("I don't have tastes to choose by, so that one is yours. If it turns on numbers, tell me them and I'll compare.");
    }
    if has(&["will|can|do you remember ?me|this|that|it|my|what|everything ?name|i|said|told ?you ?next|tomorrow|later ?time|chat|week", "how long do|will|can you remember ?this|that|me|it|things|for", "do you save|store|keep ?my|this|our ?data|chat|conversation|chats|information", "do you remember our last|previous ?chat|conversation"]) && w.len() > 3 {
        return says("I keep what you tell me for this chat only. A new chat or a reset starts empty.");
    }
    if has(&["you are ?so|very|really|pretty|quite|a|an ?bit slow|fast|smart|clever|funny|great|awesome|amazing|helpful|useful|useless|dumb|stupid|wrong|nice|kind|cool|good|quick|brilliant|annoying|weird|boring ?today|bot|tool|helper", "good|nice|bad bot", "i like you", "you did ?a ?great|good|well ?job"]) {
        return small("Thanks for telling me. What's next?");
    }
    (w.iter().map(|w| w.key.as_str()).eq(["got", "it"])
        || w.len() <= 3 && has(&["awesome|nice|perfect|neat|sweet|wow|amazing|excellent|brilliant|interesting|good ?job|one|work", "that is|was awesome|nice|perfect|neat|great|cool|good|amazing|right|correct", "sounds good", "makes sense", "no|not worries|problem|bad", "never mind", "nevermind"]))
    .then(|| small("Okay. What's next?"))?
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn a_name_is_not_a_mood_or_a_number() {
        let one = |t: &str| name(&sentences(t).remove(0).0);
        assert_eq!(one("Jo Lee").as_deref(), Some("Jo Lee"));
        assert_eq!(one("Renée please").as_deref(), Some("Renée"));
        for no in ["tired", "at 5", "really long", "not Drew", "a secret"] {
            assert_eq!(one(no), None, "{no}");
        }
    }
}
