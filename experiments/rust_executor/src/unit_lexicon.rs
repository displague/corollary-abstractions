//! Train-only lexical proposals. A spelling relation does not resolve a semantic role.
use std::collections::{BTreeMap, BTreeSet};

const MIN_EXACT_DOCUMENTS: usize = 2;
const MIN_RULE_LEMMAS_AND_DOCUMENTS: usize = 4;
const MIN_SHARED_PREFIX_CHARS: usize = 2;

#[derive(Clone, Copy, Debug, Eq, PartialEq)]
pub struct Address {
    pub line: usize,
    pub document_line: usize,
    pub sentence: usize,
}

#[derive(Clone, Debug, Eq, PartialEq, Ord, PartialOrd)]
pub struct Suffix {
    pub remove: String,
    pub append: String,
}

#[derive(Clone, Debug, Eq, PartialEq)]
pub struct PairWitness {
    pub lemma: String,
    pub plural: String,
    pub address: Address,
}

#[derive(Clone, Debug, Eq, PartialEq)]
pub struct Proposal {
    pub lemma: String,
    pub exact: Vec<Address>,
    pub transformation: Option<Suffix>,
    /// Each retained witness has a distinct lemma and document from all others.
    pub independent_examples: Vec<PairWitness>,
    pub other_attested_plurals: BTreeMap<String, Vec<Address>>,
}

#[derive(Clone, Debug, Default, Eq, PartialEq)]
pub struct Lookup {
    pub proposals: Vec<Proposal>,
    pub attested_plural_lemmas: BTreeMap<String, Vec<Address>>,
    /// Index into proposals. Abstains when evidence is insufficient or ambiguous.
    pub selected: Option<usize>,
}

type Observations = BTreeMap<usize, Address>;
type Pairs = BTreeMap<String, BTreeMap<String, Observations>>;

pub struct Lexicon {
    pub source: String,
    pub bytes: usize,
    pub noun_singular_rows: usize,
    pub noun_plural_rows: usize,
    pub changed_plural_rows: usize,
    pub noun_singulars: BTreeSet<String>,
    pairs: Pairs,
    base_plurals: BTreeMap<String, BTreeSet<String>>,
    rules: BTreeMap<Suffix, Vec<PairWitness>>,
}

fn spelling(text: &str) -> Option<String> {
    (!text.is_empty() && text.chars().all(char::is_alphabetic)).then(|| text.to_lowercase())
}

fn suffix(lemma: &str, plural: &str) -> Option<Suffix> {
    if lemma == plural {
        return None;
    }
    let shared: String = lemma
        .chars()
        .zip(plural.chars())
        .take_while(|(left, right)| left == right)
        .map(|(left, _)| left)
        .collect();
    if shared.chars().count() < MIN_SHARED_PREFIX_CHARS {
        return None;
    }
    Some(Suffix {
        remove: lemma[shared.len()..].to_owned(),
        append: plural[shared.len()..].to_owned(),
    })
}

