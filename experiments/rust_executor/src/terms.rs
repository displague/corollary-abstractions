//! A possible denominator is evidence against blindly multiplying
//! two amounts. No world fact or completed transfer is asserted.
use crate::{
    adjudication::{self, Binding, Branch, Hypothesis, Revision, Specialist},
    conditional,
    language::Resources,
    predicates::{DISTRIBUTIVE, Predicates},
    relation_inputs::{Span, Token, tokenize, unsupported_literal},
};

#[derive(Clone, Debug, PartialEq, Eq)]
pub struct Nominal {
    pub support: Witnesses,
    pub amount: Span,
    pub first: Span,
    pub pair: Option<Span>,
    /// Cheap control and seeds 11, 23 and 47, in basis points.
    /// All four share a corpus. None of them is proof of a unit.
    pub edge: Option<[u16; 4]>,
}
#[derive(Default, Clone, Debug, PartialEq, Eq)]
pub struct Witnesses {
    pub lines: Vec<usize>,
    pub head: Option<u32>,
    pub modifier: Option<u32>,
}
impl Nominal {
    pub(super) fn new(ts: &[Token], at: usize, raw: &str, r: &Resources) -> Option<Self> {
        let word = ts.get(at + 1).filter(|x| x.word)?;
        let mut item = Self {
            support: Witnesses::default(),
            amount: ts[at].span,
            first: word.span,
            pair: None,
            edge: None,
        };
        let Some(next) = ts.get(at + 2).filter(|x| x.word) else {
            return Some(item);
        };
        let text = |s: Span| {
            raw.chars()
                .skip(s.start)
                .take(s.end - s.start)
                .collect::<String>()
        };
        let gap = text(Span {
            start: word.span.end,
            end: next.span.start,
            ..word.span
        });
        if gap.is_empty() || !gap.chars().all(char::is_whitespace) {
            return Some(item);
        }
        item.pair = Some(Span {
            end: next.span.end,
            ..word.span
        });
        if let Some(model) = &r.edges {
            let (a, b) = (text(word.span), text(next.span));
            let [x, y, z] = model.predict(&a, &b);
            item.edge =
                Some([model.baseline(&a, &b), x, y, z].map(|v| (v * 10000.).round() as u16));
        }
        Some(item)
    }
    fn options(&self) -> Binding<Span, Span> {
        let mut alternatives = vec![];
        for span in [Some(self.first), self.pair].into_iter().flatten() {
            alternatives.push(Hypothesis {
                reader: Specialist::Structure,
                interpretation: span,
                lineage: 0,
                citations: vec![self.amount, span],
                confidence: None,
            });
        }
        if let (Some(pair), Some(scores)) = (self.pair, self.edge) {
            let span = if scores[1..].iter().filter(|&&x| x >= 5000).count() >= 2 {
                pair
            } else {
                self.first
            };
            alternatives.push(Hypothesis {
                reader: Specialist::Learned,
                interpretation: span,
                lineage: 1,
                citations: vec![pair],
                confidence: None,
            });
        }
        Binding { alternatives }
    }
}

#[derive(Clone, Debug, PartialEq, Eq)]
pub struct Terms {
    pub input: Nominal,
    pub output: Nominal,
    pub case: Span,
    pub determiner: Span,
    pub witnesses: [usize; 2],
    pub sense: u32,
    /// Full nominal spans only if every source word is supported.
    pub units: Option<[Span; 2]>,
    pub application: Option<Application>,
    /// Input and output amount addresses for an unresolved earlier offer.
    pub competing: Option<[Span; 2]>,
}
#[derive(Clone, Debug, PartialEq, Eq)]
pub struct Application {
    pub amount: Span,
    pub unit: Span,
    pub value: u64,
    pub checked: usize,
    pub revisions: usize,
}

// Two full modifiers can distinguish categories of the same head.
// An unmodified head does not by itself identify a second category.
fn distinct_units(a: &[Token], b: &[Token]) -> bool {
    match (a, b) {
        ([am, ah], [bm, bh]) => am.key != bm.key || ah.key != bh.key,
        _ => {
            a.last().map(|t| &t.key) != b.last().map(|t| &t.key)
                && a.first().map(|t| &t.key) != b.first().map(|t| &t.key)
        }
    }
}

