//! One claim per reported amount. A claim owns the words between the
//! boundaries around its amount. It may inherit an omitted item, subject
//! or verb from the claim before it, never a description. Questions must
//! be used up word by word, and every word must fit the same claim.
//! Consulted only where the established readers decline.
use crate::kind_judge::Belongs;
use crate::{
    adjudication::{self, Binding, Branch, Hypothesis, Revision, Specialist},
    arguments::Role,
    grammar::Upos,
    grounding::Grounding,
    language::Resources,
    predicates::{
        ADDING, ADDITIVE, AGAIN, CONTENTS, COUNTING, DISTRIBUTIVE, EXACT, HEDGE, INDIVIDUAL,
        INSTANCE, INTERIOR, LEAVING, MANY, NUMBER_OF, OPINION, PLACEMENT, PLUS, Predicates,
        QUANTITY, SEQUEL, SUM, TOTAL, UNITED, WHOLE_AMOUNT,
    },
    relation_inputs::{Span, Token, tokenize},
    session::{Kind, Reply},
};
use std::collections::{BTreeMap, BTreeSet};

pub(crate) mod aside;
mod elimination;
mod recall;

const MAX_CLAIMS: usize = 8;

/// A word and the case marker that introduces it, if any.
#[derive(Clone, Debug, PartialEq, Eq)]
struct Word {
    token: Token,
    case: Option<String>,
}

#[derive(Clone, Debug, PartialEq, Eq)]
pub struct Claim {
    pub amount: Span,
    pub value: u64,
    pub head: Span,
    pub inherited: bool,
    /// Listed in the same sentence as the claim before it.
    joined: bool,
    /// How many of the three installed readers link the head to the amount.
    pub votes: usize,
    pub source: Span,
    head_key: String,
    modifiers: Vec<Token>,
    subject: Vec<Token>,
    /// A named holder or place, not "there" or an omitted subject.
    owned: bool,
    /// None: a listed group with a place and no verb.
    verb: Option<Token>,
    /// "Have got": acquiring something and still having it.
    held: bool,
    details: Vec<Word>,
    /// "Picked up 9 lemons" leaves out the speaker.
    dropped: bool,
    /// Said to come on top of the claims before it.
    added: bool,
    /// The last word of "cans of soup".
    of: Option<Token>,
}

#[derive(Clone, Debug, Default, PartialEq, Eq)]
pub struct Tally {
    pub claims: Vec<Claim>,
    /// Some clause may state an amount that was not read.
    pub unread: bool,
    pub selected: Vec<usize>,
    pub excluded: Vec<usize>,
    pub checked: usize,
    /// Words of the question that ruled claims in or out.
    pub decided: Vec<(Span, Vec<usize>)>,
    /// An unanswered question mentioned an event nobody reported. Only
    /// reported events can be asked about from then on.
    pub doubt: bool,
}

/// More likely than not, over the whole sentence.
const CLEAR: f64 = 0.5;

struct Reader<'a> {
    r: &'a Resources,
    lex: &'a Predicates,
    turn: usize,
    raw: Vec<char>,
    /// Verb forms used to describe a noun ("the drying rack").
    describing: BTreeMap<Span, Upos>,
    /// Roles that the sentence makes clear, where the usual one differs.
    roles: BTreeMap<Span, Upos>,
    /// Particles after each reported verb ("set out", "went in").
    particles: BTreeMap<Span, Vec<String>>,
}

enum Ask {
    /// An existential or copular question about a present state.
    State,
    /// "How many were in the bowl?"
    Past,
    /// The subject and verb of the event that was asked about.
    Event(Vec<Token>, Token, bool),
    /// "How many on Tuesday?" and "How many is that?"
    Open,
}

/// How a clause stands to the clauses around it.
#[derive(Clone, Copy)]
struct Shape<'a> {
    joined: bool,
    /// Every amount in the sentence has its own item and no verb.
    listed: bool,
    /// Nobody but the speaker has been named as a subject.
    speaking: bool,
    /// "And 6 for the table", in a new sentence.
    continues: bool,
    last: Option<&'a Claim>,
}

struct Question {
    /// "And the lemons?"
    clipped: bool,
    head: Option<Token>,
    modifiers: Vec<Token>,
    ask: Ask,
    details: Vec<Word>,
    total: Option<Span>,
}

