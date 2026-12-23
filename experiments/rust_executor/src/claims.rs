//! Adjudicate the evidence for an ownership relation, separately from
//! either the conditional calculation or a permission to write state.
use crate::{
    Span, Token,
    action_inputs::{Alternatives, local},
    adjudication::{self, Binding, Branch, Hypothesis, Limits, Revision, Specialist},
    grammar::{Grammar, Upos},
    loc, quote,
    relation_inputs::tokenize,
};

#[derive(Clone, Debug, PartialEq, Eq)]
struct List {
    members: [Span; 4],
    conjunctions: [(Span, usize); 2],
}

fn coordinated(row: &[Token], named: &[&Token], grammar: &Grammar) -> Option<List> {
    let [a, b, c, d] = named else { return None };
    let join = |left: &Token, right: &Token| {
        let mut middle = row
            .iter()
            .filter(|t| left.span.end <= t.span.start && t.span.end <= right.span.start);
        let word = middle.next()?;
        if middle.next().is_some() {
            return None;
        }
        let info = grammar.evidence(&word.key)?;
        let tag = info.tags().get(&Upos::Cconj)?;
        (tag.occurrences >= 2 && tag.occurrences * 2 > info.occurrences())
            .then_some((word.span, tag.first_line))
    };
    Some(List {
        members: [a.span, b.span, c.span, d.span],
        conjunctions: [join(a, b)?, join(c, d)?],
    })
}

