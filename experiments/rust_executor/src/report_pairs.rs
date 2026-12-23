//! Compare reports before constructing a product over individual mentions.
use crate::{
    Span, Token,
    action_inputs::predicates,
    conversion::{UnitId, UnitRef},
    grammar::{Grammar, Upos},
    loc,
    mixed_inputs::{Link, Reading},
    mixed_reasoning::calculate,
    mixed_worker::outcome,
    quote,
    relation_inputs::tokenize,
    routes::{Graph, Path},
};
const ROLE_GROUPS: usize = 32;
const WINDOWS: usize = 128;
const PAIRS: usize = 64;

struct Clause {
    link: Link,
    side: usize,
    support: Vec<(Span, Span, usize)>,
    first: Span,
    last: Span,
}
impl Clause {
    fn render(&self, target: Span, path: &Path, marks: [Span; 2]) -> String {
        let mut amounts = path.amounts;
        amounts.sort_by_key(|q| q.amount_evidence);
        let f = Reading {
            target,
            who: 0,
            owners: self.link.left,
            amounts,
            rate: path.rate,
            output: UnitRef {
                id: UnitId(1),
                evidence: path.requested,
            },
            singular_line: path.singular_line,
            morphology: path.witnesses.clone(),
            marks: Some(marks),
            links: vec![self.link.clone()],
            shared: vec![],
            blocked: None,
        };
        let claims = outcome(calculate(&f, self.side));
        let links = self
            .link
            .spans()
            .into_iter()
            .map(loc)
            .collect::<Vec<_>>()
            .join(",");
        let verbs = self
            .support
            .iter()
            .map(|&(a, b, n)| format!("[{},{},{n}]", loc(a), loc(b)))
            .collect::<Vec<_>>()
            .join(",");
        format!(
            r#"{{"target":{},"marks":[{},{}],"links":[{links}],"side":{},"predicates":[{verbs}],"answers":{claims}}}"#,
            loc(target),
            loc(marks[0]),
            loc(marks[1]),
            self.side
        )
    }
}

fn clauses(
    rows: &[Vec<Token>],
    names: [&str; 4],
    grammar: &Grammar,
    examined: &mut usize,
) -> Option<Vec<Clause>> {
    let mut result = vec![];
    for row in rows {
        if row.iter().any(|t| t.digit) {
            continue;
        }
        let matches = row
            .iter()
            .filter_map(|t| names.iter().position(|&s| s == t.key).map(|i| (i, t.span)))
            .collect::<Vec<_>>();
        for seq in matches.windows(4) {
            if *examined >= WINDOWS {
                return None;
            }
            *examined += 1;
            let mut ordered = seq.to_vec();
            ordered.sort_by_key(|e| e.0);
            if !ordered.iter().enumerate().all(|(i, x)| x.0 == i) {
                continue;
            }
            let link = Link {
                left: [ordered[0].1, ordered[1].1],
                right: [ordered[2].1, ordered[3].1],
            };
            let Some(side) = link.preferred() else {
                continue;
            };
            let support = predicates(&link, rows, grammar)
                .into_iter()
                .filter(|(a, _, _)| {
                    let t = row.iter().find(|t| t.span == *a).unwrap();
                    let g = grammar.evidence(&t.key).unwrap();
                    let n = [Upos::Verb, Upos::Aux]
                        .iter()
                        .filter_map(|tag| g.tags().get(tag))
                        .map(|x| x.occurrences)
                        .sum::<u64>();
                    n >= 2 && n * 2 > g.occurrences()
                })
                .collect();
            result.push(Clause {
                link,
                side,
                support,
                first: seq[0].1,
                last: seq[3].1,
            });
        }
    }
    Some(result)
}

#[derive(Default)]
struct Search {
    groups: usize,
    examined: usize,
    readings: Vec<String>,
    pairs: Vec<[usize; 2]>,
    supported: Vec<usize>,
    question: Option<String>,
}