impl Reader<'_> {
    /// Merge number words, including "twenty-four". Reject any literal
    /// whose sign, unit or decimal part the tokens would hide.
    fn tokens(&self, turn: usize, text: &str) -> Option<Vec<Token>> {
        let joined = |c: char| c.is_alphanumeric() || c.is_whitespace() || ",.;:!?'’-".contains(c);
        if !self.raw.iter().all(|&c| joined(c)) {
            return None;
        }
        let mut out: Vec<Token> = vec![];
        let mut it = tokenize(turn, text).into_iter().peekable();
        while let Some(mut t) = it.next() {
            let hyphen = |end: usize, next: Option<&Token>| {
                self.raw.get(end) == Some(&'-') && next.is_some_and(|n| n.span.start == end + 1)
            };
            // "The green one" refers to something. It is not an amount.
            let anaphor = out.last().is_some_and(|p| {
                self.r.cues.definite.contains_key(&p.key) || self.class(p) == Some(Upos::Adj)
            }) && self.lex.numbers.lookup(&t.key).is_some_and(|n| n.0 == 1);
            if !anaphor && self.lex.numbers.lookup(&t.key).is_some() || t.digit {
                let mut key = t.key.clone();
                if hyphen(t.span.end, it.peek()) {
                    let next = it.next()?;
                    key = format!("{key}-{}", next.key);
                    t.span.end = next.span.end;
                }
                if !t.digit || key != t.key {
                    t.key = self.lex.numbers.lookup(&key)?.0.to_string();
                }
                t.digit = true;
                t.word = false;
                let after = &self.raw[t.span.end..];
                if t.span.start > 0 && !self.raw[t.span.start - 1].is_whitespace()
                    || after.first().is_some_and(|c| !c.is_whitespace())
                        && !(",.;:!?".contains(after[0])
                            && after.get(1).is_none_or(|c| c.is_whitespace()))
                {
                    return None;
                }
            } else if !t.word {
                return None;
            } else {
                // "T-shirts" is one word.
                while hyphen(t.span.end, it.peek())
                    && it
                        .peek()
                        .is_some_and(|n| n.word && self.lex.numbers.lookup(&n.key).is_none())
                {
                    let next = it.next()?;
                    t.key = format!("{}-{}", t.key, next.key);
                    t.span.end = next.span.end;
                }
            }
            // "A dozen" and "two dozen" are exact. "Half a dozen" is not read.
            if t.word
                && let Some((each, _)) = self.lex.numbers.alias(&t.key).filter(|n| n.0 > 1)
                && let Some(first) = out.last()
                && self.gap(first, &t).trim().is_empty()
                && !out.iter().rev().nth(1).is_some_and(|p| {
                    self.gap(p, first).trim().is_empty()
                        && self.class(p) != Some(Upos::Adp)
                        && !self.verbal(p)
                        && !self.and(p)
                })
            {
                let many = if first.digit {
                    first.key.parse::<u64>().ok()?
                } else if self.r.indefinite(first).is_some() || self.r.article(first) {
                    1
                } else {
                    0
                };
                if many > 0 {
                    t.key = many.checked_mul(each)?.to_string();
                    t.span.start = first.span.start;
                    t.digit = true;
                    t.word = false;
                    out.pop();
                }
            }
            out.push(t);
        }
        Some(out)
    }

    fn contracted(&self, t: &Token) -> bool {
        // Tokens kept from earlier turns were classified when read.
        t.span.turn == self.turn
            && t.span.start > 0
            && matches!(self.raw[t.span.start - 1], '\'' | '’')
    }

    /// After a determiner or "of", a verb form is a noun ("the shed") or
    /// describes one ("the drying rack"). So does a possessor before "'s".
    fn describe(&mut self, ts: &[Token]) {
        for (i, w) in ts.windows(2).enumerate() {
            let noun = ts
                .get(i + 2)
                .is_some_and(|t| matches!(self.class(t), Some(Upos::Noun | Upos::Propn)));
            let opens = self.r.cues.definite.contains_key(&w[0].key)
                || self.r.indefinite(&w[0]).is_some()
                || self.r.cues.partitive(&w[0].key).is_some()
                || self.class(&w[0]) == Some(Upos::Pron) && self.possessive(&w[0]);
            let form = !self.contracted(&w[1]) && self.class(&w[1]) == Some(Upos::Verb);
            // "To Bo", as opposed to "to give".
            let toward = self.role(&w[0], Role::InfinitiveMarker) && !self.verbal(&w[1]);
            if toward {
                self.describing.insert(w[0].span, Upos::Adp);
            }
            // "In the garden shed": nothing follows for "shed" to act on.
            let closes = i >= 2
                && self.nominal(&w[0])
                && (self.r.cues.definite.contains_key(&ts[i - 1].key)
                    || self.r.indefinite(&ts[i - 1]).is_some())
                && self.class(&ts[i - 2]) == Some(Upos::Adp)
                && self.lex.noun(&w[1].key).is_some()
                && ts.get(i + 2).is_none_or(|t| {
                    self.and(t) || self.gap(&w[1], t).contains([',', '.', ';', ':', '!', '?'])
                });
            // "I have 30 glue sticks": the plural of a noun, after a verb.
            let listed = i > 0
                && self.nominal(&w[0])
                && ts[i - 1].digit
                && ts[..i - 1].iter().any(|t| self.verbal(t))
                && w[1]
                    .key
                    .strip_suffix('s')
                    .is_some_and(|one| self.lex.noun(one).is_some());
            let class = if form && noun && (opens || w[0].digit) {
                Upos::Adj
            } else if form && (opens || closes || listed) {
                Upos::Noun
            } else if noun && self.contracted(&w[1]) && self.nominal(&w[0]) && w[1].key == "s" {
                Upos::Part
            } else {
                continue;
            };
            self.describing.insert(w[1].span, class);
        }
    }

    fn possessive(&self, t: &Token) -> bool {
        self.role(t, Role::PossessiveFirst)
            || self.role(t, Role::PossessiveSecond)
            || self.r.cues.possessive(&t.key)
    }

    /// Read each sentence as a whole. A role it makes clear replaces the
    /// word's usual one. Words the treebank lacks keep the dictionary's.
    fn weigh(&mut self, ts: &[Token]) {
        // "Hats" as a name is still a noun, "do" acts either way, and the
        // treebank has both labels for the "out" of "set out".
        let kind = |role| match role {
            Upos::Propn => Upos::Noun,
            Upos::Aux => Upos::Verb,
            Upos::Adv => Upos::Adp,
            other => other,
        };
        let alike = |usual: Option<Upos>, role| usual.map(kind) == Some(kind(role));
        let mut found = vec![];
        let mut start = 0;
        while start < ts.len() {
            let mut words: Vec<String> = vec![];
            let mut at = vec![];
            let mut i = start;
            while i < ts.len() {
                let t = &ts[i];
                if self.contracted(t) {
                    // The treebank splits "don't" as "do" and "n't".
                    match words
                        .last_mut()
                        .filter(|w| t.key == "t" && w.ends_with('n'))
                    {
                        Some(w) => {
                            w.pop();
                            words.push("n't".into())
                        }
                        None => words.push(format!("'{}", t.key)),
                    }
                } else {
                    at.push((words.len(), t));
                    words.push(if t.digit { "0".into() } else { t.key.clone() });
                }
                let gap = ts
                    .get(i + 1)
                    .map_or(self.raw[t.span.end..].iter().collect(), |n| self.gap(t, n));
                let marks = gap.chars().filter(|c| ",.;:!?-".contains(*c));
                words.extend(marks.map(String::from));
                i += 1;
                if gap.contains(['.', '!', '?', ';']) {
                    break;
                }
            }
            let best = self.r.roles.best(&words);
            for (k, t) in at {
                let (role, sure) = best[k];
                let had = self
                    .r
                    .usage(t)
                    .tags
                    .is_some_and(|e| e.tags().contains_key(&role));
                if t.word && had && sure >= CLEAR && !alike(self.class(t), role) {
                    found.push((t.span, role));
                }
            }
            start = i;
        }
        self.roles.extend(found);
    }

    /// The role this sentence makes clear, then the most frequent use in the
    /// treebank, then the dictionary.
    fn class(&self, t: &Token) -> Option<Upos> {
        if self.contracted(t) {
            if let Some(&class) = self.describing.get(&t.span) {
                return Some(class);
            }
            let lemmas = self.r.cues.nominal_uses.contractions.get(&t.key)?;
            return (lemmas.len() == 1 && lemmas.iter().any(|l| self.finite(l)))
                .then_some(Upos::Aux);
        }
        if let Some(&class) = self.describing.get(&t.span) {
            return Some(class);
        }
        if let Some(&role) = self.roles.get(&t.span) {
            return Some(role);
        }
        let evidence = self.r.usage(t);
        if let Some(e) = evidence.tags {
            return e
                .tags()
                .iter()
                .max_by_key(|(_, v)| v.occurrences)
                .map(|(&k, _)| k);
        }
        if self.lex.forms.past(t, self.r).is_some()
            || self.lex.sense(t, &[OPINION]).is_some()
            || self.lex.forms.only_verb(&t.key) && self.lex.noun(&t.key).is_none()
        {
            Some(Upos::Verb)
        } else {
            Some(Upos::Noun)
        }
    }

    fn finite(&self, lemma: &str) -> bool {
        matches!(lemma, "be" | "have")
    }

    fn verbal(&self, t: &Token) -> bool {
        matches!(self.class(t), Some(Upos::Verb | Upos::Aux))
    }

    fn same_item(&self, a: &str, b: &Token) -> bool {
        let plural = |many: &str, one: &str| {
            let token = Token {
                key: many.into(),
                ..b.clone()
            };
            self.r.units(&token, &[one]).selected.is_some()
        };
        a == b.key || plural(a, &b.key) || plural(&b.key, a)
    }

    fn and(&self, t: &Token) -> bool {
        self.r.cues.shared_counts.contains_key(&t.key)
            || self.r.cues.counted_pair.contains_key(&t.key)
            || self.lex.lexical(&t.key, PLUS).is_some() && self.class(t) == Some(Upos::Cconj)
    }

    fn role(&self, t: &Token, role: Role) -> bool {
        self.r.cues.arguments.line(&t.key, role).is_some()
    }

    fn nominal(&self, t: &Token) -> bool {
        t.word && matches!(self.class(t), Some(Upos::Noun | Upos::Propn | Upos::Adj))
    }

    /// A modifier that is often an adverb ("more") compares amounts.
    fn modifier(&self, t: &Token) -> bool {
        self.r.usage(t).tags.is_none_or(|e| {
            e.tags()
                .get(&Upos::Adv)
                .is_none_or(|v| v.occurrences * 10 < e.occurrences())
        })
    }

    fn gap(&self, a: &Token, b: &Token) -> String {
        self.raw[a.span.end..b.span.start].iter().collect()
    }

    /// Words that change what an amount means anywhere in a report.
    fn plain(&self, ts: &[Token]) -> bool {
        ts.iter().filter(|t| t.word).all(|t| {
            let class = self.class(t);
            let auxiliary = class != Some(Upos::Aux)
                || self.lex.copula(t).is_some()
                || self.lex.possession(t).is_some()
                || self.contracted(t);
            class.is_some()
                && auxiliary
                && !matches!(class, Some(Upos::Sconj))
                && (class != Some(Upos::Cconj) || self.and(t))
                && self.r.negative(t).is_none()
                && self.lex.speech(t).is_none()
                && !self.lex.revokes(t)
                && !(class == Some(Upos::Adv) && self.lex.lexical(&t.key, HEDGE).is_some())
                && self.lex.lexical(&t.key, DISTRIBUTIVE).is_none()
                && self.lex.lexical(&t.key, INDIVIDUAL).is_none()
                && self.lex.numbers.alias(&t.key).is_none()
        })
    }

    fn words(&self, ts: &[Token]) -> Vec<Word> {
        let mut case = None;
        let mut out = vec![];
        for t in ts {
            match self.class(t) {
                Some(Upos::Adp) => case = Some(t.key.clone()),
                Some(Upos::Det | Upos::Part | Upos::Intj) => {}
                Some(Upos::Verb | Upos::Aux) => case = None,
                _ => out.push(Word {
                    token: t.clone(),
                    case: case.clone(),
                }),
            }
        }
        out
    }

    fn report(
        &self,
        sentence: &[Token],
        tally: &mut Tally,
        text: &str,
        mut speaking: bool,
    ) -> Option<()> {
        if !self.plain(sentence) {
            return None;
        }
        // Mark every coordination or punctuation boundary once.
        let mut chunks: Vec<&[Token]> = vec![];
        let mut start = 0;
        for i in 0..sentence.len() {
            let punctuated = i > start
                && self
                    .gap(&sentence[i - 1], &sentence[i])
                    .contains([',', ':']);
            if punctuated {
                chunks.push(&sentence[start..i]);
                start = i;
            }
            if self.and(&sentence[i]) {
                if i > start {
                    chunks.push(&sentence[start..i]);
                }
                start = i + 1;
            }
        }
        if start < sentence.len() {
            chunks.push(&sentence[start..]);
        }
        let amounts = |c: &[Token]| c.iter().filter(|t| t.digit).count();
        // "Sorry, typo, 52 lemons." An unread aside before a later report.
        if !tally.claims.is_empty()
            && amounts(chunks[0]) == 0
            && self.class(&chunks[0][0]) != Some(Upos::Adp)
        {
            return None;
        }
        for (i, c) in chunks.iter().enumerate() {
            let adjunct = self.class(&c[0]) == Some(Upos::Adp);
            if amounts(c) == 0 && (i > 0 || !adjunct && self.mentions_group(c)) {
                tally.unread = true;
            }
            if amounts(c) > 1 {
                return None;
            }
        }
        let proposals = Grounding::arguments(
            &tokenize(sentence[0].span.turn, text)
                .into_iter()
                .filter(|t| {
                    t.span.start >= sentence[0].span.start
                        && t.span.end <= sentence[sentence.len() - 1].span.end
                })
                .collect::<Vec<_>>(),
            self.r,
            self.lex,
        );
        // "Old paperbacks: 9 in the shed" names the item once.
        let heading = chunks.get(1).and_then(|next| {
            let last = chunks[0].last()?;
            (amounts(chunks[0]) == 0
                && self.gap(last, &next[0]).contains(':')
                && self.class(last) == Some(Upos::Noun)
                && last.key.strip_suffix('s').is_some_and(|one| {
                    self.lex.noun(one).is_some() && self.r.units(last, &[one]).selected.is_some()
                }))
            .then(|| last.clone())
        });
        let mut read = 0;
        let stated = || chunks.iter().filter(|c| amounts(c) == 1);
        let listed = stated().count() > 1 && stated().all(|c| !c.iter().any(|t| self.verbal(t)));
        speaking &= tally
            .claims
            .last()
            .is_none_or(|c| c.dropped || c.subject.iter().all(|t| self.speaker(t)));
        for (i, c) in chunks.iter().enumerate() {
            if amounts(c) == 0 {
                speaking &= self.speaks(c);
            } else {
                // A leading case phrase belongs to the clause it opens.
                let lead = if i == 1
                    && amounts(chunks[0]) == 0
                    && self.class(&chunks[0][0]) == Some(Upos::Adp)
                {
                    chunks[0]
                } else {
                    &[]
                };
                let last = tally.claims.last();
                let continues =
                    read == 0 && i == 0 && last.is_some_and(|p| self.continues(p, &sentence[0], c));
                let shape = Shape {
                    joined: read > 0,
                    listed,
                    speaking,
                    continues,
                    last,
                };
                let prior = last
                    .filter(|p| read > 0 || continues || heading.is_none() && self.parallel(p, c));
                let claim = self.claim(lead, c, prior, shape, heading.as_ref())?;
                // "Oops, it has 52" may correct or update any earlier claim.
                if !tally.claims.is_empty()
                    && matches!(&claim.subject[..], [t] if self.refers_back(t))
                {
                    return None;
                }
                let at = claim.amount;
                let votes = proposals
                    .iter()
                    .find(|(s, _)| *s == at)
                    .map_or(0, |(_, g)| g.votes(claim.head));
                tally.claims.push(Claim { votes, ..claim });
                read += 1;
            }
        }
        (tally.claims.len() <= MAX_CLAIMS).then_some(())
    }

    fn speaker(&self, t: &Token) -> bool {
        self.role(t, Role::Speaker) || self.role(t, Role::Group)
    }

    /// A past form that cannot be an instruction, unlike "put".
    fn finished(&self, t: &Token) -> bool {
        self.class(t) == Some(Upos::Verb)
            && self
                .lex
                .forms
                .past(t, self.r)
                .is_some_and(|(root, _, _)| root != t.key)
    }

    /// No clause names a subject other than the speaker.
    fn speaks(&self, ts: &[Token]) -> bool {
        !ts.iter().any(|t| self.verbal(t))
            || ts
                .iter()
                .find(|t| !self.and(t) && !matches!(self.class(t), Some(Upos::Adv | Upos::Intj)))
                .is_none_or(|t| self.speaker(t) || self.finished(t))
    }

    /// An event of its own, not a state, a holding or a placement.
    fn happened(&self, v: &Token) -> bool {
        self.class(v) == Some(Upos::Verb)
            && self.lex.copula(v).is_none()
            && self.lex.possession(v).is_none()
            && self.lex.sense(v, &[PLACEMENT, CONTENTS]).is_none()
    }

    /// "Then 18 white ones" and "and 6 for the table" repeat an event.
    fn continues(&self, prior: &Claim, first: &Token, ts: &[Token]) -> bool {
        (self.and(first) || self.lex.lexical(&first.key, SEQUEL).is_some())
            && prior.verb.as_ref().is_some_and(|v| self.happened(v))
            && !ts
                .iter()
                .any(|t| self.verbal(t) || self.r.cues.locus(&t.key).is_some())
    }

    /// An undetermined noun or an indefinite may be another group.
    fn mentions_group(&self, ts: &[Token]) -> bool {
        ts.iter().any(|t| {
            self.class(t) == Some(Upos::Det) && !self.r.cues.definite.contains_key(&t.key)
                || self.r.indefinite(t).is_some()
        })
    }

    /// A new sentence may omit the item only in the same form, as in
    /// "4 in the bowl. 9 in the fridge." or "Also 9 on the shelf."
    fn parallel(&self, prior: &Claim, ts: &[Token]) -> bool {
        !ts.iter().any(|t| self.class(t) == Some(Upos::Verb))
            && (ts
                .iter()
                .any(|t| self.lex.lexical(&t.key, ADDITIVE).is_some())
                || self
                    .words(ts)
                    .iter()
                    .any(|w| w.case.is_some() && prior.details.iter().any(|d| d.case == w.case)))
    }

    fn claim(
        &self,
        lead: &[Token],
        ts: &[Token],
        prior: Option<&Claim>,
        shape: Shape<'_>,
        heading: Option<&Token>,
    ) -> Option<Claim> {
        let joined = shape.joined;
        let source = Span {
            end: ts.last()?.span.end,
            ..ts.first()?.span
        };
        let ts: Vec<Token> = ts
            .iter()
            .enumerate()
            .filter(|(i, t)| {
                t.digit
                    || self.lex.lexical(&t.key, ADDITIVE).is_none()
                        && (*i > 0 || self.lex.lexical(&t.key, SEQUEL).is_none())
            })
            .map(|(_, t)| t)
            .cloned()
            .collect();
        let ts = &ts[..];
        if ts
            .iter()
            .any(|t| self.r.cues.nominal_uses.relative_case(&t.key))
        {
            return None;
        }
        let at = ts.iter().position(|t| t.digit)?;
        let (before, after) = (&ts[..at], &ts[at + 1..]);
        let value = ts[at].key.parse::<u64>().ok().filter(|n| *n > 0)?;
        // An approximate, ordinal, definite or case-marked amount is not
        // the size of a newly reported group.
        let exact = before
            .iter()
            .rev()
            .take_while(|t| self.lex.lexical(&t.key, EXACT).is_some())
            .count();
        let before = &before[..before.len() - exact];
        // "The top shelf has 6 jars, the middle shelf 17."
        let gapped = joined
            && before.last().is_some_and(|t| self.nominal(t))
            && !before.iter().any(|t| self.verbal(t))
            && self.class(&before[0]) != Some(Upos::Adp)
            && prior.is_some_and(|p| p.subject.iter().any(|t| self.nominal(t)));
        if let Some(t) = before.last()
            && !gapped
            && !self.verbal(t)
            && self.r.indefinite(t).is_none()
            && !(self.r.cues.nominal_uses.particle(&t.key)
                && before.len() > 1
                && self.class(&before[before.len() - 2]) == Some(Upos::Verb))
        {
            return None;
        }
        if after
            .first()
            .is_some_and(|t| self.r.cues.partitive(&t.key).is_some())
        {
            return None;
        }
        // Longest nominal run. Its head is the last noun, or a stand-in.
        let run = after.iter().take_while(|t| self.nominal(t)).count();
        let stand_in = |t: &Token| self.r.cues.nominal_uses.stand_in.contains_key(&t.key);
        let noun = after[..run]
            .iter()
            .rposition(|t| stand_in(t) || matches!(self.class(t), Some(Upos::Noun | Upos::Propn)));
        let omits = |t: &Token| {
            self.lex.adjective(&t.key) && (heading.is_some() || joined && prior.is_some())
        };
        let (head, inherited, modifiers, mut rest) = match noun {
            Some(i) if i > 2 => return None,
            // "12 shirts and 2 extra", "27 green marbles, 15 clear".
            Some(i) if !stand_in(&after[i]) && !(i == 0 && run == 1 && omits(&after[0])) => (
                (after[i].span, after[i].key.clone()),
                false,
                after[..i].to_vec(),
                &after[i + 1..],
            ),
            found => {
                let named = heading.map(|h| (h.span, h.key.clone())).or_else(|| {
                    // "I bought 4 more."
                    let more = after[..run].iter().any(|t| !self.modifier(t));
                    prior
                        .or(shape.last.filter(|_| more))
                        .map(|p| (p.head, p.head_key.clone()))
                })?;
                let found = found.filter(|&i| stand_in(&after[i]));
                let n = found.unwrap_or(run);
                let skip = found.map_or(run, |i| i + 1);
                (named, true, after[..n].to_vec(), &after[skip..])
            }
        };
        let mut modifiers = modifiers;
        let mut of_what = None;
        // "16 cans of soup": the complement describes the item.
        if !inherited
            && let [of, tail @ ..] = rest
            && self.r.cues.partitive(&of.key).is_some()
        {
            let n = tail.iter().take_while(|t| self.nominal(t)).count();
            if n == 0 {
                return None;
            }
            modifiers.extend_from_slice(&tail[..n]);
            of_what = tail[..n].last().cloned();
            rest = &tail[n..];
        }
        // "4 more" is a new group only at a place of its own.
        let further = modifiers.iter().any(|t| !self.modifier(t))
            && !rest
                .iter()
                .chain(lead)
                .any(|t| self.r.cues.locus(&t.key).is_some());
        let verbal = |t: &&Token| self.verbal(t);
        let lexical = ts
            .iter()
            .filter(|t| self.class(t) == Some(Upos::Verb) && self.lex.possession(t).is_none())
            .count();
        if lexical > 1 {
            return None;
        }
        let mut details = vec![];
        let mut held = false;
        let mut dropped = false;
        let (subject, verb) = if gapped {
            let p = prior?;
            held = p.held;
            (self.subject(before), p.verb.clone())
        } else if let Some(v) = before.iter().rposition(|t| verbal(&t)) {
            // "There are 9 stacked in the garage" describes the 9.
            if rest.iter().any(|t| verbal(&t)) && self.lex.copula(&before[v]).is_none() {
                return None;
            }
            let first = before.iter().position(|t| verbal(&t))?;
            // "Used to be", "have to buy" and "know there are" do not
            // simply assert the last verb.
            if before[first..v].iter().any(|t| {
                self.class(t) == Some(Upos::Verb) && self.lex.possession(t).is_none()
                    || self.role(t, Role::InfinitiveMarker)
            }) {
                return None;
            }
            let front = &before[..first];
            let subject = match front {
                _ if front.iter().all(|t| self.class(t) == Some(Upos::Adv)) => match prior {
                    Some(p) => {
                        dropped = p.dropped;
                        p.subject.clone()
                    }
                    None if shape.speaking && first == v && self.finished(&before[v]) => {
                        dropped = true;
                        vec![]
                    }
                    None => return None,
                },
                _ => {
                    // "On Monday Dee" and "this morning I".
                    let last = front
                        .iter()
                        .rposition(|t| self.class(t) != Some(Upos::Adv))?;
                    let named = front[last].titlecase && last > 0;
                    if self.class(&front[last]) == Some(Upos::Pron) || named {
                        details.extend(self.words(&front[..last]));
                        vec![front[last].clone()]
                    } else if self.class(&front[0]) == Some(Upos::Adp) {
                        // "In the red box are 5 pins."
                        self.lex.copula(&before[v])?;
                        details.extend(self.words(front));
                        vec![]
                    } else {
                        self.subject(front)
                    }
                }
            };
            let auxiliary = before[first..v]
                .iter()
                .any(|t| self.contracted(t) && t.key == "ve" || self.lex.possession(t).is_some());
            held = auxiliary && self.lex.acquisition(&before[v]).is_some();
            (subject, Some(before[v].clone()))
        } else if let Some(v) = rest.iter().position(|t| verbal(&t)) {
            details.extend(self.words(before));
            let rest_before = &rest[..v];
            details.extend(self.words(rest_before));
            let last = rest.iter().rposition(|t| verbal(&t))?;
            let verb = rest[last].clone();
            let listed = prior.filter(|p| {
                joined
                    && (self.role(&verb, Role::Participle)
                        || verb.key.ends_with("ing") && self.lex.forms.acts(&verb.key))
                    && p.verb.as_ref().is_none_or(|v| self.lex.copula(v).is_some())
            });
            rest = &rest[last + 1..];
            match listed {
                Some(p) => (p.subject.clone(), p.verb.clone()),
                // "11 I gave to my sister"
                None => {
                    let who = rest_before
                        .last()
                        .filter(|t| self.class(t) == Some(Upos::Pron) || t.titlecase);
                    (who.into_iter().cloned().collect(), Some(verb))
                }
            }
        } else {
            match prior {
                Some(p) if joined || inherited || shape.continues => {
                    held = p.held;
                    dropped = p.dropped;
                    (p.subject.clone(), p.verb.clone())
                }
                _ => (vec![], None),
            }
        };
        details.extend(self.words(lead));
        details.extend(self.words(rest));
        // "8 clips a pack" is a rate. A list needs a place for each group.
        let rate = rest.windows(2).any(|w| {
            self.r.article(&w[1])
                && self.r.indefinite(&w[1]).is_some()
                && !matches!(self.class(&w[0]), Some(Upos::Adp))
        }) || rest.first().is_some_and(|t| self.r.indefinite(t).is_some());
        if rate
            || verb.is_none()
                && !(shape.listed && !inherited)
                && !details.iter().any(|w| {
                    w.case
                        .as_ref()
                        .is_some_and(|c| self.r.cues.locus(c).is_some())
                })
        {
            return None;
        }
        // "I spotted 29 more" adds to what the same subject did before.
        let again = shape.last.is_some_and(|p| {
            verb.as_ref().is_some_and(|v| {
                self.happened(v) && p.verb.as_ref().is_some_and(|w| w.key == v.key)
            }) && p.dropped == dropped
                && p.subject
                    .iter()
                    .map(|t| &t.key)
                    .eq(subject.iter().map(|t| &t.key))
        });
        if further {
            if !again {
                return None;
            }
            modifiers.retain(|t| self.modifier(t));
        }
        Some(Claim {
            dropped,
            added: again && (further || shape.continues),
            of: of_what,
            amount: ts[at].span,
            value,
            head: head.0,
            head_key: head.1,
            inherited,
            joined,
            votes: 0,
            source,
            modifiers,
            owned: subject.iter().any(|t| self.nominal(t)),
            subject,
            verb,
            held,
            details,
        })
    }

    fn existential(&self, t: &Token) -> bool {
        self.r
            .cues
            .counted_subjects
            .keys()
            .any(|(subject, _)| *subject == t.key)
    }

    fn refers_back(&self, t: &Token) -> bool {
        self.class(t) == Some(Upos::Pron)
            && !self.possessive(t)
            && ![Role::Speaker, Role::Group, Role::Listener]
                .into_iter()
                .any(|role| self.role(t, role))
            && !self.existential(t)
    }

    fn subject(&self, ts: &[Token]) -> Vec<Token> {
        ts.iter()
            .filter(|t| self.nominal(t) || self.class(t) == Some(Upos::Pron))
            .cloned()
            .collect()
    }

    fn tense(&self, cop: &Token) -> Option<Ask> {
        if self.r.present(cop).is_some() {
            return Some(Ask::State);
        }
        (self.r.cues.agreement(&cop.key) == Some("past")
            || self
                .r
                .cues
                .nominal_uses
                .past
                .values()
                .any(|forms| forms.contains_key(&cop.key)))
        .then_some(Ask::Past)
    }

    fn total(&self, ts: &[Token]) -> Option<(Span, usize)> {
        let last = ts.last()?;
        if let [.., a, b] = ts
            && self.lex.roles.whole(&format!("{} {}", a.key, b.key))
        {
            return Some((
                Span {
                    end: b.span.end,
                    ..a.span
                },
                2,
            ));
        }
        if self.lex.lexical(&last.key, TOTAL).is_some() {
            return Some((last.span, 1));
        }
        let [.., case, word] = ts else { return None };
        self.lex
            .lexical(&word.key, crate::predicates::WHOLE_AMOUNT)?;
        self.r
            .cues
            .nominal_uses
            .total_case
            .get(&(case.key.clone(), word.key.clone()))?;
        Some((
            Span {
                end: word.span.end,
                ..case.span
            },
            2,
        ))
    }

    fn question(&self, ts: &[Token]) -> Option<Question> {
        let mut body: Vec<Token>;
        let mut total = None;
        let mut clipped = false;
        let degree = ts.windows(2).position(|w| {
            self.r.cues.degrees.contains_key(&w[0].key)
                && self.lex.lexical(&w[1].key, QUANTITY).is_some()
        });
        if let Some(at) = degree {
            let front = &ts[..at];
            // "Lemons - how many again?"
            let topic = at > 0
                && front.iter().all(|t| self.nominal(t))
                && self.gap(&ts[at - 1], &ts[at]).contains(['-', ',', ':']);
            if !topic
                && !(at <= 2
                    && front.iter().all(|t| {
                        self.and(t)
                            || matches!(self.class(t), Some(Upos::Adv | Upos::Intj | Upos::Cconj))
                    }))
                && !self.request(front)
            {
                return None;
            }
            body = ts[at + 2..].to_vec();
            while body
                .last()
                .is_some_and(|t| self.lex.lexical(&t.key, AGAIN).is_some())
            {
                body.pop();
            }
            if topic {
                if !body.is_empty() {
                    return None;
                }
                body = front.to_vec();
            }
            // "How many of them are lemons?"
            if let [of, them, be, tail @ ..] = &body[..]
                && self.r.cues.partitive(&of.key).is_some()
                && self.refers_back(them)
                && self.lex.copula(be).is_some()
                && !tail.is_empty()
            {
                let named = tail.iter().all(|t| self.nominal(t));
                body = body[if named { 3 } else { 2 }..].to_vec();
            }
        } else {
            let (rest, sum, short) = self.clipped(ts)?;
            body = rest.to_vec();
            (total, clipped) = (sum, short);
        }
        let mut q = &body[..];
        if let Some((span, n)) = self.total(q) {
            total = Some(span);
            clipped = false;
            q = &q[..q.len() - n];
        }
        let that = q
            .last()
            .filter(|t| self.r.cues.nominal_uses.demonstratives.contains_key(&t.key));
        if q.iter().any(|t| {
            t.digit
                || self.r.negative(t).is_some()
                || self.contracted(t)
                || that != Some(t)
                    && matches!(self.class(t), None | Some(Upos::Cconj | Upos::Sconj))
                || self.lex.lexical(&t.key, DISTRIBUTIVE).is_some()
        }) {
            return None;
        }
        let run = q.iter().take_while(|t| self.nominal(t)).count();
        let (item, rest) = q.split_at(run);
        let stand_in = |t: &Token| self.r.cues.nominal_uses.stand_in.contains_key(&t.key);
        let (mut head, mut modifiers) = match item {
            [] => (None, vec![]),
            [mods @ .., h] if stand_in(h) => (None, mods.to_vec()),
            [mods @ .., h] => (Some(h.clone()), mods.to_vec()),
        };
        if !modifiers.iter().all(|t| self.modifier(t)) || head.iter().any(|t| !self.modifier(t)) {
            return None;
        }
        let mut rest = rest;
        if head.is_some()
            && let [of, tail @ ..] = rest
            && self.r.cues.partitive(&of.key).is_some()
        {
            let n = tail.iter().take_while(|t| self.nominal(t)).count();
            modifiers.extend_from_slice(&tail[..n]);
            rest = &tail[n..];
        }
        let (ask, rest) = match rest {
            [] => (Ask::Open, rest),
            [be, v, tail @ ..]
                if self.lex.copula(be).is_some() && self.class(v) == Some(Upos::Verb) =>
            {
                (Ask::Event(vec![], v.clone(), true), tail)
            }
            [v, tail @ ..]
                if self.class(v) == Some(Upos::Verb)
                    && self.lex.copula(v).is_none()
                    && self.lex.possession(v).is_none() =>
            {
                (Ask::Event(vec![], v.clone(), true), tail)
            }
            [cop, tail @ ..] if self.lex.copula(cop).is_some() => match tail {
                // "How many eggs is that altogether?"
                [that]
                    if total.is_some()
                        && self
                            .r
                            .cues
                            .nominal_uses
                            .demonstratives
                            .contains_key(&that.key) =>
                {
                    (Ask::Open, &tail[1..])
                }
                [ex, more @ ..] if self.existential(ex) => (self.tense(cop)?, more),
                _ => (self.tense(cop)?, tail),
            },
            [aux, tail @ ..]
                if self.role(aux, Role::PastAux) || self.role(aux, Role::PresentAux) =>
            {
                // "Have" is most often tagged as an auxiliary.
                let v = tail.iter().position(|t| {
                    self.class(t) == Some(Upos::Verb) || self.lex.possession(t).is_some()
                });
                // "Did I fold": a word that is usually a noun.
                let v = v.or_else(|| {
                    (self.class(tail.first()?) == Some(Upos::Pron)
                        && self.lex.forms.acts(&tail.get(1)?.key))
                    .then_some(1)
                })?;
                let subject = self.subject(&tail[..v]);
                if subject.is_empty() {
                    return None;
                }
                (
                    Ask::Event(subject, tail[v].clone(), self.role(aux, Role::PastAux)),
                    &tail[v + 1..],
                )
            }
            [case, ..] if self.class(case) == Some(Upos::Adp) => (Ask::Open, rest),
            _ => return None,
        };
        if degree.is_none() && !matches!(ask, Ask::Open) {
            return None;
        }
        // Every remaining word must describe a claim.
        if rest.iter().any(|t| {
            matches!(
                self.class(t),
                Some(Upos::Verb | Upos::Aux | Upos::Adv | Upos::Part)
            )
        }) || rest
            .first()
            .is_some_and(|t| self.class(t) != Some(Upos::Adp))
        {
            return None;
        }
        if head
            .as_ref()
            .is_some_and(|h| self.class(h) == Some(Upos::Adj))
        {
            modifiers.push(head.take()?);
        }
        Some(Question {
            clipped,
            head,
            modifiers,
            ask,
            details: self.words(rest),
            total,
        })
    }

    /// "Could you tell me" and "remind me".
    fn request(&self, ts: &[Token]) -> bool {
        ts.len() <= 6
            && ts.iter().all(|t| {
                !t.digit
                    && self.r.negative(t).is_none()
                    && match self.class(t) {
                        Some(Upos::Adv | Upos::Intj | Upos::Cconj | Upos::Aux | Upos::Pron) => true,
                        Some(Upos::Verb) => !self.finished(t),
                        _ => false,
                    }
            })
    }

    /// Questions without "how many": "the total number of cans",
    /// "and the lemons?". Returns the words left to describe a group.
    fn clipped<'t>(&self, mut ts: &'t [Token]) -> Option<(&'t [Token], Option<Span>, bool)> {
        while let [t, rest @ ..] = ts
            && (self.and(t) || self.lex.lexical(&t.key, EXACT).is_some())
        {
            ts = rest;
        }
        while let [rest @ .., t] = ts
            && (self.lex.lexical(&t.key, EXACT).is_some()
                || self.lex.lexical(&t.key, AGAIN).is_some())
        {
            ts = rest;
        }
        let mut asked = false;
        if let [what, next, rest @ ..] = ts
            && what.key == "what"
        {
            asked = self.lex.copula(next).is_some() || self.contracted(next) && next.key == "s";
            if !asked && self.class(next) != Some(Upos::Adp) {
                return None;
            }
            ts = rest;
        }
        let definite = |ts: &'t [Token]| match ts {
            [t, rest @ ..] if self.r.cues.definite.contains_key(&t.key) => rest,
            _ => ts,
        };
        ts = definite(ts);
        let mut total = None;
        let mut counted = false;
        if let [t, rest @ ..] = ts
            && !rest.is_empty()
            && self.lex.lexical(&t.key, WHOLE_AMOUNT).is_some()
        {
            total = Some(t.span);
            ts = rest;
        }
        if let [t, rest @ ..] = ts {
            let of = rest
                .first()
                .is_some_and(|t| self.r.cues.partitive(&t.key).is_some());
            let sum = self.lex.roles.names(&t.key, SUM);
            if of && (sum || self.lex.roles.names(&t.key, NUMBER_OF)) {
                counted = true;
                ts = definite(&rest[1..]);
                if sum {
                    total = Some(t.span);
                }
            } else if sum && rest.is_empty() {
                total = Some(t.span);
                ts = rest;
            }
        }
        (!(asked && total.is_none() && !counted) && (total.is_some() || !ts.is_empty()))
            .then_some((ts, total, total.is_none() && !counted))
    }

    fn placed(&self, c: &Claim) -> bool {
        c.verb.as_ref().is_some_and(|v| {
            self.lex.sense(v, &[PLACEMENT]).is_some()
                    // "Bo left 9 there", not "9 left on the bus".
                    || v.span.start < c.amount.start
                        && self.lex.sense(v, &[LEAVING]).is_some()
        })
    }
    fn holds(&self, c: &Claim) -> bool {
        c.held
            || c.verb.as_ref().is_some_and(|v| {
                self.lex.copula(v).is_none()
                    && (self.lex.possession(v).is_some()
                        || self.lex.sense(v, &[CONTENTS]).is_some())
            })
    }
    /// A present state. "Had" and "were" may no longer be true.
    fn state(&self, c: &Claim) -> bool {
        let Some(verb) = &c.verb else { return true };
        c.held
            || self.placed(c)
            || ((self.holds(c) || self.lex.copula(verb).is_some())
                && self.r.cues.agreement(&verb.key) != Some("past")
                && self
                    .r
                    .cues
                    .nominal_uses
                    .past
                    .values()
                    .all(|forms| !forms.contains_key(&verb.key)))
    }

    fn event(&self, c: &Claim, subject: &[Token], verb: &Token, past: bool) -> bool {
        // "How many do I have?" can ask about unowned groups in a list.
        let speaker =
            matches!(subject, [s] if self.role(s, Role::Speaker) || self.role(s, Role::Group));
        if speaker
            && self.lex.possession(verb).is_some()
            && c.verb.as_ref().is_none_or(|v| self.lex.copula(v).is_some())
            && (c.verb.is_some() || !c.details.is_empty())
            && self.state(c)
            && !c.owned
            && c.details.iter().all(|w| !w.token.titlecase)
        {
            return true;
        }
        // "My tank has 9" says that I have them.
        if speaker
            && self.lex.possession(verb).is_some()
            && self.holds(c)
            && self.state(c)
            && c.subject
                .first()
                .is_some_and(|t| self.role(t, Role::PossessiveFirst))
            && c.subject
                .last()
                .is_some_and(|t| self.lex.roles.container(&t.key).is_some())
        {
            return true;
        }
        let Some(own) = &c.verb else { return false };
        // To buy or find something is one way to get it.
        let gained = past
            && self.lex.acquisition(own).is_some()
            && self
                .lex
                .acquisition(verb)
                .is_some_and(|w| w.parent.is_none());
        let present = own.key.starts_with(&verb.key) && own.key.ends_with('s');
        let same = gained
            || own.key == verb.key
            || self.lex.forms.root(&own.key) == Some(&verb.key) && past != present
            || !past && present && own.key.len() == verb.key.len() + 1
            || past
                && self
                    .r
                    .cues
                    .nominal_uses
                    .past
                    .get(&verb.key)
                    .is_some_and(|forms| forms.contains_key(&own.key))
            || self
                .r
                .cues
                .arguments
                .verb(&own.key, &verb.key, true)
                .is_some()
            || self
                .lex
                .forms
                .past(own, self.r)
                .is_some_and(|(root, _, _)| root == verb.key)
            || (self.holds(c)
                && self.state(c)
                && (self.lex.possession(verb).is_some()
                    || self.lex.sense(verb, &[CONTENTS]).is_some()));
        same && if c.dropped {
            speaker
        } else {
            c.subject
                .iter()
                .map(|t| &t.key)
                .eq(subject.iter().map(|t| &t.key))
        }
    }

    /// The word and its case marker must both fit. A holder can answer
    /// for the place it is ("the red tin holds" and "in the red tin").
    fn described(&self, c: &Claim, w: &Word) -> bool {
        c.details
            .iter()
            .any(|d| d.token.key == w.token.key && d.case == w.case)
            || (self.holds(c)
                && c.subject.iter().any(|t| t.key == w.token.key)
                && w.case.as_ref().is_some_and(|k| {
                    // On a box is not in a box. A shelf has no inside.
                    self.lex.lexical(k, INTERIOR).is_some()
                        || self.r.cues.locus(k).is_some()
                            && c.subject
                                .last()
                                .is_some_and(|t| self.lex.roles.container(&t.key).is_none())
                }))
    }

    /// "The bowl" need not be the red bowl. A shorter description can
    /// choose between reported places, not identify the only one.
    fn shortened(&self, c: &Claim, q: &Question) -> bool {
        c.details.iter().any(|d| {
            d.case.is_some()
                && q.details.iter().any(|w| w.case == d.case)
                && !q.details.iter().any(|w| w.token.key == d.token.key)
        })
    }

    fn fits(&self, c: &Claim, q: &Question, alone: bool) -> bool {
        self.fits_item(c, q) && self.fits_rest(c, q, alone)
    }

    fn fits_item(&self, c: &Claim, q: &Question) -> bool {
        q.head.as_ref().is_none_or(|h| {
            self.same_item(&c.head_key, h)
                || c.of
                    .as_ref()
                    .is_some_and(|of| q.clipped && self.same_item(&of.key, h))
                || q.total.is_some() && self.belongs(&c.head_key, &h.key) == Belongs::Yes
        })
    }

    fn fits_rest(&self, c: &Claim, q: &Question, alone: bool) -> bool {
        q.modifiers
            .iter()
            .all(|m| c.modifiers.iter().any(|t| t.key == m.key))
            && q.details.iter().all(|w| self.described(c, w))
            && (!alone || !self.shortened(c, q))
            && match &q.ask {
                Ask::State => self.state(c),
                Ask::Past => {
                    self.placed(c)
                        || self.holds(c)
                        || c.verb.as_ref().is_none_or(|v| self.lex.copula(v).is_some())
                }
                Ask::Event(s, v, past) => self.event(c, s, v, *past),
                Ask::Open => true,
            }
    }

    /// One noun, singular or plural.
    fn alike(&self, a: &str, b: &str) -> bool {
        let b = self.roots(b);
        self.roots(a).iter().any(|r| b.contains(r))
    }

    /// The word at this span is the claim's item.
    fn names_item(&self, span: Span, turns: &[&str], c: &Claim) -> bool {
        tokenize(span.turn, turns[span.turn])
            .iter()
            .any(|t| t.span == span && self.same_item(&c.head_key, t))
    }

    fn roots(&self, word: &str) -> Vec<String> {
        let mut out: Vec<String> = self
            .lex
            .forms
            .noun_roots(word)
            .map(String::from)
            .chain([word.to_owned()])
            .collect();
        out.extend(word.strip_suffix("ies").map(|w| format!("{w}y")));
        out.extend(word.strip_suffix("es").map(String::from));
        out.extend(word.strip_suffix('s').map(String::from));
        out
    }

    /// Hens are birds. People are never compared.
    fn kind(&self, member: &str, kind: &str) -> bool {
        let kinds = self.roots(kind);
        self.roots(member)
            .iter()
            .any(|m| kinds.iter().any(|k| self.lex.roles.kind(m, k)))
    }

    /// What people said, then the dictionary, then the learned judge.
    fn belongs(&self, member: &str, kind: &str) -> Belongs {
        // Women and teachers are both people, and may be the same ones.
        if self.roots(kind).iter().any(|k| k == "person" || k == "people") {
            return if self.kind(member, kind) { Belongs::Yes } else { Belongs::Unsure };
        }
        self.lex.judge.belongs(
            &self.roots(member),
            &self.roots(kind),
            self.kind(member, kind),
        )
    }

    /// Do two descriptions name different groups? They must differ in the
    /// same respect: holder, place or kind. "5 red pins" and "4 pins in
    /// the box" may well overlap.
    fn separate(&self, a: &Claim, b: &Claim) -> bool {
        if b.added || a.added {
            return true;
        }
        let keys = |v: Vec<&Token>| v.iter().map(|t| t.key.clone()).collect::<BTreeSet<_>>();
        let differ = |x: &BTreeSet<String>, y: &BTreeSet<String>| {
            !x.is_empty() && !y.is_empty() && !x.is_subset(y) && !y.is_subset(x)
        };
        let places = [a, b].map(|c| keys(c.details.iter().map(|w| &w.token).collect()));
        let located = [a, b].map(|c| {
            c.details.iter().any(|w| {
                w.case
                    .as_ref()
                    .is_some_and(|k| self.r.cues.locus(k).is_some())
            })
        });
        let alike = located == [true, true]
            || a.details
                .iter()
                .any(|x| x.case.is_some() && b.details.iter().any(|y| y.case == x.case));
        let [x, y] =
            [a, b].map(|c| keys(c.subject.iter().filter(|t| !self.existential(t)).collect()));
        let [m, n] = [a, b].map(|c| keys(c.modifiers.iter().collect()));
        alike && differ(&places[0], &places[1])
            || differ(&x, &y)
            || places[0] == places[1] && x == y && differ(&m, &n)
    }
}

