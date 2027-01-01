//! The word core (ADR 0252): what a word means, what kind of thing it is, its
//! parts, its opposite, other words for it, and which word fits a description.
//! Everything comes from Open English WordNet (CC BY 4.0). `setup.rs` makes the
//! files. Without them this says nothing.
use crate::meaning;
use std::{
    collections::{HashMap, HashSet},
    fs,
    path::Path,
    sync::{Mutex, OnceLock},
};

pub(crate) const FILE: &str = "ordinary-words-v1.tsv";
pub(crate) const POINTS: &str = "ordinary-glosses-v1.bin";

pub(crate) struct Meaning {
    pub(crate) file: &'static str,
    pub(crate) names: Vec<&'static str>,
    pub(crate) gloss: &'static str,
    above: Vec<usize>,
    parts: Vec<usize>,
    pub(crate) example: &'static str,
}

#[derive(Default)]
pub(crate) struct Book {
    pub(crate) all: Vec<Meaning>,
    below: HashMap<usize, Vec<usize>>,
    /// Lower-case word and part of speech, to its meanings, most usual first.
    words: HashMap<(String, char), Vec<usize>>,
    against: HashMap<(String, char), Vec<(usize, &'static str)>>,
    forms: HashMap<&'static str, Vec<(&'static str, char)>>,
    points: Vec<u8>,
    /// Which meaning each point is for, and the other way round.
    placed: Vec<usize>,
    at: HashMap<usize, usize>,
    usual: Mutex<HashMap<(String, char), Vec<usize>>>,
}

static BOOK: OnceLock<Option<Book>> = OnceLock::new();

/// The book beside the program. Read when it is first needed.
pub(crate) fn book() -> Option<&'static Book> {
    BOOK.get_or_init(|| meaning::beside().and_then(Book::load)).as_ref()
}

/// Which meanings get a point: things, not the names of animals in Latin.
fn placed(file: &str, gloss: &str) -> bool {
    file.starts_with("noun.") && !gloss.is_empty() || file.starts_with("verb.") || file == "adj.all"
}

pub(crate) fn glosses(text: &str) -> Vec<String> {
    text.lines()
        .filter_map(|l| {
            let mut c = l.strip_prefix("S\t")?.split('\t');
            let (file, _, gloss) = (c.next()?, c.next()?, c.next()?);
            placed(file, gloss).then(|| short(gloss).to_owned())
        })
        .collect()
}

fn likeness(small: &[u8], point: &[f32]) -> f32 {
    let (mut sum, mut size) = (0f32, 0i32);
    for (&a, b) in small.iter().zip(point) {
        let a = a as i8;
        sum += f32::from(a) * b;
        size += i32::from(a) * i32::from(a);
    }
    sum / (size as f32).sqrt().max(1.0)
}

/// A meaning without its second half and the field in front.
pub(crate) fn short(gloss: &str) -> &str {
    let g = gloss.split("; ").next().unwrap_or(gloss);
    let g = if g.starts_with('(') { g.split_once(") ").map_or(g, |(_, g)| g) } else { g };
    g.trim()
}