impl Terms {
    pub(crate) fn propose(
        ts: &[Token],
        raw: &str,
        r: &Resources,
        lex: &Predicates,
    ) -> Option<Self> {
        Self::in_clause(ts, raw, raw, r, lex)
    }
    /// Evidence addresses always refer to the full original turn, even
    /// for an argument nested in a larger utterance.
    pub(crate) fn in_clause(
        ts: &[Token],
        raw: &str,
        fragment: &str,
        r: &Resources,
        lex: &Predicates,
    ) -> Option<Self> {
        let mut amounts = ts
            .iter()
            .enumerate()
            .filter(|(_, t)| t.digit)
            .map(|(i, _)| i);
        let indices = [amounts.next()?, amounts.next()?];
        if amounts.next().is_some() || unsupported_literal(fragment) {
            return None;
        }
        let mut marked = indices.iter().enumerate().filter_map(|(side, &i)| {
            let d = ts.get(i.checked_sub(1)?)?;
            let c = ts.get(i.checked_sub(2)?)?;
            let sense = lex
                .lexical(&d.key, DISTRIBUTIVE)?
                .strip_suffix("-s")?
                .parse::<u32>()
                .ok()?;
            Some((
                side,
                c,
                d,
                sense,
                [r.price(c)?, *r.cues.universal.get(&d.key)?],
            ))
        });
        let (side, c, d, sense, witnesses) = marked.next()?;
        let input = Nominal::new(ts, indices[side], raw, r)?;
        let output = Nominal::new(ts, indices[1 - side], raw, r)?;
        let mut proposal = Self {
            input,
            output,
            case: c.span,
            determiner: d.span,
            witnesses,
            sense,
            units: None,
            application: None,
            competing: None,
        };
        // A possible rate is sufficient to contest a product. For
        // application demand a pure nominal ratio with no other claims.
        if marked.next().is_none()
            && side == 1
            && indices[0] == 0
            && indices
                .iter()
                .all(|&i| ts[i].key.parse::<u64>().is_ok_and(|n| n > 0))
            && plain(fragment)
            && fragment.split_whitespace().count() == ts.len()
            && ts.iter().all(|t| r.usage(t).caution_line.is_none())
        {
            let source = &ts[indices[1] + 1..];
            let target = ts.get(1..indices[1] - 2)?;
            if let (Some(a), Some(b)) = (
                nominal(source, r, lex, &mut proposal.input.support),
                nominal(target, r, lex, &mut proposal.output.support),
            ) && distinct_units(source, target)
            {
                proposal.units = Some([a, b]);
            }
        }
        Some(proposal)
    }
    /// A mismatched but well-formed quantity can be corrected on the
    /// following turn. Never skip over a possible amendment or qualification.
    pub(crate) fn quantity(ts: &[Token], raw: &str, r: &Resources, lex: &Predicates) -> bool {
        let Some((n, units)) = ts.split_first() else {
            return false;
        };
        plain(raw)
            && !unsupported_literal(raw)
            && (n.digit || lex.numbers.lookup(&n.key).is_some())
            && ts.iter().all(|t| r.usage(t).caution_line.is_none())
            && (matches!(units, [t] if t.word)
                || nominal(units, r, lex, &mut Witnesses::default()).is_some())
    }

    /// A bare quantity in response to a request for the amount.
    /// The new mention cannot lend the original an extra word.
    pub(crate) fn apply(
        &mut self,
        turns: &[&str],
        lex: &Predicates,
        budget: usize,
    ) -> Option<String> {
        let [source, result] = self.units?;
        let reply = turns.last()?.trim_end();
        let raw = reply.strip_suffix('?').unwrap_or(reply);
        if !plain(raw) || unsupported_literal(raw) {
            return None;
        }
        let q = tokenize(turns.len() - 1, raw);
        let (n, words) = q.split_first()?;
        if words.is_empty() || !words.iter().all(|t| t.word) {
            return None;
        }
        let word = |s: Span| s.text(turns).unwrap();
        let number = |s: Span| {
            word(s)
                .parse::<u64>()
                .ok()
                .or_else(|| lex.numbers.lookup(word(s)).map(|p| p.0))
        };
        let amount = number(n.span)?;
        let divisor = number(self.input.amount)?;
        let output = number(self.output.amount)?;
        if amount == 0 || raw.split_whitespace().count() != q.len() {
            return None;
        }
        let unit = Span {
            end: words.last()?.span.end,
            ..words.first()?.span
        };
        // A later mention must independently cover the full source.
        // A proposed output must consume all material before the
        // case marker without swallowing the case marker itself.
        let same_input = |s: Span| {
            word(s)
                .split_whitespace()
                .map(str::to_lowercase)
                .eq(word(unit).split_whitespace().map(str::to_lowercase))
        };
        let covers_output = |s: Span| {
            s.end < self.case.start
                && Span {
                    start: s.end,
                    end: self.case.start,
                    ..s
                }
                .text(turns)
                .is_some_and(|gap| gap.chars().all(char::is_whitespace))
        };
        self.application = Some(
            Rate {
                units: [source, result],
                mentions: [&self.input, &self.output],
                factors: [amount, output, divisor],
                boundary: self.case,
            }
            .check(budget, n.span, unit, same_input, covers_output)?,
        );
        let value = self.application.as_ref()?.value;
        Some(format!(
            "Assuming a proportional rate of {output} {} for every {divisor} {}, {amount} × {output} ÷ {divisor} gives {value} {}. I used turns {} and {}.",
            word(result),
            word(source),
            word(result),
            self.input.amount.turn + 1,
            n.span.turn + 1
        ))
    }