/// What a total of a kind does not count.
#[derive(Default)]
struct Rest {
    unsure: Vec<usize>,
    left: Vec<usize>,
}

impl Tally {
    /// Add the claims of a complete report. None suspends the old ones.
    fn observe(
        mut self,
        reader: &Reader<'_>,
        sentences: &[Vec<Token>],
        text: &str,
        mut speaking: bool,
    ) -> Option<Self> {
        self.selected.clear();
        self.excluded.clear();
        self.decided.clear();
        for s in sentences {
            if s.iter().any(|t| t.digit) {
                reader.report(s, &mut self, text, speaking)?;
            } else if reader.plain(s)
                && (self.claims.is_empty()
                    || !s.iter().any(|t| {
                        matches!(
                            reader.class(t),
                            Some(Upos::Verb | Upos::Aux | Upos::Pron) | None
                        )
                    }))
            {
                self.unread |= reader.mentions_group(s);
            } else {
                return None;
            }
            speaking &= reader.speaks(s);
        }
        (!self.claims.is_empty()).then_some(self)
    }

    fn ask(&mut self, reader: &Reader<'_>, mut q: Question, turns: &[&str]) -> Option<Reply> {
        self.selected.clear();
        self.excluded.clear();
        self.decided.clear();
        let named = |q: &Question, c: &Claim| {
            q.head
                .as_ref()
                .is_some_and(|h| reader.same_item(&c.head_key, h))
        };
        // "Pieces of fruit" are fruit, unless pieces were reported.
        if let Some(h) = &q.head
            && let [kind] = &q.modifiers[..]
            && reader
                .roots(&h.key)
                .iter()
                .any(|w| reader.lex.roles.names(w, INSTANCE))
            && !self.claims.iter().any(|c| named(&q, c))
        {
            q.head = Some(kind.clone());
            q.modifiers.clear();
        }
        if let Some(h) = &q.head {
            let members = self
                .claims
                .iter()
                .filter(|c| reader.belongs(&c.head_key, &h.key) == Belongs::Yes)
                .count();
            let exact = self.claims.iter().any(|c| named(&q, c));
            // Priya's cookies are not my brownies, though brownies are cookies.
            if exact
                && self
                    .claims
                    .iter()
                    .any(|c| reader.kind(&c.head_key, &h.key) && reader.fits_rest(c, &q, false))
            {
                return None;
            }
            if members > 0 && !exact && q.total.is_none() {
                q.total = Some(h.span);
            }
        }
        if self.doubt
            && (q.total.is_some()
                || !matches!(&q.ask, Ask::Event(_, v, _) if reader.lex.possession(v).is_none()))
        {
            return None;
        }
        let q = &q;
        let current = matches!(q.ask, Ask::State)
            || matches!(&q.ask, Ask::Event(_, v, _) if reader.lex.possession(v).is_some());
        // An event reported after a state may have changed that state.
        if (current || matches!(q.ask, Ask::Open))
            && self
                .claims
                .iter()
                .skip_while(|c| !reader.state(c))
                .any(|c| !reader.state(c))
        {
            return None;
        }
        if q.head.is_none()
            && q.details.is_empty()
            && q.modifiers.is_empty()
            && self
                .claims
                .iter()
                .any(|c| c.head_key != self.claims[0].head_key)
        {
            return None;
        }
        if q.total.is_some() {
            return self.add(reader, q, turns);
        }
        let fits: Vec<bool> = self
            .claims
            .iter()
            .map(|c| reader.fits(c, q, self.claims.len() == 1))
            .collect();
        // Modifiers of an omitted noun are unknown. "4 red pins and 5 in
        // the box" does not say the 5 are not red.
        if !q.modifiers.is_empty()
            && q.details.is_empty()
            && self
                .claims
                .iter()
                .any(|c| c.inherited && c.modifiers.is_empty())
        {
            return None;
        }
        // "8 extra pieces" does not answer for all the pieces.
        let partial = |c: &Claim| {
            q.head.is_some()
                && q.details.is_empty()
                && c.modifiers
                    .iter()
                    .filter(|t| !(q.clipped && c.of.as_ref().is_some_and(|of| of.key == t.key)))
                    .any(|t| !q.modifiers.iter().any(|m| m.key == t.key))
        };
        if self
            .claims
            .iter()
            .zip(&fits)
            .any(|(c, &fit)| fit && partial(c))
        {
            return None;
        }
        let review = adjudication::bounded_with_evidence(
            &[Binding {
                alternatives: self
                    .claims
                    .iter()
                    .enumerate()
                    .map(|(i, c)| Hypothesis {
                        reader: Specialist::Structure,
                        interpretation: i,
                        lineage: 0,
                        citations: vec![c.amount, c.head, c.source],
                        confidence: None,
                    })
                    .collect(),
            }],
            &(0..self.claims.len())
                .map(|i| Branch {
                    inputs: vec![(0, i)],
                })
                .collect::<Vec<_>>(),
            adjudication::Limits {
                proposals: MAX_CLAIMS,
                nodes: 2 * MAX_CLAIMS,
                requests: 1,
            },
            |b| {
                let i = b.inputs[0].1;
                fits[i].then_some(i).ok_or(0)
            },
            |at, _| {
                let evidence: Vec<_> = q
                    .details
                    .iter()
                    .map(|w| w.token.span)
                    .chain(q.modifiers.iter().chain(&q.head).map(|t| t.span))
                    .chain(match &q.ask {
                        Ask::Event(_, verb, _) => Some(verb.span),
                        _ => None,
                    })
                    .collect();
                (!evidence.is_empty()).then(|| Revision {
                    at,
                    admissible: (0..fits.len()).filter(|&i| fits[i]).collect(),
                    evidence,
                })
            },
            |_, change| {
                change.evidence.iter().all(|s| s.text(turns).is_some())
                    && (0..fits.len()).all(|i| change.admissible.contains(&i) == fits[i])
            },
        );
        self.checked = review.evaluations;
        let i = review.accepted?;
        if fits.iter().filter(|x| **x).count() != 1 {
            return None;
        }
        // "4 in the shed and 1 spare": the spare may be there too.
        let c = &self.claims[i];
        if !q.details.is_empty()
            && self.claims.iter().enumerate().any(|(j, d)| {
                j > i
                    && d.details.is_empty()
                    && (q.head.is_none() || d.head_key == c.head_key)
                    && d.subject == c.subject
            })
        {
            return None;
        }
        // A later sentence about the item must describe another group.
        let c = &self.claims[i];
        if self.claims[i + 1..]
            .iter()
            .skip_while(|d| d.joined)
            .any(|d| d.head_key == c.head_key && !reader.separate(c, d))
        {
            return None;
        }
        self.selected = vec![i];
        self.excluded = (0..fits.len()).filter(|&k| k != i).collect();
        self.part(i, turns)
    }

