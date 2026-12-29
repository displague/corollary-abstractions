//! How likely each grammatical role is for each word of one sentence.
//!
//! Counted from the pinned training text: which roles a word had, and which
//! roles follow which. The result is evidence for the readers. It never
//! names an owner or an amount by itself.
use crate::grammar::Upos;
use std::collections::HashMap;

const N: usize = Upos::ALL.len();
/// One extra row for "before the sentence".
const EDGE: usize = N;
type Row = [f64; N];

pub(crate) struct Roles {
    words: HashMap<String, Row>,
    endings: HashMap<String, Row>,
    overall: Row,
    /// `after[a][b][t]`: how often role `t` follows roles `a b`.
    after: Vec<[Row; N + 1]>,
    /// How often a sentence ends after roles `a b`.
    ends: [[f64; N + 1]; N + 1],
}

/// The last three letters stand for a word that was never seen.
fn ending(word: &str) -> String {
    let n = word.chars().count().saturating_sub(3);
    word.chars().skip(n).collect()
}

/// Every numeral behaves alike.
fn form(word: &str) -> String {
    if word.starts_with(|c: char| c.is_ascii_digit()) {
        "0".into()
    } else {
        word.to_lowercase()
    }
}

impl Roles {
    pub(crate) fn train(text: &str) -> Self {
        let mut s = Self {
            words: HashMap::new(),
            endings: HashMap::new(),
            overall: [0.; N],
            after: vec![[[0.; N]; N + 1]; N + 1],
            ends: [[0.; N + 1]; N + 1],
        };
        let (mut a, mut b) = (EDGE, EDGE);
        for line in text.lines().chain([""]) {
            if line.is_empty() {
                if b != EDGE {
                    s.ends[a][b] += 1.;
                }
                (a, b) = (EDGE, EDGE);
                continue;
            }
            let mut fields = line.split('\t');
            let (Some(id), Some(word), Some(tag)) = (fields.next(), fields.next(), fields.nth(1))
            else {
                continue;
            };
            if !id.bytes().all(|c| c.is_ascii_digit()) {
                continue;
            }
            let Some(t) = Upos::parse(tag).map(|t| t as usize) else {
                continue;
            };
            let word = form(word);
            s.endings.entry(ending(&word)).or_insert([0.; N])[t] += 1.;
            s.words.entry(word).or_insert([0.; N])[t] += 1.;
            s.overall[t] += 1.;
            s.after[a][b][t] += 1.;
            (a, b) = (b, t);
        }
        s
    }

    /// Relative support for each role from the word alone.
    fn word(&self, word: &str) -> Row {
        let word = form(word);
        let sum = |r: &Row| r.iter().sum::<f64>();
        let (counts, doubt) = match self.words.get(&word) {
            Some(r) => (r, 0.02),
            None => match self.endings.get(&ending(&word)) {
                Some(r) if sum(r) > 2. => (r, 0.5),
                _ => (&self.overall, 0.5),
            },
        };
        let (n, all) = (sum(counts), sum(&self.overall));
        std::array::from_fn(|t| {
            let share = self.overall[t] / all;
            // A role never seen in training has no support at all.
            if share == 0. {
                0.
            } else {
                (counts[t] + doubt * n.sqrt() * share) / n / share
            }
        })
    }

    /// The certainty of every role for every word, in order.
    pub(crate) fn read(&self, words: &[String]) -> Vec<[f64; N]> {
        if words.is_empty() {
            return vec![];
        }
        // Mix what follows two roles, one role, and any role.
        let all = self.overall.iter().sum::<f64>();
        let mut one = [[0.; N]; N + 1];
        let mut one_end = [0.; N + 1];
        for a in 0..=N {
            for b in 0..=N {
                for t in 0..N {
                    one[b][t] += self.after[a][b][t];
                }
                one_end[b] += self.ends[a][b];
            }
        }
        let step: Vec<Vec<Row>> = (0..=N)
            .map(|a| {
                (0..=N)
                    .map(|b| {
                        let two = self.after[a][b].iter().sum::<f64>() + self.ends[a][b];
                        let single = one[b].iter().sum::<f64>() + one_end[b];
                        std::array::from_fn(|t| {
                            0.6 * self.after[a][b][t] / two.max(1.)
                                + 0.35 * one[b][t] / single.max(1.)
                                + 0.05 * self.overall[t] / all
                        })
                    })
                    .collect()
            })
            .collect();
        let end = |a: usize, b: usize| {
            let two = self.after[a][b].iter().sum::<f64>() + self.ends[a][b];
            let single = one[b].iter().sum::<f64>() + one_end[b];
            0.6 * self.ends[a][b] / two.max(1.) + 0.35 * one_end[b] / single.max(1.) + 0.0025
        };
        type State = [[f64; N + 1]; N + 1];
        let level = |s: &mut State| {
            let sum = s.iter().flatten().sum::<f64>();
            s.iter_mut().flatten().for_each(|v| *v /= sum);
        };
        let seen: Vec<Row> = words.iter().map(|w| self.word(w)).collect();
        let mut forward = vec![[[0.; N + 1]; N + 1]; words.len() + 1];
        forward[0][EDGE][EDGE] = 1.;
        for i in 0..words.len() {
            let mut next = [[0.; N + 1]; N + 1];
            for a in 0..=N {
                for b in 0..=N {
                    let p = forward[i][a][b];
                    if p > 0. {
                        for t in 0..N {
                            next[b][t] += p * step[a][b][t] * seen[i][t];
                        }
                    }
                }
            }
            level(&mut next);
            forward[i + 1] = next;
        }
        let mut back: State = std::array::from_fn(|a| std::array::from_fn(|b| end(a, b)));
        let mut out = vec![[0.; N]; words.len()];
        for i in (0..words.len()).rev() {
            for b in 0..=N {
                for t in 0..N {
                    out[i][t] += forward[i + 1][b][t] * back[b][t];
                }
            }
            let sum = out[i].iter().sum::<f64>();
            out[i].iter_mut().for_each(|v| *v /= sum);
            back = std::array::from_fn(|a| {
                std::array::from_fn(|b| {
                    (0..N)
                        .map(|t| step[a][b][t] * seen[i][t] * back[b][t])
                        .sum()
                })
            });
            level(&mut back);
        }
        out
    }

