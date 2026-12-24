//! A counted grammatical subject can be the denominator without
//! being the person who performed a placement. Check the complement
//! independently of the numerical consequences.
use super::*;
use crate::{
    adjudication::{self, Binding, Branch, Hypothesis, Revision, Specialist},
    arguments::ObjectArc,
    predicates::INDIVIDUAL,
};

#[derive(Clone, Debug, PartialEq, Eq)]
pub struct CountedArguments {
    pub subject: Span,
    pub marker: Span,
    pub object_head: Span,
    /// An adjunct is part of the scope even if it is not a counted unit.
    pub adjunct: Option<Span>,
    pub adjunct_host: Option<Span>,
    pub alternatives: Vec<ObjectArc>,
    pub requests: usize,
}

impl CountedArguments {
    pub(super) fn json(&self, s: fn(Span) -> String) -> String {
        let options = self
            .alternatives
            .iter()
            .map(|x| x.json(s))
            .collect::<Vec<_>>()
            .join(",");
        format!(
            r#","arguments":{{"subject":{},"marker":{},"object_head":{},"adjunct":{},"adjunct_host":{},"alternatives":[{}],"requests":{}}}"#,
            s(self.subject),
            s(self.marker),
            s(self.object_head),
            self.adjunct.map_or_else(|| "null".into(), s),
            self.adjunct_host.map_or_else(|| "null".into(), s),
            options,
            self.requests
        )
    }

    // Check the grammatical proposal against the *question*, including
    // follow-ups in later turns. Do not use a predicted head as its own
    // verifying evidence. A repeated head inside a PP stays out of scope.
    pub(super) fn verify(
        &self,
        turns: &[&str],
        amount: Span,
        requested: Span,
        budget: usize,
    ) -> Option<usize> {
        let name = requested
            .text(turns)?
            .split_whitespace()
            .last()?
            .to_lowercase();
        let supports = |s: Span| {
            s.turn == amount.turn
                && s.start > amount.end
                && !self
                    .adjunct
                    .is_some_and(|p| s.start >= p.start && s.end <= p.end)
                && s.text(turns).is_some_and(|w| w.to_lowercase() == name)
        };
        let mut hypotheses = vec![];
        let mut branches = vec![];
        for arc in &self.alternatives {
            let mut add = |reader, lineage| {
                hypotheses.push(Hypothesis {
                    reader,
                    interpretation: arc.object,
                    lineage,
                    citations: vec![arc.predicate.span, arc.object],
                    confidence: None,
                })
            };
            add(Specialist::Structure, 0);
            if arc
                .logits
                .is_some_and(|scores| scores.iter().filter(|s| **s > 0).count() >= 2)
            {
                add(Specialist::Learned, 1);
            }
            branches.push(Branch {
                inputs: vec![(0, arc.object)],
            });
        }
        let result = adjudication::decide(
            &[Binding {
                alternatives: hypotheses,
            }],
            &branches,
            budget,
            |plan| {
                let head = plan.inputs[0].1;
                supports(head).then_some(head).ok_or(0)
            },
            |at, _| {
                Some(Revision {
                    at,
                    admissible: self
                        .alternatives
                        .iter()
                        .map(|x| x.object)
                        .filter(|s| supports(*s))
                        .collect(),
                    evidence: vec![self.subject, amount, requested],
                })
            },
        );
        if result.accepted? != self.object_head {
            return None;
        }
        Some(result.requests)
    }
}

