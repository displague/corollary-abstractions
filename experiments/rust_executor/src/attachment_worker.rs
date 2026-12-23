//! Attach a number to candidate noun heads, then ask whether their units
//! could participate in one common conversion. No owner or fact is inferred.
use crate::{
    Span, Token,
    attachment::Ranker,
    grammar::EWT_TRAIN_PIN,
    loc, quote,
    relation_inputs::{tokenize, unsupported_literal},
    unit_lexicon::Lexicon,
};
use std::io::{self, BufRead};
use std::time::Instant;

#[derive(Clone, Debug)]
pub struct Head {
    pub number: Span,
    pub word: Span,
    pub spelling: String,
    pub offset: usize,
    pub score: f64,
    pub counts: Option<[usize; 2]>,
    pub features: Vec<(String, f64)>,
}

impl Head {
    fn render(&self) -> String {
        let features = self
            .features
            .iter()
            .map(|(name, score)| format!("[{},{}]", quote(name), score))
            .collect::<Vec<_>>()
            .join(",");
        let counts = self.counts.map_or("null".to_string(), |x| format!("{x:?}"));
        format!(
            r#"{{"number":{},"word":{},"offset":{},"score":{},"counts":{counts},"features":[{features}]}}"#,
            loc(self.number),
            loc(self.word),
            self.offset,
            self.score
        )
    }
}

/// Indices reference the flat, original head proposals. A repeated word
/// needs a separate occurrence, even if its lemma and unit ID are identical.
#[derive(Clone, Debug)]
pub struct Join {
    pub rate: usize,
    pub source: usize,
    pub direct: usize,
    pub base: Span,
    pub requested: Span,
    pub witnesses: Vec<usize>,
}

impl Join {
    fn render(&self) -> String {
        format!(
            r#"{{"rate":{},"source":{},"direct":{},"base":{},"requested":{},"witnesses":{:?}}}"#,
            self.rate,
            self.source,
            self.direct,
            loc(self.base),
            loc(self.requested),
            self.witnesses
        )
    }
}

/// Every candidate pairing before the local morphology selection. Original
/// source words stay external. The line numbers identify support and dissent.
pub struct Inflection {
    pub selected: bool,
    pub exact: Vec<usize>,
    pub related: Vec<usize>,
    pub conflicts: Vec<usize>,
}

pub struct Pool {
    pub heads: Vec<Head>,
    pub joins: Vec<Join>,
    pub inflections: std::collections::BTreeMap<(usize, Span), Inflection>,
    pub incomplete: bool,
}

fn propose(rows: &[Vec<Token>], turns: &[&str], ranker: &Ranker) -> Vec<Head> {
    let mut heads = vec![];
    for row in rows {
        let forms = row
            .iter()
            .map(|t| t.span.text(turns).unwrap())
            .collect::<Vec<_>>();
        for (i, token) in row.iter().enumerate().filter(|(_, t)| t.digit) {
            for p in ranker.rank(&forms, i) {
                heads.push(Head {
                    number: token.span,
                    word: row[p.index].span,
                    spelling: row[p.index].key.clone(),
                    offset: p.index - i,
                    score: p.score,
                    counts: p.lexical_counts.map(|v| [v.noun, v.total]),
                    features: p
                        .evidence
                        .into_iter()
                        .map(|e| (e.feature, e.contribution))
                        .collect(),
                });
            }
        }
    }
    heads
}

