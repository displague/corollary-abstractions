//! A conservative lexical evidence reader for Universal Dependencies training data.
//!
//! Observations describe how a word was tagged in an external corpus. They do
//! not establish a word's grammatical role in a new sentence. Use the optional
//! distractor filters to produce an additional proposal; retain the unfiltered
//! proposal and expose disagreements to the caller.

use std::collections::BTreeMap;

/// A deterministic byte pin. FNV-1a is a non-cryptographic integrity check;
/// authenticate the corpus separately with the recorded SHA-256 before use.
#[derive(Clone, Copy, Debug, PartialEq, Eq)]
pub struct CorpusPin<'a> {
    pub source: &'a str,
    pub bytes: usize,
    pub fnv1a64: u64,
}

/// UD English EWT training split in the archived data sources. Its separately
/// verified SHA-256 is fa6b2c9fc048273ee52f9609bcdc5880df366b6b72847e01a353259ea78c2a37.
pub const EWT_TRAIN_PIN: CorpusPin<'static> = CorpusPin {
    source: "data_sources/archives/ewt/en_ewt-ud-train.conllu",
    bytes: 15_040_965,
    fnv1a64: 0x6a3ba6513df416bf,
};

#[derive(Clone, Debug, PartialEq, Eq)]
pub struct Provenance {
    pub source: String,
    pub bytes: usize,
    pub fnv1a64: u64,
    pub sentences: u64,
    pub token_rows: u64,
    pub alphabetic_rows: u64,
    pub distinct_keys: usize,
    pub range_rows: u64,
    pub empty_node_rows: u64,
}

#[derive(Clone, Debug, PartialEq, Eq)]
pub struct ParseError {
    pub line: Option<usize>,
    pub reason: &'static str,
}

#[derive(Clone, Copy, Debug, PartialEq, Eq, PartialOrd, Ord)]
pub enum Upos {
    Adj,
    Adp,
    Adv,
    Aux,
    Cconj,
    Det,
    Intj,
    Noun,
    Num,
    Part,
    Pron,
    Propn,
    Punct,
    Sconj,
    Sym,
    Verb,
    X,
}

impl Upos {
    /// Every role, in declaration order.
    pub(crate) const ALL: [Self; 17] = [
        Self::Adj,
        Self::Adp,
        Self::Adv,
        Self::Aux,
        Self::Cconj,
        Self::Det,
        Self::Intj,
        Self::Noun,
        Self::Num,
        Self::Part,
        Self::Pron,
        Self::Propn,
        Self::Punct,
        Self::Sconj,
        Self::Sym,
        Self::Verb,
        Self::X,
    ];

    pub(crate) fn parse(tag: &str) -> Option<Self> {
        Some(match tag {
            "ADJ" => Self::Adj,
            "ADP" => Self::Adp,
            "ADV" => Self::Adv,
            "AUX" => Self::Aux,
            "CCONJ" => Self::Cconj,
            "DET" => Self::Det,
            "INTJ" => Self::Intj,
            "NOUN" => Self::Noun,
            "NUM" => Self::Num,
            "PART" => Self::Part,
            "PRON" => Self::Pron,
            "PROPN" => Self::Propn,
            "PUNCT" => Self::Punct,
            "SCONJ" => Self::Sconj,
            "SYM" => Self::Sym,
            "VERB" => Self::Verb,
            "X" => Self::X,
            _ => return None,
        })
    }

    pub(crate) fn closed_class(self) -> bool {
        matches!(
            self,
            Self::Adp | Self::Aux | Self::Cconj | Self::Det | Self::Part | Self::Pron | Self::Sconj
        )
    }
}

#[derive(Clone, Copy, Debug, PartialEq, Eq)]
pub struct TagEvidence {
    pub occurrences: u64,
    /// One witness address in the pinned source, using one-based line numbers.
    pub first_line: usize,
}

#[derive(Clone, Debug, Default, PartialEq, Eq)]
pub struct WordEvidence {
    occurrences: u64,
    sentences: u64,
    tags: BTreeMap<Upos, TagEvidence>,
    last_sentence: u64,
}

/// An evidence summary, deliberately distinct from a context-specific POS tag.
#[derive(Clone, Copy, Debug, PartialEq, Eq)]
pub enum LexicalSignal {
    Sparse,
    MixedOrOther,
    ClosedClassOnly,
    ClosedClassOrVerbOnly,
}

