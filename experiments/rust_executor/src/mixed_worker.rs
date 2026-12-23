//! Versioned diagnostic in the existing lesson worker. No answer key or test ID.
use crate::{
    Span,
    grammar::{EWT_TRAIN_PIN, Grammar},
    loc,
    mixed_inputs::{self, Knowledge, Missing, Reading},
    mixed_reasoning::{self, Answer, Review},
    quote,
    role_suggestions::decode,
    scope_cues::Cues,
    unit_lexicon::Lexicon,
};
use std::io::{self, BufRead};
use std::time::Instant;

fn blocked(reason: &Missing) -> String {
    let (kind, detail, question) = match reason {
        Missing::Quantity => (
            "quantity",
            "null".into(),
            "Which two amounts are we comparing and what is the rate?",
        ),
        Missing::Unit => (
            "unit",
            "null".into(),
            "How much of the requested unit is in one of the larger units?",
        ),
        Missing::Person => ("person", "null".into(), "Who actually received each item?"),
        Missing::Reference => (
            "reference",
            "null".into(),
            "Which item went to each person?",
        ),
        Missing::Scope(s, line) => (
            "scope",
            format!("[{},{line}]", loc(*s)),
            "Which assignments and amounts actually hold?",
        ),
    };
    format!(
        r#"{{"missing":"{kind}","evidence":{detail},"ask":{}}}"#,
        quote(question)
    )
}

pub fn outcome(answer: Option<Answer>) -> String {
    let Some(pair) = answer else {
        return "null".into();
    };
    let encoded = pair.map(|c| {
        format!(
            "[{},{},{},{}]",
            loc(c.person),
            loc(c.source),
            c.amount,
            c.uses_rate
        )
    });
    format!("[{}]", encoded.join(","))
}

pub fn trace(review: &Review) -> String {
    let revised = review
        .revisions
        .iter()
        .map(|r| [r.at, *r.admissible.first().unwrap()])
        .collect::<Vec<_>>();
    let removed = review
        .excluded
        .iter()
        .map(|&(a, b)| [a, b])
        .collect::<Vec<_>>();
    let failed = review
        .failed_checks
        .iter()
        .map(|c| [c.branch, c.evaluation, c.binding])
        .collect::<Vec<_>>();
    format!(
        r#"{{"stop":"{:?}","requests":{},"checks":{},"revised":{:?},"removed":{:?},"failed":{:?},"pending":{:?},"live":{:?}}}"#,
        review.stop,
        review.requests,
        review.evaluations,
        revised,
        removed,
        failed,
        review.pending,
        review.surviving
    )
}

fn explain(turns: &[&str], frame: &Reading, answer: Answer) -> String {
    let text = |s: Span| s.text(turns).unwrap();
    let c = answer[frame.who];
    let item = frame
        .amounts
        .iter()
        .position(|a| a.amount_evidence == c.source)
        .unwrap();
    let label = text(frame.marks.unwrap()[item]);
    let first = format!(
        "If {} received {} from message {}, I get {} {}.",
        text(c.person),
        label,
        c.source.turn + 1,
        c.amount,
        text(frame.output.evidence)
    );
    let mut why = if frame.links.len() == 2 {
        let link = &frame.links[0];
        let word = text(link.left[item ^ link.preferred().unwrap()]);
        format!(
            "I read {} as {} in message {}. ",
            word,
            label,
            link.left[0].turn + 1
        )
    } else {
        String::new()
    };
    why.push_str(&format!(
        "I paired {} with {} in message {}. ",
        text(c.person),
        text(
            frame.links.last().unwrap().right
                [frame.who ^ frame.links.last().unwrap().preferred().unwrap()]
        ),
        c.person.turn + 1
    ));
    let amount = frame.amounts[item];
    let rate = frame.rate;
    if c.uses_rate {
        why.push_str(&format!(
            "If one {} holds {} {} as I read message {}, {} {} give {} × {} = {} {}.",
            text(rate.left.unit.evidence),
            rate.right.amount,
            text(frame.output.evidence),
            rate.right.amount_evidence.turn + 1,
            amount.amount,
            text(amount.unit.evidence),
            amount.amount,
            rate.right.amount,
            c.amount,
            text(frame.output.evidence)
        ));
    } else {
        why.push_str(&format!(
            "Message {} gives {} {} directly.",
            c.source.turn + 1,
            c.amount,
            text(frame.output.evidence)
        ));
    }
    format!("[{},{}]", quote(&first), quote(&why))
}