pub fn gather(turns: &[&str], ranker: &Ranker, nouns: &Lexicon) -> Pool {
    let mut pool = Pool {
        heads: vec![],
        joins: vec![],
        inflections: Default::default(),
        incomplete: true,
    };
    if turns.len() < 2
        || turns.len() > 24
        || turns
            .iter()
            .any(|s| s.chars().count() > 512 || unsupported_literal(s))
    {
        return pool;
    }
    let rows = turns
        .iter()
        .enumerate()
        .map(|(i, s)| tokenize(i, s))
        .collect::<Vec<_>>();
    let (question, context) = rows.split_last().unwrap();
    if context.iter().flatten().filter(|t| t.digit).count() > 12 {
        return pool;
    }
    pool.heads = propose(context, turns, ranker);
    let all = &pool.heads;
    for target in question.iter().filter(|t| t.word) {
        for (rate, a) in all
            .iter()
            .enumerate()
            .filter(|(_, h)| h.spelling == target.key)
        {
            let row = &context[a.number.turn];
            let forms = row
                .iter()
                .filter(|t| t.word)
                .map(|t| t.key.as_str())
                .collect::<Vec<_>>();
            for (source, b) in all
                .iter()
                .enumerate()
                .filter(|(_, h)| h.spelling != target.key && h.number.turn != a.number.turn)
            {
                // The larger unit can recur verbatim or be linked by the independent
                // morphology reader. Do not treat a lower rank as a refutation.
                let inflections = nouns.lookup(&b.spelling, &forms);
                for (index, p) in inflections.proposals.iter().enumerate() {
                    for token in row.iter().filter(|t| t.key == p.lemma) {
                        if pool.inflections.len() >= 512 {
                            return pool;
                        }
                        pool.inflections
                            .entry((source, token.span))
                            .or_insert_with(|| Inflection {
                                selected: inflections.selected == Some(index),
                                exact: p.exact.iter().map(|e| e.line).collect(),
                                related: p
                                    .independent_examples
                                    .iter()
                                    .map(|e| e.address.line)
                                    .collect(),
                                conflicts: p
                                    .other_attested_plurals
                                    .values()
                                    .flatten()
                                    .chain(
                                        inflections
                                            .attested_plural_lemmas
                                            .iter()
                                            .filter(|(key, _)| *key != &p.lemma)
                                            .flat_map(|(_, v)| v),
                                    )
                                    .map(|e| e.line)
                                    .collect(),
                            });
                    }
                }
                let lemma = inflections.selected.map(|i| &inflections.proposals[i]);
                for token in row.iter().filter(|t| t.word && t.span != a.word) {
                    let witnesses = if token.key == b.spelling {
                        vec![]
                    } else if let Some(p) = lemma.filter(|p| token.key == p.lemma) {
                        p.exact
                            .iter()
                            .map(|e| e.line)
                            .chain(p.independent_examples.iter().map(|e| e.address.line))
                            .collect()
                    } else {
                        continue;
                    };
                    for (direct, c) in all.iter().enumerate() {
                        if c.spelling != target.key
                            || [a.number.turn, b.number.turn].contains(&c.number.turn)
                        {
                            continue;
                        }
                        if pool.joins.len() >= 256 {
                            return pool;
                        }
                        pool.joins.push(Join {
                            rate,
                            source,
                            direct,
                            base: token.span,
                            requested: target.span,
                            witnesses: witnesses.clone(),
                        });
                    }
                }
            }
        }
    }
    pool.incomplete = false;
    pool
}

pub fn render(pool: &Pool) -> String {
    let heads = pool
        .heads
        .iter()
        .map(Head::render)
        .collect::<Vec<_>>()
        .join(",");
    let joins = pool
        .joins
        .iter()
        .map(Join::render)
        .collect::<Vec<_>>()
        .join(",");
    let morphology = pool.inflections.iter().map(|((source,span),e)|format!(
        r#"{{"source":{source},"base":{},"selected":{},"exact":{:?},"related":{:?},"conflicts":{:?}}}"#,
        loc(*span),e.selected,e.exact,e.related,e.conflicts
    )).collect::<Vec<_>>().join(",");
    format!(
        r#""heads":[{heads}],"joins":[{joins}],"morphology":[{morphology}],"incomplete":{}"#,
        pool.incomplete
    )
}

pub fn run() -> io::Result<()> {
    let corpus = std::fs::read_to_string(EWT_TRAIN_PIN.source)?;
    let mut lines = io::stdin().lock().lines();
    let blob = lines.next().ok_or(io::ErrorKind::InvalidInput)??;
    let ranker = Ranker::frozen(&corpus, &blob).ok_or(io::ErrorKind::InvalidData)?;
    let nouns = Lexicon::from_conllu(EWT_TRAIN_PIN.source, &corpus)
        .map_err(|_| io::ErrorKind::InvalidData)?;
    for line in lines {
        let line = line?;
        let turns = line.split('\t').collect::<Vec<_>>();
        let start = Instant::now();
        let pool = gather(&turns, &ranker, &nouns);
        let ns = start.elapsed().as_nanos();
        println!(r#"{{{},"ns":{ns}}}"#, render(&pool));
    }
    Ok(())
}
