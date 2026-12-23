//! Addressed OEWN verb senses, used only as necessary evidence. Related
//! meanings may fit other readings too. A hit never authorizes a write.
use crate::{
    grammar::{Upos, fingerprint},
    language::{Resources, Transcript},
    relation_inputs::{Span, Token},
};
use std::{collections::BTreeMap, fs, path::Path};

// Positive custody, acquisition, containment, production, equivalence
// and denotation relations in Open English WordNet 2025.
const CUSTODY: &[u32] = &[2208144, 2209474, 2207166, 2208626, 2288169, 2307200];
// The two immediate parent relations are acquisition and reciprocal transfer.
const TRADE: &[u32] = &[2215637, 2262178];
// Source withdrawal and disavowal. A possible reading can require
// clarification even when no repeated owner or label identifies the source.
const REVOKE: &[u32] = &[800379, 800738, 801045];
const GET: &[u32] = &[2215637, 2214901, 2240906, 2293158, 2364339, 2360592];
const CONTAIN: &[u32] = &[2635616, 2706727, 2707070];
const PRODUCE: &[u32] = &[1624592, 1632192, 1756303, 1756692, 2332196, 2344167];
// Causative completion ("make full"), distinct from consuming a quantity.
const COMPLETE: &[u32] = &[453467];
const EQUAL: &[u32] = &[2670846, 2639615, 2705339];
const DENOTE: &[u32] = &[933814, 933429, 934123];

#[derive(Clone, Copy, Debug, PartialEq, Eq)]
pub struct Witness {
    pub span: Span,
    pub synset: u32,
    pub parent: Option<u32>,
}

