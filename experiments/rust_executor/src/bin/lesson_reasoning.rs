//! Offline transport for the shared decision experiment. Input contains only text.
//! Keep prototype modules isolated from the shipped library's ABI and qualification.
#[path = "../action_inputs.rs"]
mod action_inputs;
#[path = "../action_worker.rs"]
mod action_worker;
#[path = "../adjudication.rs"]
mod adjudication;
#[cfg(test)]
#[path = "../assignment_check.rs"]
mod assignment_check;
#[path = "../attachment.rs"]
mod attachment;
#[path = "../attachment_worker.rs"]
mod attachment_worker;
#[path = "../claims.rs"]
mod claims;
#[path = "../conditional.rs"]
mod conditional;
#[path = "../conversion.rs"]
mod conversion;
#[cfg(test)]
#[path = "../conversion_check.rs"]
mod conversion_check;
#[path = "../expressions.rs"]
mod expressions;
#[path = "../grammar.rs"]
mod grammar;
#[path = "../lesson_reasoning.rs"]
mod lesson_reasoning;
#[path = "../mixed_inputs.rs"]
mod mixed_inputs;
#[path = "../mixed_reasoning.rs"]
mod mixed_reasoning;
#[path = "../mixed_worker.rs"]
mod mixed_worker;
#[path = "../relation_inputs.rs"]
mod relation_inputs;
#[path = "../report_pairs.rs"]
mod report_pairs;
#[path = "../role_suggestions.rs"]
mod role_suggestions;
#[path = "../routes.rs"]
mod routes;
#[path = "../scope_cues.rs"]
mod scope_cues;
#[path = "../unit_edges.rs"]
mod unit_edges;
#[path = "../unit_lexicon.rs"]
mod unit_lexicon;
use lesson_reasoning::{Pool, Review};
use relation_inputs::{Gap, Scene, Span, Token};
use role_suggestions::Evidence;
use std::io::{self, BufRead};
use std::time::Instant;

fn loc(s: Span) -> String {
    format!("[{},{},{}]", s.turn, s.start, s.end)
}

fn quote(text: &str) -> String {
    use std::fmt::Write;
    let mut s = String::from("\"");
    for c in text.chars() {
        match c {
            '"' | '\\' => {
                s.push('\\');
                s.push(c);
            }
            c if c.is_control() => write!(s, "\\u{:04x}", c as u32).unwrap(),
            c => s.push(c),
        }
    }
    s.push('"');
    s
}

fn explain(turns: &[&str], scene: &Scene, a: &lesson_reasoning::Answer) -> String {
    let r = &a.both[a.who];
    let get = |s: Span| s.text(turns).expect("checked role");
    let p = get(r.person);
    let unit = get(scene.answer_unit);
    let reply = format!("I get {} {} for {}.", r.value, unit, p);
    let reason = if let Some((alias, mark)) = r.lesson {
        format!(
            "You used “{}” for {} in message {}. That connects {} to the {} quantity in message {}.",
            get(alias),
            get(mark),
            alias.turn + 1,
            p,
            get(r.mark),
            r.amount.turn + 1
        )
    } else {
        format!(
            "Message {} links {} directly to {} in message {}.",
            r.reference.turn + 1,
            p,
            get(r.reference),
            r.amount.turn + 1
        )
    };
    let why = format!(
        "{} I used {} {} at {} {} per {} {}. {} × {} ÷ {} = {} {}.",
        reason,
        get(r.amount),
        get(r.measured_unit),
        get(scene.output),
        unit,
        get(scene.divisor),
        get(scene.unit),
        get(r.amount),
        get(scene.output),
        get(scene.divisor),
        r.value,
        unit
    );
    format!("[{},{}]", quote(&reply), quote(&why))
}