impl Reader<'_> {
    // Only accept an independent location with its own definite
    // nominal. The head is also available to the object reader.
    fn place(&self, ts: &[Token], grammar: &mut Vec<(Span, usize)>) -> Option<Span> {
        let [case, det, head] = ts else { return None };
        let lines = self.r.cues.location(&case.key)?;
        let article = *self.r.cues.definite.get(&det.key)?;
        let noun = self.r.observed_singular(&head.key)?;
        grammar.extend(lines.map(|n| (case.span, n)));
        grammar.extend([(det.span, article), (head.span, noun)]);
        Some(Span {
            end: head.span.end,
            ..case.span
        })
    }

    fn object_links(&self, ts: &[Token], v: usize, predicate: Witness) -> Option<Vec<ObjectArc>> {
        let words: Vec<_> = ts
            .iter()
            .map(|t| t.span.text(self.turns).map(str::to_lowercase))
            .collect::<Option<_>>()?;
        let keys = words.iter().map(String::as_str).collect::<Vec<_>>();
        let mut arcs = vec![];
        for (i, t) in ts.iter().enumerate() {
            if i == v || !t.word {
                continue;
            }
            let tags = self.r.usage(t).tags;
            if tags.is_some_and(|e| e.tags().keys().all(|x| x.closed_class())) {
                continue;
            }
            let logits =
                (self.head != Head::Structural).then(|| self.r.cues.arcs.scores(&keys, v, i));
            arcs.push(ObjectArc {
                predicate,
                object: t.span,
                logits,
            });
        }
        // Only order. Do not drop contrary links. Unknown heads stay
        // eligible and all three seeds have the same training lineage.
        arcs.sort_by_key(|arc| {
            std::cmp::Reverse(arc.logits.map(|mut s| {
                s.sort();
                s[1]
            }))
        });
        Some(arcs)
    }

    fn quantified(
        &self,
        ts: &[Token],
        group: bool,
        proof: &mut Vec<(Span, usize)>,
    ) -> Option<(Nominal, Span, Option<Span>)> {
        let split = ts
            .iter()
            .enumerate()
            .skip(2)
            .find_map(|(i, t)| self.r.cues.location(&t.key).is_some().then_some(i))
            .unwrap_or(ts.len());
        let adjunct = if split < ts.len() {
            Some(self.place(&ts[split..], proof)?)
        } else {
            None
        };
        let raw = self.turns[ts.first()?.span.turn];
        let (mut n, span) = self.nominal(ts, 0, split, raw)?;
        if group {
            self.plural(ts, 0, split, &mut n)?;
        }
        Some((n, span, adjunct))
    }

    pub(super) fn inventory(
        &self,
        body: &[Token],
        change: Option<Span>,
        previous: Option<&Distribution>,
    ) -> Option<Distribution> {
        let cues = &self.r.cues;
        if change.is_some() != previous.is_some()
            || body.iter().any(|t| self.r.usage(t).caution_line.is_some())
        {
            return None;
        }
        let mut indices = body
            .iter()
            .enumerate()
            .filter_map(|(i, t)| t.digit.then_some(i));
        let (g, i) = (indices.next()?, indices.next()?);
        if indices.next().is_some() {
            return None;
        }
        // Reject punctuation which would join independent fragments.
        let clause = Span {
            end: body.last()?.span.end,
            ..body.first()?.span
        };
        if !clause
            .text(self.turns)?
            .chars()
            .all(|c| c.is_alphanumeric() || c.is_whitespace())
        {
            return None;
        }
        let mut markers = body.iter().enumerate().filter_map(|(m, w)| {
            let tag = if m + 1 == body.len() {
                INDIVIDUAL
            } else {
                DISTRIBUTIVE
            };
            Some((m, self.lex.lexical(&w.key, tag)?))
        });
        let (m, code) = markers.next()?;
        if markers.next().is_some() {
            return None;
        }
        let marker = &body[m];
        let mut grammar = vec![];
        let subject = m < g;
        let mut group_end = None;
        let mut item_end = body.len();
        if subject {
            // Quantifier as subject and a partitive complement.
            let [_, case, rest @ ..] = &body[..g] else {
                return None;
            };
            if m != 0 {
                return None;
            }
            grammar.push((marker.span, cues.frames.distribution(&marker.key, true)?));
            grammar.push((case.span, cues.partitive(&case.key)?));
            match rest {
                [] => {}
                [det] => grammar.push((det.span, *cues.definite.get(&det.key)?)),
                _ => return None,
            }
        } else {
            if g != 0 {
                return None;
            }
            if m + 1 == body.len() {
                item_end = m;
            } else {
                grammar.push((marker.span, cues.frames.distribution(&marker.key, false)?));
                group_end = Some(m);
            }
        }
        // A finite governor must have both dependants, with all
        // intervening words accounted for. A modal or a second verb
        // cannot silently become part of a quantity.
        let mut verbs = body.iter().enumerate().filter_map(|(v, t)| {
            if v <= g || v >= i {
                return None;
            }
            Some((
                v,
                self.lex.inventory(t)?,
                cues.frames.transitive(&t.key, subject)?,
            ))
        });
        let (v, predicate, lines) = verbs.next()?;
        if verbs.next().is_some() || v + 1 != i || group_end.is_some_and(|e| e + 1 != v) {
            return None;
        }
        let alternatives = self.object_links(body, v, predicate)?;
        let (group, source, left) =
            self.quantified(body.get(g..group_end.unwrap_or(v))?, true, &mut grammar)?;
        let (items, target, right) =
            self.quantified(body.get(i..item_end)?, false, &mut grammar)?;
        if left.is_some() && right.is_some() {
            return None;
        }
        let adjunct = left.or(right);
        let head = |s: Span| body.iter().find(|t| t.span.end == s.end);
        let (a, b) = (head(source)?, head(target)?);
        if a.key == b.key
            || self
                .r
                .usage(b)
                .tags
                .is_some_and(|e| e.tags().keys().all(|x| x.closed_class()))
        {
            return None;
        }
        grammar.extend([
            (a.span, lines[0]),
            (predicate.span, lines[1]),
            (b.span, lines[2]),
            (predicate.span, lines[3]),
        ]);
        let links = CountedArguments {
            subject: source,
            marker: marker.span,
            object_head: b.span,
            adjunct,
            adjunct_host: left.map(|_| source).or_else(|| right.map(|_| target)),
            alternatives,
            requests: 0,
        };

        let n = body[g].key.parse::<u64>().ok().filter(|x| *x > 0)?;
        let per_group = body[i].key.parse::<u64>().ok().filter(|x| *x > 0)?;
        let mut d = Distribution {
            actor: None,
            attachment: Attachment::Direct,
            arguments: Some(links),
            location: adjunct,
            batch_choice: None,
            predicate,
            group,
            groups: (body[g].span, n, source),
            items,
            units: [source, target],
            per_group,
            requested: None,
            question_action: None,
            scores: None,
            grammar,
            senses: vec![(marker.span, code)],
            numbers: vec![],
            replacement: None,
            application: None,
        };
        if let Some(old) = previous {
            if !old.same_scope(&d, self.turns)
                || !same(old.units[1], target, self.turns)
                || (old.per_group == per_group) == (old.groups.1 == n)
            {
                return None;
            }
            let amount = if old.per_group == per_group {
                old.groups.0
            } else {
                old.items.amount
            };
            d.replacement = Some((change?, amount, old.predicate));
            d.batch_choice = old.batch_choice;
            d.grammar.extend(&old.grammar);
            d.numbers.extend(&old.numbers);
            d.senses.extend(&old.senses);
        }
        Some(d)
    }
}