pub struct Predicates {
    entries: BTreeMap<String, Vec<u32>>,
    parents: BTreeMap<u32, Vec<u32>>,
}
impl Predicates {
    /// Projected by the local qualification command, never supplied by a dialogue.
    pub fn load(path: &Path) -> Result<Self, &'static str> {
        const BYTES: u64 = 2035198;
        const PIN: u64 = 0x5321284118bd6b14;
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
        let mut parents = BTreeMap::new();
        for row in raw.lines() {
            let (word, id) = row.split_once('\t').ok_or("bad row")?;
            let id = id
                .strip_suffix("-v")
                .ok_or("bad domain")?
                .parse::<u32>()
                .map_err(|_| "bad synset")?;
            if let Some(child) = word.strip_prefix('@') {
                if TRADE.contains(&id) {
                    let child = child
                        .strip_suffix("-v")
                        .ok_or("invalid edge")?
                        .parse::<u32>()
                        .map_err(|_| "bad child")?;
                    parents.entry(child).or_insert_with(Vec::new).push(id);
                }
                continue;
            }
            if parents.contains_key(&id)
                || [
                    CUSTODY, GET, CONTAIN, PRODUCE, COMPLETE, EQUAL, DENOTE, TRADE, REVOKE,
                ]
                .iter()
                .any(|s| s.contains(&id))
            {
                entries
                    .entry(word.to_owned())
                    .or_insert_with(Vec::new)
                    .push(id);
            }
        }
        Ok(Self { entries, parents })
    }

    fn sense(&self, token: &Token, allowed: &[&[u32]]) -> Option<Witness> {
        let ids = self.entries.get(&token.key)?;
        let admits = |id: &u32| allowed.iter().any(|s| s.contains(id));
        if let Some(&synset) = ids.iter().find(|id| admits(id)) {
            return Some(Witness {
                span: token.span,
                synset,
                parent: None,
            });
        }
        ids.iter().find_map(|&synset| {
            let &parent = self.parents.get(&synset)?.iter().find(|id| admits(id))?;
            Some(Witness {
                span: token.span,
                synset,
                parent: Some(parent),
            })
        })
    }

    pub(crate) fn revokes(&self, token: &Token) -> bool {
        self.sense(token, &[REVOKE]).is_some()
    }

    pub(crate) fn possible_revision(&self, token: &Token) -> bool {
        self.revokes(token) || self.sense(token, &[&[2262178]]).is_some()
    }

    // Initial context detection and final review use the same relation.
    fn rate(&self, tokens: &[Token], resources: &Resources) -> Option<(Span, Span, Witness)> {
        let mut numbers = tokens.iter().enumerate().filter(|(_, t)| t.digit);
        let (i, divisor) = numbers.next()?;
        let (j, output) = numbers.next()?;
        if numbers.next().is_some()
            || !tokens.get(i + 1)?.word
            || !tokens.get(j + 1)?.word
            || tokens[i + 1].key == tokens[j + 1].key
            || divisor.key.parse::<u64>().ok()? == 0
            || output.key.parse::<u64>().ok()? == 0
        {
            return None;
        }
        let predicate = match &tokens[i + 2..j] {
            [adp] if i > 0 && predominant(resources, adp, &[Upos::Adp]) => {
                self.sense(&tokens[i - 1], &[&[2262178]])?
            }
            [verb] => self.sense(verb, &[PRODUCE, COMPLETE, EQUAL, TRADE])?,
            [verb, object] if predominant(resources, object, &[Upos::Pron]) => {
                self.sense(verb, &[PRODUCE, TRADE])?
            }
            _ => return None,
        };
        Some((divisor.span, output.span, predicate))
    }

    pub(crate) fn starts_calculation(&self, tokens: &[Token], resources: &Resources) -> bool {
        self.rate(tokens, resources).is_some()
    }

    /// Require the predicate connecting each pair to be independently attested.
    fn link(
        &self,
        history: &Transcript<'_>,
        resources: &Resources,
        left: Span,
        right: Span,
        allowed: &[&[u32]],
    ) -> Option<Witness> {
        if left.turn != right.turn || left.end > right.start {
            return None;
        }
        let between = history.tokens().iter().filter(|t| {
            t.span.turn == left.turn && t.span.start >= left.end && t.span.end <= right.start
        });
        let mut predicate = None;
        for t in between {
            if let Some(w) = self.sense(t, allowed) {
                if predicate.replace(w).is_some() {
                    return None;
                }
            } else if !predominant(resources, t, &[Upos::Det, Upos::Noun, Upos::Adj]) {
                return None;
            }
        }
        predicate
    }
    pub(crate) fn inspect(
        &self,
        history: &Transcript<'_>,
        resources: &Resources,
        scene: &crate::relation_inputs::Scene,
        answer: &crate::lesson_reasoning::Answer,
    ) -> Option<Vec<Witness>> {
        let source = history.tokens();
        let start = source.partition_point(|t| t.span.turn < scene.unit.turn);
        let end = source.partition_point(|t| t.span.turn <= scene.unit.turn);
        let (divisor, output, rate) = self.rate(&source[start..end], resources)?;
        if (divisor, output) != (scene.divisor, scene.output) {
            return None;
        }
        let mut proof = vec![rate];
        for a in &answer.both {
            proof.push(self.link(history, resources, a.person, a.reference, &[CUSTODY, GET])?);
            proof.push(self.link(history, resources, a.mark, a.amount, &[CONTAIN, CUSTODY])?);
            if let Some((alias, mark)) = a.lesson {
                proof.push(self.link(history, resources, alias, mark, &[DENOTE, EQUAL])?);
            }
        }
        // A different operation on the same named object needs separate evidence.
        let operations: &[&[u32]] = if COMPLETE.contains(&rate.synset) {
            &[COMPLETE]
        } else if PRODUCE.contains(&rate.synset) {
            &[PRODUCE, GET, CUSTODY, TRADE]
        } else {
            &[GET, CUSTODY, TRADE]
        };
        let mut asked = history
            .tokens()
            .iter()
            .filter(|t| {
                t.span.turn == scene.answer_unit.turn
                    && t.span != scene.target
                    && t.span != scene.answer_unit
            })
            .filter_map(|t| self.sense(t, operations));
        proof.push(asked.next()?);
        if asked.next().is_some() {
            return None;
        }
        Some(proof)
    }
}

pub(crate) fn predominant(resources: &Resources, token: &Token, categories: &[Upos]) -> bool {
    let usage = resources.usage(token);
    let Some(stats) = usage.tags else {
        return false;
    };
    let count: u64 = stats
        .tags()
        .iter()
        .filter(|(pos, _)| categories.contains(pos))
        .map(|(_, v)| v.occurrences)
        .sum();
    usage.caution_line.is_none() && count * 10 >= stats.occurrences() * 9
}
