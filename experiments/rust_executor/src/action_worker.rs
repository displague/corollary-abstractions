//! Compare independent restrictions on the same Rust proposals. No action
//! can create a memory. All implicit unit rates are stated as conditions.
use crate::{
    Evidence, Span,
    action_inputs::{self, Candidate, local},
    attachment::Ranker,
    attachment_worker,
    grammar::{EWT_TRAIN_PIN, Grammar, Upos},
    loc,
    mixed_inputs::{Knowledge, Reading},
    mixed_reasoning::{Answer, calculate, review_by},
    mixed_worker::{outcome, trace},
    quote,
    role_suggestions::decode,
    scope_cues::Cues,
    unit_lexicon::Lexicon,
};
use std::{
    collections::BTreeMap,
    io::{self, BufRead},
    time::Instant,
};

type Votes = BTreeMap<usize, [u8; 2]>;
fn permission(header: &str, question: usize) -> Option<Votes> {
    let mut votes = Votes::new();
    if header.is_empty() {
        return Some(votes);
    }
    for entry in header.split(';') {
        let mut fields = entry.split(',');
        let turn = fields.next()?.parse().ok()?;
        let bits: [u8; 2] = [fields.next()?.parse().ok()?, fields.next()?.parse().ok()?];
        if turn >= question
            || bits.iter().any(|&v| v > 7)
            || fields.next().is_some()
            || votes.insert(turn, bits).is_some()
        {
            return None;
        }
    }
    Some(votes)
}

fn explain(
    turns: &[&str],
    f: &Reading<Option<crate::conversion::Ratio>>,
    answer: Answer,
    term: Option<Span>,
) -> String {
    let text = |s: Span| s.text(turns).unwrap();
    let c = answer[f.who];
    let pos = f
        .amounts
        .iter()
        .position(|a| a.amount_evidence == c.source)
        .unwrap();
    let name = text(c.person);
    let label = text(f.marks.unwrap()[pos]);
    let unit = text(term.unwrap_or(f.output.evidence));
    let value = c.amount;
    let mut why = format!(
        "I paired {name} with {label} in message {}. Message {} gives {} {}.",
        c.person.turn + 1,
        c.source.turn + 1,
        text(c.source),
        if term.is_some() && !c.uses_rate {
            unit
        } else {
            text(f.amounts[pos].unit.evidence)
        }
    );
    let condition = if c.uses_rate {
        let ratio = f.rate.expect("converted without rate");
        let rate = ratio.right;
        why.push_str(&format!(
            " With the rate from message {}, {} × {} = {value} {unit}.",
            rate.amount_evidence.turn + 1,
            text(c.source),
            rate.amount
        ));
        format!(
            " and the rate for “{}” is {} {unit} per unit",
            text(ratio.left.unit.evidence),
            rate.amount
        )
    } else {
        String::new()
    };
    let reply = format!("If {name} received {label}{condition}, I get {value} {unit}.");
    format!("[{},{}]", quote(&reply), quote(&why))
}

struct Evaluation {
    data: String,
    answers: [Option<Answer>; 4],
    names: [u8; 2],
    permissions: [[u8; 2]; 2],
    attested: bool,
    repeated: bool,
}