/// A prespecified support threshold, not an empirically calibrated probability.
/// Repetition in a single training sentence contributes at most one sentence.
pub const MIN_DISTINCT_SENTENCES: u64 = 8;

impl WordEvidence {
    pub fn occurrences(&self) -> u64 {
        self.occurrences
    }

    pub fn sentences(&self) -> u64 {
        self.sentences
    }

    pub fn tags(&self) -> &BTreeMap<Upos, TagEvidence> {
        &self.tags
    }

    pub fn signal(&self) -> LexicalSignal {
        if self.sentences < MIN_DISTINCT_SENTENCES {
            LexicalSignal::Sparse
        } else if self.tags.keys().all(|tag| tag.closed_class()) {
            LexicalSignal::ClosedClassOnly
        } else if self
            .tags
            .keys()
            .all(|tag| tag.closed_class() || *tag == Upos::Verb)
        {
            LexicalSignal::ClosedClassOrVerbOnly
        } else {
            LexicalSignal::MixedOrOther
        }
    }

    fn observe(&mut self, tag: Upos, line: usize, sentence: u64) {
        self.occurrences += 1;
        if self.last_sentence != sentence {
            self.sentences += 1;
            self.last_sentence = sentence;
        }
        self.tags
            .entry(tag)
            .or_insert(TagEvidence {
                occurrences: 0,
                first_line: line,
            })
            .occurrences += 1;
    }
}

pub struct Grammar {
    provenance: Provenance,
    words: BTreeMap<String, WordEvidence>,
}

pub fn fingerprint(bytes: &[u8]) -> u64 {
    bytes.iter().fold(0xcbf29ce484222325, |hash, &byte| {
        (hash ^ u64::from(byte)).wrapping_mul(0x100000001b3)
    })
}

impl Grammar {
    /// Parse a caller-selected annotated corpus. Use `from_pinned_conllu` for
    /// reproducible experiments with a known training artifact.
    pub fn from_conllu(source: &str, text: &str) -> Result<Self, ParseError> {
        if source.trim().is_empty() {
            return Err(ParseError {
                line: None,
                reason: "missing corpus identity",
            });
        }
        let mut provenance = Provenance {
            source: source.to_owned(),
            bytes: text.len(),
            fnv1a64: fingerprint(text.as_bytes()),
            sentences: 0,
            token_rows: 0,
            alphabetic_rows: 0,
            distinct_keys: 0,
            range_rows: 0,
            empty_node_rows: 0,
        };
        let mut words = BTreeMap::<String, WordEvidence>::new();
        let mut last_id = 0u64;
        for (index, line) in text.lines().enumerate() {
            let line_number = index + 1;
            let error = |reason| ParseError {
                line: Some(line_number),
                reason,
            };
            if line.trim().is_empty() {
                last_id = 0;
                continue;
            }
            if line.starts_with('#') {
                continue;
            }
            let fields: Vec<_> = line.split('\t').collect();
            if fields.len() != 10 {
                return Err(error("expected ten CoNLL-U fields"));
            }
            let id = fields[0];
            if let Some((first, last)) = id.split_once('-') {
                let first = positive_id(first).ok_or_else(|| error("invalid range ID"))?;
                let last = positive_id(last).ok_or_else(|| error("invalid range ID"))?;
                if first >= last || first != last_id + 1 {
                    return Err(error("invalid range order"));
                }
                provenance.range_rows += 1;
                continue;
            }
            if let Some((base, suffix)) = id.split_once('.') {
                let base = base
                    .parse::<u64>()
                    .map_err(|_| error("invalid empty node ID"))?;
                positive_id(suffix).ok_or_else(|| error("invalid empty node ID"))?;
                if base != last_id {
                    return Err(error("invalid empty node order"));
                }
                provenance.empty_node_rows += 1;
                continue;
            }
            let id = positive_id(id).ok_or_else(|| error("invalid token ID"))?;
            if last_id.checked_add(1) != Some(id) {
                return Err(error("nonconsecutive token ID"));
            }
            if id == 1 {
                provenance.sentences += 1;
            }
            last_id = id;
            let tag = Upos::parse(fields[3]).ok_or_else(|| error("unknown UPOS tag"))?;
            let form = fields[1];
            if form.is_empty() {
                return Err(error("missing token form"));
            }
            provenance.token_rows += 1;
            // Match the reader's alphabetic word representation. Do not split
            // an annotated token into fragments and invent tags for the pieces.
            if !form.chars().all(char::is_alphabetic) {
                continue;
            }
            provenance.alphabetic_rows += 1;
            words.entry(form.to_lowercase()).or_default().observe(
                tag,
                line_number,
                provenance.sentences,
            );
        }
        if provenance.token_rows == 0 || provenance.alphabetic_rows == 0 {
            return Err(ParseError {
                line: None,
                reason: "empty annotated corpus",
            });
        }
        provenance.distinct_keys = words.len();
        Ok(Self { provenance, words })
    }

