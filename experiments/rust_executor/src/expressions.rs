//! Addressed unit expressions for all routes. A question can constrain
//! a measurement but cannot supply a missing modifier by itself.
use crate::{
    Span, Token,
    adjudication::{Binding, Hypothesis, Specialist},
    loc,
    relation_inputs::tokenize,
    routes::Path,
    unit_edges::EdgeReader,
};

const WIDTH: usize = 4;

struct Edge {
    a: Span,
    b: Span,
    scores: [f64; 4],
}

impl Edge {
    fn accepts(&self, reader: usize) -> bool {
        if reader < 4 {
            self.scores[reader] >= 0.5
        } else {
            self.scores[1..].iter().filter(|&&x| x >= 0.5).count() >= 2
        }
    }
}

fn follows(turns: &[&str], a: &Token, b: &Token) -> bool {
    let gap = Span {
        turn: a.span.turn,
        start: a.span.end,
        end: b.span.start,
    };
    a.word
        && b.word
        && a.span.turn == b.span.turn
        && gap
            .text(turns)
            .is_some_and(|s| !s.is_empty() && s.chars().all(char::is_whitespace))
}

struct Row<'a> {
    tokens: &'a [Token],
    at: usize,
}

impl Row<'_> {
    fn token(&self, offset: isize) -> Option<&Token> {
        self.tokens.get(self.at.checked_add_signed(offset)?)
    }

    fn span(&self, left: isize, right: isize) -> Span {
        let start = self.token(left).unwrap().span;
        Span {
            end: self.token(right).unwrap().span.end,
            ..start
        }
    }
}

pub struct Proposal {
    sources: Vec<Span>,
    edges: Vec<Edge>,
    alternatives: Binding<Option<Span>, Span>,
    pub guarded: Option<Span>,
    overflow: bool,
}

fn grow(mut accept: impl FnMut(isize) -> bool) -> (isize, isize) {
    let (mut l, mut r) = (0, 0);
    while r - l < WIDTH as isize && accept(l - 1) {
        l -= 1
    }
    while r - l < WIDTH as isize && accept(r) {
        r += 1
    }
    (l, r)
}

