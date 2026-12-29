//! Ordered, source-addressed spellings. Equality of a lexical key never
//! establishes that two mentions refer to the same entity.
use crate::{
    grammar::{CorpusPin, Grammar, ParseError, Provenance, WordEvidence},
    relation_inputs::{Span, Token, tokenize},
    scope_cues::Cues,
    unit_lexicon::{Lexicon, Lookup},
};
use std::collections::BTreeMap;

/// External observations about usage in one explicit corpus snapshot.
pub struct Resources {
    grammar: Grammar,
    units: Lexicon,
    pub(crate) cues: Cues,
    pub(crate) roles: crate::roles::Roles,
    pub(crate) edges: Option<crate::unit_edges::EdgeReader>,
}

pub struct Usage<'a> {
    pub tags: Option<&'a WordEvidence>,
    pub caution_line: Option<usize>,
    pub singular_line: Option<usize>,
}

impl Resources {
    /// Verify identity before building any of the three indexes.
    /// The supplied pin checks byte identity, not source authority.
    pub fn from_pinned_conllu(pin: CorpusPin<'_>, text: &str) -> Result<Self, ParseError> {
        let grammar = Grammar::from_pinned_conllu(pin, text)?;
        let units = Lexicon::from_conllu(pin.source, text).map_err(|line| ParseError {
            line: Some(line),
            reason: "invalid unit lexicon input",
        })?;
        let edges = crate::unit_edges::EdgeReader::installed(text);
        if pin == crate::grammar::EWT_TRAIN_PIN && edges.is_none() {
            return Err(ParseError {
                line: None,
                reason: "invalid installed unit edge checkpoint",
            });
        }
        Ok(Self {
            grammar,
            units,
            cues: Cues::train(text),
            roles: crate::roles::Roles::train(text),
            edges,
        })
    }

    pub fn provenance(&self) -> &Provenance {
        self.grammar.provenance()
    }

    /// An unseen spelling still has an address in its conversation.
    pub fn usage(&self, occurrence: &Token) -> Usage<'_> {
        let key = &occurrence.key;
        Usage {
            tags: self.grammar.evidence(key),
            caution_line: self.cues.caution(key),
            singular_line: self.cues.singular(key),
        }
    }

    /// Nearly always a noun in the treebank and never a verb.
    pub(crate) fn only_noun(&self, key: &str) -> bool {
        use crate::grammar::Upos;
        self.grammar.evidence(key).is_some_and(|e| {
            let nouns = e.tags().get(&Upos::Noun).map_or(0, |t| t.occurrences);
            nouns * 10 >= e.occurrences() * 8 && !e.tags().contains_key(&Upos::Verb)
        })
    }

    pub(crate) fn observed_singular(&self, key: &str) -> Option<usize> {
        self.units.noun_singulars.contains(key).then_some(())?;
        Some(
            self.grammar
                .evidence(key)?
                .tags()
                .get(&crate::grammar::Upos::Noun)?
                .first_line,
        )
    }
    pub(crate) fn present(&self, token: &Token) -> Option<usize> {
        self.cues.present(&token.key)
    }
    pub(crate) fn article(&self, t: &Token) -> bool {
        self.cues.article(&t.key).is_some()
    }
    pub(crate) fn agreement(&self, word: &str) -> Option<&'static str> {
        self.cues.agreement(word)
    }
    pub(crate) fn subject(&self, token: &Token) -> Option<usize> {
        self.cues.subject(&token.key)
    }
    pub(crate) fn complement(&self, token: &Token) -> Option<usize> {
        self.cues.complement(&token.key)
    }
    pub(crate) fn price(&self, token: &Token) -> Option<usize> {
        self.cues.price(&token.key)
    }
    pub(crate) fn coordinated(&self, token: &Token) -> bool {
        self.cues.coordination(&token.key).is_some()
    }
    pub(crate) fn connector(&self, token: &Token) -> Option<usize> {
        self.cues.connector(&token.key)
    }
    pub(crate) fn negative(&self, token: &Token) -> Option<usize> {
        self.cues.negative(&token.key)
    }
    pub(crate) fn first_subject(&self, token: &Token) -> Option<usize> {
        self.cues.first_subject(&token.key)
    }
    pub(crate) fn indefinite(&self, token: &Token) -> Option<usize> {
        self.cues.indefinite(&token.key)
    }

    /// One-based EWT lines supporting case and third-person possession.
    /// These are distinct training observations, not pronoun resolution.
    pub fn nominal_evidence(&self, case: &Token, possessor: &Token) -> Option<[usize; 2]> {
        self.cues.nominal(&case.key, &possessor.key)
    }

    /// Restrict possible lemmas to supplied candidates. Keep conflicts and witnesses.
    pub fn units(&self, plural: &Token, candidates: &[&str]) -> Lookup {
        if !plural.word {
            return Lookup::default();
        }
        self.units.lookup_normalized(plural.key.clone(), candidates)
    }
}

/// Immutable transcript with turn-local Unicode scalar offsets. Keep the
/// literal text, including punctuation between tokens and leading zeroes.
pub struct Transcript<'a> {
    turns: &'a [&'a str],
    tokens: Vec<Token>,
    by_key: BTreeMap<String, Vec<usize>>,
    by_span: BTreeMap<Span, usize>,
}

impl<'a> Transcript<'a> {
    pub fn new(turns: &'a [&'a str]) -> Self {
        Self::using(turns, tokenize)
    }

    pub(crate) fn using(
        turns: &'a [&'a str],
        tokenize: impl Fn(usize, &str) -> Vec<Token>,
    ) -> Self {
        let mut tokens = Vec::new();
        let mut by_key = BTreeMap::<String, Vec<usize>>::new();
        let mut by_span = BTreeMap::new();
        for (turn, text) in turns.iter().enumerate() {
            for token in tokenize(turn, text) {
                by_key
                    .entry(token.key.clone())
                    .or_default()
                    .push(tokens.len());
                by_span.insert(token.span, tokens.len());
                tokens.push(token);
            }
        }
        Self {
            turns,
            tokens,
            by_key,
            by_span,
        }
    }
    pub(crate) fn quantity(&self, s: Span) -> Option<u64> {
        let t = self.at(s)?;
        if !t.digit {
            return None;
        }
        t.key.parse().ok()
    }

    pub(crate) fn raw(&self, turn: usize) -> Option<&'a str> {
        self.turns.get(turn).copied()
    }
    pub fn tokens(&self) -> &[Token] {
        &self.tokens
    }
    pub fn text(&self, span: Span) -> Option<&'a str> {
        span.text(self.turns)
    }
    /// A substring or a span crossing word boundaries is not a token.
    pub fn at(&self, span: Span) -> Option<&Token> {
        self.by_span.get(&span).map(|i| &self.tokens[*i])
    }
    /// The first occurrence is a stable local spelling ID. New turns never
    /// renumber old ones. Starting a new transcript clears all associations.
    pub fn spelling_id(&self, span: Span) -> Option<Span> {
        let key = &self.at(span)?.key;
        Some(self.tokens[*self.by_key.get(key)?.first()?].span)
    }
    pub fn occurrences(&self, key: &str) -> impl Iterator<Item = &Token> {
        self.by_key
            .get(&key.to_lowercase())
            .into_iter()
            .flatten()
            .map(|&i| &self.tokens[i])
    }
}