impl Lexicon {
    pub fn from_conllu(source: &str, text: &str) -> Result<Self, usize> {
        if source.trim().is_empty() {
            return Err(0);
        }
        let mut result = Self {
            source: source.to_owned(),
            bytes: text.len(),
            noun_singular_rows: 0,
            noun_plural_rows: 0,
            changed_plural_rows: 0,
            noun_singulars: BTreeSet::new(),
            pairs: BTreeMap::new(),
            base_plurals: BTreeMap::new(),
            rules: BTreeMap::new(),
        };
        let mut document_ids = BTreeMap::new();
        let mut document_line = 0;
        let mut sentence = 0;
        for (index, line) in text.lines().enumerate() {
            let line_number = index + 1;
            if let Some(id) = line.strip_prefix("# newdoc id = ") {
                document_line = *document_ids.entry(id).or_insert(line_number);
            }
            if line.starts_with("# sent_id = ") {
                sentence = line_number;
            }
            if line.starts_with('#') || line.trim().is_empty() {
                continue;
            }
            let fields: Vec<_> = line.split('\t').collect();
            if fields.len() != 10 {
                return Err(line_number);
            }
            if fields[0].parse::<usize>().is_err() || fields[3] != "NOUN" {
                continue;
            }
            let (Some(form), Some(lemma)) = (spelling(fields[1]), spelling(fields[2])) else {
                continue;
            };
            let features = fields[5].split('|');
            if features.clone().any(|feature| feature == "Number=Sing") {
                result.noun_singular_rows += 1;
                if form == lemma {
                    result.noun_singulars.insert(form);
                }
            } else if features.clone().any(|feature| feature == "Number=Plur") {
                result.noun_plural_rows += 1;
                if form != lemma {
                    result.changed_plural_rows += 1;
                }
                // Also retain invariant plurals as potential contradictions.
                result
                    .base_plurals
                    .entry(lemma.clone())
                    .or_default()
                    .insert(form.clone());
                result
                    .pairs
                    .entry(form)
                    .or_default()
                    .entry(lemma)
                    .or_default()
                    .entry(document_line)
                    .or_insert(Address {
                        line: line_number,
                        document_line,
                        sentence,
                    });
            }
        }
        for (plural, alternatives) in &result.pairs {
            if alternatives.len() != 1 {
                continue; // No ambiguous training pair contributes to rule learning.
            }
            let (lemma, documents) = alternatives.first_key_value().unwrap();
            if let Some(rule) = suffix(lemma, plural) {
                let witnesses = result.rules.entry(rule).or_default();
                witnesses.extend(documents.values().map(|address| PairWitness {
                    lemma: lemma.clone(),
                    plural: plural.clone(),
                    address: *address,
                }));
            }
        }
        Ok(result)
    }

    pub fn lookup(&self, plural: &str, co_present: &[&str]) -> Lookup {
        let Some(plural) = spelling(plural) else {
            return Lookup::default();
        };
        self.lookup_normalized(plural, co_present)
    }

    // Token keys were validated before Unicode lowercasing, which may
    // introduce combining marks. Raw public input still uses spelling().
    pub(crate) fn lookup_normalized(&self, plural: String, co_present: &[&str]) -> Lookup {
        let known = self.pairs.get(&plural);
        let mut result = Lookup {
            attested_plural_lemmas: known
                .into_iter()
                .flat_map(|m| m.iter())
                .map(|(lemma, docs)| (lemma.clone(), docs.values().copied().collect()))
                .collect(),
            ..Lookup::default()
        };
        for lemma in co_present
            .iter()
            .filter_map(|word| spelling(word))
            .collect::<BTreeSet<_>>()
        {
            if lemma == plural {
                continue;
            }
            let exact: Vec<_> = known
                .and_then(|m| m.get(&lemma))
                .into_iter()
                .flat_map(|m| m.values().copied())
                .collect();
            let transformation =
                suffix(&lemma, &plural).filter(|rule| self.rules.contains_key(rule));
            if exact.is_empty() && transformation.is_none() {
                continue;
            }
            let independent_examples = transformation.as_ref().map_or_else(Vec::new, |rule| {
                independent(&self.rules[rule], &lemma, MIN_RULE_LEMMAS_AND_DOCUMENTS)
            });
            let other_attested_plurals = self
                .base_plurals
                .get(&lemma)
                .into_iter()
                .flat_map(|words| words.iter())
                .filter(|word| *word != &plural)
                .map(|word| {
                    (
                        word.clone(),
                        self.pairs[word][&lemma].values().copied().collect(),
                    )
                })
                .collect();
            result.proposals.push(Proposal {
                lemma,
                exact,
                transformation,
                independent_examples,
                other_attested_plurals,
            });
        }
        // An attested plural licenses only its unique attested lemma, and never
        // permits a learned alternative to override a conflicting attestation.
        let compatible: Vec<_> = result
            .proposals
            .iter()
            .enumerate()
            .filter(|(_, p)| {
                result.attested_plural_lemmas.is_empty()
                    || (result.attested_plural_lemmas.len() == 1
                        && result.attested_plural_lemmas.contains_key(&p.lemma))
            })
            .collect();
        if let [(index, p)] = compatible.as_slice() {
            let exact_supported = p.exact.len() >= MIN_EXACT_DOCUMENTS;
            let rule_supported = p.independent_examples.len() >= MIN_RULE_LEMMAS_AND_DOCUMENTS
                && (!p.exact.is_empty() || p.other_attested_plurals.is_empty());
            if exact_supported || rule_supported {
                result.selected = Some(*index);
            }
        }
        result
    }