fn project(
    turns: &[&str],
    rows: &[Row<'_>],
    predict: &impl Fn(&str, &str) -> [f64; 4],
) -> Proposal {
    let query = &rows[0];
    let mut edges = vec![];
    for n in -(WIDTH as isize)..(WIDTH as isize) {
        if let (Some(a), Some(b)) = (query.token(n), query.token(n + 1))
            && follows(turns, a, b)
        {
            edges.push(Edge {
                a: a.span,
                b: b.span,
                scores: predict(a.span.text(turns).unwrap(), b.span.text(turns).unwrap()),
            });
        }
    }
    let shared = |n: isize| {
        rows.iter().all(|r| match (r.token(n), r.token(n + 1)) {
            (Some(a), Some(b)) if follows(turns, a, b) => {
                query.token(n).is_some_and(|x| x.key == a.key)
                    && query.token(n + 1).is_some_and(|y| y.key == b.key)
            }
            _ => false,
        })
    };
    let (l, r) = grow(shared);
    let overflow = r - l >= WIDTH as isize;
    let sources = rows.iter().map(|row| row.span(l, r)).collect::<Vec<_>>();
    let text = (!overflow).then_some(sources[0]);
    let mut alternatives = vec![Hypothesis {
        interpretation: text,
        reader: Specialist::Structure,
        lineage: 1,
        citations: sources.clone(),
        confidence: None,
    }];
    // Odds and all three fits share training data. Do not count
    // them as four independent sources of evidence.
    for model in 0..5 {
        let (x, y) = grow(|n| {
            query
                .token(n)
                .is_some_and(|t| edges.iter().any(|e| e.a == t.span && e.accepts(model)))
        });
        let supported = !overflow && l <= x && y <= r;
        let citations = if supported {
            rows.iter().map(|row| row.span(x, y)).collect()
        } else {
            vec![query.span(x, y)]
        };
        alternatives.push(Hypothesis {
            interpretation: supported.then_some(citations[0]),
            reader: Specialist::Learned,
            lineage: 2,
            citations,
            confidence: None,
        });
    }
    let guarded = alternatives.last().unwrap().interpretation.and(text);
    Proposal {
        sources,
        edges,
        alternatives: Binding { alternatives },
        guarded,
        overflow,
    }
}

fn spans(items: &[Span]) -> String {
    format!(
        "[{}]",
        items.iter().map(|&x| loc(x)).collect::<Vec<_>>().join(",")
    )
}

fn show(span: Option<Span>) -> String {
    span.map_or_else(|| "null".to_owned(), loc)
}

impl Proposal {
    pub fn render(&self) -> String {
        let edges = self
            .edges
            .iter()
            .map(|e| format!("[{},{},{:?}]", loc(e.a), loc(e.b), e.scores))
            .collect::<Vec<_>>()
            .join(",");
        let groups = self.alternatives.support();
        let choices = self
            .alternatives
            .alternatives
            .iter()
            .map(|h| {
                format!(
                    r#"{{"term":{},"sources":{},"lineage":{},"families":{}}}"#,
                    show(h.interpretation),
                    spans(&h.citations),
                    h.lineage,
                    if h.interpretation.is_none() {
                        0
                    } else {
                        groups[&h.interpretation].len()
                    }
                )
            })
            .collect::<Vec<_>>()
            .join(",");
        format!(
            r#"{{"shared":{},"overflow":{},"edges":[{edges}],"choices":[{choices}],"guarded":{}}}"#,
            spans(&self.sources),
            self.overflow,
            show(self.guarded)
        )
    }
}

pub struct Bundle {
    query: Proposal,
    measurements: Vec<Proposal>,
    pub guarded: Option<Span>,
}

impl Bundle {
    pub fn shared(&self) -> Option<Span> {
        self.query.alternatives.alternatives[0].interpretation
    }

    fn agrees(&self) -> Option<Span> {
        let all = std::iter::once(&self.query).chain(&self.measurements);
        all.into_iter()
            .all(|p| {
                p.alternatives.alternatives.last().unwrap().interpretation == Some(p.sources[0])
            })
            .then_some(self.query.sources[0])
    }

    pub fn render(&self) -> String {
        let measurements = self
            .measurements
            .iter()
            .map(Proposal::render)
            .collect::<Vec<_>>()
            .join(",");
        format!(
            r#"{{"query":{},"measurements":[{measurements}],"agreement":{}}}"#,
            self.query.render(),
            show(self.agrees())
        )
    }
}

fn bundle(
    turns: &[&str],
    mut rows: Vec<Row<'_>>,
    score: impl Fn(&str, &str) -> [f64; 4],
) -> Bundle {
    let query = project(turns, &rows, &score);
    let guarded = query.guarded;
    let mut measurements = Vec::new();
    for _ in 1..rows.len() {
        rows.rotate_left(1);
        measurements.push(project(turns, &rows, &score));
    }
    Bundle {
        query,
        measurements,
        guarded,
    }
}

pub fn propose(turns: &[&str], paths: &[Path], reader: &EdgeReader) -> Vec<Bundle> {
    let tokens = turns
        .iter()
        .enumerate()
        .map(|(i, t)| tokenize(i, t))
        .collect::<Vec<_>>();
    paths
        .iter()
        .map(|p| {
            let mut anchors = vec![p.requested];
            for q in p.amounts {
                if q.unit.id.0 == 1 {
                    anchors.push(q.unit.evidence);
                }
            }
            if let Some(rate) = p.rate {
                anchors.push(rate.right.unit.evidence)
            }
            let rows = anchors
                .iter()
                .map(|a| {
                    let row = &tokens[a.turn];
                    let at = row
                        .iter()
                        .position(|t| t.span == *a)
                        .expect("route must cite a token");
                    Row { tokens: row, at }
                })
                .collect::<Vec<_>>();
            bundle(turns, rows, |a, b| {
                let [s, t, u] = reader.predict(a, b);
                [reader.baseline(a, b), s, t, u]
            })
        })
        .collect()
}

#[cfg(test)]
mod tests {
    use super::*;
    fn example(turns: &[&str], anchor: &str, join: &str) -> Proposal {
        let tokens = turns
            .iter()
            .enumerate()
            .map(|(i, t)| tokenize(i, t))
            .collect::<Vec<_>>();
        let rows = tokens
            .iter()
            .map(|row| Row {
                tokens: row,
                at: row.iter().position(|t| t.key == anchor).unwrap(),
            })
            .collect::<Vec<_>>();
        project(turns, &rows, &|a, b| {
            if format!("{a} {b}") == join {
                [0.01, 0.99, 0.51, 0.02]
            } else {
                [0.; 4]
            }
        })
    }
    #[test]
    fn source_only_modifiers_and_shared_predicates_remain_disputed() {
        let examples = [
            ["tokens", "4 steel tokens", "9 tokens"],
            [
                "tokens were damaged",
                "4 tokens were damaged",
                "9 tokens were damaged",
            ],
        ];
        for t in examples {
            let tokens = t
                .iter()
                .enumerate()
                .map(|(i, x)| tokenize(i, x))
                .collect::<Vec<_>>();
            let rows = tokens
                .iter()
                .map(|row| Row {
                    tokens: row,
                    at: row.iter().position(|x| x.key == "tokens").unwrap(),
                })
                .collect();
            let p = bundle(&t, rows, |a, b| {
                if (a, b) == ("steel", "tokens") {
                    [0.9; 4]
                } else {
                    [0.; 4]
                }
            });
            assert!(p.guarded.is_some());
            assert!(p.agrees().is_none());
        }
    }
    #[test]
    fn identical_whole_unit_at_each_address() {
        let t = [
            "How many wax crayons?",
            "A crate has 4 wax crayons.",
            "I have 2 wax crayons.",
        ];
        for anchor in ["wax", "crayons"] {
            let p = example(&t, anchor, "wax crayons");
            assert_eq!(p.guarded.unwrap().text(&t), Some("wax crayons"));
            assert_eq!(p.sources.len(), 3);
            assert!(p.sources.iter().all(|s| s.text(&t) == Some("wax crayons")));
            assert_eq!(p.alternatives.support()[&p.guarded].len(), 2);
        }
    }
    #[test]
    fn support_must_include_every_measurement() {
        let t = [
            "How many wax crayons?",
            "A crate has 4 wax crayons.",
            "I have 2 chalk crayons.",
        ];
        let p = example(&t, "crayons", "wax crayons");
        assert_eq!(p.sources[0].text(&t), Some("crayons"));
        assert!(p.guarded.is_none());
        assert_eq!(p.alternatives.alternatives[5].citations.len(), 1);
    }
    #[test]
    fn bounds_and_punctuation() {
        let t = ["red wax, boxes", "4 red wax boxes"];
        let p = example(&t, "boxes", "wax boxes");
        assert_eq!(p.guarded.unwrap().text(&t), Some("boxes"));
        let t = ["a b c d e", "7 a b c d e"];
        let p = example(&t, "c", "b c");
        assert!(p.overflow && p.guarded.is_none());
        assert!(
            p.alternatives
                .alternatives
                .iter()
                .all(|h| h.interpretation.is_none())
        );
    }
}