    pub fn from_pinned_conllu(pin: CorpusPin<'_>, text: &str) -> Result<Self, ParseError> {
        if text.len() != pin.bytes || fingerprint(text.as_bytes()) != pin.fnv1a64 {
            return Err(ParseError {
                line: None,
                reason: "training corpus byte pin mismatch",
            });
        }
        Self::from_conllu(pin.source, text)
    }

    pub fn provenance(&self) -> &Provenance {
        &self.provenance
    }

    /// `key` is the same lowercase Unicode identity used by relation_inputs.
    /// Unseen keys have no corpus evidence, including unseen proper names.
    pub fn evidence(&self, key: &str) -> Option<&WordEvidence> {
        self.words.get(key)
    }

    /// Sum of all per-tag occurrence counts and vocabulary entries are exposed
    /// for replay and consistency checks without storing every training token.
    pub fn iter(&self) -> impl Iterator<Item = (&str, &WordEvidence)> {
        self.words.iter().map(|(key, value)| (key.as_str(), value))
    }

    /// Optional narrow filter for titlecase owner candidates. A single corpus
    /// observation in a different class (including PROPN) defeats the filter.
    pub fn owner_distractor(&self, key: &str) -> bool {
        self.evidence(key)
            .is_some_and(|word| word.signal() == LexicalSignal::ClosedClassOnly)
    }

    /// Optional reference/label filter, including words consistently observed
    /// as predicates. General nouns, adjectives, adverbs, names, rare words
    /// and unseen keys remain candidates. Even unanimous observations cannot
    /// prove exclusion in a new sentence: preserve the unconstrained branch.
    pub fn reference_distractor(&self, key: &str) -> bool {
        self.evidence(key).is_some_and(|word| {
            matches!(
                word.signal(),
                LexicalSignal::ClosedClassOnly | LexicalSignal::ClosedClassOrVerbOnly
            )
        })
    }
}

fn positive_id(id: &str) -> Option<u64> {
    let id = id.parse::<u64>().ok()?;
    (id > 0).then_some(id)
}

#[cfg(test)]
mod tests {
    use super::*;

    fn sentence(words: &[(&str, &str)]) -> String {
        let mut text = String::new();
        for (index, &(word, tag)) in words.iter().enumerate() {
            text.push_str(&format!(
                "{}\t{}\t_\t{}\t_\t_\t0\troot\t_\t_\n",
                index + 1,
                word,
                tag
            ));
        }
        text.push('\n');
        text
    }

