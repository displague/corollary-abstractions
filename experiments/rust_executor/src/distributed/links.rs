//! Anchors survive missing predicates. A possible edge is never a
//! licensed assertion. All spans below address the unedited message.
use super::*;
use crate::adjudication::{self, Binding, Branch, Hypothesis, Revision, Specialist};
use crate::grounding::Grounding;

#[derive(Clone, Debug, PartialEq, Eq)]
pub struct HeadProposal {
    pub word: Span,
    pub scores: Option<[i16; 3]>,
}

#[derive(Clone, Debug, PartialEq, Eq)]
pub struct Question {
    pub degree: Span,
    pub modifier: Span,
    /// Include competing heads inside later prepositional phrases.
    pub heads: Vec<HeadProposal>,
}

#[derive(Clone, Debug, PartialEq, Eq)]
pub struct Antecedent {
    pub mention: Span,
    pub subject: Span,
    pub relation: Witness,
    pub evidence: [usize; 3],
}

#[derive(Clone, Debug, Default, PartialEq, Eq)]
pub struct PartialPlan {
    pub antecedent: Option<Antecedent>,
    pub amounts: Vec<Nominal>,
    pub anchors: Vec<(Span, Grounding)>,
    pub possessors: Vec<(Span, [usize; 2])>,
    pub locations: Vec<(Span, [usize; 2])>,
    pub questions: Vec<Question>,
    pub caution: Vec<(Span, usize)>,
    pub review: Option<HeadCheck>,
}

impl PartialPlan {
    /// Analyze independent links even when polarity, competing clauses or
    /// unfamiliar predicates prohibit an executable interpretation.
    pub fn analyze(raw: &str, r: &Resources, lex: &Predicates) -> Option<Self> {
        Self::at(0, raw, r, lex)
    }

    pub(crate) fn at(turn: usize, raw: &str, r: &Resources, lex: &Predicates) -> Option<Self> {
        if raw.chars().count() > 600 || raw.chars().any(char::is_control) {
            return None;
        }
        let mut words = tokenize(turn, raw);
        if words.len() > 48 || unsupported_literal(raw) {
            return None;
        }
        for t in &mut words {
            if let Some((value, _)) = lex.numbers.lookup(&t.key)
                && r.cues.arguments.line(&t.key, Role::Cardinal).is_some()
            {
                t.key = value.to_string();
                t.digit = true;
                t.word = false;
            }
        }
        let mut plan = Self::extract(&words, raw, r, lex.policy == Policy::Joint);
        if lex.policy == Policy::Joint
            && words.iter().filter(|w| w.digit).count() >= 2
            && words
                .iter()
                .any(|w| r.cues.counted_pair.contains_key(&w.key))
        {
            plan.anchors = Grounding::arguments(&tokenize(turn, raw), r, lex);
        }
        Some(plan)
    }

    pub(super) fn extract(words: &[Token], raw: &str, r: &Resources, neural: bool) -> Self {
        let mut plan = Self::default();
        for (i, w) in words.iter().enumerate() {
            if w.digit
                && let Some(n) = Nominal::new(words, i, raw, r)
            {
                plan.amounts.push(n);
            }
            if let Some(&lines) = r.cues.personal.get(&w.key) {
                plan.possessors.push((w.span, lines));
            }
            if let Some(lines) = r.cues.location(&w.key) {
                plan.locations.push((w.span, lines));
            }
            if let Some(line) = r.negative(w).or(r.usage(w).caution_line) {
                plan.caution.push((w.span, line));
            }
            if r.cues.degrees.contains_key(&w.key)
                && let Some(m) = words.get(i + 1)
                && r.cues.question_modifiers.contains_key(&m.key)
            {
                plan.questions
                    .push(Question::propose(&words[i..], r, neural));
            }
        }
        plan
    }