    pub(crate) fn json(&self, span: fn(Span) -> String) -> String {
        let competing = self.competing.map_or_else(
            || "null".into(),
            |u| format!("[{},{}]", span(u[0]), span(u[1])),
        );
        let units = self.units.map_or_else(
            || "null".into(),
            |u| format!("[{},{}]", span(u[0]), span(u[1])),
        );
        let application = application_json(&self.application, span);
        format!(
            r#","terms":{{"input":{},"output":{},"case":{},"determiner":{},"sense":"{:08}-s","ewt_lines":{:?},"units":{},"competing":{competing},"application":{}}}"#,
            nominal_json(&self.input, span),
            nominal_json(&self.output, span),
            span(self.case),
            span(self.determiner),
            self.sense,
            self.witnesses,
            units,
            application
        )
    }
}

pub(super) struct Rate<'a> {
    pub units: [Span; 2],
    pub mentions: [&'a Nominal; 2],
    pub factors: [u64; 3],
    pub boundary: Span,
}

impl Rate<'_> {
    pub fn check(
        &self,
        budget: usize,
        at: Span,
        unit: Span,
        same_input: impl Fn(Span) -> bool,
        covers_output: impl Fn(Span) -> bool,
    ) -> Option<Application> {
        let [source, result] = self.units;
        let [amount, output, divisor] = self.factors;
        if !same_input(source) || !covers_output(result) {
            return None;
        }
        // Keep the single-word and extended candidates even if the
        // edge model disagrees. Revisit only the disputed binding.
        let bindings = [self.mentions[0].options(), self.mentions[1].options()];
        let candidates = bindings
            .each_ref()
            .map(|b| b.support().keys().map(|v| **v).collect::<Vec<_>>());
        let mut plans = vec![];
        for &a in &candidates[0] {
            for &b in &candidates[1] {
                plans.push(Branch {
                    inputs: vec![(0, a), (1, b)],
                });
            }
        }
        let review = adjudication::decide(
            &bindings,
            &plans,
            budget,
            |branch| {
                if !same_input(branch.inputs[0].1) {
                    return Err(0);
                }
                if !covers_output(branch.inputs[1].1) {
                    return Err(1);
                }
                conditional::exact(amount, output, divisor).ok_or(0)
            },
            |at, _| {
                Some(Revision {
                    at,
                    admissible: [[source, result][at]].into(),
                    evidence: if at == 0 {
                        vec![source, unit]
                    } else {
                        vec![result, self.boundary]
                    },
                })
            },
        );
        let value = review.accepted?;
        if !conditional::verifies(amount, output, divisor, value)
            || conditional::exact(value, divisor, output) != Some(amount)
        {
            return None;
        }
        Some(Application {
            amount: at,
            unit,
            value,
            checked: review.evaluations,
            revisions: review.requests,
        })
    }
}

