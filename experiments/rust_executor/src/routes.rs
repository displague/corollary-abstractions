//! A quantity may already have the requested unit, or reach it by
//! conversion. Neither owner's path constrains the other to be direct.
use crate::{
    Span, Token,
    action_inputs::{amount, identifiers, unit_rate},
    attachment_worker::Pool,
    conversion::{Quantity, Ratio},
    loc,
    mixed_inputs::Knowledge,
    relation_inputs::tokenize,
};
use std::collections::BTreeMap;

pub struct Path {
    pub requested: Span,
    pub amounts: [Quantity; 2],
    pub rate: Option<Ratio>,
    pub singular_line: usize,
    pub witnesses: Vec<usize>,
    heads: [usize; 2],
    rate_head: Option<usize>,
    score: f64,
    linked: bool,
}

#[derive(Default)]
pub struct Graph {
    pub paths: Vec<Path>,
    pub selected: Option<usize>,
    pub incomplete: bool,
    review: Option<String>,
}

fn number(n: Option<usize>) -> String {
    n.map_or("null".into(), |v| v.to_string())
}

impl Graph {
    fn unique(&self, linked: bool) -> Option<usize> {
        if self.incomplete {
            return None;
        }
        let eligible = || {
            self.paths
                .iter()
                .enumerate()
                .filter(|(_, p)| !linked || p.linked)
        };
        let top = eligible().map(|(_, p)| p.score).reduce(f64::max)?;
        let mut near = eligible().filter(|(_, p)| (p.score - top).abs() <= 1e-7);
        let (i, _) = near.next()?;
        near.next().is_none().then_some(i)
    }
    pub fn render(&self) -> String {
        let data=self.paths.iter().map(|p|{
            let base=p.rate.map_or("null".into(),|r|loc(r.left.unit.evidence));
            let via=p.amounts.map(|q|q.unit.id.0==0);
            format!(r#"{{"heads":{:?},"unit":{},"rate":{},"base":{base},"via":{via:?},"score":{},"linked":{},"witnesses":{:?}}}"#,
                p.heads,loc(p.requested),number(p.rate_head),p.score,p.linked,p.witnesses)
        }).collect::<Vec<_>>().join(",");
        format!(
            r#"{{"paths":[{data}],"incomplete":{},"top":{},"initial":{},"selected":{},"review":{}}}"#,
            self.incomplete,
            number(self.unique(false)),
            number(self.unique(true)),
            number(self.selected),
            self.review.as_deref().unwrap_or("null")
        )
    }
}

// Addresses are specific occurrences in the rate message. Preserve distinct
// occurrences of the same base even if they imply identical arithmetic.
fn witness(pool: &Pool, i: usize, base: &Token) -> Option<Vec<usize>> {
    if base.key == pool.heads[i].spelling {
        return Some(vec![]);
    }
    let evidence = pool.inflections.get(&(i, base.span))?;
    evidence.selected.then(|| {
        evidence
            .exact
            .iter()
            .chain(&evidence.related)
            .copied()
            .collect()
    })
}

fn expand(turns: &[&str], k: &Knowledge, pool: &Pool, graph: &mut Graph) -> Option<()> {
    if pool.incomplete {
        return None;
    }
    let rows = turns
        .iter()
        .enumerate()
        .map(|(i, t)| tokenize(i, t))
        .collect::<Vec<_>>();
    let (question, context) = rows.split_last()?;
    let observations = context
        .iter()
        .flatten()
        .filter(|t| t.digit)
        .map(|t| t.span.turn)
        .collect::<Vec<_>>();
    if question.iter().any(|t| t.digit)
        || observations.len() != 3
        || observations.windows(2).any(|w| w[0] == w[1])
    {
        return Some(());
    }
    let mut links = BTreeMap::new();
    let mut budget = 32768usize;
    for target in question.iter().filter(|t| t.word) {
        for (i, a) in pool.heads.iter().enumerate() {
            for (j, b) in pool.heads.iter().enumerate().skip(i + 1) {
                budget = budget.checked_sub(1)?;
                if a.number.turn == b.number.turn {
                    continue;
                }
                let via = [a, b].map(|head| head.spelling != target.key);
                let direct = via == [false, false];
                if !direct && !pool.heads.iter().any(|h| h.spelling == target.key) {
                    continue;
                }
                let (Some(x), Some(y)) = (
                    amount(a, u32::from(!via[0]), turns),
                    amount(b, u32::from(!via[1]), turns),
                ) else {
                    continue;
                };
                let amounts = [x, y];
                let linked = *links.entry((i, j)).or_insert_with(|| {
                    identifiers(context, &amounts, &k.grammar)
                        .iter()
                        .all(|r| !r.is_empty())
                });
                let other = pool
                    .heads
                    .iter()
                    .enumerate()
                    .filter(|(_, h)| ![a.number.turn, b.number.turn].contains(&h.number.turn));
                let mut push = |rate_head, rate, singular_line, witnesses, extra: f64| {
                    if graph.paths.len() >= 256 {
                        return None;
                    }
                    graph.paths.push(Path {
                        requested: target.span,
                        heads: [i, j],
                        amounts,
                        rate,
                        rate_head,
                        singular_line,
                        witnesses,
                        score: a.score + b.score + extra,
                        linked,
                    });
                    Some(())
                };
                if direct {
                    let ignored = other.map(|(_, h)| h.score).reduce(f64::max).unwrap_or(0.);
                    push(None, None, 0, vec![], ignored)?;
                    continue;
                }
                for (r, h) in other.filter(|(_, h)| h.spelling == target.key) {
                    let Some(right) = amount(h, 1, turns) else {
                        continue;
                    };
                    for base in context[h.number.turn]
                        .iter()
                        .filter(|t| t.word && t.span != h.word)
                    {
                        budget = budget.checked_sub(1)?;
                        let Some(support) = [i, j]
                            .iter()
                            .zip(via)
                            .filter(|(_, v)| *v)
                            .map(|(&idx, _)| witness(pool, idx, base))
                            .collect::<Option<Vec<_>>>()
                        else {
                            continue;
                        };
                        let (rate, line) = unit_rate(context, k, base.span, right);
                        push(Some(r), Some(rate), line, support.concat(), h.score)?;
                    }
                }
            }
        }
    }
    Some(())
}