    fn part(&self, i: usize, turns: &[&str]) -> Option<Reply> {
        let c = &self.claims[i];
        Some(Reply::new(
            Kind::Answer,
            format!(
                "From your report, that's {} {}. I used \"{}\" in turn {}.",
                c.value,
                c.head.text(turns)?,
                c.source.text(turns)?,
                c.amount.turn + 1
            ),
        ))
    }

    fn add(&mut self, reader: &Reader<'_>, q: &Question, turns: &[&str]) -> Option<Reply> {
        if self.unread || !q.details.is_empty() {
            return None;
        }
        let named = |c: &Claim| {
            q.head
                .as_ref()
                .is_none_or(|h| reader.same_item(&c.head_key, h))
        };
        let place = |c: &Claim| match &q.head {
            Some(h) => reader.belongs(&c.head_key, &h.key),
            None => Belongs::No,
        };
        // A question that names a reported item is about that item. Only the
        // dictionary can make it a kind.
        let by_kind = if self.claims.iter().any(named) {
            let h = q.head.as_ref();
            h.is_some_and(|h| self.claims.iter().any(|c| reader.kind(&c.head_key, &h.key)))
        } else {
            self.claims.iter().any(|c| place(c) == Belongs::Yes)
        };
        let mut about = vec![];
        let mut rest = Rest::default();
        for (i, c) in self.claims.iter().enumerate() {
            match place(c) {
                _ if named(c) => about.push(i),
                Belongs::Yes if by_kind => about.push(i),
                _ if !by_kind || !reader.fits_rest(c, q, false) => {}
                Belongs::Unsure => rest.unsure.push(i),
                _ => rest.left.push(i),
            }
        }
        if !about
            .iter()
            .all(|&i| reader.fits(&self.claims[i], q, false))
        {
            return None;
        }
        let open = matches!(q.ask, Ask::Open);
        let label = q.head.as_ref().filter(|_| by_kind).map(|h| h.span);
        self.sum_as(reader, about, by_kind, open, label, &rest, turns)
    }