fn render(turns: &[&str], parsed: Result<Reading, Missing>) -> String {
    let f = match parsed {
        Ok(f) => f,
        Err(err) => return format!(r#"{{"gap":{}}}"#, blocked(&err)),
    };
    let links = f
        .links
        .iter()
        .map(|l| {
            format!(
                "[{}]",
                l.spans()
                    .iter()
                    .copied()
                    .map(loc)
                    .collect::<Vec<_>>()
                    .join(",")
            )
        })
        .collect::<Vec<_>>()
        .join(",");
    let a = f.amounts;
    let ratio = f.rate;
    let addresses = [
        f.target,
        f.output.evidence,
        ratio.left.amount_evidence,
        ratio.left.unit.evidence,
        ratio.right.amount_evidence,
        ratio.right.unit.evidence,
        a[0].amount_evidence,
        a[0].unit.evidence,
        a[1].amount_evidence,
        a[1].unit.evidence,
        f.owners[0],
        f.owners[1],
    ]
    .map(loc)
    .join(",");
    let marks = f
        .marks
        .map_or("null".into(), |m| format!("[{}]", m.map(loc).join(",")));
    let shared = f
        .shared
        .iter()
        .map(|pair| format!("[{}]", pair.map(loc).join(",")))
        .collect::<Vec<_>>()
        .join(",");
    let mut clocks = vec![];
    let mut measure = |n| {
        let start = Instant::now();
        let r = mixed_reasoning::review(&f, n);
        clocks.push(start.elapsed().as_nanos());
        r
    };
    let without = measure(0);
    let with = measure(2);
    let start = Instant::now();
    let simple = mixed_reasoning::direct(&f);
    clocks.push(start.elapsed().as_nanos());
    let accepted = with.as_ref().and_then(|r| r.accepted);
    let gap = if accepted.is_some() {
        "null".into()
    } else {
        blocked(f.blocked.as_ref().unwrap_or(&Missing::Reference))
    };
    let spoken = accepted.map_or("null".into(), |pair| explain(turns, &f, pair));
    let audits = [without.as_ref(), with.as_ref()].map(|o| o.map_or("null".into(), trace));
    let answers = [
        mixed_reasoning::calculate(&f, 0),
        without.and_then(|r| r.accepted),
        accepted,
        simple,
    ]
    .map(outcome)
    .join(",");
    format!(
        r#"{{"sources":[{addresses}],"marks":{marks},"shared":[{shared}],"who":{},"line":{},"witnesses":{:?},"links":[{links}],"gap":{gap},"answers":[{answers}],"traces":[{}],"spoken":{spoken},"ns":{clocks:?}}}"#,
        f.who,
        f.singular_line,
        f.morphology,
        audits.join(",")
    )
}

pub fn run() -> io::Result<()> {
    let corpus = std::fs::read_to_string(EWT_TRAIN_PIN.source)?;
    let grammar = Grammar::from_pinned_conllu(EWT_TRAIN_PIN, &corpus)
        .map_err(|_| io::ErrorKind::InvalidData)?;
    let nouns = Lexicon::from_conllu(EWT_TRAIN_PIN.source, &corpus)
        .map_err(|_| io::ErrorKind::InvalidData)?;
    if nouns.source != EWT_TRAIN_PIN.source || nouns.bytes != EWT_TRAIN_PIN.bytes {
        return Err(io::ErrorKind::InvalidData.into());
    }
    let knowledge = Knowledge {
        grammar,
        nouns,
        cues: Cues::train(&corpus),
    };
    for line in io::stdin().lock().lines() {
        let line = line?;
        let (header, body) = line.split_once('\t').ok_or(io::ErrorKind::InvalidInput)?;
        let turns = body.split('\t').collect::<Vec<_>>();
        let scores = decode(&turns, header).ok_or(io::ErrorKind::InvalidInput)?;
        let start = Instant::now();
        let raw = mixed_inputs::propose(&turns, &knowledge, &scores, false);
        let retry = matches!(raw, Err(Missing::Person));
        let original = render(&turns, raw);
        let extra = if retry {
            render(
                &turns,
                mixed_inputs::propose(&turns, &knowledge, &scores, true),
            )
        } else {
            "null".into()
        };
        println!(
            r#"{{"original":{original},"tie":{extra},"ns":{}}}"#,
            start.elapsed().as_nanos()
        );
    }
    Ok(())
}