fn outcome(turns: &[&str], scene: &Scene, pool: &Pool, review: &Review) -> String {
    let stop = format!("{:?}", review.stop);
    let requests = review.requests;
    let checks = review.evaluations;
    let changed = review.revisions.iter().map(|r| r.at).collect::<Vec<_>>();
    let mut details = String::from("null");
    let spoken = if let Some(a) = &review.accepted {
        let both = a
            .both
            .iter()
            .map(|p| {
                let lesson = p.lesson.map_or("null".to_owned(), |(alias, mark)| {
                    format!("[{},{}]", loc(alias), loc(mark))
                });
                format!(
                    "[{},{},{},{},{},{},{}]",
                    loc(p.person),
                    loc(p.reference),
                    lesson,
                    loc(p.mark),
                    loc(p.amount),
                    loc(p.measured_unit),
                    p.value
                )
            })
            .collect::<Vec<_>>();
        details = format!(r#"{{"who":{},"both":[{},{}]}}"#, a.who, both[0], both[1]);
        explain(turns, scene, a)
    } else {
        let question = match review.dispute.map(|i| pool.links[i].0) {
            Some(lesson_reasoning::Relation::Meaning) => "Which label goes with each description?",
            Some(lesson_reasoning::Relation::Measurement) => {
                "Which amount goes with each description?"
            }
            Some(lesson_reasoning::Relation::Owner) => "Which item belongs to each person?",
            None => "Which quantities should I connect?",
        };
        format!(
            r#"[{},"I found no single supported assignment."]"#,
            quote(question)
        )
    };
    let pending = &review.pending;
    let live = &review.surviving;
    let excluded = review
        .excluded
        .iter()
        .map(|&(branch, step)| [branch, step])
        .collect::<Vec<_>>();
    let altered = [None, Some(19)]
        .iter()
        .any(|&old| lesson_reasoning::after_review(old, review) != old);
    format!(
        r#"{{"stop":"{stop}","requests":{requests},"checks":{checks},"revised":{changed:?},"changed_store":{altered},"pending":{pending:?},"live":{live:?},"excluded":{excluded:?},"claim":{details},"spoken":{spoken}}}"#
    )
}

// Keep execution failures distinct from exclusions. An unresolved branch
// can fail several checks across revisions and is never a negative vote.
fn audit(review: &Review) -> String {
    let failed = review
        .failed_checks
        .iter()
        .map(|f| [f.branch, f.evaluation, f.binding])
        .collect::<Vec<_>>();
    let corrections = review.revisions.iter().map(|r|{
        let spans = r.evidence.iter().copied().map(loc).collect::<Vec<_>>().join(",");
        let kept:Vec<_>=r.admissible.iter().collect();
        format!(r#"{{"binding":{},"predicate":"disjoint_local_groups","citations":[{spans}],"kept":{kept:?}}}"#,r.at)
    }).collect::<Vec<_>>().join(",");
    format!(r#"{{"failures":{failed:?},"revisions":[{corrections}]}}"#)
}

fn process(turns: &[&str], receipt: &mut String) -> String {
    render(turns, relation_inputs::propose(turns), receipt, false)
}

fn render(
    turns: &[&str],
    proposal: Result<Scene, Gap>,
    receipt: &mut String,
    ordered_only: bool,
) -> String {
    let scene = match proposal {
        Ok(s) => s,
        Err(Gap::Missing(at)) => {
            let term = at.text(turns).expect("source span");
            let prompt = quote(&format!("What does “{term}” mean here?"));
            return format!(
                r#"{{"gap":"meaning","at":{},"spoken":[{},"I need that definition to connect the person with an amount."]}}"#,
                loc(at),
                prompt
            );
        }
        Err(gap) => return format!(r#"{{"gap":"{gap:?}"}}"#),
    };
    let Some(pool) = lesson_reasoning::prepare(&scene, turns) else {
        return r#"{"gap":"address"}"#.into();
    };
    if ordered_only {
        let ordered = lesson_reasoning::ordered(&scene, turns, &pool);
        let inputs = [
            scene.target,
            scene.answer_unit,
            scene.divisor,
            scene.unit,
            scene.output,
            scene.source,
        ]
        .map(loc)
        .join(",");
        return format!(
            r#"{{"inputs":[{inputs}],"order":{}}}"#,
            outcome(turns, &scene, &pool, &ordered)
        );
    }
    let plans = pool
        .plans
        .iter()
        .map(|b| b.inputs.iter().map(|(_, m)| *m).collect::<Vec<_>>())
        .collect::<Vec<_>>();
    let sources=pool.links.iter().zip(&pool.readings).map(|((relation,pair),binding)|{
        let mappings=binding.alternatives.iter().map(|p|p.interpretation).collect::<Vec<_>>();
        let ids=binding.alternatives.iter().map(|p|p.lineage).collect::<Vec<_>>();
        format!(r#"{{"role":"{relation:?}","sides":[{},{},{},{}],"readings":{mappings:?},"lineages":{ids:?}}}"#,
            loc(pair.left[0]),loc(pair.left[1]),loc(pair.right[0]),loc(pair.right[1]))
    }).collect::<Vec<_>>().join(",");
    let start = Instant::now();
    let initial = lesson_reasoning::answer(&scene, turns, &pool, 0);
    let first = start.elapsed().as_nanos();
    let start = Instant::now();
    let revised = lesson_reasoning::answer(&scene, turns, &pool, 3);
    let later = start.elapsed().as_nanos();
    let start = Instant::now();
    let ordered = lesson_reasoning::ordered(&scene, turns, &pool);
    let simple = start.elapsed().as_nanos();
    *receipt = format!(
        r#"{{"first":{},"review":{},"order":{}}}"#,
        audit(&initial),
        audit(&revised),
        audit(&ordered)
    );
    format!(
        r#"{{"inputs":[{},{},{},{},{},{}],"proposals":[{sources}],"plans":{plans:?},"first":{},"review":{},"order":{},"decision_ns":[{first},{later},{simple}]}}"#,
        loc(scene.target),
        loc(scene.answer_unit),
        loc(scene.divisor),
        loc(scene.unit),
        loc(scene.output),
        loc(scene.source),
        outcome(turns, &scene, &pool, &initial),
        outcome(turns, &scene, &pool, &revised),
        outcome(turns, &scene, &pool, &ordered)
    )
}

fn main() -> io::Result<()> {
    let args: Vec<_> = std::env::args().skip(1).collect();
    if matches!(
        args.first().map(String::as_str),
        Some("train-edges" | "check-edges")
    ) {
        unit_edges::study(&args);
        return Ok(());
    }
    let reports = args == ["reports"];
    let claims = args == ["claims"] || reports;
    let expressions = args == ["expressions"] || claims;
    if args == ["actions"] || args == ["routes"] || args == ["request"] || expressions {
        return action_worker::run(
            args != ["actions"],
            args == ["request"] || expressions,
            expressions,
            claims,
            reports,
        );
    }
    if args == ["fit-heads"] {
        attachment::study(&std::fs::read(grammar::EWT_TRAIN_PIN.source)?);
        return Ok(());
    }
    if args == ["heads"] {
        return attachment_worker::run();
    }
    if args == ["mixed"] {
        return mixed_worker::run();
    }
    if args == ["roles"] {
        return role_suggestions::run();
    }
    if !args.is_empty() {
        return Err(io::ErrorKind::InvalidInput.into());
    }
    for line in io::stdin().lock().lines() {
        let line = line?;
        let turns = line.split('\t').collect::<Vec<_>>();
        let start = Instant::now();
        let mut receipt = "null".to_owned();
        let result = process(&turns, &mut receipt);
        println!(
            r#"{{"record":{result},"audit":{receipt},"elapsed_ns":{}}}"#,
            start.elapsed().as_nanos()
        );
    }
    Ok(())
}