impl Book {
    fn load(folder: &Path) -> Option<Self> {
        // It stays for as long as the program runs.
        let text: &'static str = Box::leak(fs::read_to_string(folder.join(FILE)).ok()?.into_boxed_str());
        let mut b = Self::default();
        let mut names = vec![];
        let numbers = |t: &str| t.split(',').filter_map(|n| n.parse().ok()).collect::<Vec<usize>>();
        for line in text.lines() {
            let c: Vec<&'static str> = line.split('\t').collect();
            match c[..] {
                ["S", file, names, gloss, above, parts, example] => {
                    let i = b.all.len();
                    let above = numbers(above);
                    above.iter().for_each(|&a| b.below.entry(a).or_default().push(i));
                    if placed(file, gloss) {
                        b.placed.push(i);
                    }
                    b.all.push(Meaning { file, names: names.split('|').collect(), gloss, above, parts: numbers(parts), example });
                }
                ["W", word, pos, ids, against] => {
                    let key = (word.to_lowercase(), pos.chars().next()?);
                    // "Fox" the people come after "fox" the animal.
                    if word.starts_with(char::is_uppercase) {
                        names.push((key.clone(), numbers(ids)));
                    } else {
                        b.words.entry(key.clone()).or_default().extend(numbers(ids));
                    }
                    let more = against.split('|').filter_map(|a| a.split_once('=')).filter_map(|(i, a)| Some((i.parse().ok()?, a)));
                    b.against.entry(key).or_default().extend(more);
                }
                ["F", form, word, pos] => b.forms.entry(form).or_default().push((word, pos.chars().next()?)),
                _ => return None,
            }
        }
        for (key, ids) in names {
            b.words.entry(key).or_default().extend(ids);
        }
        b.points = fs::read(folder.join(POINTS)).unwrap_or_default();
        if b.points.len() != b.placed.len() * meaning::WIDE {
            b.points.clear();
        }
        b.at = b.placed.iter().enumerate().map(|(at, &i)| (i, at)).collect();
        Some(b)
    }

    /// The word as the book has it: "geese" is "goose", "went" is "go".
    pub(crate) fn base(&self, word: &str, pos: char) -> Option<String> {
        let w = word.to_lowercase();
        let has = |w: &str| self.words.contains_key(&(w.to_owned(), pos));
        if let Some((b, _)) = self.forms.get(w.as_str()).and_then(|f| f.iter().find(|f| f.1 == pos)) {
            // "Better" is a word of its own, and "was" is not.
            if pos != 'a' || !has(&w) {
                return Some((*b).to_owned());
            }
        }
        if has(&w) && !(pos == 'n' && w.ends_with('s') && w.len() > 4 && has(&w[..w.len() - 1])) {
            return Some(w);
        }
        let cut = |end: &str, put: &str| w.strip_suffix(end).filter(|s| s.len() > 1).map(|s| format!("{s}{put}"));
        let twice = |end: &str| {
            let s = w.strip_suffix(end)?;
            let (a, b) = (s.chars().last()?, s.chars().rev().nth(1)?);
            (a == b).then(|| s[..s.len() - a.len_utf8()].to_owned())
        };
        let tries = match pos {
            'n' => vec![cut("ies", "y"), cut("ves", "f"), cut("es", ""), cut("s", ""), cut("men", "man")],
            'v' => vec![cut("ies", "y"), cut("es", "e"), cut("es", ""), cut("s", ""), cut("ied", "y"), twice("ed"), cut("ed", "e"), cut("ed", ""), twice("ing"), cut("ing", "e"), cut("ing", "")],
            'a' => vec![cut("ier", "y"), cut("iest", "y"), twice("er"), twice("est"), cut("er", "e"), cut("est", "e"), cut("er", ""), cut("est", "")],
            _ => vec![],
        };
        tries.into_iter().flatten().find(|t| has(t)).or_else(|| has(&w).then_some(w))
    }

    pub(crate) fn senses(&self, word: &str, pos: char) -> &[usize] {
        self.base(word, pos).and_then(|b| self.words.get(&(b, pos))).map_or(&[], |v| v)
    }

