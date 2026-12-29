//! Alternative grammatical evidence from the same pinned EWT training
//! split. A lexical use alone cannot establish the role in a new clause.
use std::collections::{BTreeMap, BTreeSet};
#[derive(Default)]
pub(crate) struct NominalUses {
    pub demonstratives: BTreeMap<String, usize>,
    pub third_plural: BTreeMap<String, usize>,
    pub stand_in: BTreeMap<String, usize>,
    pub location_nouns: BTreeMap<String, usize>,
    pub past: BTreeMap<String, BTreeMap<String, usize>>,
    pub named_case: BTreeMap<String, [usize; 2]>,
    pub endings: BTreeMap<String, BTreeMap<String, usize>>,
    /// "2 in total": a lone case phrase describing a cardinal. Necessary
    /// evidence only, since "at least" has the same shape.
    pub total_case: BTreeMap<(String, String), [usize; 2]>,
    /// Lemmas behind each apostrophe form. Only "'s" and "'d" have several.
    pub contractions: BTreeMap<String, BTreeSet<String>>,
    /// Case words: all uses, a bare noun describing a noun ("per pack"),
    /// and a standard of comparison ("than Bo").
    pub cases: BTreeMap<String, [usize; 4]>,
    pub nominal_topic: BTreeMap<(String, String), [usize; 3]>,
    pub subject_object: Option<[usize; 3]>,
    pub active: BTreeMap<String, usize>,
    pub cardinal: BTreeMap<String, usize>,
    pub attributes: BTreeMap<String, [usize; 2]>,
    pub compounds: BTreeMap<String, [usize; 2]>,
    pub counted_attribute: Option<[usize; 3]>,
    pub compound_location: Option<[usize; 2]>,
    pub fronted: Option<[usize; 5]>,
    /// "Set out": uses as part of a verb, and uses that qualify a number
    /// ("about 9").
    pub particles: BTreeMap<String, [usize; 2]>,
}
impl NominalUses {
    /// A rate or a comparison. Neither describes the counted group.
    pub(crate) fn relative_case(&self, word: &str) -> bool {
        self.cases
            .get(word)
            .is_some_and(|&[all, bare, than, senses]| bare * 2 > all || than * 2 > senses)
    }
    /// "I set out 9", as opposed to "I bought about 9" or "under 9".
    pub(crate) fn particle(&self, word: &str) -> bool {
        self.particles
            .get(word)
            .is_some_and(|p| p[0] > 0 && p[1] == 0)
    }
    pub(super) fn observe(&mut self, rows: &[(usize, Vec<&str>)]) {
        for (i, (_, w)) in rows.iter().enumerate() {
            let number = rows
                .get(i + 1)
                .is_some_and(|(_, n)| n[3] == "NUM" && n[0] == w[6] && w[7] == "advmod");
            let uses = [w[7] == "compound:prt", number];
            if uses != [false; 2] {
                let row = self.particles.entry(w[1].to_lowercase()).or_default();
                row.iter_mut()
                    .zip(uses)
                    .for_each(|(n, u)| *n += usize::from(u));
            }
        }
        // Corpus-attested interrogative heads governing a case-marked nominal.
        if let [(at, wh), (prep, p), ..] = rows
            && wh[7] == "root"
            && wh[5].contains("PronType=Int")
            && p[3] == "ADP"
            && p[7] == "case"
            && let Some((head, _)) = rows.iter().find(|(_, n)| {
                n[0] == p[6] && n[6] == wh[0] && n[3] == "NOUN" && matches!(n[7], "obl" | "nmod")
            })
        {
            self.nominal_topic
                .entry((wh[1].to_lowercase(), p[1].to_lowercase()))
                .or_insert([*at, *prep, *head]);
        }
        for (line, w) in rows {
            if w[5].contains("Typo=Yes") || w[5].contains("Polarity=Neg") {
                continue;
            }
            if let Some(form) = w[1].strip_prefix('\'')
                && !form.is_empty()
                && form.chars().all(char::is_alphabetic)
            {
                self.contractions
                    .entry(form.to_lowercase())
                    .or_default()
                    .insert(w[2].to_lowercase());
            }
            if matches!(w[3], "ADP" | "SCONJ") {
                let bare = w[7] == "case"
                    && rows.iter().any(|(_, n)| {
                        n[0] == w[6]
                            && n[3] == "NOUN"
                            && n[5].contains("Number=Sing")
                            && n[7] == "nmod"
                    })
                    && !rows.iter().any(|(_, c)| {
                        c[6] == w[6]
                            && matches!(c[7], "det" | "nummod" | "amod" | "compound" | "nmod:poss")
                    });
                let use_ = self.cases.entry(w[1].to_lowercase()).or_default();
                use_[0] += 1;
                use_[1] += usize::from(bare);
                use_[2] += usize::from(w[9].contains("p.ComparisonRef"));
                use_[3] += usize::from(w[9].contains("Supersense=p."));
            }
            if w[3] == "ADP"
                && w[7] == "case"
                && w[9]
                    .split('|')
                    .any(|f| matches!(f, "Supersense=p.Locus" | "Supersense=p.Goal"))
                && let Some((head, _)) = rows
                    .iter()
                    .find(|(at, t)| *at == line + 1 && t[0] == w[6] && t[3] == "PROPN")
            {
                self.named_case
                    .entry(w[1].to_lowercase())
                    .or_insert([*line, *head]);
            }
            if w[3] == "ADP"
                && w[7] == "case"
                && let Some((at, word)) = rows.iter().find(|(at, t)| {
                    *at == line + 1 && t[0] == w[6] && matches!(t[7], "obl" | "nmod")
                })
                && !rows
                    .iter()
                    .any(|(l, t)| l != line && t[6] == word[0] && t[7] != "punct")
                && word[3] == "ADJ"
                && rows
                    .iter()
                    .any(|(_, n)| n[0] == word[6] && n[5].contains("NumType=Card"))
            {
                self.total_case
                    .entry((w[1].to_lowercase(), word[1].to_lowercase()))
                    .or_insert([*line, *at]);
            }
            if w[5].contains("PronType=Dem") && matches!(w[3], "DET" | "PRON") {
                self.demonstratives
                    .entry(w[1].to_lowercase())
                    .or_insert(*line);
            }
            if w[3] == "PRON"
                && w[5].contains("Person=3")
                && w[5].contains("Number=Plur")
                && w[5].contains("Case=Acc")
                && !w[5].contains("Reflex=Yes")
            {
                self.third_plural
                    .entry(w[1].to_lowercase())
                    .or_insert(*line);
            }
            // Substitute nominal ('one' as the plural head after an
            // attributive adjective), not a cardinal quantity.
            if w[3] == "NOUN"
                && w[2] == "one"
                && w[5].contains("Number=Plur")
                && rows.iter().any(|(_, a)| a[6] == w[0] && a[7] == "amod")
            {
                self.stand_in.entry(w[1].to_lowercase()).or_insert(*line);
            }
            if w[3] == "NOUN"
                && w[5].contains("Number=Sing")
                && w[9].split('|').any(|x| x == "Supersense=n.LOCATION")
            {
                self.location_nouns
                    .entry(w[1].to_lowercase())
                    .or_insert(*line);
            }
            if w[3] == "VERB" && matches!(w[4], "VBD" | "VBP") && w[5].contains("VerbForm=Fin") {
                self.active.entry(w[1].to_lowercase()).or_insert(*line);
                if w[4] == "VBD" {
                    let (form, root) = (w[1].to_lowercase(), w[2].to_lowercase());
                    self.past
                        .entry(root.clone())
                        .or_default()
                        .entry(form.clone())
                        .or_insert(*line);
                    if let Some(ending) = form.strip_prefix(&root)
                        && !ending.is_empty()
                    {
                        self.endings
                            .entry(ending.to_owned())
                            .or_default()
                            .entry(root)
                            .or_insert(*line);
                    }
                    if self.subject_object.is_none()
                        && let Some((s, _)) = rows.iter().find(|(at, t)| {
                            at < line
                                && t[6] == w[0]
                                && t[7] == "nsubj"
                                && t[3] == "PRON"
                                && t[5].contains("Person=1")
                        })
                        && let Some((o, _)) = rows.iter().find(|(at, t)| {
                            at > line && t[6] == w[0] && t[7] == "obj" && t[3] == "NOUN"
                        })
                        && !rows
                            .iter()
                            .any(|(_, t)| t[6] == w[0] && matches!(t[7], "aux" | "compound:prt"))
                    {
                        self.subject_object = Some([*s, *line, *o]);
                    }
                }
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
                if self.compound_location.is_none()
                    && rows.iter().any(|(l, t)| {
                        l == h && t[9].split('|').any(|x| x == "Supersense=n.LOCATION")
                    })
                {
                    self.compound_location = Some([*line, *h]);
                }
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