#[cfg(test)]
mod tests {
    use super::*;
    use crate::session::Session;
    use std::{fs, path::Path};
    /// Conditional retention given the same verified frame. The session
    /// replay below separately counts answers with all learned votes off.
    fn ranks(a: &CountedArguments, turns: &[&str], r: &Resources) -> [usize; 7] {
        let words = tokenize(a.subject.turn, turns[a.subject.turn]);
        let index = |s| words.iter().position(|t| t.span == s).unwrap();
        let mut links = a.alternatives.clone();
        let verb = index(links[0].predicate.span);
        let mut ranks = [0; 7];
        for (order, rank) in ranks.iter_mut().enumerate() {
            links.sort_by_key(|link| {
                let j = index(link.object);
                let noun = r.usage(&words[j]).tags.is_some_and(|e| {
                    let n = e
                        .tags()
                        .iter()
                        .filter(|(tag, _)| matches!(tag, Upos::Noun | Upos::Propn))
                        .map(|(_, f)| f.occurrences)
                        .sum::<u64>();
                    2 * n > e.occurrences()
                });
                let mut x = link.logits.unwrap();
                let score = match order {
                    0 => -(j as i32),                                      // fixed
                    1 => j as i32,                                         // last
                    2 => 1000 * i32::from(noun) - j.abs_diff(verb) as i32, // proximity
                    3..=5 => x[order - 3] as i32,
                    _ => {
                        x.sort();
                        x[1] as i32
                    }
                };
                (std::cmp::Reverse(score), j)
            });
            *rank = links
                .iter()
                .position(|x| x.object == a.object_head)
                .unwrap()
                + 1;
        }
        ranks
    }

