//! Retain attributed numerical alternatives before any calculation is chosen.
//! Shared unit spellings and repeated grammatical roles permit comparison;
//! they neither establish co-reference nor certify either account.
use crate::{
    grammar::Upos,
    language::Resources,
    predicates::{CONTRAST, DISTRIBUTIVE, Predicates, Witness},
    relation_inputs::{Span, Token},
};

#[derive(Debug, Clone, PartialEq, Eq)]
pub struct Competing {
    reports: Vec<Report>,
    alternatives: Vec<[usize; 2]>,
}

#[derive(Debug, Clone, PartialEq, Eq)]
struct Report {
    source: Span,
    source_key: Vec<String>,
    clause: Vec<String>,
    qualified: bool,
    source_line: Option<usize>,
    source_contrast: Option<&'static str>,
    speech: Witness,
    speech_line: usize,
    amount: Span,
    value: u64,
    unit: Option<Span>,
    unit_key: Vec<String>,
    amount_ends_clause: bool,
    determinant: Option<Determiner>,
    subject: Option<Span>,
    relation: Option<(Span, String, usize)>,
}

#[derive(Debug, Clone, PartialEq, Eq)]
struct Determiner {
    span: Span,
    sense: &'static str,
    line: usize,
}

fn tag_line(r: &Resources, t: &Token, tags: &[Upos]) -> Option<usize> {
    let evidence = r.usage(t).tags?;
    tags.iter()
        .filter_map(|tag| evidence.tags().get(tag))
        .max_by_key(|row| row.occurrences)
        .map(|row| row.first_line)
}

fn numeral(t: &Token, lex: &Predicates) -> Option<u64> {
    // A source determiner is outside the claim window. Even when the
    // cardinal projection classifies it as a number, it is not an amount.
    t.key
        .parse::<u64>()
        .ok()
        .or_else(|| lex.numbers.lookup(&t.key).map(|(n, _)| n))
}

fn nominal(r: &Resources, lex: &Predicates, t: &Token) -> bool {
    t.word
        && numeral(t, lex).is_none()
        && (crate::predicates::predominant(r, t, &[Upos::Noun, Upos::Propn])
            || r.usage(t).tags.is_none() && lex.noun(&t.key).is_some())
}

// A source has an independently plausible nominal or contrastive role.
// Source identities are local textual distinctions, never speaker trust scores.
fn source(ts: &[Token], i: usize, r: &Resources, lex: &Predicates) -> Option<usize> {
    let head = ts.get(i.checked_sub(1)?)?;
    if !adjacent(head, &ts[i]) {
        return None;
    }
    let contrast = lex.lexical(&head.key, CONTRAST).is_some()
        && tag_line(r, head, &[Upos::Det, Upos::Pron, Upos::Adj]).is_some();
    let name = head.titlecase
        && tag_line(r, head, &[Upos::Pron, Upos::Det, Upos::Cconj, Upos::Sconj]).is_none();
    if !contrast
        && !name
        && tag_line(r, head, &[Upos::Noun, Upos::Propn]).is_none()
        && lex.noun(&head.key).is_none()
    {
        return None;
    }
    let mut start = i - 1;
    if let Some(before) = start.checked_sub(1).and_then(|j| ts.get(j)) {
        if adjacent(before, head)
            && (r.article(before)
                || numeral(before, lex).is_some()
                || lex.lexical(&before.key, CONTRAST).is_some())
        {
            start -= 1;
        }
    }
    Some(start)
}

#[cfg(test)]
mod tests {
    use super::*;
    use crate::relation_inputs::tokenize;

    #[test]
    #[ignore = "requires pinned EWT and ordinary OEWN data"]
    fn only_attributed_distinct_amounts_form_alternatives() {
        let root = std::path::Path::new(env!("CARGO_MANIFEST_DIR"));
        let pin = crate::grammar::EWT_TRAIN_PIN;
        let corpus = std::fs::read_to_string(root.join("../..").join(pin.source)).unwrap();
        let r = Resources::from_pinned_conllu(pin, &corpus).unwrap();
        let lex = Predicates::load(&root.join("target/release/ordinary-senses-v7.tsv")).unwrap();
        let raw = "One note says each kayaking class has 10 students; another says each has 12. I have no reason to trust either note over the other.";
        let proposed = Competing::propose(&tokenize(0, raw), &r, &lex).unwrap();
        assert_eq!(proposed.alternatives, vec![[0, 1]]);
        let reports = &proposed.reports;
        assert_eq!(reports.len(), 2);
        assert_eq!([reports[0].value, reports[1].value], [10, 12]);
        assert_eq!(reports[0].source.text(&[raw]), Some("One note"));
        assert_eq!(reports[1].source.text(&[raw]), Some("another"));
        assert_eq!(reports[0].unit.unwrap().text(&[raw]), Some("students"));
        assert!(reports[1].unit.is_none());
        for raw in [
            "Each class has 10 students. There are 12 classes.",
            "One note says 10 students; another says 12 teachers.",
            "One note says it is fine. There are 10 students; another says it is fine. There are 12 students.",
            "One note says 10 students; another says 10 students.",
        ] {
            assert!(
                Competing::propose(&tokenize(0, raw), &r, &lex).is_none(),
                "{raw}"
            );
        }
        let raw = "One note says 10 students; another says 12 students.";
        assert!(Competing::propose(&tokenize(0, raw), &r, &lex).is_some());
    }
}