    pub(crate) fn json(&self, s: fn(Span) -> String) -> String {
        let addresses = |xs: &[(Span, [usize; 2])]| {
            xs.iter()
                .map(|(x, n)| format!("[{},{n:?}]", s(*x)))
                .collect::<Vec<_>>()
                .join(",")
        };
        let amounts = self
            .amounts
            .iter()
            .map(|n| terms::nominal_json(n, s))
            .collect::<Vec<_>>()
            .join(",");
        let caution = self
            .caution
            .iter()
            .map(|(x, n)| format!("[{},{n}]", s(*x)))
            .collect::<Vec<_>>()
            .join(",");
        let questions = self
            .questions
            .iter()
            .map(|q| {
                let heads = q
                    .heads
                    .iter()
                    .map(|h| {
                        format!(
                            "[{},{}]",
                            s(h.word),
                            h.scores.map_or_else(|| "null".into(), |n| format!("{n:?}"))
                        )
                    })
                    .collect::<Vec<_>>()
                    .join(",");
                format!(
                    r#"{{"degree":{},"modifier":{},"heads":[{heads}]}}"#,
                    s(q.degree),
                    s(q.modifier)
                )
            })
            .collect::<Vec<_>>()
            .join(",");
        let anchors = if self.anchors.is_empty() {
            String::new()
        } else {
            format!(r#","anchors":[{}]"#, Grounding::claims(&self.anchors, s))
        };
        let antecedent=self.antecedent.as_ref().map_or_else(String::new,|r|
            format!(r#","antecedent":{{"mention":{},"subject":{},"relation":[{},"{:08}-v"],"grammar":{:?}}}"#,
                s(r.mention),s(r.subject),s(r.relation.span),r.relation.synset,r.evidence));
        let review = self.review.as_ref().map_or_else(
            || "null".into(),
            |r| {
                let order = r.order.iter().map(|&x| s(x)).collect::<Vec<_>>().join(",");
                format!(
                    r#"{{"order":[{order}],"unit":{},"requests":{},"excluded":{:?},"checked":{}}}"#,
                    s(r.unit),
                    r.requests,
                    r.excluded,
                    r.checked
                )
            },
        );
        format!(
            r#","partial":{{"amounts":[{amounts}]{anchors}{antecedent},"possessors":[{}],"locations":[{}],"questions":[{questions}],"caution":[{caution}],"review":{review}}}"#,
            addresses(&self.possessors),
            addresses(&self.locations)
        )
    }

    pub(super) fn owner(&self, token: &Token) -> Option<[usize; 2]> {
        self.possessors
            .iter()
            .find_map(|&(at, lines)| (at == token.span).then_some(lines))
    }
}

#[derive(Clone, Debug, PartialEq, Eq)]
pub struct HeadCheck {
    pub order: Vec<Span>,
    pub unit: Span,
    pub requests: usize,
    pub checked: usize,
    pub excluded: Vec<usize>,
}

impl Question {
    pub(super) fn propose(q: &[Token], r: &Resources, neural: bool) -> Self {
        let keys: Vec<_> = q.iter().map(|t| t.key.as_str()).collect();
        let heads = q
            .iter()
            .enumerate()
            .skip(2)
            .filter(|(_, t)| t.word)
            .map(|(i, t)| HeadProposal {
                word: t.span,
                scores: neural.then(|| r.cues.reader.scores(&keys, i)),
            })
            .collect();
        Self {
            degree: q[0].span,
            modifier: q[1].span,
            heads,
        }
    }