fn evaluate(
    c: &Candidate,
    events: &Evidence,
    votes: &Votes,
    turns: &[&str],
    g: &Grammar,
) -> Evaluation {
    let f = &c.reading;
    let first = review_by(f, 0, local).unwrap();
    let reviewed = review_by(f, 1, local).unwrap();
    let simpler = local(&f.links[0]).and_then(|bit| calculate(f, bit));
    let answers = [calculate(f, 0), first.accepted, reviewed.accepted, simpler];
    let alternatives = [answers[0], calculate(f, 1)].map(outcome).join(",");
    let [x, y] = f.amounts;
    let rate = f.rate.map_or("null,null,null,null".into(), |r| {
        [
            r.left.amount_evidence,
            r.left.unit.evidence,
            r.right.amount_evidence,
            r.right.unit.evidence,
        ]
        .map(loc)
        .join(",")
    });
    let rest = [
        x.amount_evidence,
        x.unit.evidence,
        y.amount_evidence,
        y.unit.evidence,
        f.owners[0],
        f.owners[1],
    ]
    .map(loc)
    .join(",");
    let sources = format!("{},{},{rate},{rest}", loc(f.target), loc(f.output.evidence));
    let marks = f.marks.unwrap().map(loc).join(",");
    let links = f.links[0]
        .spans()
        .into_iter()
        .map(loc)
        .collect::<Vec<_>>()
        .join(",");
    let predicates = c
        .predicates
        .iter()
        .map(|&(x, y, l)| format!("[{},{},{l}]", loc(x), loc(y)))
        .collect::<Vec<_>>()
        .join(",");
    let support = c
        .predicates
        .iter()
        .map(|&(s, _, _)| {
            let item = g.evidence(&s.text(turns).unwrap().to_lowercase()).unwrap();
            let count = [Upos::Verb, Upos::Aux]
                .iter()
                .filter_map(|key| item.tags().get(key))
                .map(|v| v.occurrences)
                .sum::<u64>();
            [count, item.occurrences()]
        })
        .collect::<Vec<_>>();
    let names = f.owners.map(|s| events.get(&s).copied().unwrap_or(0));
    let permissions = f
        .owners
        .map(|s| votes.get(&s.turn).copied().unwrap_or([0, 0]));
    let data = format!(
        r#"{{"sources":[{sources}],"marks":[{marks}],"links":[[{links}]],"predicates":[{predicates}],"support":{support:?},"who":{},"line":{},"names":{names:?},"permissions":{permissions:?},"alternatives":[{alternatives}],"answers":[{}],"traces":[{},{}]}}"#,
        f.who,
        f.singular_line,
        answers.map(outcome).join(","),
        trace(&first),
        trace(&reviewed)
    );
    Evaluation {
        data,
        answers,
        names,
        permissions,
        attested: !c.predicates.is_empty(),
        repeated: support
            .iter()
            .any(|&[count, all]| count >= 2 && count * 2 > all),
    }
}

fn unanimous_frame(
    values: &[Evaluation],
    which: usize,
    eligible: impl Fn(&Evaluation) -> bool,
) -> Option<usize> {
    let mut hits = values.iter().enumerate().filter(|(_, v)| eligible(v));
    let (i, v) = hits.next()?;
    (hits.next().is_none() && v.answers[which].is_some()).then_some(i)
}

fn vote(bits: u8, seed: Option<usize>) -> bool {
    seed.map_or_else(|| bits.count_ones() >= 2, |i| bits & (1 << i) != 0)
}