    fn sum(
        &mut self,
        reader: &Reader<'_>,
        about: Vec<usize>,
        by_kind: bool,
        turns: &[&str],
    ) -> Option<Reply> {
        if self.unread {
            return None;
        }
        self.sum_as(reader, about, by_kind, true, None, &Rest::default(), turns)
    }

    fn sum_as(
        &mut self,
        reader: &Reader<'_>,
        about: Vec<usize>,
        by_kind: bool,
        open: bool,
        label: Option<Span>,
        rest: &Rest,
        turns: &[&str],
    ) -> Option<Reply> {
        let first = &self.claims[*about.first()?];
        let mut value = 0u64;
        for (k, &i) in about.iter().enumerate() {
            let c = &self.claims[i];
            let alike = c.verb.as_ref().map(|v| &v.key) == first.verb.as_ref().map(|v| &v.key)
                || (reader.state(c)
                    && reader.state(first)
                    && reader.placed(c) == reader.placed(first));
            let who = !open
                || reader.state(c)
                || c.subject
                    .iter()
                    .map(|t| &t.key)
                    .eq(first.subject.iter().map(|t| &t.key));
            // "Had 9 on Monday and 4 on Friday" can be the same group.
            let lapsed = !reader.state(c)
                && (reader.holds(c)
                    || c.verb
                        .as_ref()
                        .is_some_and(|v| reader.lex.copula(v).is_some()));
            if lapsed || !alike || !who {
                return None;
            }
            // "1 lemon and 4 lemons" name one item.
            let same =
                |a: &str, b: &str| reader.roots(a).iter().any(|r| reader.roots(b).contains(r));
            // "7 hens and 3 ducks" are listed as different birds.
            let distinct = |j: usize| {
                let d = &self.claims[j];
                (by_kind || label.is_none())
                    && !same(&c.head_key, &d.head_key)
                    && !reader.kind(&c.head_key, &d.head_key)
                    && !reader.kind(&d.head_key, &c.head_key)
                    && self.claims[j + 1..=i].iter().all(|c| c.joined)
            };
            if about[..k]
                .iter()
                .any(|&j| !distinct(j) && !reader.separate(c, &self.claims[j]))
            {
                return None;
            }
            value = value.checked_add(c.value)?;
        }
        if about.len() < 2 && !(by_kind && label.is_some()) {
            return None;
        }
        let list = |v: Vec<String>| {
            let (last, rest) = v.split_last()?;
            Some(if rest.is_empty() {
                last.clone()
            } else {
                format!("{} and {last}", rest.join(", "))
            })
        };
        let listed = |v: &[usize]| {
            list(
                v.iter()
                    .map(|&i| {
                        let c = &self.claims[i];
                        Some(format!("{} {}", c.value, c.head.text(turns)?))
                    })
                    .collect::<Option<_>>()?,
            )
        };
        let mut notes = String::new();
        if !rest.unsure.is_empty() {
            let more = rest
                .unsure
                .iter()
                .try_fold(value, |n, &i| n.checked_add(self.claims[i].value))?;
            notes += &format!(
                " I'm not sure about the {}. With them it's {more}. Should they count?",
                listed(&rest.unsure)?
            );
        }
        if !rest.left.is_empty() {
            notes += &format!(" I left out {}.", listed(&rest.left)?);
        }
        let mut used: Vec<_> = about
            .iter()
            .map(|&i| self.claims[i].amount.turn + 1)
            .collect();
        used.dedup();
        let turn = format!(
            "turn{} {}",
            if used.len() > 1 { "s" } else { "" },
            list(used.iter().map(ToString::to_string).collect())?
        );
        let reply = Reply::new(
            Kind::Answer,
            match label {
                // Name what was counted. The person may not agree.
                Some(h) if about.len() == 1 => format!(
                    "From your report, that's {value} {}. I counted {} from {turn}.{notes}",
                    h.text(turns)?,
                    listed(&about)?
                ),
                Some(h) => format!(
                    "If those groups are separate, that comes to {value} {}. I added {} from {turn}.{notes}",
                    h.text(turns)?,
                    listed(&about)?
                ),
                None => {
                    let mut heads: Vec<String> = vec![];
                    for &i in &about {
                        let c = &self.claims[i];
                        if !about
                            .iter()
                            .any(|&j| j < i && self.claims[j].head_key == c.head_key)
                        {
                            heads.push(c.head.text(turns)?.to_string());
                        }
                    }
                    let amounts = about.iter().map(|&i| self.claims[i].value.to_string());
                    format!(
                        "If those groups are separate, that comes to {value} {}. I added {} from {turn}.",
                        list(heads)?,
                        list(amounts.collect())?
                    )
                }
            },
        );
        self.checked = about.len();
        self.selected = about;
        Some(reply)
    }

