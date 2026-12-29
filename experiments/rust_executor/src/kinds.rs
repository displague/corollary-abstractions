//! Which things are of which kind, from the pinned dictionary's nouns.
//!
//! The file is sorted, so a word is found by halving and nothing is parsed
//! at start. Rows are `noun<TAB>sense` and `+sense<TAB>broader sense`.
use std::{collections::HashSet, fs, path::Path};

const BYTES: u64 = 4_588_931;
const PIN: u64 = 0xc6f5ebe7618a83f3;

pub struct Kinds(String);

impl Kinds {
    pub(crate) fn load(path: &Path) -> Result<Self, &'static str> {
        let size = fs::metadata(path)
            .map_err(|_| "missing noun projection")?
            .len();
        if size != BYTES {
            return Err("unexpected noun projection size");
        }
        let raw = fs::read_to_string(path).map_err(|_| "invalid noun projection")?;
        if crate::grammar::fingerprint(raw.as_bytes()) != PIN {
            return Err("noun projection changed");
        }
        Ok(Self(raw))
    }

    fn rows(&self, key: &str) -> Vec<&str> {
        let text = self.0.as_bytes();
        let start = |mut i: usize| {
            while i > 0 && text[i - 1] != b'\n' {
                i -= 1;
            }
            i
        };
        let word = |i: usize| {
            let line = &text[i..];
            &line[..line.iter().position(|&c| c == b'\t').unwrap_or(line.len())]
        };
        let (mut low, mut high) = (0, text.len());
        while low < high {
            let at = start((low + high) / 2);
            if word(at) < key.as_bytes() {
                low = at + text[at..].iter().position(|&c| c == b'\n').unwrap() + 1;
            } else {
                high = at;
            }
        }
        self.0[low..]
            .lines()
            .map_while(|l| l.split_once('\t').filter(|(w, _)| *w == key))
            .map(|(_, id)| id)
            .collect()
    }

    /// The word itself and the singulars a regular plural could come from.
    pub(crate) fn spellings(phrase: &str) -> Vec<String> {
        let mut out = vec![phrase.to_owned()];
        if let Some(stem) = phrase.strip_suffix("ies").filter(|s| s.len() > 1) {
            out.push(format!("{stem}y"));
        }
        if let Some(stem) = phrase.strip_suffix("ves") {
            out.extend([format!("{stem}f"), format!("{stem}fe")]);
        }
        if ["ses", "xes", "zes", "ches", "shes", "oes"]
            .iter()
            .any(|e| phrase.ends_with(e))
        {
            out.push(phrase[..phrase.len() - 2].to_owned());
        }
        if phrase.ends_with('s') && !phrase.ends_with("ss") && phrase.len() > 2 {
            out.push(phrase[..phrase.len() - 1].to_owned());
        }
        out
    }

    fn senses(&self, phrase: &str) -> Vec<&str> {
        Self::spellings(phrase)
            .iter()
            .flat_map(|form| self.rows(form))
            .collect()
    }

    pub(crate) fn known(&self, phrase: &str) -> bool {
        !self.senses(phrase).is_empty()
    }

    /// Some sense of the thing lies under some sense of the kind.
    pub(crate) fn within(&self, thing: &str, kind: &str) -> bool {
        let goal: HashSet<_> = self.senses(kind).into_iter().collect();
        let mut queue = self.senses(thing);
        let mut seen: HashSet<_> = queue.iter().copied().collect();
        while let Some(id) = queue.pop() {
            if goal.contains(id) {
                return true;
            }
            for parent in self.rows(&format!("+{id}")) {
                if seen.insert(parent) {
                    queue.push(parent);
                }
            }
        }
        false
    }
}