    /// The same, with the meaning people have in mind first: the one nearest
    /// to the bare word, and with the most kinds of its own. WordNet has the
    /// guns before the battery in a torch.
    pub(crate) fn usual(&self, word: &str, pos: char) -> Vec<usize> {
        let all = self.senses(word, pos);
        if all.len() < 2 || self.points.is_empty() {
            return all.to_vec();
        }
        let key = (word.to_lowercase(), pos);
        if let Some(v) = self.usual.lock().ok().and_then(|u| u.get(&key).cloned()) {
            return v;
        }
        let Some(p) = meaning::point(word) else { return all.to_vec() };
        let animal = all.iter().any(|&i| self.all[i].file == "noun.animal");
        let score = |at: usize, i: usize| {
            let near = self.at.get(&i).map_or(0.0, |&k| likeness(&self.points[k * meaning::WIDE..(k + 1) * meaning::WIDE], &p));
            let kinds = self.below.get(&i).map_or(0, Vec::len);
            // The first meaning listed is mostly the commonest, so another
            // one has to be clearly nearer and to have kinds of its own. An
            // animal comes before its meat, fur or light.
            let bare = if kinds == 0 && at > 0 { 0.2 } else { 0.0 };
            let eaten = if self.all[i].file == "noun.food" && animal { 0.5 } else { 0.0 };
            near + 0.05 * (1.0 + kinds as f32).ln() - 0.04 * at as f32 - bare - eaten
        };
        let mut ranked: Vec<(f32, usize)> = all.iter().enumerate().map(|(at, &i)| (score(at, i), i)).collect();
        ranked.sort_by(|a, b| b.0.total_cmp(&a.0));
        let out: Vec<usize> = ranked.into_iter().map(|r| r.1).collect();
        if let Ok(mut u) = self.usual.lock() {
            u.insert(key, out.clone());
        }
        out
    }

    /// Every meaning in any part of speech. Things come first if the word is
    /// mostly a thing.
    pub(crate) fn any(&self, word: &str) -> Vec<usize> {
        let mut out: Vec<(usize, usize)> = vec![];
        // "Ephemeral" is a thing, too, but hardly ever.
        let quality = ["al", "ous", "ive", "ful", "less", "able", "ible", "ic", "id", "ary"].iter().any(|e| word.ends_with(e));
        let order = if word.ends_with("ly") { ['r', 'a', 'n', 'v'] } else if quality { ['a', 'n', 'v', 'r'] } else { ['n', 'a', 'v', 'r'] };
        for (order, pos) in order.into_iter().enumerate() {
            // A base form in this part of speech counts before "means" as "mean".
            let whole = self.words.contains_key(&(word.to_lowercase(), pos));
            out.extend(self.usual(word, pos).iter().map(|&i| (if whole { order } else { order + 4 }, i)));
        }
        out.sort_by_key(|o| o.0);
        out.into_iter().map(|o| o.1).collect()
    }

    fn up(&self, from: usize) -> Vec<usize> {
        let (mut out, mut at) = (vec![], 0);
        out.push(from);
        while at < out.len() {
            for &a in &self.all[out[at]].above {
                if !out.contains(&a) {
                    out.push(a);
                }
            }
            at += 1;
        }
        out
    }

