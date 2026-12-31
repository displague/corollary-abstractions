//! Does a message that was not read leave the reported amounts alone (ADR 0247)?
use super::*;

/// These reach back to several things said before.
const MANY_BACK: &[&str] = &[
    "them", "those", "these", "they", "they're", "they've", "ones", "half", "rest", "other", "others", "another", "more",
    "extra", "left", "few", "couple", "both", "most", "none", "instead", "actually", "mistake", "wrong", "miscounted",
    "nevermind", "mind", "kidding", "lied", "now",
];
/// These may reach back to one thing, or to nothing: "it's raining".
const ONE_BACK: &[&str] = &["it", "that", "this", "one", "some", "any", "again", "sorry"];
/// These take in everything, whatever else the message is about.
const EVERY: &[&str] = &[
    "everything", "all", "lot", "stuff", "things", "thing", "contents", "nothing", "anything", "bunch", "whatever",
    "whole", "entire", "supply", "stock", "stash", "collection",
];
/// "What if", "suppose": a change nobody reported may still be meant.
const SUPPOSED: &[&str] = &["if", "suppose", "imagine", "unless", "say", "let's", "lets"];
const ASKING: &[&str] = &[
    "how", "what", "what's", "whats", "if", "do", "does", "did", "can", "could", "is", "are", "who", "where", "when", "why",
];
const SUMS: &[&str] = &["times", "plus", "minus", "x", "divided", "multiplied"];
const MONEY: &[&str] = &["earn", "earns", "save", "saves", "pay", "pays", "charge", "charges", "cost", "costs"];
/// "I ate 3 yesterday" says when, not what.
const WHEN: &[&str] = &["yesterday", "today", "tonight", "tomorrow", "morning", "night", "time", "times", "ago", "so"];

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
        if self.claims.iter().any(|c| words.iter().any(|t| reader.touches(t, c)))
            || words.iter().any(|t| says(EVERY, t))
            || !(reader.sum_of_its_own(&words) || reader.nothing_happened(&words))
        {
            return None;
        }
        Some(Self { unread: true, selected: vec![], excluded: vec![], decided: vec![], ..self })
    }
}

fn says(set: &[&str], t: &Token) -> bool {
    set.contains(&t.key.replace('’', "'").as_str())
}

impl Reader<'_> {
    fn number(&self, t: &Token) -> bool {
        t.digit || self.lex.numbers.lookup(&t.key).is_some_and(|n| n.0 != 1)
    }

    fn asks_something(&self, ws: &[Token]) -> bool {
        self.raw.contains(&'?')
            || ws.iter().enumerate().any(|(i, t)| {
                says(ASKING, t)
                    && (i == 0
                        || says(&["also", "so", "ok", "okay", "and", "hey", "ta", "thanks"], &ws[i - 1])
                        || self.gap(&ws[i - 1], t).contains([',', '.', '!', ';']))
            })
    }

    /// The number says what it counts or measures: "12 rolls", "$15", "6 times 45".
    fn owned_number(&self, ws: &[Token], i: usize) -> bool {
        let t = &ws[i];
        let at = |k: Option<usize>| k.and_then(|k| self.raw.get(k)).copied().unwrap_or(' ');
        if "$£€".contains(at(t.span.start.checked_sub(1))) || at(Some(t.span.end)) == '%' {
            return true;
        }
        if ws.get(i + 1).is_some_and(|s| says(SUMS, s)) && ws[i + 2..].iter().take(2).any(|n| self.number(n)) {
            return true;
        }
        if i > 0 && says(MONEY, &ws[i - 1]) {
            return true;
        }
        ws[i + 1..]
            .iter()
            .take(3)
            .take_while(|t| !self.number(t) && !says(WHEN, t) && matches!(self.class(t), Some(Upos::Noun | Upos::Adj)))
            .any(|t| self.class(t) == Some(Upos::Noun))
    }

    /// "A baker makes 12 rolls and sells 5 of them. How many are left?" It
    /// brings its own amounts, so what it does to them is its own affair.
    fn sum_of_its_own(&self, ws: &[Token]) -> bool {
        let Some(first) = ws.iter().position(|t| self.number(t)) else {
            return false;
        };
        self.asks_something(ws)
            && self.owned_number(ws, first)
            && !ws.iter().any(|t| says(&["now"], t))
            && !ws[..first].iter().any(|t| says(MANY_BACK, t) || self.lex.forms.past(t, self.r).is_some())
    }

    /// A question, or what something is: "My name is Sam", "It's raining".
    fn nothing_happened(&self, ws: &[Token]) -> bool {
        let asks = self.asks_something(ws);
        let be = |t: &Token| self.lex.copula(t).is_some() || says(&["was", "were", "been", "am", "is", "are"], t);
        ws.iter().enumerate().all(|(i, t)| {
            let next = ws.get(i + 1);
            let before = i.checked_sub(1).map(|k| &ws[k]);
            if says(MANY_BACK, t) || says(SUPPOSED, t) || self.number(t) && !self.owned_number(ws, i) {
                return false;
            }
            if says(ONE_BACK, t) && !asks {
                return next.is_some_and(be);
            }
            if says(&["did"], t) {
                return asks && next.is_some_and(|n| says(&["you"], n));
            }
            if says(&["has", "have", "had"], t) {
                return next.is_some_and(|n| says(&["been"], n));
            }
            if be(t) {
                return true;
            }
            if says(&["gone", "will", "didn't"], t) || self.lex.forms.past(t, self.r).is_some() {
                return false;
            }
            // "It's pouring", "tips for keeping rice", but not "Bea is eating".
            !(t.key.ends_with("ing") && self.class(t) == Some(Upos::Verb))
                || before.is_some_and(|b| says(&["it", "it's", "its"], b))
                || !ws[..i].iter().any(|b| be(b) || self.contracted(b))
                    && asks
        })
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
