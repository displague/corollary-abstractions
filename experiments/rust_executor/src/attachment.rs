//! Train-only word attachment. A proposal score ranks the supplied candidates only.
use std::collections::{BTreeMap, BTreeSet};
use std::time::Instant;

pub const WINDOW: usize = 4;
pub const CORPUS_BYTES: usize = 15_040_965;
pub const CORPUS_FNV1A: u64 = 0x6a3ba6513df416bf;

#[derive(Clone, Debug)]
struct Token {
    line: usize,
    id: usize,
    form: String,
    noun: bool,
    head: usize,
    nummod: bool,
}

#[derive(Clone, Debug)]
struct Sentence {
    doc: String,
    tokens: Vec<Token>,
}

fn hash(bytes: &[u8]) -> u64 {
    bytes.iter().fold(0xcbf29ce484222325, |h, b| {
        (h ^ u64::from(*b)).wrapping_mul(0x100000001b3)
    })
}

fn fold(doc: &str) -> usize {
    (hash(doc.as_bytes()) % 5) as usize
}

fn parse(input: &str) -> Vec<Sentence> {
    let mut result = Vec::new();
    let mut doc = String::new();
    let mut tokens = Vec::new();
    for (number, line) in input.lines().chain(std::iter::once("")).enumerate() {
        if let Some(id) = line.strip_prefix("# newdoc id = ") {
            assert!(tokens.is_empty());
            doc = id.to_owned();
        } else if line.is_empty() {
            if !tokens.is_empty() {
                assert!(!doc.is_empty());
                result.push(Sentence {
                    doc: doc.clone(),
                    tokens: std::mem::take(&mut tokens),
                });
            }
        } else if !line.starts_with('#') {
            let fields: Vec<_> = line.split('\t').collect();
            assert_eq!(fields.len(), 10);
            if let Ok(id) = fields[0].parse() {
                tokens.push(Token {
                    line: number + 1,
                    id,
                    form: fields[1].to_owned(),
                    noun: matches!(fields[3], "NOUN" | "PROPN"),
                    head: fields[6].parse().unwrap(),
                    nummod: fields[7].split(':').next() == Some("nummod"),
                });
            }
        }
    }
    result
}

fn digit(token: &str) -> bool {
    !token.is_empty() && token.bytes().all(|b| b.is_ascii_digit())
}

fn candidates(tokens: &[&str], number: usize) -> Vec<usize> {
    if !tokens.get(number).is_some_and(|t| digit(t)) {
        return vec![];
    }
    ((number + 1)..tokens.len().min(number + WINDOW + 1))
        .filter(|&i| tokens[i].chars().any(char::is_alphabetic))
        .collect()
}

#[derive(Default, Clone, Copy, Debug, PartialEq, Eq)]
pub struct LexicalCounts {
    pub total: usize,
    pub noun: usize,
}

type Lexicon = BTreeMap<String, LexicalCounts>;

fn lexicon(sentences: &[Sentence]) -> Lexicon {
    let mut result = Lexicon::new();
    for sentence in sentences {
        for token in &sentence.tokens {
            let counts = result.entry(token.form.to_lowercase()).or_default();
            counts.total += 1;
            counts.noun += usize::from(token.noun);
        }
    }
    result
}

#[derive(Debug)]
struct Example<'a> {
    line: usize,
    tokens: Vec<&'a str>,
    number: usize,
    gold: usize,
}

#[derive(Default, Debug)]
struct Scope {
    digit_nummod_noun: usize,
    eligible: usize,
    eligible_nonadjacent: usize,
    excluded_left: usize,
    excluded_far: usize,
    excluded_surface: usize,
}

fn examples(sentences: &[Sentence]) -> (Vec<Example<'_>>, Scope) {
    let mut result = Vec::new();
    let mut scope = Scope::default();
    for sentence in sentences {
        let forms: Vec<_> = sentence.tokens.iter().map(|t| t.form.as_str()).collect();
        for (number, token) in sentence.tokens.iter().enumerate() {
            if !digit(&token.form) || !token.nummod {
                continue;
            }
            let Some(gold) = sentence
                .tokens
                .iter()
                .position(|t| t.id == token.head && t.noun)
            else {
                continue;
            };
            scope.digit_nummod_noun += 1;
            if gold <= number {
                scope.excluded_left += 1;
            } else if gold - number > WINDOW {
                scope.excluded_far += 1;
            } else if !candidates(&forms, number).contains(&gold) {
                scope.excluded_surface += 1;
            } else {
                scope.eligible += 1;
                scope.eligible_nonadjacent += usize::from(gold != number + 1);
                result.push(Example {
                    line: token.line,
                    tokens: forms.clone(),
                    number,
                    gold,
                });
            }
        }
    }
    (result, scope)
}