pub fn enumerate(turns: &[&str], k: &Knowledge, pool: &Pool) -> Graph {
    let mut graph = Graph::default();
    graph.incomplete = expand(turns, k, pool, &mut graph).is_none();
    graph.selected = graph.unique(true);
    graph
}

impl Graph {
    /// A tie in unit paths is earlier than the dispute over which owner
    /// gets which amount. Seek participant support without evaluating a
    /// preferred answer, and retain the unsupported branch identities.
    pub fn reconsider(&mut self, turns: &[&str], k: &Knowledge, pool: &Pool) {
        use crate::action_inputs::{gather, local};
        use crate::adjudication::{
            self, Binding, Branch, Hypothesis, Limits, Revision, Specialist,
        };
        if self.incomplete || self.selected.is_some() {
            return;
        }
        let Some(top) = self
            .paths
            .iter()
            .filter(|p| p.linked)
            .map(|p| p.score)
            .reduce(f64::max)
        else {
            return;
        };
        let ties = self
            .paths
            .iter()
            .enumerate()
            .filter(|(_, p)| p.linked && (p.score - top).abs() <= 1e-7)
            .map(|(i, _)| i)
            .collect::<Vec<_>>();
        let pool_binding = Binding {
            alternatives: ties
                .iter()
                .map(|&i| {
                    let p = &self.paths[i];
                    let mut citations = vec![p.requested];
                    for q in &p.amounts {
                        citations.extend([q.amount_evidence, q.unit.evidence])
                    }
                    if let Some(rate) = p.rate {
                        citations.extend([
                            rate.left.unit.evidence,
                            rate.right.amount_evidence,
                            rate.right.unit.evidence,
                        ])
                    }
                    Hypothesis {
                        interpretation: i,
                        reader: Specialist::Structure,
                        lineage: 1,
                        citations,
                        confidence: None,
                    }
                })
                .collect(),
        };
        let branches = ties
            .iter()
            .map(|&i| Branch {
                inputs: vec![(0, i)],
            })
            .collect::<Vec<_>>();
        let mut matches = BTreeMap::<usize, Vec<Span>>::new();
        let amounts = self.paths.iter().map(|p| p.amounts).collect::<Vec<_>>();
        let mut truncated = false;
        let trace = adjudication::bounded_with_evidence(
            &[pool_binding],
            &branches,
            Limits {
                proposals: 16,
                nodes: 32,
                requests: 1,
            },
            |b| Ok(b.inputs[0].1),
            |at, _| {
                for &i in &ties {
                    self.selected = Some(i);
                    let trial = gather(turns, k, pool, Some(self));
                    self.selected = None;
                    if trial.gap == Some("limit") {
                        truncated = true;
                        return None;
                    }
                    if let Some(c) = trial
                        .frames
                        .iter()
                        .find(|c| local(&c.reading.links[0]).is_some())
                    {
                        let f = &c.reading;
                        let mut spans = f.links[0].spans();
                        spans.extend(f.marks.unwrap());
                        spans.push(f.target);
                        matches.insert(i, spans);
                    }
                }
                if matches.is_empty() {
                    return None;
                }
                Some(Revision {
                    at,
                    admissible: matches.keys().copied().collect(),
                    evidence: matches.values().flatten().copied().collect(),
                })
            },
            |_, r| {
                r.evidence.len() == r.admissible.len() * 7
                    && r.evidence
                        .chunks_exact(7)
                        .zip(&r.admissible)
                        .all(|(a, &id)| {
                            let link = crate::mixed_inputs::Link {
                                left: [a[0], a[1]],
                                right: [a[2], a[3]],
                            };
                            if local(&link).is_none()
                                || a[6].turn + 1 != turns.len()
                                || !(0..2).all(|i| {
                                    a[i + 4].turn == amounts[id][i].amount_evidence.turn
                                        && a[i + 4] != amounts[id][i].unit.evidence
                                })
                            {
                                return false;
                            }
                            let words = a
                                .iter()
                                .map(|s| s.text(turns).map(str::to_lowercase))
                                .collect::<Option<Vec<_>>>();
                            words.is_some_and(|w| {
                                w[0] != w[1] && w[0..2].contains(&w[6]) && w[2..4] == w[4..6]
                            })
                        })
            },
        );
        self.selected = trace.accepted;
        let found = matches
            .iter()
            .map(|(id, spans)| {
                format!(
                    "[{id},[{}]]",
                    spans.iter().copied().map(loc).collect::<Vec<_>>().join(",")
                )
            })
            .collect::<Vec<_>>()
            .join(",");
        let excluded = trace
            .excluded
            .iter()
            .map(|&(a, b)| [a, b])
            .collect::<Vec<_>>();
        self.review = Some(format!(
            r#"{{"ties":{ties:?},"stop":"{:?}","requests":{},"checks":{},"found":[{found}],"truncated":{truncated},"excluded":{excluded:?},"pending":{:?},"live":{:?}}}"#,
            trace.stop, trace.requests, trace.evaluations, trace.pending, trace.surviving
        ));
    }
}