fn extent(ts: &[Token]) -> Option<Span> {
    Some(Span {
        end: ts.last()?.span.end,
        ..ts.first()?.span
    })
}

fn keys(ts: &[Token]) -> Vec<String> {
    ts.iter().map(|t| t.key.clone()).collect()
}

// Offsets retain gaps while tokenization drops punctuation. A wider
// gap can hide a clause boundary; let transcript-aware readers propose
// such attachments independently.
fn adjacent(a: &Token, b: &Token) -> bool {
    a.span.turn == b.span.turn && a.span.end.checked_add(1) == Some(b.span.start)
}

fn unit<'a>(ts: &'a [Token], r: &Resources, lex: &Predicates) -> &'a [Token] {
    let Some(first) = ts.first() else {
        return ts;
    };
    if let Some(second) = ts.get(1) {
        if adjacent(first, second)
            && first.word
            && (nominal(r, lex, first)
                || crate::predicates::predominant(r, first, &[Upos::Adj, Upos::Noun]))
            && nominal(r, lex, second)
        {
            return &ts[..2];
        }
    }
    &ts[..usize::from(nominal(r, lex, first))]
}

fn report(
    ts: &[Token],
    start: usize,
    voice: usize,
    end: usize,
    speech: Witness,
    r: &Resources,
    lex: &Predicates,
) -> Option<Report> {
    let sources = ts.get(start..voice)?;
    let head = sources.last()?;
    let body = ts.get(voice + 1..end)?;
    // A short proposition after a witnessed reporting relation, rather
    // than any quantity before that relation or later in the conversation.
    let (i, value) = body
        .iter()
        .take(12)
        .enumerate()
        .find_map(|(i, t)| numeral(t, lex).map(|n| (i, n)))?;
    if !ts[voice..=voice + i + 1]
        .windows(2)
        .all(|p| adjacent(&p[0], &p[1]))
    {
        return None;
    }
    let prefix = &body[..i];
    let rest = &body[i + 1..];
    let amount_ends_clause = rest.first().is_none_or(|t| !adjacent(&body[i], t));
    let units = if amount_ends_clause {
        &rest[..0]
    } else {
        unit(rest, r, lex)
    };
    let relation = prefix.last().and_then(|t| {
        Some((
            t.span,
            t.key.clone(),
            tag_line(r, t, &[Upos::Verb, Upos::Aux])?,
        ))
    });
    if !prefix.is_empty() && relation.is_none() {
        return None;
    }
    let mut determinants = prefix.iter().enumerate().filter_map(|(j, t)| {
        Some((
            j,
            Determiner {
                span: t.span,
                sense: lex.lexical(&t.key, DISTRIBUTIVE)?,
                line: *r.cues.universal.get(&t.key)?,
            },
        ))
    });
    let (determinant, subject) = if let Some((j, determinant)) = determinants.next() {
        if determinants.next().is_some() || relation.is_none() || j >= prefix.len() - 1 {
            return None;
        }
        (Some(determinant), extent(&prefix[j + 1..prefix.len() - 1]))
    } else {
        (
            None,
            prefix
                .len()
                .checked_sub(1)
                .and_then(|end| extent(&prefix[..end])),
        )
    };
    Some(Report {
        source: extent(sources)?,
        source_key: keys(sources),
        clause: keys(prefix),
        qualified: prefix.iter().any(|w| r.usage(w).caution_line.is_some()),
        source_line: tag_line(r, head, &[Upos::Noun, Upos::Propn, Upos::Det, Upos::Pron]),
        source_contrast: sources.iter().find_map(|t| lex.lexical(&t.key, CONTRAST)),
        speech,
        speech_line: tag_line(r, &ts[voice], &[Upos::Verb])?,
        amount: body[i].span,
        value,
        unit: extent(units),
        unit_key: keys(units),
        amount_ends_clause,
        determinant,
        subject,
        relation,
    })
}

