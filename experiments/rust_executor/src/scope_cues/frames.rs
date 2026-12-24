//! Transitive argument evidence from EWT train. The lemma can license
//! an argument frame even when a surface form is usually an auxiliary.
use std::collections::BTreeMap;

#[derive(Default)]
pub(crate) struct Frames {
    // Observed verb stem -> subject, transitive predicate and object.
    links: BTreeMap<String, [usize; 3]>,
    // Surface form and singular agreement -> possible stem(s).
    forms: BTreeMap<(String, bool), BTreeMap<String, usize>>,
    subject: BTreeMap<String, usize>,
    floated: BTreeMap<String, usize>,
}

impl Frames {
    pub(super) fn observe(&mut self, rows: &[(usize, Vec<&str>)]) {
        for (line, t) in rows {
            if t[5].contains("Typo=Yes") || t[5].contains("=Neg") {
                continue;
            }
            if t[3] == "DET"
                && t[5].contains("PronType=Tot")
                && let Some((p, _)) = rows.iter().find(|(_, v)| v[0] == t[6] && v[3] == "VERB")
                && line < p
            {
                match t[7] {
                    "nsubj" => {
                        self.subject.entry(t[1].to_lowercase()).or_insert(*line);
                    }
                    "advmod" => {
                        self.floated.entry(t[1].to_lowercase()).or_insert(*line);
                    }
                    _ => {}
                }
            }
            if t[3] != "VERB" {
                continue;
            }
            let root = t[2].to_lowercase();
            // Present indicative third person. A base form can also
            // realize the plural. Require independent transitivity below.
            if matches!(t[4], "VBP" | "VBZ") && t[5].contains("Tense=Pres")
                || (t[4] == "VB" && t[1].to_lowercase() == root)
            {
                self.forms
                    .entry((t[1].to_lowercase(), t[4] == "VBZ"))
                    .or_default()
                    .entry(root.clone())
                    .or_insert(*line);
            }
            if !t[5].contains("VerbForm=Fin") || self.links.contains_key(&root) {
                continue;
            }
            let mut deps = rows.iter().filter(|(_, d)| d[6] == t[0]);
            if let Some((a, _)) = deps.clone().find(|(l, d)| l < line && d[7] == "nsubj")
                && let Some((b, _)) = deps
                    .find(|(l, d)| l > line && d[7] == "obj" && matches!(d[3], "NOUN" | "PROPN"))
            {
                self.links.insert(root, [*a, *line, *b]);
            }
        }
    }
    pub(crate) fn distribution(&self, word: &str, subject: bool) -> Option<usize> {
        (if subject {
            &self.subject
        } else {
            &self.floated
        })
        .get(word)
        .copied()
    }
    pub(crate) fn transitive(&self, word: &str, singular: bool) -> Option<[usize; 4]> {
        let mut frames = self
            .forms
            .get(&(word.to_owned(), singular))?
            .iter()
            .filter_map(|(root, line)| {
                let [s, v, o] = *self.links.get(root)?;
                Some([s, v, o, *line])
            });
        let first = frames.next()?;
        frames.next().is_none().then_some(first)
    }
}
