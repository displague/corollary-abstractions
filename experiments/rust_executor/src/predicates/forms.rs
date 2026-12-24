//! Inflection and direct-object frame proposals from the pinned OEWN projection.
//! Keep these distinct from sense selection in the older readers.
use crate::{language::Resources, relation_inputs::Token};
use std::collections::BTreeMap;

#[derive(Default)]
pub(crate) struct Forms {
    actions: BTreeMap<String, Vec<(String, u32)>>,
    nouns: BTreeMap<String, Vec<(String, u32)>>,
}

impl Forms {
    pub(super) fn observe(&mut self, word: &str, id: &str) -> Result<bool, &'static str> {
        let (rows, suffix) = match word.as_bytes().first() {
            Some(b'>') => (&mut self.actions, "-v"),
            Some(b'<') => (&mut self.nouns, "-n"),
            _ => return Ok(false),
        };
        let (surface, lemma) = word[1..].split_once('=').ok_or("missing form")?;
        let sense = id
            .strip_suffix(suffix)
            .ok_or("wrong domain")?
            .parse::<u32>()
            .map_err(|_| "bad sense")?;
        rows.entry(surface.to_owned())
            .or_default()
            .push((lemma.to_owned(), sense));
        Ok(true)
    }

    pub(crate) fn noun_forms(&self, word: &str) -> Option<Vec<u32>> {
        let rows = self.nouns.get(word)?;
        rows.iter()
            .all(|(base, _)| base == &rows[0].0)
            .then(|| rows.iter().map(|(_, s)| *s).collect())
    }

    pub(crate) fn noun_roots(&self, word: &str) -> impl Iterator<Item = &str> {
        self.nouns.get(word).into_iter().flatten().map(|r| &r.0[..])
    }

    /// The one dictionary form behind an inflected spelling.
    pub(crate) fn root(&self, word: &str) -> Option<&str> {
        let rows = self.actions.get(word)?;
        let (root, _) = rows.first()?;
        rows.iter().all(|(r, _)| r == root).then_some(root)
    }

    pub(crate) fn acts(&self, word: &str) -> bool {
        self.actions.contains_key(word)
    }

    /// An inflected spelling with no noun reading ("swam").
    pub(crate) fn only_verb(&self, word: &str) -> bool {
        self.actions.contains_key(word) && !self.nouns.contains_key(word)
    }

    /// The candidate spelling carries no tense claim. Require an attested
    /// finite past form or independently observed regular inflection.
    pub(crate) fn past(&self, v: &Token, r: &Resources) -> Option<(String, Vec<u32>, Vec<usize>)> {
        let forms = self.actions.get(&v.key)?;
        let usage = &r.cues.nominal_uses;
        let mut found = None;
        for (lemma, _) in forms {
            let proof =
                if let Some(&line) = usage.past.get(lemma).and_then(|forms| forms.get(&v.key)) {
                    vec![line]
                } else if let Some(suffix) = v.key.strip_prefix(lemma)
                    && !suffix.is_empty()
                    && !usage.past.contains_key(lemma)
                    && let Some(examples) = usage.endings.get(suffix)
                    && examples.len() >= 2
                {
                    examples.values().take(2).copied().collect()
                } else {
                    continue;
                };
            if found.as_ref().is_some_and(|(root, _)| *root != lemma) {
                return None;
            }
            found = Some((lemma, proof));
        }
        let (root, proof) = found?;
        Some((
            root.clone(),
            forms
                .iter()
                .filter_map(|(base, sense)| (root == base).then_some(*sense))
                .collect(),
            proof,
        ))
    }
}