    pub fn statistics(&self) -> Stats {
        Stats {
            plural_spellings: self.pairs.len(),
            ambiguous_plural_spellings: self.pairs.values().filter(|m| m.len() > 1).count(),
            changed_pairs: self
                .pairs
                .iter()
                .map(|(word, m)| m.keys().filter(|lemma| *lemma != word).count())
                .sum(),
            independently_attested_changed_pairs: self
                .pairs
                .iter()
                .map(|(word, m)| {
                    m.iter()
                        .filter(|(lemma, docs)| {
                            *lemma != word && m.len() == 1 && docs.len() >= MIN_EXACT_DOCUMENTS
                        })
                        .count()
                })
                .sum(),
            rules: self
                .rules
                .iter()
                .map(|(rule, witnesses)| {
                    (rule.clone(), independent(witnesses, "", usize::MAX).len())
                })
                .collect(),
        }
    }
}

#[derive(Debug)]
pub struct Stats {
    pub plural_spellings: usize,
    pub ambiguous_plural_spellings: usize,
    pub changed_pairs: usize,
    pub independently_attested_changed_pairs: usize,
    pub rules: Vec<(Suffix, usize)>,
}

// A conservative greedy matching; each accepted edge has a different lemma
// and source document. No claim that this finds the maximum matching.
fn independent(witnesses: &[PairWitness], exclude_lemma: &str, limit: usize) -> Vec<PairWitness> {
    let mut lemmas = BTreeSet::new();
    let mut documents = BTreeSet::new();
    let mut accepted = Vec::new();
    for witness in witnesses {
        if witness.lemma == exclude_lemma
            || lemmas.contains(&witness.lemma)
            || documents.contains(&witness.address.document_line)
        {
            continue;
        }
        lemmas.insert(witness.lemma.clone());
        documents.insert(witness.address.document_line);
        accepted.push(witness.clone());
        if accepted.len() >= limit {
            break;
        }
    }
    accepted
}

#[cfg(test)]
mod tests {
    use super::*;

    fn row(form: &str, lemma: &str, tag: &str, number: &str) -> String {
        format!("1\t{form}\t{lemma}\t{tag}\t_\tNumber={number}\t0\troot\t_\t_\n")
    }

    fn corpus(docs: &[Vec<String>]) -> String {
        docs.iter()
            .enumerate()
            .map(|(i, rows)| format!("# newdoc id = d{i}\n# sent_id = s{i}\n{}\n", rows.concat()))
            .collect()
    }

    fn learned() -> Vec<Vec<String>> {
        ["mav", "zup", "fir", "nok", "sul"]
            .iter()
            .map(|base| vec![row(&format!("{base}ek"), base, "NOUN", "Plur")])
            .collect()
    }

    #[test]
    fn fresh_pair_from_independent_lemmas() {
        let lex = Lexicon::from_conllu("synthetic", &corpus(&learned())).unwrap();
        let result = lex.lookup("Tavek", &["Tav", "fan"]);
        let proposal = &result.proposals[result.selected.unwrap()];
        assert_eq!(proposal.lemma, "tav");
        assert_eq!(proposal.exact.len(), 0);
        assert_eq!(proposal.independent_examples.len(), 4);
    }