    /// Read a turn. Returns the claims that remain usable and a reply when
    /// this reader can give one. The caller decides whether to use it.
    pub(crate) fn step(
        previous: Option<Self>,
        turns: &[&str],
        r: &Resources,
        lex: &Predicates,
    ) -> (Option<Self>, Option<Reply>) {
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
        let marked = text.trim_end().ends_with('?');
        let Some(words) = reader.tokens(turn, text) else {
            return (None, None);
        };
        let mut sentences: Vec<Vec<Token>> = vec![vec![]];
        for (i, t) in words.iter().enumerate() {
            if i > 0 && reader.gap(&words[i - 1], t).contains(['.', '!', '?', ';']) {
                sentences.push(vec![]);
            }
            sentences.last_mut().unwrap().push(t.clone());
        }
        reader.weigh(&words);
        reader.describe(&words);
        reader.particles = (0..=turn)
            .flat_map(|n| {
                let ts = tokenize(n, turns[n]);
                (0..ts.len().saturating_sub(1))
                    .map(|i| {
                        let after = ts[i + 1..]
                            .iter()
                            .take_while(|t| t.word)
                            .map(|t| t.key.clone())
                            .take(6)
                            .collect();
                        (ts[i].span, after)
                    })
                    .collect::<Vec<_>>()
            })
            .collect();
        let reader = reader;
        let asks = marked
            || sentences.last().is_some_and(|s| {
                s.windows(2).take(2).any(|w| {
                    r.cues.degrees.contains_key(&w[0].key)
                        && lex.lexical(&w[1].key, QUANTITY).is_some()
                })
            });
        let question = if asks { sentences.pop() } else { None };
        let mut state = previous;
        if !sentences.is_empty() && !sentences[0].is_empty() {
            // "Bo came over." / "Baked 9 cakes." Whose cakes?
            let speaking = state.is_some()
                || turn == 0
                || turns[turn - 1].trim_end().ends_with('?')
                || reader.speaks(&tokenize(turn - 1, turns[turn - 1]));
            state = state
                .unwrap_or_default()
                .observe(&reader, &sentences, text, speaking);
        }
        let Some(tally) = &mut state else {
            return (None, None);
        };
        let reply = match question {
            Some(words) => match reader
                .question(&words)
                .map(|q| tally.ask(&reader, q, turns))
            {
                Some(Some(reply)) => Some(reply),
                // Not a known form. Let each word rule claims out.
                _ if let Some(reply) = tally.choose(&reader, &words, turns) => Some(reply),
                Some(None) => {
                    tally.doubt |= reader.unsettles(&words, &tally.claims);
                    None
                }
                // An unread question may report another change.
                None if words.iter().enumerate().any(|(i, t)| {
                    // "The three days" refers back.
                    t.digit
                        && !i
                            .checked_sub(1)
                            .is_some_and(|k| r.cues.definite.contains_key(&words[k].key))
                        || matches!(reader.class(t), Some(Upos::Sconj))
                        || lex.forms.past(t, r).is_some()
                        || reader.class(t) == Some(Upos::Verb) && !reader.role(t, Role::Infinitive)
                }) =>
                {
                    return (None, None);
                }
                None => {
                    tally.doubt |= reader.unsettles(&words, &tally.claims);
                    None
                }
            },
            None => Some(Reply::new(
                Kind::Observe,
                "I'll keep each amount with its own description.",
            )),
        };
        let reply = reply.map(|mut r| {
            r.tally = Some(tally.clone());
            r
        });
        (state, reply)
    }