    /// The request model orders checks. Evidence that the *complete* unit
    /// occupies the questioned constituent can eliminate a repeated head
    /// inside another nominal. Neither position nor score can do this alone.
    pub(super) fn resolve(
        &self,
        q: &[Token],
        unit: Span,
        turns: &[&str],
        budget: usize,
    ) -> Option<(Span, usize, Option<[i16; 3]>, HeadCheck)> {
        let mut order: Vec<_> = self.heads.iter().collect();
        order.sort_by_key(|p| {
            std::cmp::Reverse(p.scores.map(|mut s| {
                s.sort();
                s[1]
            }))
        });
        let mut options = vec![];
        let mut branches = vec![];
        for p in order {
            let mut add = |reader| {
                options.push(Hypothesis {
                    reader,
                    interpretation: p.word,
                    lineage: 0,
                    citations: vec![self.modifier, p.word],
                    confidence: None,
                })
            };
            add(Specialist::Structure);
            if p.scores
                .is_some_and(|v| v.iter().filter(|&&x| x > 0).count() >= 2)
            {
                add(Specialist::Learned);
            }
            branches.push(Branch {
                inputs: vec![(0, p.word)],
            });
        }
        let binding = Binding {
            alternatives: options,
        };
        // First pass reads the question alone. Only a disputed head
        // triggers retrieval of the premise's independently bound unit.
        let prefix = |at: Span| {
            let i = q.iter().position(|w| w.span == at)?;
            Some((extent(q.get(2..=i)?, turns)?, i))
        };
        let review = adjudication::decide(
            &[binding],
            &branches,
            budget,
            |b| prefix(b.inputs[0].1).ok_or(0),
            |at, _| {
                Some(Revision {
                    at,
                    admissible: self
                        .heads
                        .iter()
                        .filter(|h| prefix(h.word).is_some_and(|(name, _)| same(unit, name, turns)))
                        .map(|h| h.word)
                        .collect(),
                    evidence: vec![unit, self.degree, self.modifier],
                })
            },
        );
        let (name, i) = review.accepted?;
        let p = self.heads.iter().find(|h| h.word == q[i].span)?;
        if !same(name, unit, turns) {
            return None;
        }
        let check = HeadCheck {
            order: branches.iter().map(|b| b.inputs[0].1).collect(),
            unit,
            requests: review.requests,
            checked: review.evaluations,
            excluded: review.excluded.iter().map(|(i, _)| *i).collect(),
        };
        Some((name, i + 1, p.scores, check))
    }
}

/// Unresolved possessors are grammatical anchors, never a transfer
/// of custody to the actor. The reference is local to the current query.
#[derive(Clone, Debug, PartialEq, Eq)]
pub struct Site {
    pub owner: Option<Span>,
    pub aspect: Option<Span>,
    pub reference: Option<Location>,
}

#[derive(Clone, Debug, PartialEq, Eq)]
pub struct Location {
    pub marker: Span,
    pub owner: Option<Span>,
    pub name: Span,
}

impl Site {
    pub(super) fn json(&self, s: fn(Span) -> String) -> String {
        let reference = self.reference.as_ref().map_or_else(
            || "null".into(),
            |r| {
                format!(
                    r#"{{"marker":{},"owner":{},"name":{}}}"#,
                    s(r.marker),
                    r.owner.map_or_else(|| "null".into(), s),
                    s(r.name)
                )
            },
        );
        format!(
            r#"{{"role":"spatial","owner":{},"aspect":{},"reference":{}}}"#,
            self.owner.map_or_else(|| "null".into(), s),
            self.aspect.map_or_else(|| "null".into(), s),
            reference
        )
    }
}

impl Distribution {
    pub(super) fn owner(&self) -> Option<Span> {
        if let Attachment::Spatial(ref site) = self.attachment {
            site.owner
        } else {
            None
        }
    }
    pub(super) fn clear_reference(&mut self) {
        if let Attachment::Spatial(ref mut site) = self.attachment {
            if site.owner.is_none() {
                self.attachment = Attachment::Direct;
            } else {
                site.reference = None;
                site.aspect = None;
            }
        }
    }
}

// This is evidence for a possible correspondence, never an
// entailment that something sent to a destination is still there.
fn spatial_evidence(
    source: Span,
    case: &Token,
    stationary: bool,
    turns: &[&str],
    r: &Resources,
) -> Option<Vec<(Span, usize)>> {
    let cues = &r.cues;
    let lines = if stationary {
        cues.locus(&case.key)?
    } else {
        cues.location(&case.key)?
    };
    let mut addresses = lines.map(|line| (case.span, line)).to_vec();
    let original = source.text(turns)?.to_lowercase();
    if original != case.key {
        if !stationary {
            return None;
        }
        let suffix = original.strip_prefix(&case.key)?;
        addresses.extend(cues.goal(&original)?.map(|n| (source, n)));
        addresses.extend(cues.goal(suffix)?.map(|n| (source, n)));
    }
    Some(addresses)
}

impl Reader<'_> {
    /// Resolve an independently supplied location against the event.
    /// Markers on the question may denote a stationary locus or repeat
    /// the action goal. A shared supersense alone is insufficient.
    pub(super) fn restrict<'a>(
        &self,
        tail: &'a [Token],
        d: &mut Distribution,
        links: &PartialPlan,
    ) -> Option<&'a [Token]> {
        let Some(source) = d.location else {
            return Some(tail);
        };
        if !matches!(d.attachment, Attachment::Direct | Attachment::Spatial(_)) {
            return Some(tail);
        }
        let Some(i) = tail
            .iter()
            .position(|t| links.locations.iter().any(|(s, _)| *s == t.span))
        else {
            return Some(tail);
        };
        let (rest, loc) = tail.split_at(i);
        let [case, det, group @ ..] = loc else {
            return None;
        };
        let name = extent(group, self.turns)?;
        if !same(name, d.groups.2, self.turns) {
            return None;
        }
        let owner = if let Some(lines) = links.owner(det) {
            if !same(det.span, d.owner()?, self.turns) {
                return None;
            }
            d.grammar.extend([(det.span, lines[0]), (name, lines[1])]);
            Some(det.span)
        } else {
            d.grammar
                .push((det.span, *self.r.cues.definite.get(&det.key)?));
            None
        };
        let stationary = rest.len() == 1;
        if stationary {
            let cop = &rest[0];
            d.grammar
                .push((cop.span, self.role(cop, Role::CopularPlural)?));
        }
        d.grammar.extend(spatial_evidence(
            source, case, stationary, self.turns, self.r,
        )?);
        let reference = Location {
            marker: case.span,
            owner,
            name,
        };
        d.attachment = Attachment::Spatial(Site {
            owner: d.owner(),
            aspect: None,
            reference: Some(reference),
        });
        Some(if stationary { &[] } else { rest })
    }
}

