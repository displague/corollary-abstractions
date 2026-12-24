//! Project only paired, explicit cardinal arguments to numerical tokens.
//! Underlying turns and Unicode offsets stay intact. The global tokenizer,
//! lesson-only workers and other language readers do not use this view.
use crate::relation_inputs::{Span, Token, tokenize};
use std::collections::BTreeMap;

#[derive(Default)]
pub(crate) struct Lexicon(
    BTreeMap<String, (u64, u32)>,
    BTreeMap<String, (u64, u32)>,
    BTreeMap<String, u32>,
);

impl Lexicon {
    pub(crate) fn register(&mut self, pair: &str, code: &str) -> Result<(), &'static str> {
        let (name, digits) = pair.split_once('=').ok_or("bad cardinal pair")?;
        let n = digits.parse::<u64>().map_err(|_| "invalid cardinal")?;
        if n == 0 {
            let code = code
                .strip_suffix("-s")
                .ok_or("bad cardinal domain")?
                .parse()
                .map_err(|_| "bad cardinal")?;
            if self.2.insert(name.to_owned(), code).is_some() {
                return Err("ambiguous empty cardinal");
            }
        }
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

    /// Set intersections can be empty. Rates and counts still require
    /// positive cardinal arguments through the existing lookup.
    pub(crate) fn intersection(&self, text: &str) -> Option<(u64, u32)> {
        self.lookup(text).or_else(|| Some((0, *self.2.get(text)?)))
    }

    /// Build a separate alias index from the loaded projection. The caller
    /// needs grammatical evidence before interpreting an alias as a number.
    pub(crate) fn index_aliases(&mut self, raw: &str) {
        let mut pairings = BTreeMap::new();
        for &pair in self.0.values() {
            let (_, sense) = pair;
            let code = format!("{sense:08}-s");
            pairings
                .entry(code)
                .and_modify(|value| *value = None)
                .or_insert(Some(pair));
        }

        let rows = || raw.lines().filter_map(|row| row.split_once('\t'));
        self.1.clear();
        for (word, code) in rows() {
            let Some(Some(pair)) = pairings.get(code) else {
                continue;
            };
            if word.is_empty()
                || !word.bytes().all(|c| c.is_ascii_lowercase())
                || word.bytes().all(|c| b"ivxlcdm".contains(&c))
                || matches!(word, "a" | "an" | "the")
                || self.0.contains_key(word)
            {
                continue;
            }
            self.1.insert(word.to_owned(), *pair);
        }
        // Distinct lexical senses, including other cardinal senses,
        // disqualify a candidate. Repeated identical rows are harmless.
        for (word, code) in rows() {
            if let Some(&pair) = self.1.get(word) {
                if pairings.get(code).copied().flatten() != Some(pair) {
                    self.1.remove(word);
                }
            }
        }
    }

    pub(crate) fn alias(&self, key: &str) -> Option<(u64, u32)> {
        self.1.get(&key.to_ascii_lowercase()).copied()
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

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn aliases_require_unique_explicit_cardinal_evidence() {
        let mut lexicon = Lexicon::default();
        for (pair, code) in [
            ("one=1", "02193977-s"),
            ("twelve=12", "02195104-s"),
            ("twenty=20", "02195956-s"),
            ("two=2", "02194109-s"),
            ("duplicate=3", "02194109-s"),
            ("hundred=100", "02203776-s"),
        ] {
            lexicon.register(pair, code).unwrap();
        }
        lexicon.index_aliases(concat!(
            "twelve\t02195104-s\n",
            "ane\t02193977-s\n",
            "dozen\t02195104-s\n",
            "dozen\t02195104-s\n",
            "score\t02195956-s\n",
            "score\t11111111-n\n",
            "mixed\t02195104-s\n",
            "mixed\t02195956-s\n",
            "mixed\t02195104-s\n",
            "xii\t02195104-s\n",
            "a\t02193977-s\n",
            "an\t02193977-s\n",
            "the\t02193977-s\n",
            "two words\t02195104-s\n",
            "hy-phen\t02195104-s\n",
            "one\t02195104-s\n",
            "pair\t02194109-s\n",
            "magnitude\t02203776-s\n",
            "several\t22222222-s\n",
        ));
        assert_eq!(lexicon.alias("Dozen"), Some((12, 2195104)));
        assert_eq!(lexicon.alias("ane"), Some((1, 2193977)));
        for key in [
            "score",
            "mixed",
            "xii",
            "a",
            "an",
            "the",
            "two words",
            "hy-phen",
            "one",
            "twelve",
            "pair",
            "magnitude",
            "several",
        ] {
            assert_eq!(lexicon.alias(key), None, "{key}");
        }
    }

    #[test]
    fn alias_evidence_leaves_existing_projection_unchanged() {
        let mut lexicon = Lexicon::default();
        lexicon.register("twelve=12", "02195104-s").unwrap();
        lexicon.index_aliases("dozen\t02195104-s\n");
        assert_eq!(lexicon.lookup("twelve"), Some((12, 2195104)));
        assert_eq!(lexicon.lookup("dozen"), None);
        let tokens = lexicon.tokens(0, "A dozen widgets and a dozen wheels");
        assert!(!lexicon.mentions_number(&tokens));
        assert_eq!(tokens.iter().filter(|t| t.key == "dozen").count(), 2);
        assert!(tokens.iter().all(|t| !t.digit));
    }
}