fn shape(t: &str) -> String {
    let chars: Vec<_> = t.chars().collect();
    let len = match chars.len() {
        0..=2 => "short",
        3..=5 => "medium",
        6..=9 => "long",
        _ => "very_long",
    };
    format!(
        "{len}:{}:{}:{}",
        chars.iter().all(|c| c.is_lowercase()),
        chars.first().is_some_and(|c| c.is_uppercase()),
        chars.iter().all(|c| c.is_alphabetic())
    )
}

fn frequency(counts: Option<&LexicalCounts>) -> String {
    match counts {
        None => "unknown".to_owned(),
        Some(c) => format!(
            "{}:{}",
            if c.total < 3 { "rare" } else { "seen" },
            (c.noun * 4 / c.total).min(4)
        ),
    }
}

fn features(
    tokens: &[&str],
    number: usize,
    head: usize,
    lex: &Lexicon,
    lexical: bool,
) -> Vec<String> {
    let distance = head - number;
    let mut result = vec![
        format!("distance={distance}"),
        format!("shape={}", shape(tokens[head])),
        format!("distance_shape={distance}:{}", shape(tokens[head])),
    ];
    if lexical {
        let word = tokens[head].to_lowercase();
        result.push(format!("word={word}"));
        let chars: Vec<_> = word.chars().collect();
        for n in [1, 2, 3] {
            if chars.len() >= n {
                result.push(format!(
                    "suffix{n}={}",
                    chars[chars.len() - n..].iter().collect::<String>()
                ));
            }
        }
        let f = frequency(lex.get(&word));
        result.push(format!("noun_frequency={f}"));
        result.push(format!("distance_noun_frequency={distance}:{f}"));
        for i in number + 1..head {
            let skipped = tokens[i].to_lowercase();
            result.push(format!(
                "skipped_{}_noun_frequency={}",
                i - number,
                frequency(lex.get(&skipped))
            ));
        }
    }
    result
}

#[derive(Debug)]
pub struct Evidence {
    pub feature: String,
    pub contribution: f64,
}

#[derive(Debug)]
pub struct Proposal {
    pub index: usize,
    pub score: f64,
    pub lexical_counts: Option<LexicalCounts>,
    pub evidence: Vec<Evidence>,
}

#[derive(Default)]
pub struct Ranker {
    weights: BTreeMap<String, f64>,
    lex: Lexicon,
    lexical: bool,
}

impl Ranker {
    pub fn rank(&self, tokens: &[&str], number: usize) -> Vec<Proposal> {
        let mut result: Vec<_> = candidates(tokens, number)
            .into_iter()
            .map(|index| {
                let evidence: Vec<_> = features(tokens, number, index, &self.lex, self.lexical)
                    .into_iter()
                    .map(|feature| Evidence {
                        contribution: self.weights.get(&feature).copied().unwrap_or_default(),
                        feature,
                    })
                    .collect();
                Proposal {
                    index,
                    score: evidence.iter().map(|e| e.contribution).sum(),
                    lexical_counts: self.lex.get(&tokens[index].to_lowercase()).copied(),
                    evidence,
                }
            })
            .collect();
        result.sort_by(|a, b| b.score.total_cmp(&a.score).then(a.index.cmp(&b.index)));
        result
    }

    fn fit(&mut self, train: &[Example<'_>]) {
        for _ in 0..12 {
            for example in train {
                let proposals = self.rank(&example.tokens, example.number);
                let max = proposals[0].score;
                let denominator: f64 = proposals.iter().map(|p| (p.score - max).exp()).sum();
                let mut gradients = BTreeMap::new();
                for proposal in proposals {
                    let residual = f64::from(proposal.index == example.gold)
                        - (proposal.score - max).exp() / denominator;
                    for evidence in proposal.evidence {
                        *gradients.entry(evidence.feature).or_insert(0.0) += residual;
                    }
                }
                for (feature, gradient) in gradients {
                    let weight = self.weights.entry(feature).or_default();
                    *weight = *weight * 0.999 + 0.08 * gradient;
                }
            }
        }
    }
}

/// Ordered vocabulary derives from the external archive. Store only IEEE-754
/// coefficients plus a vocabulary fingerprint, never the training text.
impl Ranker {
    fn signature(&self, held: usize) -> String {
        let mut bytes = vec![];
        for key in self.weights.keys() {
            bytes.extend_from_slice(key.as_bytes());
            bytes.push(0);
        }
        format!(
            "heads-v1-{held}-{}-{:016x}",
            usize::from(self.lexical),
            hash(&bytes)
        )
    }