impl List {
    fn citations(&self) -> Vec<Span> {
        let mut v = self.members.to_vec();
        v.extend(self.conjunctions.map(|c| c.0));
        v
    }
    fn render(&self) -> String {
        let words = self.members.map(loc).join(",");
        let joins = self
            .conjunctions
            .map(|(s, n)| format!("[{},{}]", loc(s), n))
            .join(",");
        format!(r#"{{"members":[{words}],"joins":[{joins}]}}"#)
    }
}

#[derive(Default)]
struct Evidence {
    lists: Vec<List>,
    unresolved: Vec<Span>,
    remaining: Vec<usize>,
}

fn participants(turns: &[&str], g: &Grammar, alt: &Alternatives, chosen: usize) -> Evidence {
    let mut result = Evidence::default();
    let reading = &alt.frames[chosen].reading;
    let relation = &reading.links[0];
    let anchors = relation.spans();
    let names = anchors
        .iter()
        .map(|s| s.text(turns).unwrap().to_lowercase())
        .collect::<Vec<_>>();
    let at = anchors[0].turn;
    for (turn, msg) in turns[..turns.len() - 1].iter().enumerate() {
        let row = tokenize(turn, msg);
        let mentioned = row
            .iter()
            .filter(|t| names.contains(&t.key))
            .collect::<Vec<_>>();
        if mentioned.is_empty() {
            continue;
        }
        if turn == at {
            result.unresolved.extend(
                mentioned
                    .iter()
                    .filter(|t| !anchors.contains(&t.span))
                    .map(|t| t.span),
            );
            continue;
        }
        // The two lot measurements and the common rate have already been
        // selected. Only the selected lot identifiers are accounted for.
        if row.iter().any(|t| t.digit) {
            result.unresolved.extend(
                mentioned
                    .iter()
                    .filter(|t| !reading.marks.unwrap().contains(&t.span))
                    .map(|t| t.span),
            );
            continue;
        }
        if turn < at
            && mentioned.len() == 4
            && names
                .iter()
                .all(|s| mentioned.iter().filter(|t| *s == t.key).count() == 1)
            && names[..2].contains(&mentioned[0].key) == names[..2].contains(&mentioned[1].key)
            && let Some(list) = coordinated(&row, &mentioned, g)
        {
            result.lists.push(list);
        } else {
            result.unresolved.extend(mentioned.iter().map(|t| t.span))
        }
    }
    // A different reading on the same claim or with a different person
    // cannot be discounted merely because some list also exists.
    for (i, c) in alt.frames.iter().enumerate() {
        if i == chosen {
            continue;
        }
        let spans = c.reading.links[0].spans();
        let on_list = |s: &Span| result.lists.iter().any(|l| l.members.contains(s));
        if !spans.iter().any(on_list) || !spans.iter().all(|s| anchors.contains(s) || on_list(s)) {
            result.remaining.push(i)
        }
    }
    result
}

fn option(id: Option<usize>) -> String {
    id.map_or("null".into(), |i| i.to_string())
}
pub struct Decision {
    pub selected: Option<usize>,
    pub report: String,
}
pub fn decide(
    turns: &[&str],
    g: &Grammar,
    alt: &Alternatives,
    repeated: &[bool],
    executable: &[bool],
) -> Decision {
    let allowed = alt.gap.is_none() && alt.cautions.is_empty();
    let strong = alt
        .frames
        .iter()
        .enumerate()
        .filter_map(|(i, c)| {
            let link = &c.reading.links[0];
            (repeated[i] && local(link).is_some() && link.left[0].turn == link.left[1].turn)
                .then_some(i)
        })
        .collect::<Vec<_>>();
    let sole = match strong.as_slice() {
        [i] if allowed && executable[*i] => Some(*i),
        _ => None,
    };
    let complete = |e: &Evidence| e.unresolved.is_empty() && e.remaining.is_empty();
    let pool = Binding {
        alternatives: alt
            .frames
            .iter()
            .enumerate()
            .map(|(i, c)| Hypothesis {
                interpretation: i,
                reader: Specialist::Structure,
                lineage: 1,
                confidence: None,
                citations: c.reading.links[0].spans(),
            })
            .collect(),
    };
    let branches = (0..alt.frames.len())
        .map(|i| Branch {
            inputs: vec![(0, i)],
        })
        .collect::<Vec<_>>();
    let run = |budget| {
        adjudication::bounded_with_evidence(
            std::slice::from_ref(&pool),
            &branches,
            Limits {
                proposals: 32,
                nodes: 33,
                requests: budget,
            },
            |branch| {
                let id = branch.inputs[0].1;
                if Some(id) != sole {
                    return Err(0);
                }
                // A singleton still has to account for unpaired mentions.
                // With rivals, defer the list check to the evidence request.
                if branches.len() == 1 && !complete(&participants(turns, g, alt, id)) {
                    return Err(0);
                }
                let f = &alt.frames[id].reading;
                let bit = local(&f.links[0]).ok_or(0usize)?;
                crate::mixed_reasoning::calculate(f, bit)
                    .map(|answer| (id, answer))
                    .ok_or(0)
            },
            |at, _| {
                let id = sole?;
                let evidence = participants(turns, g, alt, id);
                if !complete(&evidence) || evidence.lists.is_empty() {
                    return None;
                }
                Some(Revision {
                    at,
                    admissible: [id].into_iter().collect(),
                    evidence: evidence.lists.iter().flat_map(List::citations).collect(),
                })
            },
            |_, change| {
                let Some(id) = sole else { return false };
                let verified = participants(turns, g, alt, id);
                change.at == 0
                    && change.admissible == [id].into_iter().collect()
                    && verified.unresolved.is_empty()
                    && verified.remaining.is_empty()
                    && verified
                        .lists
                        .iter()
                        .flat_map(List::citations)
                        .eq(change.evidence.iter().copied())
            },
        )
    };
    let trace = |t: adjudication::Review<usize, Span, (usize, crate::mixed_reasoning::Answer)>| {
        if branches.is_empty() {
            return "null".to_owned();
        }
        let failures = t
            .failed_checks
            .iter()
            .map(|f| [f.branch, f.evaluation, f.binding])
            .collect::<Vec<_>>();
        let excluded = t.excluded.iter().map(|&(a, b)| [a, b]).collect::<Vec<_>>();
        format!(
            r#"{{"id":{},"stop":{},"checks":{},"requests":{},"failed":{failures:?},"removed":{excluded:?},"pending":{:?},"live":{:?}}}"#,
            option(t.accepted.map(|a| a.0)),
            quote(&format!("{:?}", t.stop)),
            t.evaluations,
            t.requests,
            t.pending,
            t.surviving
        )
    };
    let off = run(0);
    let on = run(1);
    let selected = on.accepted.map(|a| a.0);
    // Direct control gets the same evidence without search.
    let evidence = sole
        .map(|i| participants(turns, g, alt, i))
        .unwrap_or_default();
    let justified =
        sole.filter(|_| evidence.unresolved.is_empty() && evidence.remaining.is_empty());
    let bare = justified.filter(|_| {
        evidence.lists.iter().all(|entry| {
            let t = entry.members[0].turn;
            tokenize(t, turns[t]).len() == 6
        })
    });
    let lists = evidence
        .lists
        .iter()
        .map(List::render)
        .collect::<Vec<_>>()
        .join(",");
    let contested = evidence
        .unresolved
        .iter()
        .map(|&s| loc(s))
        .collect::<Vec<_>>()
        .join(",");
    let report = format!(
        r#""strong":{strong:?},"sole":{},"direct":{},"bare":{},"lists":[{lists}],"contested":[{contested}],"remaining":{:?},"off":{},"on":{}"#,
        option(sole),
        option(justified),
        option(bare),
        evidence.remaining,
        trace(off),
        trace(on)
    );
    Decision { selected, report }
}

#[cfg(test)]
mod tests {
    use super::*;
    use crate::{
        action_inputs::Candidate,
        conversion::{Quantity, UnitId, UnitRef},
        mixed_inputs::{Link, Reading},
    };