    #[test]
    #[ignore = "requires pinned EWT and ordinary OEWN data"]
    fn count_argument_controls() {
        let root = Path::new(env!("CARGO_MANIFEST_DIR"));
        let pin = crate::grammar::EWT_TRAIN_PIN;
        let text = fs::read_to_string(root.join("../..").join(pin.source)).unwrap();
        let r = Resources::from_pinned_conllu(pin, &text).unwrap();
        let p = || Predicates::load(&root.join("target/release/ordinary-senses-v6.tsv")).unwrap();
        let (lex, grammar) = (p(), p().with_policy(Policy::Structural));
        let make = || (Session::new(&r, &lex), Session::new(&r, &grammar));
        let (mut joint, mut basic) = make();
        let probe = std::env::var_os("COROLLARY_ARGUMENT_PROBE");
        let inputs = probe
            .as_ref()
            .map(|f| fs::read_to_string(f).unwrap())
            .unwrap_or_else(|| {
                "Each of 3 boxes has 7 books on the shelf. How many books?\nHow many books?".into()
            });
        let mut history = Vec::new();
        let mut totals = [0usize; 11];
        let mut outputs = Vec::new();
        for (i, line) in inputs.lines().enumerate() {
            if line.is_empty() {
                history.clear();
                (joint, basic) = make();
                continue;
            }
            history.push(line);
            let (a, b) = (joint.reply(line).unwrap(), basic.reply(line).unwrap());
            let get = |x: &Reply| {
                let d = x.placement.as_ref()?;
                d.arguments.as_ref()?;
                Some(d.application.as_ref()?.value)
            };
            let pair = [get(&a).unwrap_or(0), get(&b).unwrap_or(0)];
            outputs.push(pair);
            if pair[0] == 0 {
                continue;
            }
            let d = a.placement.unwrap();
            let links = d.arguments.unwrap();
            let request = d.requested.unwrap();
            let ranking = ranks(&links, &history, &r);
            totals[0] += 1;
            for (count, rank) in totals[1..8].iter_mut().zip(ranking) {
                *count += usize::from(rank == 1);
            }
            for budget in 0..=1 {
                let test =
                    |x: &CountedArguments| x.verify(&history, d.items.amount, request, budget);
                let mut stripped = links.clone();
                stripped.alternatives.reverse();
                for arc in &mut stripped.alternatives {
                    arc.logits = None;
                }
                assert_eq!(test(&links), test(&stripped));
                totals[8 + budget] += usize::from(test(&links).is_some());
            }
            totals[10] += usize::from(pair[0] == pair[1]);
            println!("rank {i} {ranking:?}");
        }
        if probe.is_none() {
            assert_eq!(outputs, [[21, 21], [21, 21]]);
            assert_eq!(&totals[8..10], &[0, 2]);
            assert_eq!(totals[2], 0);
        }
        println!("argument-values {outputs:?}");
        println!("argument-summary {totals:?}");
    }
}