    #[test]
    fn corpus_evidence_is_conservative_and_source_addressed() {
        let sample = sentence(&[
            ("While", "SCONJ"),
            ("remains", "VERB"),
            ("ivory", "ADJ"),
            ("Éloise", "PROPN"),
            ("Will", "AUX"),
            ("about", "ADP"),
            ("daily", "ADV"),
        ]);
        let mut text = sample.repeat(MIN_DISTINCT_SENTENCES as usize);
        text.push_str(&sentence(&[("will", "PROPN"), ("About", "ADJ")]));
        let pin = CorpusPin {
            source: "synthetic-train.conllu",
            bytes: text.len(),
            fnv1a64: fingerprint(text.as_bytes()),
        };
        let grammar = Grammar::from_pinned_conllu(pin, &text).unwrap();
        assert_eq!(grammar.provenance().source, pin.source);
        assert_eq!(grammar.provenance().bytes, pin.bytes);
        assert_eq!(grammar.provenance().fnv1a64, pin.fnv1a64);
        assert_eq!(grammar.provenance().sentences, MIN_DISTINCT_SENTENCES + 1);
        assert_eq!(
            grammar.provenance().token_rows,
            7 * MIN_DISTINCT_SENTENCES + 2
        );
        assert_eq!(
            grammar.provenance().alphabetic_rows,
            grammar.provenance().token_rows
        );
        assert_eq!(grammar.provenance().distinct_keys, 7);
        assert!(grammar.owner_distractor("while"));
        assert!(grammar.reference_distractor("while"));
        assert!(!grammar.owner_distractor("remains"));
        assert!(grammar.reference_distractor("remains"));
        for key in ["ivory", "éloise", "will", "about", "daily", "unseenname"] {
            assert!(!grammar.owner_distractor(key), "{key}");
            assert!(!grammar.reference_distractor(key), "{key}");
        }
        assert!(grammar.evidence("unseenname").is_none());
        let while_evidence = grammar.evidence("while").unwrap();
        assert_eq!(while_evidence.sentences(), MIN_DISTINCT_SENTENCES);
        assert_eq!(while_evidence.occurrences(), MIN_DISTINCT_SENTENCES);
        assert_eq!(while_evidence.tags()[&Upos::Sconj].first_line, 1);
        let will_evidence = grammar.evidence("will").unwrap();
        assert_eq!(will_evidence.tags()[&Upos::Propn].occurrences, 1);
        assert_eq!(
            will_evidence.tags()[&Upos::Aux].occurrences,
            MIN_DISTINCT_SENTENCES
        );
        for (key, evidence) in grammar.iter() {
            assert_eq!(
                evidence.occurrences(),
                evidence
                    .tags()
                    .values()
                    .map(|tag| tag.occurrences)
                    .sum::<u64>()
            );
            for (&upos, tag) in evidence.tags() {
                let source_fields: Vec<_> = text
                    .lines()
                    .nth(tag.first_line - 1)
                    .unwrap()
                    .split('\t')
                    .collect();
                assert_eq!(source_fields[1].to_lowercase(), key);
                assert_eq!(Upos::parse(source_fields[3]), Some(upos));
            }
        }
    }

    #[test]
    fn repeated_tokens_in_one_sentence_do_not_qualify() {
        let text = sentence(&vec![("rare", "SCONJ"); 50]);
        let grammar = Grammar::from_conllu("synthetic-train", &text).unwrap();
        let rare = grammar.evidence("rare").unwrap();
        assert_eq!(rare.occurrences(), 50);
        assert_eq!(rare.sentences(), 1);
        assert_eq!(rare.signal(), LexicalSignal::Sparse);
        assert!(!grammar.owner_distractor("rare"));
        assert!(!grammar.reference_distractor("rare"));
    }

    #[test]
    fn multiword_ranges_and_empty_nodes_do_not_invent_evidence() {
        let text = concat!(
            "# sent_id = example\n",
            "1-2\tCannot\t_\t_\t_\t_\t_\t_\t_\t_\n",
            "1\tCan\tcan\tAUX\t_\t_\t0\troot\t_\t_\n",
            "2\tnot\tnot\tPART\t_\t_\t1\tadvmod\t_\t_\n",
            "2.1\tghost\tghost\tNOUN\t_\t_\t_\t_\t1:obj\t_\n",
            "3\t!\t!\tPUNCT\t_\t_\t1\tpunct\t_\t_\n\n",
        );
        let grammar = Grammar::from_conllu("synthetic-train", text).unwrap();
        assert_eq!(grammar.provenance().token_rows, 3);
        assert_eq!(grammar.provenance().alphabetic_rows, 2);
        assert_eq!(grammar.provenance().range_rows, 1);
        assert_eq!(grammar.provenance().empty_node_rows, 1);
        assert!(grammar.evidence("cannot").is_none());
        assert!(grammar.evidence("ghost").is_none());
    }

    #[test]
    fn malformed_or_mismatched_training_bytes_are_rejected() {
        let text = sentence(&[("word", "NOUN")]);
        let pin = CorpusPin {
            source: "synthetic-train",
            bytes: text.len(),
            fnv1a64: fingerprint(text.as_bytes()),
        };
        assert!(Grammar::from_pinned_conllu(pin, &text.replace("word", "bell")).is_err());
        assert!(Grammar::from_pinned_conllu(pin, &text.replace('\n', "\r\n")).is_err());
        assert!(Grammar::from_conllu("", &text).is_err());
        assert!(Grammar::from_conllu("synthetic-train", "").is_err());
        assert!(Grammar::from_conllu("synthetic-train", &text.replace("NOUN", "TYPO")).is_err());
        assert!(Grammar::from_conllu("synthetic-train", "1\tbroken").is_err());
    }
}