    /// The most likely role of each word, with its certainty.
    pub(crate) fn best(&self, words: &[String]) -> Vec<(Upos, f64)> {
        self.read(words)
            .iter()
            .map(|row| {
                let t = (0..N).max_by(|&a, &b| row[a].total_cmp(&row[b])).unwrap();
                (Upos::ALL[t], row[t])
            })
            .collect()
    }
}

#[cfg(test)]
mod tests {
    use super::*;
    use std::fs;

    fn sentences(text: &str) -> Vec<Vec<(String, Upos)>> {
        text.split("\n\n")
            .map(|s| {
                s.lines()
                    .filter_map(|l| {
                        let f: Vec<_> = l.split('\t').collect();
                        (f.len() == 10 && f[0].bytes().all(|c| c.is_ascii_digit()))
                            .then(|| (f[1].to_owned(), Upos::parse(f[3]).unwrap()))
                    })
                    .collect()
            })
            .collect()
    }

    /// The development file is never counted, so this is a fresh measurement.
    #[test]
    fn context_beats_the_common_role_on_unseen_text() {
        let root = concat!(
            env!("CARGO_MANIFEST_DIR"),
            "/../../data_sources/archives/ewt/"
        );
        let train = fs::read_to_string(format!("{root}en_ewt-ud-train.conllu")).unwrap();
        let dev = fs::read_to_string(format!("{root}en_ewt-ud-dev.conllu")).unwrap();
        let started = std::time::Instant::now();
        let roles = Roles::train(&train);
        let loading = started.elapsed();
        let bars = [0.5, 0.8, 0.9, 0.95, 0.99];
        let (mut n, mut common, mut context) = (0, 0, 0);
        let mut changed = [[0; 2]; 5];
        for s in sentences(&dev) {
            let words: Vec<_> = s.iter().map(|w| w.0.clone()).collect();
            for ((word, key), (best, sure)) in s.iter().zip(roles.best(&words)) {
                if matches!(key, Upos::Punct | Upos::Sym | Upos::X | Upos::Num) {
                    continue;
                }
                let usual = roles.words.get(&form(word)).map_or(Upos::Noun, |r| {
                    Upos::ALL[(0..N).max_by(|&a, &b| r[a].total_cmp(&r[b])).unwrap()]
                });
                n += 1;
                common += usize::from(usual == *key);
                context += usize::from(best == *key);
                for (bar, row) in bars.iter().zip(&mut changed) {
                    if best != usual && sure >= *bar {
                        row[usize::from(best == *key)] += 1;
                    }
                }
            }
        }
        let share = |k: usize| k as f64 / n as f64;
        eprintln!(
            "{n} words, common {:.4}, context {:.4}, load {loading:?}, changed [wrong, right] {changed:?}",
            share(common),
            share(context)
        );
        assert!(share(context) >= share(common) + 0.04);
    }

    /// ADR 0228. Roles counted from one treebank or three, on text neither saw.
    #[test]
    #[ignore = "needs the added treebanks in data_sources/archives/ud"]
    fn more_treebanks() {
        let root = concat!(env!("CARGO_MANIFEST_DIR"), "/../../data_sources/archives/");
        let open = |f: &str| fs::read_to_string(format!("{root}{f}")).unwrap();
        let ewt = open("ewt/en_ewt-ud-train.conllu");
        let all = [
            &ewt[..],
            &open("ud/en_atis-ud-train.conllu"),
            &open("ud/en_eslspok-ud-train.conllu"),
        ]
        .join("\n");
        for (name, text) in [("EWT alone", &ewt), ("all three", &all)] {
            let roles = Roles::train(text);
            for file in [
                "ewt/en_ewt-ud-dev.conllu",
                "ud/en_atis-ud-dev.conllu",
                "ud/en_eslspok-ud-dev.conllu",
                "ud/en_pud-ud-test.conllu",
            ] {
                let (mut n, mut hits) = (0, 0);
                for s in sentences(&open(file)) {
                    let words: Vec<_> = s.iter().map(|w| w.0.clone()).collect();
                    for ((_, key), (best, _)) in s.iter().zip(roles.best(&words)) {
                        if !matches!(key, Upos::Punct | Upos::Sym | Upos::X | Upos::Num) {
                            n += 1;
                            hits += usize::from(best == *key);
                        }
                    }
                }
                println!(
                    "{name} {file} {hits}/{n} {:.2}%",
                    100. * hits as f64 / n as f64
                );
            }
        }
    }
}
