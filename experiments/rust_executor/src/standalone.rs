//! A complete user turn may supply the syntax for an exact, non-writing operation.
use crate::{
    adjudication::{self, Binding, Branch, Hypothesis, Specialist},
    expression::{self, Value},
    relation_inputs::Span,
};

#[derive(Clone, Copy, Debug, PartialEq, Eq)]
enum ExactValue {
    Integer(i64),
    Boolean(bool),
}

#[derive(Clone, Debug, PartialEq, Eq)]
pub struct Standalone {
    source: Span,
    value: ExactValue,
    evaluations: usize,
}

/// The calculation inside "what's 12 * 4?"
fn asked(raw: &str) -> Option<(usize, usize)> {
    let low = raw.to_ascii_lowercase();
    let start = low.find(|c: char| c.is_ascii_digit() || matches!(c, '(' | '-'))?;
    let end = low.rfind(|c: char| c.is_ascii_digit() || c == ')')? + 1;
    let idle = |t: &str, known: &[&str]| t.split(|c: char| !c.is_ascii_alphabetic() && c != '\'').all(|w| w.is_empty() || known.contains(&w));
    let inside = low.get(start..end)?;
    (idle(&low[..start], &["what", "what's", "whats", "is", "how", "much", "calculate", "compute", "work", "out", "evaluate", "solve", "ok", "okay", "so", "hi", "hey", "hello", "can", "could", "you", "please", "tell", "me", "do", "the", "first", "start", "with", "let's", "lets", "find", "quick", "give", "i", "need", "want", "to", "know", "for", "and", "now", "value", "of", "answer", "help", "would", "like", "begin", "by", "calculating", "computing", "us", "let", "product", "sum", "result", "does", "maths", "math", "check", "add", "up"])
        && idle(&low[end..], &["please", "equal", "equals", "is", "what", "what's", "thanks", "for", "me", "first", "to", "start", "come", "make", "give", "thank", "you", "now"])
        && low.contains(|c: char| c.is_ascii_alphabetic())
        && inside.contains(['+', '*', '/', '-'])
        && !inside.contains(|c: char| c.is_ascii_alphabetic()))
    .then_some((start, end))
}

impl Standalone {
    pub(crate) fn resolve(turn: usize, raw: &str) -> Option<Self> {
        if raw.len() > expression::BYTES || !raw.is_ascii() {
            return None;
        }
        // ASCII bytes are also scalar offsets.
        Self::span(turn, raw, 0, raw.len()).or_else(|| {
            let (start, end) = asked(raw)?;
            Self::span(turn, raw, start, end).filter(|x| matches!(x.value, ExactValue::Integer(_)))
        })
    }

    fn span(turn: usize, raw: &str, start: usize, end: usize) -> Option<Self> {
        let source = Span { turn, start, end };
        let review = adjudication::decide(
            &[Binding {
                alternatives: vec![Hypothesis {
                    interpretation: source,
                    reader: Specialist::Mathematics,
                    lineage: 0,
                    citations: vec![source],
                    confidence: None,
                }],
            }],
            &[Branch {
                inputs: vec![(0, source)],
            }],
            0,
            |branch| {
                let [(0, at)] = branch.inputs.as_slice() else {
                    return Err(0);
                };
                if *at != source {
                    return Err(0);
                }
                // The evaluator parses the original bytes to exhaustion and
                // checks every operand and intermediate before accepting.
                match expression::evaluate(&raw.as_bytes()[at.start..at.end]) {
                    Some(Value::Int(n)) => Ok(ExactValue::Integer(n)),
                    Some(Value::Bool(b)) => Ok(ExactValue::Boolean(b)),
                    None => Err(0),
                }
            },
            |_, _| None,
        );
        Some(Self {
            source,
            value: review.accepted?,
            evaluations: review.evaluations,
        })
    }

