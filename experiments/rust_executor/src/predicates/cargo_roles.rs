//! Addressed lexical evidence for container and cargo roles.
use std::collections::{BTreeMap, BTreeSet, VecDeque};

const CONTAINER: u32 = 3099154;
type LexicalSenses = BTreeMap<String, BTreeSet<u32>>;

#[derive(Default)]
pub(crate) struct CargoRoles {
    frames: LexicalSenses,
    artifacts: LexicalSenses,
    foods: LexicalSenses,
    other_nouns: LexicalSenses,
    parents: BTreeMap<u32, BTreeSet<u32>>,
    /// Animals, plants and food, with the kinds above them.
    kinds: LexicalSenses,
    kinds_of: BTreeMap<u32, BTreeSet<u32>>,
    whole: BTreeSet<String>,
}

fn synset(id: &str, suffix: &str) -> Result<u32, &'static str> {
    let digits = id.strip_suffix(suffix).ok_or("bad cargo synset domain")?;
    if digits.len() != 8 || !digits.bytes().all(|digit| digit.is_ascii_digit()) {
        return Err("bad cargo synset offset");
    }
    digits.parse().map_err(|_| "bad cargo synset offset")
}

impl CargoRoles {
    /// Consume only the semantic projection rows, leaving legacy rows to their reader.
    pub(crate) fn observe(&mut self, word: &str, id: &str) -> Result<bool, &'static str> {
        let (index, suffix) = match word.as_bytes().first() {
            Some(b'!') => (&mut self.frames, "-v"),
            Some(b'&') => (&mut self.artifacts, "-n"),
            Some(b'%') => (&mut self.foods, "-n"),
            Some(b'^') => (&mut self.other_nouns, "-n"),
            Some(b'$') if word.as_bytes().get(1).is_some_and(u8::is_ascii_digit) => {
                let (child, parent) = (synset(&word[1..], "-n")?, synset(id, "-n")?);
                self.kinds_of.entry(child).or_default().insert(parent);
                return Ok(true);
            }
            Some(b'$') if id.ends_with("-r") => {
                self.whole.insert(word[1..].to_owned());
                return Ok(true);
            }
            Some(b'$') => (&mut self.kinds, "-n"),
            Some(b'+') => {
                let child = synset(&word[1..], "-n")?;
                let parent = synset(id, "-n")?;
                self.parents.entry(child).or_default().insert(parent);
                return Ok(true);
            }
            _ => return Ok(false),
        };
        let lemma = &word[1..];
        if lemma.is_empty()
            || !lemma.chars().all(char::is_alphabetic)
            || !lemma.chars().flat_map(char::to_lowercase).eq(lemma.chars())
        {
            return Err("bad cargo lexeme");
        }
        let sense = synset(id, suffix)?;
        index.entry(lemma.to_owned()).or_default().insert(sense);
        Ok(true)
    }

    #[cfg(test)]
    pub(crate) fn withhold(&mut self, source: &str) {
        match source {
            "frame" => self.frames.clear(),
            "container" => self.parents.clear(),
            "food" => self.foods.clear(),
            "conflicts" => {
                self.other_nouns.clear();
                self.artifacts
                    .retain(|lemma, _| !self.foods.contains_key(lemma));
            }
            _ => panic!("unrecognized source"),
        }
    }

    pub(crate) fn frame(&self, verb: &str, id: u32) -> bool {
        self.frames
            .get(verb)
            .is_some_and(|senses| senses.contains(&id))
    }

    /// Find the shortest path from any artifact sense, including both endpoints.
    /// Sorted roots and parent edges make ties deterministic. Each node is visited once.
    pub(crate) fn container(&self, lemma: &str) -> Option<Vec<u32>> {
        let roots = self.artifacts.get(lemma)?;
        let mut previous: BTreeMap<u32, Option<u32>> =
            roots.iter().map(|&sense| (sense, None)).collect();
        let mut pending: VecDeque<u32> = roots.iter().copied().collect();
        while let Some(sense) = pending.pop_front() {
            if sense == CONTAINER {
                let mut path = vec![sense];
                while let Some(child) = previous[path.last()?] {
                    path.push(child);
                }
                path.reverse();
                return Some(path);
            }
            for &parent in self.parents.get(&sense).into_iter().flatten() {
                if let std::collections::btree_map::Entry::Vacant(entry) = previous.entry(parent) {
                    entry.insert(Some(sense));
                    pending.push_back(parent);
                }
            }
        }
        None
    }

    /// "In all" and other phrases for a full amount.
    pub(crate) fn whole(&self, phrase: &str) -> bool {
        self.whole.contains(phrase)
    }

    pub(crate) fn names(&self, lemma: &str, sense: u32) -> bool {
        [&self.kinds, &self.artifacts]
            .iter()
            .any(|m| m.get(lemma).is_some_and(|s| s.contains(&sense)))
    }

    pub(crate) fn classified(&self, lemma: &str) -> bool {
        self.kinds.contains_key(lemma) || self.artifacts.contains_key(lemma)
    }

    /// Is some sense of the member strictly below some sense of the kind?
    pub(crate) fn kind(&self, member: &str, kind: &str) -> bool {
        let senses = |lemma: &str| -> BTreeSet<u32> {
            [&self.kinds, &self.artifacts]
                .iter()
                .filter_map(|m| m.get(lemma))
                .flatten()
                .copied()
                .collect()
        };
        let above = |s: &u32| {
            [&self.kinds_of, &self.parents]
                .iter()
                .filter_map(|m| m.get(s))
                .flatten()
                .copied()
                .collect::<Vec<_>>()
        };
        let goal = senses(kind);
        let mut pending: Vec<u32> = senses(member).iter().flat_map(above).collect();
        let mut seen = BTreeSet::new();
        while let Some(sense) = pending.pop() {
            if goal.contains(&sense) {
                return true;
            }
            if seen.insert(sense) {
                pending.extend(above(&sense));
            }
        }
        false
    }

    pub(crate) fn food(&self, lemma: &str) -> Option<Vec<u32>> {
        if self.artifacts.contains_key(lemma) || self.other_nouns.contains_key(lemma) {
            return None;
        }
        Some(self.foods.get(lemma)?.iter().copied().collect())
    }

    pub(crate) fn knows(&self, lemma: &str) -> bool {
        self.artifacts.contains_key(lemma)
            || self.foods.contains_key(lemma)
            || self.other_nouns.contains_key(lemma)
    }
}