impl Distribution {
    pub(super) fn qualify_event(&mut self, aux: Span) -> Option<()> {
        if self.arguments.is_some() || self.actor.is_none() {
            return None;
        }
        match &mut self.attachment {
            Attachment::Spatial(site) => site.aspect = Some(aux),
            Attachment::Direct => {
                self.attachment = Attachment::Spatial(Site {
                    owner: None,
                    reference: None,
                    aspect: Some(aux),
                })
            }
            _ => return None,
        }
        Some(())
    }

    pub(super) fn different_owner(&self, other: &Self, turns: &[&str]) -> bool {
        self.owner()
            .zip(other.owner())
            .is_some_and(|(a, b)| !same(a, b, turns))
            && same(self.units[1], other.units[1], turns)
            && same(self.groups.2, other.groups.2, turns)
    }
}

impl Events {
    pub(super) fn ask_owner(
        &mut self,
        mut a: Distribution,
        mut b: Distribution,
        turns: &[&str],
    ) -> Option<Reply> {
        let group = a.groups.2.text(turns)?;
        let mut result = Reply::new(
            Kind::Clarify,
            format!(
                "Which group did you mean by that count, “{} {group}” or “{} {group}”?",
                a.owner()?.text(turns)?,
                b.owner()?.text(turns)?
            ),
        );
        for d in [&mut a, &mut b] {
            d.application = None;
            d.batch_choice = None;
        }
        result.batches = Some(Box::new([a.clone(), b.clone()]));
        self.current = Some(a);
        self.alternative = Some(b);
        self.paused = false;
        Some(result)
    }

