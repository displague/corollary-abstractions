//! Addressed OEWN verb senses, used only as necessary evidence. Related
//! meanings may fit other readings too. A hit never authorizes a write.
use crate::{
    grammar::fingerprint,
    language::Transcript,
    relation_inputs::{Span, Token},
};
use std::{collections::BTreeMap, fs, path::Path};

// Positive custody, acquisition, containment, production, equivalence
// and denotation relations in Open English WordNet 2025.
const CUSTODY: &[u32] = &[2208144, 2209474, 2207166, 2208626, 2288169, 2307200];
const GET: &[u32] = &[2215637, 2214901, 2240906, 2293158, 2364339, 2360592];
const CONTAIN: &[u32] = &[2635616, 2706727, 2707070];
const PRODUCE: &[u32] = &[1624592, 1632192, 1756303, 1756692, 2332196, 2344167];
const EQUAL: &[u32] = &[2670846, 2639615, 2705339];
const DENOTE: &[u32] = &[933814, 933429, 934123];

#[derive(Clone, Copy, Debug, PartialEq, Eq)]
pub struct Witness {
    pub span: Span,
    pub synset: u32,
}

pub struct Predicates(BTreeMap<String, Vec<u32>>);
impl Predicates {
    /// Projected by the local qualification command, never supplied by a dialogue.
    pub fn load(path: &Path) -> Result<Self, &'static str> {
        const BYTES: u64 = 1716625;
        const PIN: u64 = 0x3d4e406f011cfb47;
        if fs::metadata(path)
            .map_err(|_| "missing lexical projection")?
            .len()
            != BYTES
        {
            return Err("unexpected lexical projection size");
        }
        let raw = fs::read_to_string(path).map_err(|_| "invalid lexical projection")?;
        if fingerprint(raw.as_bytes()) != PIN {
            return Err("lexical projection changed");
        }
        let mut entries = BTreeMap::new();
        for row in raw.lines() {
            let (word, id) = row.split_once('\t').ok_or("bad row")?;
            let id = id
                .strip_suffix("-v")
                .ok_or("bad domain")?
                .parse::<u32>()
                .map_err(|_| "bad synset")?;
            if [CUSTODY, GET, CONTAIN, PRODUCE, EQUAL, DENOTE]
                .iter()
                .any(|s| s.contains(&id))
            {
                entries
                    .entry(word.to_owned())
                    .or_insert_with(Vec::new)
                    .push(id);
            }
        }
        Ok(Self(entries))
    }

    fn sense(&self, token: &Token, allowed: &[&[u32]]) -> Option<Witness> {
        let &synset = self
            .0
            .get(&token.key)?
            .iter()
            .find(|id| allowed.iter().any(|s| s.contains(id)))?;
        Some(Witness {
            span: token.span,
            synset,
        })
    }

    /// A new calculation needs a relation, not just two arbitrary numbers.
    pub(crate) fn starts_calculation(&self, tokens: &[Token]) -> bool {
        let numbers = tokens
            .iter()
            .enumerate()
            .filter(|(_, t)| t.digit)
            .map(|(i, _)| i)
            .collect::<Vec<_>>();
        if let [first, second] = numbers.as_slice() {
            return *second == first + 3
                && tokens.get(first + 1).is_some_and(|u| u.word)
                && tokens.get(second + 1).is_some_and(|u| u.word)
                && self.sense(&tokens[first + 2], &[PRODUCE, EQUAL]).is_some();
        }
        false
    }

    /// Require the predicate connecting each pair to be independently attested.
    /// A second word in a link may change the action or polarity. Leave such
    /// compositions open instead of interpreting only the convenient verb.
    fn link(
        &self,
        history: &Transcript<'_>,
        left: Span,
        right: Span,
        allowed: &[&[u32]],
    ) -> Option<Witness> {
        if left.turn != right.turn || left.end > right.start {
            return None;
        }
        let mut between = history.tokens().iter().filter(|t| {
            t.span.turn == left.turn && t.span.start >= left.end && t.span.end <= right.start
        });
        let verb = between.next()?;
        if between.next().is_some() {
            return None;
        }
        self.sense(verb, allowed)
    }

    pub(crate) fn inspect(
        &self,
        history: &Transcript<'_>,
        scene: &crate::relation_inputs::Scene,
        answer: &crate::lesson_reasoning::Answer,
    ) -> Option<Vec<Witness>> {
        let mut proof = vec![self.link(history, scene.unit, scene.output, &[PRODUCE, EQUAL])?];
        for a in &answer.both {
            proof.push(self.link(history, a.person, a.reference, &[CUSTODY, GET])?);
            proof.push(self.link(history, a.mark, a.amount, &[CONTAIN, CUSTODY])?);
            if let Some((alias, mark)) = a.lesson {
                proof.push(self.link(history, alias, mark, &[DENOTE, EQUAL])?);
            }
        }
        // A different operation on the same named object needs separate evidence.
        let mut asked = history
            .tokens()
            .iter()
            .filter(|t| {
                t.span.turn == scene.target.turn
                    && t.span != scene.target
                    && t.span != scene.answer_unit
            })
            .filter_map(|t| self.sense(t, &[GET, CUSTODY]));
        proof.push(asked.next()?);
        if asked.next().is_some() {
            return None;
        }
        Some(proof)
    }
}