#[cfg(test)]
mod tests {
    use super::*;

    fn roles(rows: &[(&str, &str)]) -> CargoRoles {
        let mut roles = CargoRoles::default();
        for &(word, id) in rows {
            assert_eq!(roles.observe(word, id), Ok(true));
        }
        roles
    }

    #[test]
    fn semantic_rows_are_distinct_from_legacy_rows() {
        let mut roles = roles(&[
            ("!loaded", "00000010-v"),
            ("&crate", "03099154-n"),
            ("%plum", "00000020-n"),
            ("^plum", "00000030-n"),
        ]);
        for row in [
            ("loaded", "00000010-v"),
            ("@00000010-v", "00000011-v"),
            ("~sugar", "00000012-n"),
            ("=two=2", "00000013-a"),
            ("", "bad"),
        ] {
            assert_eq!(roles.observe(row.0, row.1), Ok(false));
        }
        assert!(roles.frame("loaded", 10));
        assert!(!roles.frame("loaded", 11));
        assert!(!roles.frame("load", 10));
        assert_eq!(roles.container("crate"), Some(vec![CONTAINER]));
        assert!(roles.knows("crate"));
        assert!(roles.knows("plum"));
        assert!(!roles.knows("loaded"));
        assert!(!roles.knows("sugar"));
        assert_eq!(roles.container("plum"), None);
        assert_eq!(roles.food("crate"), None);
        assert_eq!(roles.food("plum"), None);
    }

    #[test]
    fn shortest_container_path_uses_stable_ties_and_guards_cycles() {
        let roles = roles(&[
            ("&vessel", "00000002-n"),
            ("&vessel", "00000001-n"),
            ("&vessel", "00000009-n"),
            ("+00000001-n", "00000004-n"),
            ("+00000001-n", "00000003-n"),
            ("+00000001-n", "00000001-n"),
            ("+00000002-n", "00000005-n"),
            ("+00000003-n", "03099154-n"),
            ("+00000004-n", "03099154-n"),
            ("+00000005-n", "03099154-n"),
            ("+00000009-n", "00000008-n"),
            ("+00000008-n", "00000007-n"),
            ("+00000008-n", "00000009-n"),
            ("+00000007-n", "03099154-n"),
            ("&short", "00000009-n"),
            ("&short", "00000011-n"),
            ("+00000011-n", "03099154-n"),
            ("&widget", "00000012-n"),
            ("+00000012-n", "00000013-n"),
            ("+00000013-n", "00000012-n"),
        ]);
        assert_eq!(roles.container("vessel"), Some(vec![1, 3, CONTAINER]));
        assert_eq!(roles.container("short"), Some(vec![11, CONTAINER]));
        assert_eq!(roles.container("widget"), None);
        assert_eq!(roles.container("absent"), None);
    }

    #[test]
    fn food_excludes_competing_nouns_and_keeps_all_food_senses() {
        let roles = roles(&[
            ("%berry", "00000024-n"),
            ("%berry", "00000020-n"),
            ("%berry", "00000024-n"),
            ("%date", "00000026-n"),
            ("^date", "00000030-n"),
            ("%can", "00000031-n"),
            ("&can", "00000032-n"),
            ("^other", "00000033-n"),
        ]);
        assert_eq!(roles.food("berry"), Some(vec![20, 24]));
        assert_eq!(roles.food("date"), None);
        assert_eq!(roles.food("can"), None);
        assert_eq!(roles.food("other"), None);
        assert_eq!(roles.food("absent"), None);
        assert!(roles.knows("berry"));
        assert!(roles.knows("other"));
        assert!(!roles.knows("absent"));
    }

    #[test]
    fn malformed_semantic_rows_never_change_the_index() {
        let mut roles = CargoRoles::default();
        for row in [
            ("!", "00000001-v"),
            ("!Load", "00000001-v"),
            ("!load\tfood", "00000001-v"),
            ("!load", "00000001-n"),
            ("!load", "0000001-v"),
            ("!load", "00000001-v\n"),
            ("&box", "0000000x-n"),
            ("+00000001-v", "03099154-n"),
            ("+00000001-n", "03099154-v"),
            ("%food", "+0000001-n"),
            ("^food", "00000001-v"),
        ] {
            assert!(roles.observe(row.0, row.1).is_err(), "{row:?}");
        }
        assert!(!roles.frame("load", 1));
        assert!(!roles.knows("box"));
        assert!(!roles.knows("food"));
        assert_eq!(roles.observe("&box", "00000001-n"), Ok(true));
        assert_eq!(roles.container("box"), None);
    }
}
