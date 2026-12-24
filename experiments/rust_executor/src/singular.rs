//! A distributive determiner can bind a single unit without an explicit
//! count. Check its scope and the inflection of the following mention.
use crate::{
    grammar::Upos,
    language::Resources,
    predicates::{DISTRIBUTIVE, Predicates, Witness},
    relation_inputs::{Span, Token, tokenize, unsupported_literal},
    terms::{self, Application, Nominal, Rate, plain},
};

#[derive(Clone, Debug, PartialEq, Eq)]
pub struct Singular {
    /// The determiner anchors the implied count. There is no supplied numeral.
    pub subject: Nominal,
    pub sense: u32,
    pub predicate: Witness,
    pub witnesses: Vec<usize>,
    pub case: Option<Span>,
    pub request: Option<[Span; 6]>,
    pub follow: Option<([Span; 4], [usize; 4])>,
    pub output: Nominal,
    pub units: [Span; 2],
    pub plural_lines: Vec<usize>,
    pub application: Option<Application>,
    pub competing: Option<[Span; 2]>,
}

impl Singular {
    pub(crate) fn propose(
        ts: &[Token],
        raw: &str,
        r: &Resources,
        lex: &Predicates,
    ) -> Option<Self> {
        if !plain(raw)
            || unsupported_literal(raw)
            || raw.split_whitespace().count() != ts.len()
            || ts.iter().any(|w| r.usage(w).caution_line.is_some())
        {
            return None;
        }
        let i = ts.iter().position(|t| t.digit)?;
        if ts[i].key.parse::<u64>().ok()? == 0 || ts[i + 1..].iter().any(|t| t.digit) {
            return None;
        }
        let d_at = ts
            .iter()
            .position(|t| r.cues.universal.contains_key(&t.key))?;
        let d = &ts[d_at];
        let marker = *r.cues.universal.get(&d.key)?;
        let sense = lex
            .lexical(&d.key, DISTRIBUTIVE)?
            .strip_suffix("-s")?
            .parse()
            .ok()?;
        // Both argument orders require full coverage. An existential
        // must be licensed by a dependency edge and a marked rate.
        let (predicate, subject_words, object_words, case, witnesses) = if d_at == 0
            && (3..=4).contains(&i)
        {
            let verb = &ts[i - 1];
            let finite = *r.cues.singular_verbs.get(&verb.key)?;
            (
                lex.distributes(verb)?,
                &ts[1..i - 1],
                &ts[i + 1..],
                None,
                vec![marker, finite],
            )
        } else if i == 2 && (5..=6).contains(&d_at) && (1..=2).contains(&(ts.len() - 1 - d_at)) {
            let [ex, v] = *r
                .cues
                .existential
                .get(&(ts[0].key.clone(), ts[1].key.clone()))?;
            let c = &ts[d_at - 1];
            (
                lex.copula(&ts[1])?,
                &ts[d_at + 1..],
                &ts[i + 1..d_at - 1],
                Some(c.span),
                vec![marker, ex, v, r.price(c)?],
            )
        } else {
            return None;
        };
        let head = subject_words.last()?;
        if !subject_words.iter().all(|w| w.word)
            || !r.units(head, &[]).attested_plural_lemmas.is_empty()
        {
            return None;
        }
        let target = object_words.last()?;
        let alternative = r.units(target, &[&head.key]);
        if head.key == target.key
            || alternative.attested_plural_lemmas.contains_key(&head.key)
            || alternative.selected.is_some()
        {
            return None;
        }
        let mut subject = Nominal::new(ts, d_at, raw, r)?;
        let mut output = Nominal::new(ts, i, raw, r)?;
        let obj = terms::nominal(object_words, r, lex, &mut output.support)?;
        subject.support.head = lex.noun(&head.key);
        if let Some(w) = r.usage(head).tags.and_then(|t| t.tags().get(&Upos::Noun)) {
            subject.support.lines.push(w.first_line);
        } else if subject.support.head.is_none() {
            return None;
        }
        if let [modifier, _] = subject_words
            && let Some(&line) = r.cues.gerunds.get(&modifier.key)
        {
            // Gerunds can modify a noun. A later full match including
            // this word is still mandatory.
            subject.support.lines.push(line);
        } else {
            terms::modifier_supported(subject_words, r, lex, &mut subject.support)?;
        }
        let src = Span {
            end: head.span.end,
            ..subject.first
        };
        Some(Self {
            subject,
            sense,
            predicate,
            case,
            request: None,
            follow: None,
            witnesses,
            output,
            units: [src, obj],
            plural_lines: vec![],
            application: None,
            competing: None,
        })
    }