    pub(super) fn owner_choice(
        &mut self,
        turns: &[&str],
        words: &[Token],
        budget: usize,
    ) -> Option<Reply> {
        let (a, b) = (self.current.as_ref()?, self.alternative.as_ref()?);
        let [det, noun @ ..] = words else {
            return None;
        };
        let unit = extent(noun, turns)?;
        if !same(unit, a.groups.2, turns) {
            return None;
        }
        let (mut chosen, other) = if same(det.span, a.owner()?, turns) {
            (a.clone(), b.clone())
        } else if same(det.span, b.owner()?, turns) {
            (b.clone(), a.clone())
        } else {
            return None;
        };
        let label = Span {
            end: unit.end,
            ..det.span
        };
        if !label
            .text(turns)?
            .chars()
            .all(|c| c.is_alphabetic() || c.is_whitespace())
        {
            return None;
        }
        chosen.batch_choice = Some(label);
        let mut reply = chosen.answer(turns, budget)?;
        reply.selected_by = Some(label);
        reply.placement = Some(chosen.clone());
        self.current = Some(chosen);
        self.others.push(other);
        self.alternative = None;
        self.paused = false;
        Some(reply)
    }
}

impl Distribution {
    // Only a fully consumed, stationary request with a conflicting
    // possessive is harmless here. Other failures suspend the event.
    pub(super) fn missing_owner(
        &self,
        turns: &[&str],
        r: &Resources,
        lex: &Predicates,
        budget: usize,
    ) -> Option<Reply> {
        let i = turns.len().checked_sub(1)?;
        let raw = turns[i];
        let words = tokenize(i, raw);
        if !raw.trim_end().ends_with('?')
            || !continuous(&words, turns)
            || self.location.is_none()
            || self.offers_choice()
            || self.needs_object()
        {
            return None;
        }
        let mut links = PartialPlan::at(i, raw, r, lex)?;
        let [q] = links.questions.as_slice() else {
            return None;
        };
        if words.first()?.span != q.degree || !links.caution.is_empty() {
            return None;
        }
        lex.lexical(&words[1].key, QUANTITY)?;
        let (_, end, _, check) = q.resolve(&words, self.units[1], turns, budget.min(1))?;
        let [cop, case, poss, group @ ..] = &words[end..] else {
            return None;
        };
        r.cues.arguments.line(&cop.key, Role::CopularPlural)?;
        spatial_evidence(self.location?, case, true, turns, r)?;
        links.owner(poss)?;
        let name = extent(group, turns)?;
        if !same(name, self.groups.2, turns)
            || self.owner().is_some_and(|x| same(x, poss.span, turns))
        {
            return None;
        }
        links.review = Some(check);
        let mut reply = Reply::new(
            Kind::Observe,
            format!(
                "I can’t establish a count for “{} {}” from the group you described.",
                poss.span.text(turns)?,
                name.text(turns)?
            ),
        );
        reply.partial = Some(links);
        Some(reply)
    }
}

#[cfg(test)]
mod tests {
    use super::*;
    use crate::session::Session;
    #[test]
    fn contrary_scores_cannot_erase_a_modifier() {
        let history = ["eight blue lids", "How many blue lids"];
        let words = tokenize(1, history[1]);
        let q = Question {
            degree: words[0].span,
            modifier: words[1].span,
            heads: vec![
                HeadProposal {
                    word: words[2].span,
                    scores: Some([4; 3]),
                },
                HeadProposal {
                    word: words[3].span,
                    scores: Some([-5; 3]),
                },
            ],
        };
        let unit = Span {
            turn: 0,
            start: 6,
            end: 15,
        };
        assert!(q.resolve(&words, unit, &history, 0).is_none());
        let (span, _, _, check) = q.resolve(&words, unit, &history, 1).unwrap();
        assert_eq!(span.text(&history), Some("blue lids"));
        assert_eq!(check.excluded, vec![0]);
        assert_eq!(check.checked, 3);
        assert!(
            q.resolve(&words, Span { start: 11, ..unit }, &history, 1)
                .is_none()
        );
    }

