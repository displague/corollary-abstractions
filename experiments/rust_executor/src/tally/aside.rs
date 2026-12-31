//! Does a message that was not read leave the reported amounts alone (ADR 0247)?
use super::*;

/// These reach back to something said before.
const BACK: &[&str] = &[
    "them", "those", "these", "it", "they", "that", "this", "one", "ones", "half", "rest", "other", "others",
    "another", "more", "extra", "left", "some", "few", "couple", "both", "most", "none", "any", "again", "instead",
    "actually", "mistake", "wrong", "sorry", "nevermind", "mind", "kidding", "lied",
];
/// These take in everything, whatever else the message is about.
const EVERY: &[&str] = &[
    "everything", "all", "lot", "stuff", "things", "thing", "contents", "nothing", "anything", "bunch", "whatever",
    "whole", "entire", "supply", "stock", "stash", "collection",
];
/// "What if", "suppose": a change nobody reported may still be meant.
const SUPPOSED: &[&str] = &["if", "suppose", "imagine", "unless", "say", "let's", "lets"];

impl Tally {
    /// What still stands after a message nobody could read as a report.
    pub(crate) fn beside(self, turns: &[&str], r: &Resources, lex: &Predicates) -> Option<Self> {
        let turn = turns.len() - 1;
        let text = turns[turn];
        let mut reader = Reader {
            r,
            lex,
            turn,
            raw: text.chars().collect(),
            describing: BTreeMap::new(),
            roles: BTreeMap::new(),
            particles: BTreeMap::new(),
        };
        let words: Vec<Token> = tokenize(turn, text).into_iter().filter(|t| t.word || t.digit).collect();
        reader.weigh(&words);
        reader.describe(&words);
        let number = |t: &Token| t.digit || lex.numbers.lookup(&t.key).is_some_and(|n| n.0 != 1);
        // The first amount with a thing of its own.
        let own = words.iter().enumerate().position(|(i, t)| {
            number(t)
                && words[i + 1..]
                    .iter()
                    .take(3)
                    .take_while(|t| !number(t) && !matches!(reader.class(t), Some(Upos::Verb | Upos::Aux | Upos::Adp)))
                    .any(|t| matches!(reader.class(t), Some(Upos::Noun)))
        });
        let says = |set: &[&str], t: &Token| set.contains(&t.key.as_str());
        // A question with an amount of its own can be a whole story: "A baker
        // makes 12 rolls and sells 5 of them. How many are left?"
        let story = own.filter(|_| text.trim_end().ends_with('?'));
        for (i, t) in words.iter().enumerate() {
            let inside = story.is_some_and(|at| i > at);
            if says(EVERY, t)
                || !inside && (says(BACK, t) || says(SUPPOSED, t))
                || number(t) && !inside && Some(i) != own
                || story.is_none() && reader.may_happen(t)
            {
                return None;
            }
        }
        (!self.claims.iter().any(|c| words.iter().any(|t| reader.touches(t, c)))).then(|| Self {
            unread: true,
            selected: vec![],
            excluded: vec![],
            decided: vec![],
            ..self
        })
    }
}

impl Reader<'_> {
    /// A verb that may report an event. "I like tea" and "I'm Sam" do not.
    fn may_happen(&self, t: &Token) -> bool {
        if self.lex.copula(t).is_some() && self.lex.forms.past(t, self.r).is_none() {
            return false;
        }
        self.lex.forms.past(t, self.r).is_some()
            || t.key.ends_with("ing") && self.class(t) == Some(Upos::Verb)
            || matches!(t.key.as_str(), "did" | "didn't" | "had" | "has" | "have" | "was" | "were" | "been" | "will" | "gone")
    }

    fn touches(&self, t: &Token, c: &Claim) -> bool {
        let same = |other: &Token| other.key == t.key || self.same_item(&other.key, t);
        if self.same_item(&c.head_key, t)
            || c.modifiers.iter().chain(&c.of).any(same)
            || c.details.iter().any(|w| w.token.word && matches!(self.class(&w.token), Some(Upos::Noun | Upos::Propn) | None) && same(&w.token))
            || c.subject.iter().any(|s| !self.speaker(s) && same(s))
        {
            return true;
        }
        matches!(self.class(t), Some(Upos::Noun))
            && (self.belongs(&c.head_key, &t.key) == Belongs::Yes || self.belongs(&t.key, &c.head_key) == Belongs::Yes)
    }
}