    fn export(&self, held: usize) -> String {
        use std::fmt::Write;
        let mut s = self.signature(held);
        for value in self.weights.values() {
            write!(s, "-{:016x}", value.to_bits()).unwrap();
        }
        s
    }

    fn restore(
        train: &[Sentence],
        samples: &[Example<'_>],
        held: usize,
        lexical: bool,
        blob: &str,
    ) -> Option<Self> {
        if held >= 5 || train.iter().any(|s| fold(&s.doc) == held) {
            return None;
        }
        let mut model = Self {
            lexical,
            lex: if lexical {
                lexicon(train)
            } else {
                Lexicon::new()
            },
            ..Self::default()
        };
        for e in samples {
            for choice in model.rank(&e.tokens, e.number) {
                for feature in choice.evidence {
                    model.weights.insert(feature.feature, 0.);
                }
            }
        }
        let mut encoded = blob
            .strip_prefix(&model.signature(held))?
            .strip_prefix('-')?
            .split('-');
        for value in model.weights.values_mut() {
            let raw = encoded.next()?;
            if raw.len() != 16 {
                return None;
            }
            *value = f64::from_bits(u64::from_str_radix(raw, 16).ok()?);
            if !value.is_finite() {
                return None;
            }
        }
        (encoded.next().is_none() && model.export(held) == blob).then_some(model)
    }

    pub fn frozen(text: &str, blob: &str) -> Option<Self> {
        if text.len() != CORPUS_BYTES || hash(text.as_bytes()) != CORPUS_FNV1A {
            return None;
        }
        let train = parse(text)
            .into_iter()
            .filter(|s| fold(&s.doc) != 0)
            .collect::<Vec<_>>();
        let (samples, _) = examples(&train);
        Self::restore(&train, &samples, 0, true, blob)
    }
}

fn coverage(s: &Scope) -> String {
    format!(
        r#"{{"eligible":{},"all":{},"nonadjacent":{},"left":{},"far":{},"surface":{}}}"#,
        s.eligible,
        s.digit_nummod_noun,
        s.eligible_nonadjacent,
        s.excluded_left,
        s.excluded_far,
        s.excluded_surface
    )
}

/// Internal training audit. Scoring conversations never calls fit.
pub fn study(bytes: &[u8]) {
    assert_eq!((bytes.len(), hash(bytes)), (CORPUS_BYTES, CORPUS_FNV1A));
    let source = parse(std::str::from_utf8(bytes).unwrap());
    for f in 0..5 {
        let (held, train): (Vec<_>, Vec<_>) =
            source.iter().cloned().partition(|s| fold(&s.doc) == f);
        let train_docs: BTreeSet<_> = train.iter().map(|s| &s.doc).collect();
        let held_docs: BTreeSet<_> = held.iter().map(|s| &s.doc).collect();
        assert!(train_docs.is_disjoint(&held_docs));
        let lex = lexicon(&train);
        let (train_examples, train_scope) = examples(&train);
        let mut histogram = [0; WINDOW + 1];
        for e in &train_examples {
            histogram[e.gold - e.number] += 1;
        }
        let mut offsets: Vec<_> = (1..=WINDOW).collect();
        offsets.sort_by_key(|&i| (std::cmp::Reverse(histogram[i]), i));
        let fit_start = Instant::now();
        let mut shape_ranker = Ranker::default();
        shape_ranker.fit(&train_examples);
        let shape_ns = fit_start.elapsed().as_nanos();
        let fit_start = Instant::now();
        let mut lexical_ranker = Ranker {
            weights: BTreeMap::new(),
            lex,
            lexical: true,
        };
        lexical_ranker.fit(&train_examples);
        let full_ns = fit_start.elapsed().as_nanos();
        let (held_examples, held_scope) = examples(&held);
        let shape_blob = shape_ranker.export(f);
        let full_blob = lexical_ranker.export(f);
        let restored = Ranker::restore(&train, &train_examples, f, true, &full_blob).unwrap();
        assert_eq!(restored.weights, lexical_ranker.weights);
        assert_eq!(restored.lex, lexical_ranker.lex);
        assert_eq!(
            Ranker::restore(&train, &train_examples, f, false, &shape_blob)
                .unwrap()
                .weights,
            shape_ranker.weights
        );
        let mut results = vec![];
        let mut lexical_rank_time = std::time::Duration::ZERO;
        for e in held_examples.iter() {
            let c = candidates(&e.tokens, e.number);
            let start = Instant::now();
            let lexical = restored.rank(&e.tokens, e.number);
            lexical_rank_time += start.elapsed();
            let unknown = usize::from(
                lexical
                    .iter()
                    .find(|p| p.index == e.gold)
                    .unwrap()
                    .lexical_counts
                    .is_none(),
            );
            let selections = [
                c.contains(&(e.number + 1)).then_some(e.number + 1),
                c.last().copied(),
                c.iter()
                    .copied()
                    .max_by_key(|&i| (e.tokens[i].chars().count(), std::cmp::Reverse(i))),
                offsets.iter().map(|d| e.number + d).find(|i| c.contains(i)),
                shape_ranker
                    .rank(&e.tokens, e.number)
                    .first()
                    .map(|p| p.index),
                lexical.first().map(|p| p.index),
            ];
            results.push(format!(
                "[{},{},{},{:?}]",
                e.line,
                e.gold - e.number,
                unknown,
                selections.map(|p| p.map_or(0, |i| i - e.number))
            ));
        }
        println!(
            r#"{{"fold":{f},"docs":[{},{}],"train":{},"test":{},"order":{offsets:?},"shape":"{shape_blob}","lexical":"{full_blob}","vocab":{},"rows":[{}],"ns":[{shape_ns},{full_ns},{}]}}"#,
            train_docs.len(),
            held_docs.len(),
            coverage(&train_scope),
            coverage(&held_scope),
            restored.lex.len(),
            results.join(","),
            lexical_rank_time.as_nanos()
        );
    }
}

#[cfg(test)]
mod tests {
    use super::*;
    #[test]
    fn requires_matching_weight_roster_and_vocabulary() {
        let examples = [Example {
            line: 1,
            tokens: vec!["2", "small", "things"],
            number: 0,
            gold: 2,
        }];
        let mut model = Ranker::default();
        model.fit(&examples);
        let blob = model.export(0);
        let loaded = Ranker::restore(&[], &examples, 0, false, &blob).unwrap();
        assert_eq!(loaded.weights, model.weights);
        assert!(Ranker::restore(&[], &examples, 1, false, &blob).is_none());
        assert!(Ranker::restore(&[], &examples, 0, true, &blob).is_none());
        assert!(Ranker::restore(&[], &examples, 0, false, &blob[..blob.len() - 1]).is_none());
        assert!(
            Ranker::restore(
                &[],
                &examples,
                0,
                false,
                &format!("{blob}-0000000000000000")
            )
            .is_none()
        );
    }
    #[test]
    fn candidates_include_unknown_and_do_not_filter_by_lexicon() {
        let ranker = Ranker {
            lexical: true,
            ..Ranker::default()
        };
        let p = ranker.rank(&["count", "6", "clean", "wxzz", "parts", ".", "far"], 1);
        assert_eq!(p.iter().map(|p| p.index).collect::<Vec<_>>(), [2, 3, 4]);
        assert!(p.iter().all(|p| p.lexical_counts.is_none()));
        assert!(
            p[1].evidence
                .iter()
                .any(|e| e.feature == "noun_frequency=unknown")
        );
        assert!(ranker.rank(&["six", "parts"], 0).is_empty());
    }
    #[test]
    fn learns_nonadjacent_attachment_without_phrase_rules() {
        let mut r = Ranker::default();
        let e = Example {
            line: 1,
            tokens: vec!["6", "clean", "parts"],
            number: 0,
            gold: 2,
        };
        r.fit(&[e]);
        let p = r.rank(&["3", "small", "units"], 0);
        assert_eq!(p[0].index, 2);
        assert_eq!(p.len(), 2);
        assert_eq!(
            p[0].score,
            p[0].evidence.iter().map(|e| e.contribution).sum::<f64>()
        );
    }
    #[test]
    fn document_hash_independent_of_sentence() {
        let raw = "# newdoc id = physical-X\n1\t6\t6\tNUM\t_\t_\t2\tnummod\t_\t_\n2\tparts\tparts\tNOUN\t_\t_\t0\troot\t_\t_\n\n1\tloose\tloose\tADJ\t_\t_\t0\troot\t_\t_\n";
        let s = parse(raw);
        assert_eq!(s.len(), 2);
        assert_eq!(s[0].doc, s[1].doc);
        assert_eq!(fold(&s[0].doc), fold(&s[1].doc));
        assert_eq!(examples(&s).1.eligible, 1);
    }
}