    #[test]
    fn irregular_exact_and_witness_lines() {
        let lex = Lexicon::from_conllu(
            "synthetic",
            &corpus(&[
                vec![row("seep", "val", "NOUN", "Plur")],
                vec![row("seep", "val", "NOUN", "Plur")],
            ]),
        )
        .unwrap();
        let result = lex.lookup("seep", &["val"]);
        let p = &result.proposals[result.selected.unwrap()];
        assert_eq!(p.exact[0].line, 3);
        assert_eq!(p.exact[0].document_line, 1);
        assert_eq!(p.exact[0].sentence, 2);
        assert!(p.transformation.is_none());
    }

    #[test]
    fn repeated_rows_and_distinct_lemmas_in_one_document_are_insufficient() {
        let mut rows: Vec<String> = learned().into_iter().flatten().collect();
        rows.extend([
            row("seep", "val", "NOUN", "Plur"),
            row("seep", "val", "NOUN", "Plur"),
        ]);
        let lex = Lexicon::from_conllu("synthetic", &corpus(&[rows])).unwrap();
        assert_eq!(lex.lookup("seep", &["val"]).selected, None);
        assert_eq!(lex.lookup("tavek", &["tav"]).selected, None);
    }

    #[test]
    fn competing_attestation_blocks_exact_even_if_one_is_rare() {
        let lex = Lexicon::from_conllu(
            "synthetic",
            &corpus(&[
                vec![row("seep", "val", "NOUN", "Plur")],
                vec![row("seep", "val", "NOUN", "Plur")],
                vec![row("seep", "zim", "NOUN", "Plur")],
            ]),
        )
        .unwrap();
        let result = lex.lookup("seep", &["val", "zim"]);
        assert_eq!(result.proposals.len(), 2);
        assert_eq!(result.selected, None);
        assert_eq!(
            result
                .attested_plural_lemmas
                .keys()
                .map(String::as_str)
                .collect::<Vec<_>>(),
            ["val", "zim"]
        );
    }

    #[test]
    fn rare_pair_corroborated_without_counting_own_lemma() {
        let lex = Lexicon::from_conllu("synthetic", &corpus(&learned())).unwrap();
        let result = lex.lookup("mavek", &["mav"]);
        let p = &result.proposals[result.selected.unwrap()];
        assert_eq!(p.exact.len(), 1);
        assert_eq!(p.independent_examples.len(), 4);
        assert!(p.independent_examples.iter().all(|w| w.lemma != "mav"));
    }

    #[test]
    fn fresh_competition_and_conflict_are_visible() {
        let mut docs = learned();
        for base in ["mava", "zupa", "fira", "noka", "sula"] {
            docs.push(vec![row(
                &format!("{}ek", &base[..base.len() - 1]),
                base,
                "NOUN",
                "Plur",
            )]);
        }
        // Above forms happen to conflict with the first rule family, so use
        // disjoint examples to establish a second transformation.
        for base in ["fana", "sopa", "nira", "vila"] {
            docs.push(vec![row(
                &format!("{}ek", &base[..base.len() - 1]),
                base,
                "NOUN",
                "Plur",
            )]);
        }
        for base in ["vak", "zip", "bol", "nik"] {
            docs.push(vec![row(&format!("{base}ek"), base, "NOUN", "Plur")]);
        }
        docs.push(vec![row("vee", "cev", "NOUN", "Plur")]);
        let lex = Lexicon::from_conllu("synthetic", &corpus(&docs)).unwrap();
        let result = lex.lookup("tavek", &["tav", "tava"]);
        assert_eq!(result.proposals.len(), 2);
        assert_eq!(result.selected, None);
        assert_eq!(lex.lookup("cevek", &["cev"]).selected, None);
    }

    #[test]
    fn non_nouns_and_invariant_plurals_do_not_create_rules() {
        let docs: Vec<_> = ["mav", "zup", "fir", "nok"]
            .iter()
            .map(|base| {
                vec![
                    row(&format!("{base}ek"), base, "VERB", "Plur"),
                    row(base, base, "NOUN", "Plur"),
                ]
            })
            .collect();
        let lex = Lexicon::from_conllu("synthetic", &corpus(&docs)).unwrap();
        assert!(lex.statistics().rules.is_empty());
        assert!(lex.lookup("tavek", &["tav"]).selected.is_none());
    }
}