    #[test]
    #[ignore = "requires pinned EWT and ordinary OEWN data"]
    fn inspect_partial_bindings() {
        use std::{fs, path::Path};
        let root = Path::new(env!("CARGO_MANIFEST_DIR"));
        let pin = crate::grammar::EWT_TRAIN_PIN;
        let input = fs::read_to_string(root.join("../..").join(pin.source)).unwrap();
        let r = Resources::from_pinned_conllu(pin, &input).unwrap();
        let lex = Predicates::load(&root.join("target/release/ordinary-senses-v7.tsv")).unwrap();
        let path = std::env::var_os("COROLLARY_LINK_PROBE");
        let text = path
            .as_ref()
            .map(|p| fs::read_to_string(p).unwrap())
            .unwrap_or_else(|| {
                "I put 2 clips in each of my 5 boxes.\nHow many clips are in my boxes?".into()
            });
        let mut dialog = Session::new(&r, &lex);
        let mut turns = vec![];
        let mut rows = vec![];
        for raw in text.lines() {
            if raw.is_empty() {
                turns.clear();
                dialog = Session::new(&r, &lex);
                continue;
            }
            let turn = turns.len();
            turns.push(raw);
            let plan = PartialPlan::at(turn, raw, &r, &lex).unwrap_or_default();
            let reply = dialog.reply(raw).unwrap();
            let mut row = [
                plan.amounts.len(),
                plan.questions.len(),
                plan.questions.iter().map(|q| q.heads.len()).sum(),
                plan.possessors.len(),
                plan.locations.len(),
                plan.caution.len(),
                0,
                0,
                0,
                0,
                0,
                0,
                0,
                0,
                0,
                0,
            ];
            if let Some(d) = &reply.placement
                && d.application.is_some()
                && let [q] = plan.questions.as_slice()
                && d.requested.is_some_and(|s| s.turn == turn)
            {
                let words = tokenize(turn, raw);
                let start = words.iter().position(|t| t.span == q.degree).unwrap();
                let clause = &words[start..];
                let name = d.requested.unwrap();
                let mut cost = None;
                for order in 0..6 {
                    let mut control = q.clone();
                    for head in &mut control.heads {
                        let token = words.iter().find(|w| w.span == head.word).unwrap();
                        let rank = match order {
                            0 => 0,
                            1 => i16::from(
                                r.usage(token)
                                    .tags
                                    .is_some_and(|tags| tags.tags().contains_key(&Upos::Noun)),
                            ),
                            2..=4 => head.scores.unwrap()[order - 2],
                            _ => continue,
                        };
                        head.scores = Some([rank; 3]);
                    }
                    let (resolved, _, _, check) =
                        control.resolve(clause, d.units[1], &turns, 1).unwrap();
                    assert_eq!(resolved, name);
                    assert_eq!(*cost.get_or_insert(check.checked), check.checked);
                    row[6 + order] =
                        check.order.iter().position(|s| s.end == name.end).unwrap() + 1;
                }
                row[12] = usize::from(q.resolve(clause, d.units[1], &turns, 0).is_some());
                row[13] = cost.unwrap();
                // Direct structural control is supplied the same premise.
                row[14] = usize::from((1..=2).any(|n| {
                    clause
                        .get(2..2 + n)
                        .and_then(|w| extent(w, &turns))
                        .is_some_and(|s| same(s, d.units[1], &turns))
                }));
                row[15] = 1;
            }
            rows.push(row);
        }
        if path.is_none() {
            assert_eq!(rows[0][0], 2);
            assert_eq!(&rows[1][12..], &[0, 6, 1, 1]);
        }
        println!("partial-bindings {rows:?}");
    }
}