#[cfg(test)]
mod tests {
    use super::*;
    use crate::{
        attachment_worker::Head, grammar::Grammar, scope_cues::Cues, unit_lexicon::Lexicon,
    };
    fn trial(turns: &[&str], truncated: bool) -> Graph {
        let corpus =
            "# newdoc id = doc\n# sent_id = one\n1\tgets\tget\tVERB\tVB\t_\t0\troot\t_\t_\n\n";
        let k = Knowledge {
            grammar: Grammar::from_conllu("test", corpus).unwrap(),
            cues: Cues::train(corpus),
            nouns: Lexicon::from_conllu("test", corpus).unwrap(),
        };
        let heads = turns
            .iter()
            .enumerate()
            .filter_map(|(i, t)| {
                let row = tokenize(i, t);
                let j = row.iter().position(|n| n.digit)?;
                let word = &row[j + 1];
                Some(Head {
                    number: row[j].span,
                    word: word.span,
                    spelling: word.key.clone(),
                    offset: 1,
                    score: 1.,
                    counts: None,
                    features: vec![],
                })
            })
            .collect();
        let pool = Pool {
            heads,
            joins: vec![],
            inflections: Default::default(),
            incomplete: truncated,
        };
        let mut g = enumerate(turns, &k, &pool);
        g.reconsider(turns, &k, &pool);
        g
    }

    #[test]
    fn direct_and_converted_paths_are_independent() {
        for (a, b, uses) in [
            ("oak 2 pin", "elm 8 pin", [1, 1]),
            ("oak 2 kit", "elm 8 pin", [0, 1]),
            ("oak 2 pin", "elm 8 kit", [1, 0]),
            ("oak 2 kit", "elm 8 kit", [0, 0]),
        ] {
            let turns = [
                "kit 4 pin",
                a,
                b,
                "Amal gets oak and Bella gets elm",
                "Amal pin",
            ];
            let g = trial(&turns, false);
            let path = &g.paths[g.selected.unwrap()];
            assert_eq!(path.amounts.map(|q| q.unit.id.0), uses);
            assert_eq!(path.rate.is_some(), uses.contains(&0));
            let partial = trial(&turns, true);
            assert!(partial.incomplete && partial.selected.is_none() && partial.review.is_none());
        }
    }

    #[test]
    fn revisit_unit_tie_only_on_new_local_evidence() {
        let mut turns = [
            "kit 4 pin",
            "oak 2 kit",
            "elm 8 pin",
            "kit",
            "Amal gets oak and Bella gets elm",
            "Amal pin",
        ];
        let g = trial(&turns, false);
        assert!(g.unique(true).is_none() && g.review.is_some());
        assert_eq!(g.paths[g.selected.unwrap()].heads, [1, 2]);
        turns[0] = "kit 4 pin kit";
        let ambiguous = trial(&turns, false);
        assert!(ambiguous.selected.is_none() && ambiguous.review.is_some());
        turns[0] = "kit kit kit kit kit kit kit kit kit kit kit kit kit kit kit kit kit 4 pin";
        let capped = trial(&turns, false);
        assert!(capped.selected.is_none() && capped.review.unwrap().contains("Budget"));
    }
}
