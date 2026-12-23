//! Project only paired, explicit cardinal arguments to numerical tokens.
//! Underlying turns and Unicode offsets stay intact. The global tokenizer,
//! lesson-only workers and other language readers do not use this view.
use crate::relation_inputs::{Span, Token, tokenize};
use std::collections::BTreeMap;

#[derive(Default)]
pub(crate) struct Lexicon(BTreeMap<String, (u64, u32)>);

impl Lexicon {
    pub(crate) fn register(&mut self, pair: &str, code: &str) -> Result<(), &'static str> {
        let (name, digits) = pair.split_once('=').ok_or("bad cardinal pair")?;
        let n = digits.parse::<u64>().map_err(|_| "invalid cardinal")?;
        if (1..100).contains(&n) {
            let sense = code
                .strip_suffix("-s")
                .ok_or("wrong cardinal domain")?
                .parse::<u32>()
                .map_err(|_| "invalid cardinal sense")?;
            if self.0.insert(name.to_owned(), (n, sense)).is_some() {
                return Err("ambiguous cardinal");
            }
        }
        Ok(())
    }

    pub(crate) fn lookup(&self, text: &str) -> Option<(u64, u32)> {
        self.0.get(&text.to_ascii_lowercase()).copied()
    }

    pub(crate) fn mentions_number(&self, tokens: &[Token]) -> bool {
        tokens.iter().any(|t| t.word && self.0.contains_key(&t.key))
    }

    pub(crate) fn tokens(&self, turn: usize, text: &str) -> Vec<Token> {
        let original = tokenize(turn, text);
        if !self.mentions_number(&original) {
            return original;
        }
        let raw = text.chars().collect::<Vec<_>>();
        let mut projected = Vec::with_capacity(original.len());
        let mut it = original.into_iter().peekable();
        while let Some(mut t) = it.next() {
            if t.word && self.0.contains_key(&t.key) {
                let start = t.span.start;
                let mut end = t.span.end;
                if let Some(right) = it.peek() {
                    if raw.get(end) == Some(&'-') && right.span.start == end + 1 {
                        end = right.span.end;
                    }
                }
                let surface = raw[start..end].iter().collect::<String>();
                if let Some((value, _)) = self.lookup(&surface) {
                    if end != t.span.end {
                        it.next();
                    }
                    t = Token {
                        span: Span { turn, start, end },
                        key: value.to_string(),
                        digit: true,
                        word: false,
                        titlecase: false,
                    };
                }
            }
            projected.push(t);
        }
        // A lone "one" may be an anaphor. Require paired arguments.
        // Extra number mentions must stay visible to the two-slot limit.
        if projected.iter().filter(|t| t.digit).count() < 2 {
            return tokenize(turn, text);
        }
        for token in projected.iter().filter(|t| t.digit) {
            let Span { start, end, .. } = token.span;
            if (start > 0 && !raw[start - 1].is_whitespace())
                || !raw.get(end).is_some_and(|c| c.is_whitespace())
                || (start > 0
                    && raw[..start]
                        .iter()
                        .rev()
                        .find(|c| !c.is_whitespace())
                        .is_some_and(|c| !c.is_alphabetic()))
            {
                let mut rejected = tokenize(turn, text);
                for t in &mut rejected {
                    t.digit = false;
                }
                return rejected;
            }
        }
        projected
    }
}
