//! Is a tulip a flower? The dictionary states many such links and misses
//! others, so a small learned judge fills the gaps (ADR 0230).
//!
//! Each noun has one row of small numbers as a thing and, when it names a
//! kind, another as a kind. Their product, plus how broad the kind is, says
//! how likely the link is. The table is built by `experiments/kind_judge.py`.
//!
//! What thirty authors said about a pair is stored as said and outranks both.
use std::collections::HashMap;

#[derive(Clone, Copy, Debug, PartialEq, Eq)]
pub(crate) enum Belongs {
    Yes,
    No,
    /// Close, or a word the judge has never seen. The person has to say.
    Unsure,
}

struct Table {
    names: Vec<&'static str>,
    rows: &'static [u8],
}

pub(crate) struct Judge {
    rank: usize,
    things: Table,
    kinds: Table,
    /// How broad each kind is, then the size of one step in the product.
    breadth: Vec<f32>,
    step: f32,
    yes: f32,
    no: f32,
    /// "kind<TAB>thing" and y, n or a, as people said it.
    told: HashMap<&'static str, u8>,
    /// "writing tools" for "writing implements".
    names: HashMap<&'static str, &'static str>,
}

const DATA: &[u8] = include_bytes!("../../kind_judge.bin");

impl Judge {
    pub(crate) fn load() -> Self {
        let mut at = 0;
        let mut take = |n: usize| {
            let piece = &DATA[at..at + n];
            at += n;
            piece
        };
        let int = |b: &[u8]| u32::from_le_bytes(b.try_into().unwrap()) as usize;
        let float = |b: &[u8]| f32::from_le_bytes(b.try_into().unwrap());
        let rank = int(take(4));
        let [step, yes, no] = [float(take(4)), float(take(4)), float(take(4))];
        let mut table = || {
            let (count, size) = (int(take(4)), int(take(4)));
            let names: Vec<&str> = std::str::from_utf8(take(size))
                .unwrap()
                .split('\n')
                .collect();
            assert_eq!(names.len(), count);
            Table {
                names,
                rows: take(count * rank),
            }
        };
        let (things, kinds) = (table(), table());
        let breadth = take(kinds.names.len() * 4).chunks(4).map(float).collect();
        let mut lines = || {
            let size = int(take(4));
            std::str::from_utf8(take(size)).unwrap().split('\n')
        };
        let told = lines()
            .filter_map(|l| Some((l.get(..l.len().checked_sub(2)?)?, *l.as_bytes().last()?)))
            .collect();
        let names = lines().filter_map(|l| l.split_once('\t')).collect();
        assert_eq!(at, DATA.len());
        Self {
            rank,
            things,
            kinds,
            breadth,
            step,
            yes,
            no,
            told,
            names,
        }
    }

    fn row(&self, t: &Table, word: &str) -> Option<(usize, &'static [u8])> {
        let i = t.names.binary_search(&word).ok()?;
        Some((i, &t.rows[i * self.rank..(i + 1) * self.rank]))
    }

    /// How likely the thing is one of the kind, best over the spellings.
    pub(crate) fn score(&self, thing: &[String], kind: &[String]) -> Option<f32> {
        let kinds: Vec<_> = kind
            .iter()
            .flat_map(|k| [Some(k.as_str()), self.names.get(k.as_str()).copied()])
            .flatten()
            .filter_map(|k| self.row(&self.kinds, k))
            .collect();
        thing
            .iter()
            .filter_map(|w| self.row(&self.things, w))
            .flat_map(|(_, a)| {
                kinds.iter().map(move |&(k, b)| {
                    let dot: i32 = a
                        .iter()
                        .zip(b)
                        .map(|(&x, &y)| i32::from(x as i8) * i32::from(y as i8))
                        .sum();
                    dot as f32 * self.step + self.breadth[k]
                })
            })
            .reduce(f32::max)
    }

    /// Is this a kind people named?
    pub(crate) fn knows(&self, kind: &[String]) -> bool {
        kind.iter().any(|k| {
            self.names.contains_key(k.as_str()) || self.row(&self.kinds, k).is_some()
        })
    }

    /// What people said about this very pair.
    pub(crate) fn said(&self, thing: &[String], kind: &[String]) -> Option<Belongs> {
        let kinds = kind
            .iter()
            .flat_map(|k| [Some(k.as_str()), self.names.get(k.as_str()).copied()])
            .flatten();
        let found = kinds
            .flat_map(|k| thing.iter().map(move |t| format!("{k}\t{t}")))
            .find_map(|pair| self.told.get(pair.as_str()))?;
        Some(match found {
            b'y' => Belongs::Yes,
            b'n' => Belongs::No,
            _ => Belongs::Unsure,
        })
    }

    /// What people said, then a link the dictionary states, then the score.
    pub(crate) fn belongs(&self, thing: &[String], kind: &[String], linked: bool) -> Belongs {
        if let Some(said) = self.said(thing, kind) {
            return said;
        }
        match self.score(thing, kind) {
            _ if linked => Belongs::Yes,
            Some(s) if s >= self.yes => Belongs::Yes,
            Some(s) if s <= self.no => Belongs::No,
            _ => Belongs::Unsure,
        }
    }
}