    /// Resolve a quantity request in the same original turn as an
    /// unqualified premise. Offsets always address that turn.
    pub(crate) fn requested(
        ts: &[Token],
        raw: &str,
        r: &Resources,
        lex: &Predicates,
    ) -> Option<Self> {
        let (premise, question) = raw.trim_end().strip_suffix('?')?.split_once('.')?;
        if !question.starts_with(char::is_whitespace)
            || question.trim().is_empty()
            || !question
                .chars()
                .all(|c| c.is_alphabetic() || c.is_whitespace())
        {
            return None;
        }
        let boundary = premise.chars().count();
        let (first, q) = ts.split_at(ts.partition_point(|t| t.span.end <= boundary));
        let mut offer = Self::propose(first, premise, r, lex)?;
        let mut q = q.iter();
        let degree = q.next()?;
        let modifier = q.next()?;
        let predicate = q.next_back()?;
        let subject = q.next_back()?;
        let auxiliary = q.next_back()?;
        let unit = q.as_slice();
        let source_keys = first
            .iter()
            .filter(|w| w.span.start >= offer.units[1].start && w.span.end <= offer.units[1].end)
            .map(|t| &t.key);
        if !source_keys.eq(unit.iter().map(|t| &t.key))
            || lex.distributes(predicate)?.synset != offer.predicate.synset
            || r.usage(auxiliary).caution_line.is_some()
        {
            return None;
        }
        lex.lexical(&modifier.key, crate::predicates::QUANTITY)?;
        let lines = [
            r.cues.reader.cue(&degree.key)?,
            *r.cues.degrees.get(&degree.key)?,
            *r.cues.question_modifiers.get(&modifier.key)?,
            r.first_subject(subject)?,
            *r.cues.first_aux.get(&auxiliary.key)?,
            r.present(predicate)?,
        ];
        offer.witnesses.extend(lines);
        offer.request = Some([
            degree.span,
            modifier.span,
            Span {
                end: unit.last()?.span.end,
                ..unit.first()?.span
            },
            auxiliary.span,
            subject.span,
            predicate.span,
        ]);
        Some(offer)
    }

    pub(crate) fn apply(
        &mut self,
        turns: &[&str],
        r: &Resources,
        lex: &Predicates,
        budget: usize,
    ) -> Option<String> {
        let raw = turns.last()?.trim_end();
        let raw = raw.strip_suffix('?').unwrap_or(raw);
        if !plain(raw) || unsupported_literal(raw) {
            return None;
        }
        let ts = tokenize(turns.len() - 1, raw);
        let (amount_tokens, follow) =
            if let Some(at) = ts.iter().position(|t| t.digit).filter(|&i| i > 0) {
                // A quantified output and price-case input must cover the
                // entire question. Neither role may be borrowed from history.
                if !turns.last()?.trim_end().ends_with('?') || !(4..=5).contains(&at) {
                    return None;
                }
                let (degree, modifier, case) = (&ts[0], &ts[1], &ts[at - 1]);
                lex.lexical(&modifier.key, crate::predicates::QUANTITY)?;
                let lines = [
                    r.cues.reader.cue(&degree.key)?,
                    *r.cues.degrees.get(&degree.key)?,
                    *r.cues.question_modifiers.get(&modifier.key)?,
                    r.price(case)?,
                ];
                let target = Span {
                    end: ts[at - 2].span.end,
                    ..ts[2].span
                };
                if !target
                    .text(turns)?
                    .split_whitespace()
                    .map(str::to_lowercase)
                    .eq(self.units[1]
                        .text(turns)?
                        .split_whitespace()
                        .map(str::to_lowercase))
                {
                    return None;
                }
                (
                    &ts[at..],
                    Some(([degree.span, modifier.span, target, case.span], lines)),
                )
            } else {
                (ts.as_slice(), None)
            };
        let (n, words) = amount_tokens.split_first()?;
        if !words.iter().all(|t| t.word) || raw.split_whitespace().count() != ts.len() {
            return None;
        }
        let [source, result] = self.units;
        let number = |s: Span| {
            let value = s.text(turns)?;
            value
                .parse::<u64>()
                .ok()
                .or_else(|| lex.numbers.lookup(value).map(|pair| pair.0))
        };
        let (amount, per) = (number(n.span)?, number(self.output.amount)?);
        let unit = Span {
            end: words.last()?.span.end,
            ..words.first()?.span
        };
        let original = source.text(turns)?;
        let mut pieces = original
            .split_whitespace()
            .map(str::to_lowercase)
            .collect::<Vec<_>>();
        let lemma = pieces.pop()?;
        let (head, modifiers) = words.split_last()?;
        if !pieces.iter().eq(modifiers.iter().map(|w| &w.key)) {
            return None;
        }
        let plural_lines = if amount == 1 {
            if head.key != lemma {
                return None;
            }
            vec![]
        } else {
            let lookup = r.units(head, &[&lemma]);
            let proposal = &lookup.proposals[lookup.selected?];
            if proposal.lemma != lemma {
                return None;
            }
            proposal
                .exact
                .iter()
                .take(2)
                .map(|a| a.line)
                .chain(proposal.independent_examples.iter().map(|p| p.address.line))
                .collect()
        };
        // Whole-subject match, no shared head or modifier shortcuts.
        // The full output must resolve the actual clause boundary.
        let application = Rate {
            units: self.units,
            mentions: [&self.subject, &self.output],
            factors: [amount, per, 1],
            boundary: self.case.unwrap_or(self.predicate.span),
        }
        .check(
            budget,
            n.span,
            unit,
            |s| {
                s.text(turns).is_some_and(|v| {
                    v.split_whitespace().count() == words.len()
                        && v.split_whitespace()
                            .last()
                            .is_some_and(|last| last.to_lowercase() == lemma)
                })
            },
            |s| {
                if let Some(c) = self.case {
                    return s.end < c.start
                        && Span {
                            start: s.end,
                            end: c.start,
                            ..s
                        }
                        .text(turns)
                        .is_some_and(|gap| gap.chars().all(char::is_whitespace));
                }
                if let Some(q) = self.request {
                    return s.end < q[0].start
                        && Span {
                            start: s.end,
                            end: q[0].start,
                            ..s
                        }
                        .text(turns)
                        .is_some_and(|gap| gap.trim() == ".");
                }
                s.end
                    == turns[s.turn]
                        .trim_end()
                        .trim_end_matches('.')
                        .trim_end()
                        .chars()
                        .count()
            },
        )?;
        let value = application.value;
        self.plural_lines = plural_lines;
        self.follow = follow;
        self.application = Some(application);
        let result = result.text(turns)?;
        Some(format!(
            "For {amount} {} at {per} {result} per {original}, I get {amount} × {per} = {value} {result}. I used turns {} and {}.",
            unit.text(turns)?,
            source.turn + 1,
            n.span.turn + 1
        ))
    }

