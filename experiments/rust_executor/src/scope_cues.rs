//! Train-only, source-addressed grammatical cues. Absence of a cue never licenses a write.
use std::collections::BTreeMap;

#[derive(Default)]
struct Counts {
    seen: usize,
    examples: BTreeMap<usize, usize>,
}

impl Counts {
    fn add(&mut self, sentence: usize, line: usize, supports: bool) {
        self.seen += 1;
        if supports {
            self.examples.entry(sentence).or_insert(line);
        }
    }

    fn witness(&self) -> Option<usize> {
        (self.examples.len() >= 8 && self.examples.len() * 2 >= self.seen)
            .then(|| *self.examples.first_key_value().unwrap().1)
    }
}

#[derive(Default)]
pub struct Cues {
    caution: BTreeMap<String, Counts>,
    present: BTreeMap<String, usize>,
    articles: BTreeMap<String, Counts>,
    subjects: BTreeMap<String, Counts>,
    agreement: BTreeMap<String, BTreeMap<&'static str, Counts>>,
    singular: BTreeMap<String, Counts>,
    nominal_cases: BTreeMap<String, Counts>,
    possessors: BTreeMap<String, Counts>,
}

impl Cues {
    /// Call after the pinned EWT loader has verified the bytes.
    pub fn train(text: &str) -> Self {
        let mut result = Self::default();
        let mut sentence = 0;
        // Use the same line iterator and boundary test for both passes.
        // Splitting on two LF bytes loses head alignments on CRLF corpora.
        let mut heads = vec![BTreeMap::new()];
        for line in text.lines() {
            if line.trim().is_empty() {
                heads.push(BTreeMap::new());
            } else if !line.starts_with('#') {
                let fields: Vec<_> = line.split('\t').collect();
                if fields.len() == 10 && fields[3] == "NOUN" {
                    heads
                        .last_mut()
                        .unwrap()
                        .insert(fields[0], fields[5].split('|').any(|x| x == "Number=Sing"));
                }
            }
        }
        let mut block = 0;
        let mut case = None;
        for (i, line) in text.lines().enumerate() {
            if line.starts_with("# sent_id = ") {
                sentence = i + 1;
            }
            if line.trim().is_empty() {
                block += 1;
                case = None;
                continue;
            }
            if line.starts_with('#') {
                continue;
            }
            let fields: Vec<_> = line.split('\t').collect();
            if fields.len() != 10 || fields[0].parse::<usize>().is_err() {
                continue;
            }
            let form = fields[1].to_lowercase();
            let feature = |s| fields[5].split('|').any(|f| f == s);
            if feature("Tense=Pres")
                && feature("VerbForm=Fin")
                && matches!(fields[3], "AUX" | "VERB")
            {
                result.present.entry(form.clone()).or_insert(i + 1);
            }
            if fields[3] == "DET" {
                result.articles.entry(form.clone()).or_default().add(
                    sentence,
                    i + 1,
                    feature("PronType=Art") && fields[7] == "det",
                );
            }
            if fields[3] == "PRON" {
                // Grammatical agreement between user mentions. Never infer
                // this feature from an owner's name.
                if feature("Person=3") && feature("Number=Sing") {
                    for class in ["Gender=Masc", "Gender=Fem", "Gender=Neut"] {
                        if feature(class) {
                            result
                                .agreement
                                .entry(form.clone())
                                .or_default()
                                .entry(class)
                                .or_default()
                                .add(sentence, i + 1, true);
                        }
                    }
                }
                result.subjects.entry(form.clone()).or_default().add(
                    sentence,
                    i + 1,
                    feature("Person=3")
                        && feature("Number=Sing")
                        && matches!(fields[7], "nsubj" | "expl"),
                );
            }
            let cautious = fields[3] == "SCONJ"
                || fields[4] == "MD"
                || fields[5]
                    .split('|')
                    .any(|x| matches!(x, "Polarity=Neg" | "PronType=Neg"));
            result
                .caution
                .entry(form.clone())
                .or_default()
                .add(sentence, i + 1, cautious);
            // Learn the two edges independently. A case marker must have
            // shared a nominal head with a possessor. The exact word pair
            // need never have occurred. Do not store a phrase table.
            if heads.get(block).is_some_and(|h| h.contains_key(fields[6]))
                && fields[7] == "nmod:poss"
                && fields[3] == "PRON"
                && fields[5].split('|').any(|f| f == "Poss=Yes")
                && !fields[5].split('|').any(|f| f == "Typo=Yes")
            {
                if fields[5].split('|').any(|f| f == "Person=3") {
                    result
                        .possessors
                        .entry(form.clone())
                        .or_default()
                        .add(sentence, i + 1, true);
                }
                if let Some((key, head, line)) = case.take() {
                    if head == fields[6] {
                        result
                            .nominal_cases
                            .entry(key)
                            .or_default()
                            .add(sentence, line, true);
                    }
                }
            }
            case = (fields[7] == "case" && fields[3] == "ADP")
                .then(|| (form.clone(), fields[6], i + 1));
            // An indefinite or distributive determiner suggests a per-unit reading.
            // Number words alone cannot establish a multiplier.
            let candidate = fields[3] == "DET"
                && fields[5]
                    .split('|')
                    .any(|x| matches!(x, "Definite=Ind" | "PronType=Tot"))
                || fields[3] == "NUM";
            if let Some(singular) = heads.get(block).and_then(|row| row.get(fields[6])) {
                result.singular.entry(form).or_default().add(
                    sentence,
                    i + 1,
                    candidate && *singular,
                );
            }
        }
        result
    }
    pub fn nominal(&self, case: &str, possessor: &str) -> Option<[usize; 2]> {
        Some([
            self.nominal_cases.get(case)?.witness()?,
            self.possessors.get(possessor)?.witness()?,
        ])
    }
    pub(crate) fn present(&self, word: &str) -> Option<usize> {
        self.present.get(word).copied()
    }
    pub(crate) fn article(&self, word: &str) -> Option<usize> {
        self.articles.get(word)?.witness()
    }
    pub(crate) fn agreement(&self, word: &str) -> Option<&'static str> {
        let mut classes = self
            .agreement
            .get(word)?
            .iter()
            .filter(|(_, c)| c.witness().is_some());
        let (&class, _) = classes.next()?;
        classes.next().is_none().then_some(class)
    }
    pub(crate) fn subject(&self, word: &str) -> Option<usize> {
        self.subjects.get(word)?.witness()
    }
    pub fn caution(&self, word: &str) -> Option<usize> {
        self.caution.get(word)?.witness()
    }
    pub fn singular(&self, word: &str) -> Option<usize> {
        let counts = self.singular.get(word)?;
        if counts.examples.len() * 3 < counts.seen * 2 {
            return None;
        }
        counts.witness()
    }
}