fn comparable(a: &Report, b: &Report) -> bool {
    if a.value == b.value || a.source_key == b.source_key || a.qualified || b.qualified {
        return false;
    }
    if a.source_key.last() == b.source_key.last()
        && a.source_contrast.is_none()
        && b.source_contrast.is_none()
    {
        return false;
    }
    if !a.unit_key.is_empty() && a.unit_key == b.unit_key {
        return a.clause == b.clause;
    }
    // An elliptical second claim is only a possible alternative where
    // distribution and the grammatical predicate recur. The inherited
    // nominal remains the cited first report's, never an asserted fact.
    !a.unit_key.is_empty()
        && b.unit_key.is_empty()
        && b.amount_ends_clause
        && b.clause.len() == 2
        && a.subject.is_some()
        && b.subject.is_none()
        && a.determinant
            .as_ref()
            .zip(b.determinant.as_ref())
            .is_some_and(|(x, y)| x.sense == y.sense)
        && a.relation
            .as_ref()
            .zip(b.relation.as_ref())
            .is_some_and(|(x, y)| x.1 == y.1)
}

impl Competing {
    pub(crate) fn propose(ts: &[Token], r: &Resources, lex: &Predicates) -> Option<Self> {
        let turn = ts.first()?.span.turn;
        if ts.len() > 128 || ts.iter().any(|t| t.span.turn != turn) {
            return None;
        }
        let voices = ts
            .iter()
            .enumerate()
            .filter_map(|(i, t)| {
                let speech = lex.speech(t)?;
                Some((source(ts, i, r, lex)?, i, speech))
            })
            .collect::<Vec<_>>();
        let reports = voices
            .iter()
            .enumerate()
            .filter_map(|(j, &(start, voice, speech))| {
                let end = voices.get(j + 1).map_or(ts.len(), |next| next.0);
                report(ts, start, voice, end, speech, r, lex)
            })
            .collect::<Vec<_>>();
        let mut alternatives = Vec::new();
        for (i, a) in reports.iter().enumerate() {
            for (j, b) in reports.iter().enumerate().skip(i + 1) {
                if comparable(a, b) {
                    alternatives.push([i, j]);
                }
            }
        }
        // Multiple reports can block an operation without forcing
        // a source choice across different topics or predicates.
        let separate = reports.iter().enumerate().any(|(i, a)| {
            !a.unit_key.is_empty()
                && reports[i + 1..]
                    .iter()
                    .any(|b| b.unit_key == a.unit_key && b.clause != a.clause)
        });
        // An unknown noun or pronominal reference may preclude a
        // comparison, but never licenses multiplying the two reports.
        let attributed = reports.iter().enumerate().any(|(i, a)| {
            a.determinant.is_some()
                && reports[i + 1..].iter().any(|b| {
                    a.source_key != b.source_key
                        && a.value != b.value
                        && a.relation
                            .as_ref()
                            .zip(b.relation.as_ref())
                            .is_some_and(|(x, y)| x.1 == y.1)
                })
        });
        (!alternatives.is_empty() || separate || attributed).then_some(Self {
            reports,
            alternatives,
        })
    }

    /// A mere difference between attributed counts cannot establish
    /// a rate. Require distributive evidence for the candidate pair.
    pub(crate) fn rates(&self) -> bool {
        self.alternatives.iter().all(|&[i, j]| {
            self.reports[i].determinant.is_some() && self.reports[j].determinant.is_some()
        })
    }

    pub fn alternatives(&self) -> &[[usize; 2]] {
        &self.alternatives
    }
    pub(crate) fn json(&self, span: fn(Span) -> String) -> String {
        let reports = self.reports.iter().map(|r| {
            let opt_span = |s: Option<Span>| s.map_or_else(|| "null".to_owned(), span);
            let opt_line = |n: Option<usize>| n.map_or_else(|| "null".to_owned(), |n| n.to_string());
            let determinant = r.determinant.as_ref().map_or_else(|| "null".to_owned(), |d| {
                format!(r#"{{"span":{},"sense":"{}","ewt_line":{}}}"#, span(d.span), d.sense, d.line)
            });
            let relation = r.relation.as_ref().map_or_else(|| "null".to_owned(), |(s, _, line)| {
                format!(r#"{{"span":{},"ewt_line":{}}}"#, span(*s), line)
            });
            let contrast = r.source_contrast.map_or_else(|| "null".to_owned(), |c| format!("\"{c}\""));
            format!(
                concat!(r#"{{"source":{},"source_ewt_line":{},"source_contrast":{},"speech":{{"span":{},"sense":"{:08}-v","ewt_line":{}}},"#,
                        r#""amount":{},"value":{},"unit":{},"determiner":{},"subject":{},"relation":{}}}"#),
                span(r.source), opt_line(r.source_line), contrast, span(r.speech.span), r.speech.synset, r.speech_line,
                span(r.amount), r.value, opt_span(r.unit), determinant, opt_span(r.subject), relation,
            )
        }).collect::<Vec<_>>().join(",");
        format!(
            r#","competing_reports":{{"status":"{}","reports":[{}],"pairs":{:?}}}"#,
            if self.alternatives.is_empty() {
                "separate_claims"
            } else {
                "potential_alternatives"
            },
            reports,
            self.alternatives
        )
    }
}