    fn grammar() -> Grammar {
        Grammar::from_conllu(
            "fixture",
            "1\tplus\t_\tCCONJ\t_\t_\t0\troot\t_\t_\n2\tplus\t_\tCCONJ\t_\t_\t0\troot\t_\t_\n\n",
        )
        .unwrap()
    }

    const EXAMPLE: [&str; 4] = [
        "Río plus Dee saw amber plus jade.",
        "Dee had jade. Río had amber.",
        "Unrelated.",
        "Dee?",
    ];
    fn alternatives(t: &[&str]) -> Alternatives {
        let choose = |turn: usize, slots: [usize; 4]| {
            let row = tokenize(turn, t[turn]);
            let [a, b, x, y] = slots.map(|n| row[n].span);
            let unit = UnitRef {
                id: UnitId(1),
                evidence: x,
            };
            let q = Quantity {
                amount: 1,
                amount_evidence: y,
                unit,
            };
            Candidate {
                predicates: vec![],
                reading: Reading {
                    target: b,
                    who: 1,
                    owners: [a, b],
                    amounts: [q, q],
                    rate: None,
                    output: unit,
                    singular_line: 0,
                    morphology: vec![],
                    marks: Some([x, y]),
                    links: vec![Link {
                        left: [a, b],
                        right: [x, y],
                    }],
                    shared: vec![],
                    blocked: None,
                },
            }
        };
        Alternatives {
            frames: vec![choose(0, [0, 2, 4, 6]), choose(1, [0, 3, 2, 5])],
            ..Default::default()
        }
    }
    #[test]
    fn complete_evidence_required_to_cross_the_gap() {
        let g = grammar();
        let mut t = EXAMPLE;
        let mut a = alternatives(&t);
        let run = |t: &[&str], a: &Alternatives| decide(t, &g, a, &[false, true], &[true, true]);
        let d = run(&t, &a);
        assert_eq!(d.selected, Some(1));
        assert!(d.report.contains(r#""off":{"id":null,"stop":"Budget""#));
        assert!(d.report.contains(r#""removed":[[0, 1]]"#));
        assert_eq!(
            decide(&t, &g, &a, &[false, true], &[true, false]).selected,
            None
        );
        for msg in ["Río left.", "Dee had amber.", "Dee had 7 more."] {
            t[2] = msg;
            assert_eq!(run(&t, &a).selected, None);
        }
        a.gap = Some("limit");
        assert_eq!(run(&EXAMPLE, &a).selected, None);
        a.gap = None;
        a.cautions.push((a.frames[1].reading.target, 1));
        assert_eq!(run(&EXAMPLE, &a).selected, None);
    }
    #[test]
    fn bare_control_separates_two_parallel_constructions() {
        let mut t = EXAMPLE;
        for (intro, bare) in [
            ("Río plus Dee, jade plus amber.", "1"),
            (
                "Río plus Dee received jade plus amber respectively.",
                "null",
            ),
        ] {
            t[0] = intro;
            let mut a = alternatives(&EXAMPLE);
            let row = tokenize(0, intro);
            let right = if bare == "1" { 3 } else { 4 };
            a.frames[0].reading.links[0].right = [row[right].span, row[right + 2].span];
            let d = decide(&t, &grammar(), &a, &[false, true], &[true, true]);
            assert_eq!(d.selected, Some(1));
            assert!(d.report.contains(&format!(r#""bare":{bare},"#)));
        }
    }
    #[test]
    fn neither_repetition_nor_order_establishes_coordination() {
        let mut t = EXAMPLE;
        for msg in [
            "Río plus Dee saw amber near jade.",
            "Río saw Dee near amber plus jade.",
            "Dee plus Río met Dee near amber plus jade.",
        ] {
            t[0] = msg;
            assert_eq!(
                decide(
                    &t,
                    &grammar(),
                    &alternatives(&t),
                    &[false, true],
                    &[true, true]
                )
                .selected,
                None
            );
        }
        let mut a = alternatives(&EXAMPLE);
        a.frames[0].reading = a.frames[1].reading.clone();
        for repeated in [[true, true], [false, true]] {
            assert_eq!(
                decide(&EXAMPLE, &grammar(), &a, &repeated, &[true, true]).selected,
                None
            );
        }
    }
}