#[cfg(test)]
mod tests {
    use super::*;
    fn fixture(n: usize, number: &str) -> String {
        (0..n).map(|i|format!(
            "# sent_id = s{i}\n1\tzix\tzix\tDET\tDT\tPronType=Tot\t2\tdet\t_\t_\n2\tnorp\tnorp\tNOUN\tNN\tNumber={number}\t0\troot\t_\t_\n3\txyt\txyt\tAUX\tMD\t_\t2\taux\t_\t_\n\n")).collect()
    }
    #[test]
    fn nominal_support_requires_shared_heads_and_independent_examples() {
        let make = |n: usize, head: &str, person: &str| {
            (0..n).map(|i|format!(
            "# sent_id = s{i}\n1\tfoo\tfoo\tADP\t_\t_\t{head}\tcase\t_\t_\n2\tbar\tbar\tPRON\t_\tPoss=Yes|Person={person}\t3\tnmod:poss\t_\t_\n3\tzux\tzux\tNOUN\t_\t_\t0\troot\t_\t_\n\n")).collect::<String>()
        };
        for (n, h, p) in [(7, "3", "3"), (8, "4", "3"), (8, "3", "1")] {
            assert_eq!(Cues::train(&make(n, h, p)).nominal("foo", "bar"), None);
        }
        let c = Cues::train(&make(8, "3", "3"));
        assert_eq!(c.nominal("foo", "bar"), Some([2, 3]));
        assert_eq!(c.nominal("bar", "foo"), None);
    }
    #[test]
    fn requires_independent_sentences_and_singular_heads() {
        let c = Cues::train(&fixture(7, "Sing"));
        assert!(c.caution("xyt").is_none() && c.singular("zix").is_none());
        let c = Cues::train(&fixture(8, "Sing"));
        assert_eq!(c.caution("xyt"), Some(4));
        assert_eq!(c.singular("zix"), Some(2));
        let c = Cues::train(&fixture(8, "Plur"));
        assert!(c.singular("zix").is_none());
        assert!(c.caution("norp").is_none());
    }
}