pub(super) fn nominal_json(n: &Nominal, span: fn(Span) -> String) -> String {
    format!(
        r#"{{"amount":{},"first":{},"pair":{},"ewt_lines":{:?},"head_noun":{},"modifier_noun":{},"edge":{}}}"#,
        span(n.amount),
        span(n.first),
        n.pair.map_or_else(|| "null".into(), span),
        n.support.lines,
        n.support
            .head
            .map_or_else(|| "null".into(), |id| format!("\"{id:08}-n\"")),
        n.support
            .modifier
            .map_or_else(|| "null".into(), |id| format!("\"{id:08}-n\"")),
        n.edge
            .map_or_else(|| "null".into(), |scores| format!("{scores:?}"))
    )
}
pub(super) fn application_json(
    application: &Option<Application>,
    span: fn(Span) -> String,
) -> String {
    application.as_ref().map_or_else(
        || "null".into(),
        |a| {
            format!(
                r#"{{"amount":{},"unit":{},"value":{},"checked":{},"revisions":{}}}"#,
                span(a.amount),
                span(a.unit),
                a.value,
                a.checked,
                a.revisions
            )
        },
    )
}
pub(super) fn modifier_supported(
    tokens: &[Token],
    r: &Resources,
    lex: &Predicates,
    evidence: &mut Witnesses,
) -> Option<()> {
    use crate::grammar::Upos;
    if let [modifier, _] = tokens {
        if !modifier.word
            || r.cues.degree_or_participle.contains_key(&modifier.key)
            || !r.units(modifier, &[]).attested_plural_lemmas.is_empty()
        {
            return None;
        }
        let tags = r.usage(modifier).tags.map(|x| x.tags());
        if tags.is_some_and(|ts| ts.contains_key(&Upos::Adv)) {
            // An alternate adverb reading does not disprove a directly
            // observed adjective link. Closed-class conflicts still veto.
            evidence.lines.extend(r.cues.adjective(&modifier.key)?);
        }
        if tags.is_some_and(|ts| {
            ts.keys().any(|tag| {
                matches!(
                    tag,
                    Upos::Aux
                        | Upos::Det
                        | Upos::Pron
                        | Upos::Part
                        | Upos::Num
                        | Upos::Sconj
                        | Upos::Adp
                )
            })
        }) {
            return None;
        }
        evidence.modifier = lex.modifier_noun(&modifier.key);
        if let Some(w) = tags.and_then(|t| t.get(&Upos::Adj).or_else(|| t.get(&Upos::Noun))) {
            evidence.lines.push(w.first_line);
        } else if evidence.modifier.is_none() || tags.is_some_and(|t| t.contains_key(&Upos::Verb)) {
            return None;
        }
    }
    Some(())
}

pub(super) fn plain(raw: &str) -> bool {
    let s = raw.trim();
    s.strip_suffix('.')
        .unwrap_or(s)
        .chars()
        .all(|c| c.is_alphanumeric() || c.is_whitespace())
}

/// Demand a plural head, not just one historical noun tag on a
/// possible predicate. Record the plural observation or independent
/// training examples for the transfer to a dictionary lemma.
pub(super) fn nominal(
    tokens: &[Token],
    r: &Resources,
    lex: &Predicates,
    evidence: &mut Witnesses,
) -> Option<Span> {
    let head = tokens.last()?;
    if !head.word || tokens.len() > 2 || head.key.len() > 96 {
        return None;
    }
    let prefixes = head
        .key
        .char_indices()
        .skip(2)
        .map(|(i, _)| &head.key[..i])
        .filter(|p| lex.noun(p).is_some() || r.observed_singular(p).is_some())
        .collect::<Vec<_>>();
    let lookup = r.units(head, &prefixes);
    if lookup.attested_plural_lemmas.len() == 1 {
        let (lemma, lines) = lookup.attested_plural_lemmas.first_key_value()?;
        evidence.lines.push(lines.first()?.line);
        evidence.head = lex.noun(lemma);
    } else {
        let transfer = &lookup.proposals[lookup.selected?];
        evidence.head = lex.noun(&transfer.lemma);
        if evidence.head.is_none() {
            evidence.lines.push(r.observed_singular(&transfer.lemma)?);
        }
        evidence
            .lines
            .extend(transfer.independent_examples.iter().map(|p| p.address.line));
    }
    modifier_supported(tokens, r, lex, evidence)?;
    Some(Span {
        end: head.span.end,
        ..tokens.first()?.span
    })
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    #[ignore = "requires pinned EWT and ordinary OEWN data"]
    fn reconsideration_requires_both_boundaries() {
        let root = std::path::Path::new(env!("CARGO_MANIFEST_DIR"));
        let pin = crate::grammar::EWT_TRAIN_PIN;
        let corpus = std::fs::read_to_string(root.join("../..").join(pin.source)).unwrap();
        let r = Resources::from_pinned_conllu(pin, &corpus).unwrap();
        let lex = Predicates::load(&root.join("target/release/ordinary-senses-v7.tsv")).unwrap();
        let turns = ["9 ride tickets for every 4 blue stamps.", "12 blue stamps."];
        let proposal = Terms::propose(&tokenize(0, turns[0]), turns[0], &r, &lex).unwrap();
        for budget in [0, 1, 2] {
            let mut candidate = proposal.clone();
            assert_eq!(candidate.apply(&turns, &lex, budget).is_some(), budget == 2);
            assert_eq!(
                candidate.application.map(|a| a.value),
                (budget == 2).then_some(27)
            );
        }
        let mut shadow = proposal.clone();
        shadow.input.edge = None;
        shadow.output.edge = None;
        assert_eq!(
            shadow.apply(&turns, &lex, 2),
            proposal.clone().apply(&turns, &lex, 2)
        );
    }
}
