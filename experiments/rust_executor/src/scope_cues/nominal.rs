//! Alternative grammatical evidence from the same pinned EWT training
//! split. A lexical use alone cannot establish the role in a new clause.
use std::collections::BTreeMap;
#[derive(Default)]
pub(crate) struct NominalUses {
    pub cardinal: BTreeMap<String, usize>,
    pub attributes: BTreeMap<String, [usize; 2]>,
    pub compounds: BTreeMap<String, [usize; 2]>,
    pub counted_attribute: Option<[usize; 3]>,
    pub fronted: Option<[usize; 5]>,
}
impl NominalUses {
    pub(super) fn observe(&mut self, rows: &[(usize, Vec<&str>)]) {
        for (line, w) in rows {
            if w[5].contains("Typo=Yes") || w[5].contains("Polarity=Neg") {
                continue;
            }
            if w[3] == "NUM" && w[5].split('|').any(|x| x == "NumType=Card") {
                self.cardinal.entry(w[1].to_lowercase()).or_insert(*line);
            }
            if w[3] == "NOUN"
                && w[7] == "compound"
                && w[5].contains("Number=Sing")
                && let Some((h, _)) = rows
                    .iter()
                    .find(|(l, t)| *l == line + 1 && t[0] == w[6] && t[3] == "NOUN")
            {
                self.compounds
                    .entry(w[1].to_lowercase())
                    .or_insert([*line, *h]);
            }
            if w[7] == "amod"
                && ((w[3] == "ADJ" && w[5].contains("Degree=Pos"))
                    || (w[3] == "VERB" && w[5].contains("VerbForm=Part")))
                && let Some((h, head)) = rows.iter().find(|(_, t)| t[0] == w[6] && t[3] == "NOUN")
                && line < h
            {
                self.attributes
                    .entry(w[1].to_lowercase())
                    .or_insert([*line, *h]);
                if self.counted_attribute.is_none()
                    && *line + 1 == *h
                    && let Some((n, _)) = rows.iter().find(|(l, t)| {
                        *l + 1 == *line
                            && t[6] == head[0]
                            && t[3] == "NUM"
                            && t[7] == "nummod"
                            && t[5].contains("NumType=Card")
                    })
                {
                    self.counted_attribute = Some([*n, *line, *h]);
                }
            }
            // The case phrase modifies an existential predicate. The two
            // nouns both carry subject dependencies to that predicate.
            if self.fronted.is_none()
                && w[7] == "expl"
                && w[4] == "EX"
                && let Some((v, verb)) = rows.iter().find(|(_, t)| t[0] == w[6] && t[2] == "be")
                && let Some((place, p)) = rows
                    .iter()
                    .find(|(l, t)| l < line && t[7] == "obl" && t[6] == verb[0])
                && rows
                    .iter()
                    .any(|(_, t)| t[7] == "case" && t[6] == p[0] && t[3] == "ADP")
                && let Some((a, head)) = rows
                    .iter()
                    .find(|(_, t)| t[7] == "nsubj" && t[6] == verb[0])
                && let Some((b, _)) = rows.iter().find(|(_, t)| {
                    t[7] == "conj"
                        && t[6] == head[0]
                        && t[8].split('|').any(|dep| dep.ends_with(":conj:and"))
                        && t[8]
                            .split('|')
                            .any(|dep| dep.strip_suffix(":nsubj") == Some(verb[0]))
                })
                && line < v
                && v < a
                && a < b
            {
                self.fronted = Some([*place, *line, *v, *a, *b]);
            }
        }
    }
}