    /// Is one a kind of the other? With the way up, in words. Only the more
    /// usual meanings are tried, so a cat is no woman.
    pub(crate) fn kind_of(&self, what: &str, kind: &str) -> Option<Vec<&'static str>> {
        let kinds: HashSet<usize> = self.usual(kind, 'n').iter().take(3).copied().collect();
        let of = self.usual(kind, 'n').first().map(|&i| self.all[i].file);
        let meant = self.usual(what, 'n');
        let other = self.senses(what, 'n').iter().filter(|&&i| Some(self.all[i].file) == of);
        meant.iter().take(2).chain(other).find_map(|&i| {
            let path = self.way(i, &kinds)?;
            Some(path.iter().map(|&i| self.all[i].names[0]).collect())
        })
    }

    fn way(&self, from: usize, to: &HashSet<usize>) -> Option<Vec<usize>> {
        let mut from_of: HashMap<usize, usize> = HashMap::new();
        for i in self.up(from) {
            if to.contains(&i) {
                let mut path = vec![i];
                while let Some(&p) = from_of.get(path.last()?) {
                    path.push(p);
                }
                path.reverse();
                return Some(path);
            }
            for &a in &self.all[i].above {
                if a != from {
                    from_of.entry(a).or_insert(i);
                }
            }
        }
        None
    }

    /// The nearest kind above that a person would name.
    pub(crate) fn above(&self, i: usize) -> Option<&Meaning> {
        self.all[i].above.first().map(|&a| &self.all[a])
    }

    /// Kinds of a thing, the ones most talked about first.
    pub(crate) fn kinds(&self, what: &str, most: usize) -> Vec<&'static str> {
        let Some(found) = self.usual(what, 'n').iter().take(3).find_map(|i| self.below.get(i)) else { return vec![] };
        let mut all: Vec<&str> = found.iter().map(|&i| self.all[i].names[0]).collect();
        if all.len() < 4 {
            all.extend(found.iter().flat_map(|i| self.below.get(i).map_or(&[][..], |v| v)).map(|&i| self.all[i].names[0]));
        }
        // Short plain names with several meanings are the everyday ones.
        all.sort_by_key(|n| (n.contains(' ') || n.starts_with(char::is_uppercase), usize::MAX - self.any(n).len(), n.len()));
        all.dedup();
        all.truncate(most);
        all
    }

    pub(crate) fn parts(&self, what: &str) -> Vec<&'static str> {
        let Some(&i) = self.usual(what, 'n').first() else { return vec![] };
        // A dog has what every animal like it has.
        self.up(i).iter().flat_map(|&i| self.all[i].parts.iter()).map(|&p| self.all[p].names[0]).take(8).collect()
    }

    pub(crate) fn opposites(&self, word: &str) -> Vec<&'static str> {
        let mut out = vec![];
        for pos in ['a', 'n', 'v', 'r'] {
            let Some(base) = self.base(word, pos) else { continue };
            let found = self.against.get(&(base.clone(), pos)).map_or(&[][..], |v| v);
            out.extend(found.iter().map(|a| a.1));
            if out.is_empty() && pos == 'a' {
                // "Huge" has none of its own. Those of its near neighbours do.
                for &i in self.senses(&base, pos).iter().take(2) {
                    for n in &self.all[i].names {
                        out.extend(self.against.get(&(n.to_lowercase(), pos)).map_or(&[][..], |v| v).iter().filter(|a| a.0 == i).map(|a| a.1));
                    }
                }
            }
        }
        out.dedup();
        out.truncate(3);
        out
    }

    pub(crate) fn plural(&self, word: &str) -> String {
        let special: Vec<&str> = self.forms.iter().filter(|(_, v)| v.contains(&(word, 'n'))).map(|(f, _)| *f).collect();
        if let Some(f) = special.iter().min() {
            return (*f).to_owned();
        }
        let vowel = word.chars().rev().nth(1).is_some_and(|c| "aeiou".contains(c));
        match word {
            w if w.ends_with('y') && !vowel => format!("{}ies", &w[..w.len() - 1]),
            w if ["s", "x", "z", "ch", "sh"].iter().any(|e| w.ends_with(e)) => format!("{w}es"),
            w => format!("{w}s"),
        }
    }

    pub(crate) fn others(&self, word: &str) -> Vec<&'static str> {
        let low = word.to_lowercase();
        let mut out: Vec<&str> = vec![];
        for i in self.any(word).into_iter().take(4) {
            for n in &self.all[i].names {
                if !n.eq_ignore_ascii_case(&low) && self.base(&low, 'n').is_none_or(|b| !n.eq_ignore_ascii_case(&b)) && !out.contains(n) {
                    out.push(n);
                }
            }
        }
        out.truncate(6);
        out
    }

    /// Names that end with these words: "second law of thermodynamics".
    pub(crate) fn ending(&self, words: &str) -> Vec<&'static str> {
        let end = format!(" {}", words.to_lowercase());
        let mut out: Vec<_> = self.all.iter().filter(|m| m.file.starts_with("noun.")).flat_map(|m| m.names.iter().take(1)).filter(|n| n.to_lowercase().ends_with(&end)).copied().collect();
        out.sort_unstable();
        out.dedup();
        out
    }

    /// The meanings nearest to a description, and how near.
    pub(crate) fn fitting(&self, point: &[f32], most: usize) -> Vec<(f32, usize)> {
        let mut out: Vec<(f32, usize)> = self
            .points
            .chunks_exact(meaning::WIDE)
            .zip(&self.placed)
            .map(|(p, &i)| (likeness(p, point), i))
            .collect();
        out.sort_by(|a, b| b.0.total_cmp(&a.0));
        out.truncate(most);
        out
    }
}