    pub(crate) fn json(&self, span: fn(Span) -> String) -> String {
        let competing = self.competing.map_or_else(
            || "null".into(),
            |u| format!("[{},{}]", span(u[0]), span(u[1])),
        );
        let follow = self.follow.map_or_else(
            || "null".into(),
            |(xs, lines)| {
                format!(
                    r#"{{"spans":[{}],"ewt_lines":{lines:?}}}"#,
                    xs.map(span).join(",")
                )
            },
        );
        let request = self.request.map_or_else(
            || "null".into(),
            |xs| format!("[{}]", xs.map(span).join(",")),
        );
        let subject =
            terms::nominal_json(&self.subject, span).replacen("\"amount\"", "\"determiner\"", 1);
        format!(
            r#","distribution":{{"subject":{subject},"implicit_divisor":1,"request":{request},"follow":{follow},"case":{},"sense":"{:08}-s","predicate":[{},"{:08}-v"],"output":{},"units":[{},{}],"ewt_lines":{:?},"plural_lines":{:?},"competing":{competing},"application":{}}}"#,
            self.case.map_or_else(|| "null".into(), span),
            self.sense,
            span(self.predicate.span),
            self.predicate.synset,
            terms::nominal_json(&self.output, span),
            span(self.units[0]),
            span(self.units[1]),
            self.witnesses,
            self.plural_lines,
            terms::application_json(&self.application, span)
        )
    }
}

#[cfg(test)]
mod tests {
    use super::*;
    #[test]
    #[ignore = "requires pinned EWT and ordinary OEWN data"]
    fn an_implicit_unit_still_needs_both_boundary_checks() {
        let root = std::path::Path::new(env!("CARGO_MANIFEST_DIR"));
        let pin = crate::grammar::EWT_TRAIN_PIN;
        let corpus = std::fs::read_to_string(root.join("../..").join(pin.source)).unwrap();
        let r = Resources::from_pinned_conllu(pin, &corpus).unwrap();
        let lex = Predicates::load(&root.join("target/release/ordinary-senses-v7.tsv")).unwrap();
        let turns = ["Each hiking group needs 6 route maps.", "9 hiking groups"];
        let proposal = Singular::propose(&tokenize(0, turns[0]), turns[0], &r, &lex).unwrap();
        for budget in [0, 1, 2] {
            let mut row = proposal.clone();
            let result = row.apply(&turns, &r, &lex, budget);
            assert_eq!(result.is_some(), budget == 2);
            let mut ablated = proposal.clone();
            ablated.subject.edge = None;
            ablated.output.edge = None;
            assert_eq!(ablated.apply(&turns, &r, &lex, budget), result);
            assert_eq!(
                row.application.map(|app| app.value),
                (budget == 2).then_some(54)
            );
        }
    }
}