fn render(
    turns: &[&str],
    events: &Evidence,
    votes: &Votes,
    k: &Knowledge,
    ranker: &Ranker,
    independent: bool,
    request: bool,
    edges: Option<&crate::unit_edges::EdgeReader>,
    claims: bool,
    reports: bool,
) -> String {
    let pool = attachment_worker::gather(turns, ranker, &k.nouns);
    let mut graph = independent.then(|| crate::routes::enumerate(turns, k, &pool));
    // Record even the alternatives whose routes will be withheld.
    let phrases = edges
        .zip(graph.as_ref())
        .map(|(reader, g)| crate::expressions::propose(turns, &g.paths, reader));
    if request && let Some(g) = &mut graph {
        g.reconsider(turns, k, &pool);
    }
    let source_pairs =
        reports.then(|| crate::report_pairs::compare(turns, graph.as_ref().unwrap(), &k.grammar));
    let alt = action_inputs::gather(turns, k, &pool, graph.as_ref());
    let mut detail = graph
        .as_ref()
        .map_or(String::new(), |g| format!(r#","routes":{}"#, g.render()));
    if let Some(pairs) = source_pairs {
        detail.push_str(&format!(r#","reports":{pairs}"#));
    }
    let rows = alt
        .frames
        .iter()
        .map(|c| evaluate(c, events, votes, turns, &k.grammar))
        .collect::<Vec<_>>();
    let clear = alt.cautions.is_empty();
    let mut selected = BTreeMap::new();
    for (key, i) in [("order", 0), ("zero", 1), ("local", 2), ("simple", 3)] {
        selected.insert(key.to_string(), unanimous_frame(&rows, i, |_| true));
    }
    let sole = selected["local"];
    let repeated = sole.filter(|&i| rows[i].repeated);
    selected.insert("scope".into(), sole.filter(|_| clear));
    selected.insert(
        "attested".into(),
        sole.filter(|&i| clear && rows[i].attested),
    );
    selected.insert("repeated".into(), repeated);
    selected.insert("review".into(), repeated.filter(|_| clear));
    // Diagnostic only. The primary leaves nonaligned readings unresolved.
    selected.insert(
        "filtered".into(),
        unanimous_frame(&rows, 2, |r| clear && r.repeated),
    );
    selected.insert(
        "direct".into(),
        selected["simple"].filter(|&i| clear && rows[i].repeated),
    );
    for (seed, suffix) in [
        (None, ""),
        (Some(0), "11"),
        (Some(1), "23"),
        (Some(2), "47"),
    ] {
        let event = unanimous_frame(&rows, 2, |r| r.names.iter().all(|&v| vote(v, seed)));
        selected.insert(format!("event{suffix}"), event);
        selected.insert(format!("event_scope{suffix}"), event.filter(|_| clear));
        for (j, reader) in ["ordered", "anonymous"].iter().enumerate() {
            let ok = sole.filter(|&i| rows[i].permissions.iter().all(|pair| vote(pair[j], seed)));
            selected.insert(format!("{reader}{suffix}"), ok);
            selected.insert(format!("{reader}_scope{suffix}"), ok.filter(|_| clear));
        }
    }
    if alt.gap.is_some() {
        selected.values_mut().for_each(|x| *x = None)
    }
    let answer = selected["review"];
    let (gap, ask, spoken) = if let Some(i) = answer {
        (
            "null".to_owned(),
            "null".to_owned(),
            explain(
                turns,
                &alt.frames[i].reading,
                rows[i].answers[2].unwrap(),
                None,
            ),
        )
    } else {
        let reason = alt.gap.unwrap_or(if rows.len() > 1 {
            "competing"
        } else if !clear {
            "scope"
        } else if sole.is_none() {
            "assignment"
        } else {
            "predicate"
        });
        let prompt = match reason {
            "amounts" | "limit" => "Which two quantities and rate should I use?",
            "rate" => "How many of the smaller units make up one larger unit?",
            "scope" => "Which assignments are confirmed?",
            "competing" => "Which assignments still apply?",
            _ => "Which item did each person actually receive?",
        };
        (quote(reason), quote(prompt), "null".to_owned())
    };
    if let Some(phrases) = phrases {
        let term = graph
            .as_ref()
            .unwrap()
            .selected
            .and_then(|i| phrases[i].guarded);
        let response = match (answer, term) {
            (Some(i), Some(s)) => explain(
                turns,
                &alt.frames[i].reading,
                rows[i].answers[2].unwrap(),
                Some(s),
            ),
            _ => "null".to_owned(),
        };
        let prompt = if answer.is_some() && term.is_none() {
            quote("Which exact unit is shared by the measurements and the question?")
        } else {
            ask.clone()
        };
        if claims {
            let decision = crate::claims::decide(
                turns,
                &k.grammar,
                &alt,
                &rows.iter().map(|r| r.repeated).collect::<Vec<_>>(),
                &rows
                    .iter()
                    .map(|r| r.answers[2].is_some())
                    .collect::<Vec<_>>(),
            );
            let shared = graph
                .as_ref()
                .unwrap()
                .selected
                .and_then(|i| phrases[i].shared());
            let (said, question) = match (decision.selected, shared) {
                (Some(i), Some(s)) => (
                    explain(
                        turns,
                        &alt.frames[i].reading,
                        rows[i].answers[2].unwrap(),
                        Some(s),
                    ),
                    "null".to_owned(),
                ),
                (Some(_), None) => (
                    "null".to_owned(),
                    quote("Which exact unit is shared by the measurements and the question?"),
                ),
                (None, _) => (
                    "null".to_owned(),
                    if answer.is_some() {
                        quote("Which item did each person actually receive?")
                    } else {
                        ask.clone()
                    },
                ),
            };
            detail.push_str(&format!(
                r#","claims":{{{},"spoken":{said},"ask":{question}}}"#,
                decision.report
            ));
        }
        let items = phrases
            .iter()
            .map(|p| p.render())
            .collect::<Vec<_>>()
            .join(",");
        detail.push_str(&format!(
            r#","expressions":{{"paths":[{items}],"spoken":{response},"ask":{prompt}}}"#
        ));
    }
    let choices = selected
        .into_iter()
        .map(|(name, index)| {
            format!(
                "{}:{}",
                quote(&name),
                index.map_or("null".into(), |i| i.to_string())
            )
        })
        .collect::<Vec<_>>()
        .join(",");
    let cautions = alt
        .cautions
        .iter()
        .map(|&(s, l)| format!("[{},{l}]", loc(s)))
        .collect::<Vec<_>>()
        .join(",");
    let frames = rows
        .into_iter()
        .map(|r| r.data)
        .collect::<Vec<_>>()
        .join(",");
    format!(
        r#"{{"pool":{{{}}},"frames":[{frames}],"selected":{{{choices}}},"cautions":[{cautions}],"gap":{gap},"ask":{ask},"spoken":{spoken}{detail}}}"#,
        attachment_worker::render(&pool)
    )
}

pub fn run(
    independent: bool,
    request: bool,
    expressions: bool,
    claims: bool,
    reports: bool,
) -> io::Result<()> {
    let corpus = std::fs::read_to_string(EWT_TRAIN_PIN.source)?;
    let grammar = Grammar::from_pinned_conllu(EWT_TRAIN_PIN, &corpus)
        .map_err(|_| io::ErrorKind::InvalidData)?;
    let nouns = Lexicon::from_conllu(EWT_TRAIN_PIN.source, &corpus)
        .map_err(|_| io::ErrorKind::InvalidData)?;
    let k = Knowledge {
        grammar,
        nouns,
        cues: Cues::train(&corpus),
    };
    let mut lines = io::stdin().lock().lines();
    let bad = io::ErrorKind::InvalidInput;
    let blob = lines.next().ok_or(bad)??;
    let ranker = Ranker::frozen(&corpus, &blob).ok_or(bad)?;
    let reader = if expressions {
        let line = lines.next().ok_or(bad)??;
        Some(crate::unit_edges::EdgeReader::frozen(&corpus, &line).ok_or(bad)?)
    } else {
        None
    };
    for line in lines {
        let line = line?;
        let start = Instant::now();
        let (licenses, rest) = line.split_once('\t').ok_or(bad)?;
        let (event, body) = rest.split_once('\t').ok_or(bad)?;
        let turns = body.split('\t').collect::<Vec<_>>();
        let scores = decode(&turns, event).ok_or(bad)?;
        let votes = permission(licenses, turns.len() - 1).ok_or(bad)?;
        let result = render(
            &turns,
            &scores,
            &votes,
            &k,
            &ranker,
            independent,
            request,
            reader.as_ref(),
            claims,
            reports,
        );
        println!(
            r#"{{"record":{result},"ns":{}}}"#,
            start.elapsed().as_nanos()
        )
    }
    Ok(())
}

#[cfg(test)]
mod tests {
    use super::*;
    #[test]
    fn reject_unaddressed_licensing() {
        for header in ["1,2,2;1,2,2", "3,0,0", "2,8,2", "1,0", "x,1,2", "2,4,7,1"] {
            assert_eq!(permission(header, 3), None);
        }
        assert_eq!(permission("1,2,3", 2).unwrap()[&1], [2, 3]);
        assert!(vote(5, None) && !vote(4, None) && vote(4, Some(2)));
    }
    #[test]
    fn link_claims_are_local_to_two_disjoint_sources() {
        use crate::mixed_inputs::Link;
        let at = |turn, start| Span {
            turn,
            start,
            end: start + 1,
        };
        let mut link = Link {
            left: [at(0, 1), at(1, 3)],
            right: [at(1, 7), at(0, 5)],
        };
        assert_eq!(local(&link), Some(1));
        link.right.swap(0, 1);
        assert_eq!(local(&link), Some(0));
        link.right[1] = at(1, 0);
        assert_eq!(local(&link), None);
        link.right[1] = at(2, 7);
        assert_eq!(local(&link), None);
    }
}