    pub(crate) fn json(&self, s: fn(Span) -> String) -> String {
        let rows = self
            .claims
            .iter()
            .map(|c| {
                let list = |v: Vec<Span>| v.into_iter().map(s).collect::<Vec<_>>().join(",");
                format!(
                    r#"{{"amount":{},"value":{},"item":{},"inherited":{},"votes":{},"subject":[{}],"verb":{},"details":[{}],"source":{}}}"#,
                    s(c.amount),
                    c.value,
                    s(c.head),
                    c.inherited,
                    c.votes,
                    list(c.subject.iter().map(|t| t.span).collect()),
                    c.verb.as_ref().map_or("null".into(), |v| s(v.span)),
                    list(c.details.iter().map(|w| w.token.span).collect()),
                    s(c.source)
                )
            })
            .collect::<Vec<_>>()
            .join(",");
        format!(
            r#","tally":{{"claims":[{rows}],"unread":{},"selected":{:?},"excluded":{:?},"checked":{},"decided":[{}]}}"#,
            self.unread,
            self.selected,
            self.excluded,
            self.checked,
            self.decided
                .iter()
                .map(|(w, k)| format!(r#"{{"word":{},"keeps":{k:?}}}"#, s(*w)))
                .collect::<Vec<_>>()
                .join(",")
        )
    }
}