impl Search {
    fn collect(&mut self, turns: &[&str], path: &Path, g: &Grammar) -> Result<(), &'static str> {
        let rows = turns
            .iter()
            .enumerate()
            .map(|(i, t)| tokenize(i, t))
            .collect::<Vec<_>>();
        let (query, context) = rows.split_last().ok_or("question")?;
        let mut amounts = path.amounts;
        amounts.sort_by_key(|q| q.amount_evidence);
        let mut counts = std::collections::BTreeMap::new();
        for t in context
            .iter()
            .filter(|r| !r.iter().any(|t| t.digit))
            .flatten()
        {
            *counts.entry(t.key.as_str()).or_insert(0usize) += 1;
        }
        let mention = |key: &str| counts.get(key).is_some_and(|&n| n >= 2);
        let titles = |row: &Vec<Token>| {
            row.iter()
                .filter(|t| t.titlecase && mention(&t.key))
                .map(|t| t.span)
                .collect::<Vec<_>>()
        };
        let [a, b] = amounts.map(|q| titles(&context[q.amount_evidence.turn]));
        let other = context
            .iter()
            .filter(|r| !r.iter().any(|t| t.digit))
            .flatten()
            .filter(|t| t.titlecase)
            .map(|t| t.key.as_str())
            .collect::<std::collections::BTreeSet<_>>();
        let key = |s: Span| s.text(turns).unwrap().to_lowercase();
        let targets = titles(query);
        if [targets.len(), a.len(), b.len(), other.len()]
            .into_iter()
            .any(|n| n > ROLE_GROUPS)
        {
            return Err("inventory");
        }
        for target in targets {
            let who = key(target);
            for &x in &a {
                for &y in &b {
                    let (left, right) = (key(x), key(y));
                    if left == right || who == left || who == right {
                        continue;
                    }
                    for &peer in &other {
                        if [who.as_str(), &left, &right].contains(&peer) || !mention(peer) {
                            continue;
                        }
                        if self.groups >= ROLE_GROUPS {
                            return Err("groups");
                        }
                        self.groups += 1;
                        let items =
                            clauses(context, [&who, peer, &left, &right], g, &mut self.examined)
                                .ok_or("windows")?;
                        let base = self.readings.len();
                        self.readings
                            .extend(items.iter().map(|r| r.render(target, path, [x, y])));

                        for (i, first) in items.iter().enumerate() {
                            for (j, second) in items.iter().enumerate().skip(i + 1) {
                                if first.last >= second.first {
                                    continue;
                                }
                                if self.pairs.len() >= PAIRS {
                                    return Err("pairs");
                                }
                                if !first.support.is_empty() && !second.support.is_empty() {
                                    self.supported.push(self.pairs.len());
                                }
                                if self.pairs.is_empty() && first.side != second.side {
                                    let marks = [x, y].map(|s| s.text(turns).unwrap());
                                    self.question = Some(format!(
                                        "Which report should I use for {}, the one assigning {} or the one assigning {}?",
                                        target.text(turns).unwrap(),
                                        marks[first.side],
                                        marks[second.side]
                                    ));
                                }
                                self.pairs.push([base + i, base + j]);
                            }
                        }
                    }
                }
            }
        }
        Ok(())
    }
    fn render(&self, gap: Option<&str>) -> String {
        let choice = |index: Option<usize>| {
            index
                .filter(|_| gap.is_none())
                .map_or("null".into(), |i| i.to_string())
        };
        let all = choice((self.pairs.len() == 1).then_some(0));
        let ask = self
            .question
            .as_deref()
            .filter(|_| self.pairs.len() == 1 && gap.is_none())
            .map_or("null".into(), quote);
        let with_verbs = choice(match self.supported.as_slice() {
            [i] => Some(*i),
            _ => None,
        });
        format!(
            r#"{{"gap":{},"groups":{},"windows":{},"readings":[{}],"pairs":{:?},"supported":{:?},"ask":{ask},"structure":{all},"grammar":{with_verbs}}}"#,
            gap.map_or("null".into(), quote),
            self.groups,
            self.examined,
            self.readings.join(","),
            self.pairs,
            self.supported
        )
    }
}

pub fn compare(turns: &[&str], graph: &Graph, g: &Grammar) -> String {
    let mut search = Search::default();
    let gap = match graph.selected {
        Some(i) if !graph.incomplete => search.collect(turns, &graph.paths[i], g).err(),
        _ => Some("route"),
    };
    search.render(gap)
}

#[cfg(test)]
mod tests {
    use super::*;
    fn parts(messages: &[&str], visited: &mut usize) -> Option<Vec<Clause>> {
        let g = Grammar::from_conllu(
            "train",
            "1\ttook\t_\tVERB\t_\t_\t0\troot\t_\t_\n2\ttook\t_\tVERB\t_\t_\t0\troot\t_\t_\n\n",
        )
        .unwrap();
        let rows = messages
            .iter()
            .enumerate()
            .map(|(i, s)| tokenize(i, s))
            .collect::<Vec<_>>();
        clauses(&rows, ["ivy", "kai", "peach", "lime"], &g, visited)
    }
    #[test]
    fn symmetric_reversals_and_overlap() {
        let cases = [
            ("Kai took Lime, Ivy took Peach.", 0),
            ("Ivy took Lime, Kai took Peach.", 1),
            ("Lime took Kai, Peach took Ivy.", 0),
        ];
        for (message, side) in cases {
            let t = [
                "Ivy and Kai mentioned Peach and Lime.",
                message,
                "Ivy took Lime and Kai took Peach.",
            ];
            let readings = parts(&t, &mut 0).unwrap();
            assert_eq!(readings.len(), 2);
            assert_eq!(readings[0].side, side);
            assert_eq!(readings[1].side, 1);
            assert!(readings.iter().all(|r| r.support.len() == 1));
        }
        let t = ["Ivy took Peach and Kai took Lime, Ivy took Peach."];
        let readings = parts(&t, &mut 0).unwrap();
        assert!(readings.len() > 1);
        assert!(readings.last().unwrap().first <= readings[0].last);
    }
    #[test]
    fn an_unfamiliar_predicate_does_not_erase_the_structure() {
        let rows = parts(&["Ivy plimmed Peach and Kai plimmed Lime."], &mut 0).unwrap();
        assert!(rows[0].support.is_empty());
        assert_eq!(rows[0].side, 0);
    }
    #[test]
    fn incomplete_evidence_is_never_selected() {
        assert!(parts(&["Ivy took Peach. Kai took Lime."], &mut WINDOWS.clone()).is_none());
        let s = Search {
            pairs: vec![[0, 1]],
            supported: vec![0],
            ..Default::default()
        };
        for gap in ["groups", "inventory", "windows", "pairs", "route"] {
            assert!(
                s.render(Some(gap))
                    .ends_with(r#""structure":null,"grammar":null}"#)
            );
        }
    }
}