    pub(crate) fn text(&self) -> String {
        match self.value {
            ExactValue::Integer(n) => n.to_string(),
            ExactValue::Boolean(true) => "True".into(),
            ExactValue::Boolean(false) => "False".into(),
        }
    }

    pub(crate) fn explanation(&self, turns: &[String]) -> Option<String> {
        let original = turns
            .get(self.source.turn)?
            .get(self.source.start..self.source.end)?
            .trim();
        let rule = match self.value {
            ExactValue::Integer(_) => {
                "I evaluated parentheses and unary signs first, then products and exact \
                 divisions, then sums and differences."
            }
            ExactValue::Boolean(_) => "I evaluated parentheses first, then NOT, then AND, then OR.",
        };
        Some(format!("{rule} I got {} from “{original}”.", self.text()))
    }

    pub fn evidence_json(&self) -> String {
        let (kind, value) = match self.value {
            ExactValue::Integer(n) => ("integer", n.to_string()),
            ExactValue::Boolean(b) => ("boolean", b.to_string()),
        };
        let Span { turn, start, end } = self.source;
        format!(
            concat!(
                r#"{{"evaluator":"rust/expression/1","source":[{turn},{start},{end}],"#,
                r#""value_type":"{kind}","value":{value},"stop":"equivalent","evaluations":{}}}"#
            ),
            self.evaluations,
            turn = turn,
            start = start,
            end = end,
            kind = kind,
            value = value,
        )
    }
}

/// The historical `WHY` commands, after the session's command normalization.
pub(crate) fn asks_why(command: &str) -> bool {
    matches!(
        command,
        "why"
            | "why is that"
            | "why so"
            | "explain"
            | "explain that"
            | "explain it"
            | "explain your answer"
            | "can you explain"
            | "can you explain that"
            | "can you explain it"
            | "can you explain your answer"
            | "show your work"
            | "show me your work"
            | "show the math"
            | "show me the math"
            | "how did you get that"
            | "how did you get there"
            | "how did you get that answer"
            | "how did you figure out that"
            | "how did you figure out there"
            | "how did you figure out that answer"
            | "how did you work that out"
            | "how did you work it out"
            | "how did you figure that out"
            | "how did you figure it out"
            | "how do you know"
            | "how do you know that"
            | "what did you assume"
            | "what are you assuming"
            | "where did that come from"
            | "where did you get that"
            | "are you sure"
            | "are you sure about that"
    )
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn keeps_the_whole_source_for_typed_conclusions_and_followups() {
        let turns = ["3*(4+2)=".to_owned(), " not True or False is ".to_owned()];
        let number = Standalone::resolve(0, &turns[0]).unwrap();
        let truth = Standalone::resolve(1, &turns[1]).unwrap();
        assert_eq!(number.text(), "18");
        assert_eq!(truth.text(), "False");
        assert_eq!(
            truth.evidence_json(),
            r#"{"evaluator":"rust/expression/1","source":[1,0,22],"value_type":"boolean","value":false,"stop":"equivalent","evaluations":1}"#
        );
        assert_eq!(
            truth.explanation(&turns).as_deref(),
            Some(
                "I evaluated parentheses first, then NOT, then AND, then OR. I got False from “not True or False is”."
            )
        );
    }

    #[test]
    fn refuses_partial_or_invalid_turns() {
        for raw in [
            "What is true and false?",
            "I ate 2 + 2",
            "Is 2 + 2 more than 3?",
            "What is 2 + 2 apples?",
            "false and 1/0",
            "1+2?=",
            "8 / 3",
            "2+2\n",
            "true",
        ] {
            assert!(Standalone::resolve(0, raw).is_none(), "{raw:?}");
        }
        assert_eq!(Standalone::resolve(0, "What is 2 + 2?").unwrap().text(), "4");
        assert_eq!(Standalone::resolve(0, "calculate (3 + 4) * 2 please").unwrap().text(), "14");
        assert!(asks_why("show me the math"));
        assert!(!asks_why("explain why 2 + 2"));
    }
}
