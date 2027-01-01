//! A small text encoder that marks the amounts, things and question in a
//! message (ADR 0231), or judges how a story's amounts combine (ADR 0234).
//!
//! The core is MiniLM (Apache 2.0), tuned with its ends by
//! `experiments/counting_reader.py` and `story_reader.py`, or for the second
//! story reader MPNet (Apache 2.0), tuned by `story_second.py` (ADR 0245). It
//! only points at words and judges pairs. `reader.rs`
//! works out every number and `counting.rs` does the counting.
use crate::models::Model;
use std::{collections::HashMap, path::Path};

const HEADS: usize = 12;
/// The widest pointer the reader may use between two words.
const REACH: usize = 16;
/// Numbers that describe how a word is written.
pub(crate) const SHAPES: usize = 10;

struct Matrix {
    rows: usize,
    cols: usize,
    cells: Vec<f32>,
}

impl Matrix {
    fn row(&self, i: usize) -> &[f32] {
        &self.cells[i * self.cols..(i + 1) * self.cols]
    }
}

struct Linear {
    weight: Matrix,
    bias: Vec<f32>,
}

struct Layer {
    query: Linear,
    key: Linear,
    value: Linear,
    mix: Linear,
    mixed: Norm,
    wide: Linear,
    narrow: Linear,
    last: Norm,
}

struct Norm {
    scale: Vec<f32>,
    shift: Vec<f32>,
    least: f32,
}

struct Rows8 {
    cells: Vec<i8>,
    scales: Vec<f32>,
}

/// What the two published cores do differently.
enum Kind {
    /// MiniLM adds the same row to every piece.
    MiniLm(Matrix),
    /// MPNet has a liking for each distance between two pieces, one per head.
    MpNet(Matrix),
}

impl Kind {
    fn marks(&self) -> (&'static str, &'static str) {
        match self {
            Self::MiniLm(_) => ("[CLS]", "[SEP]"),
            Self::MpNet(_) => ("<s>", "</s>"),
        }
    }

    /// What each pair of `n` pieces adds to a head's attention, head by head.
    fn leanings(&self, n: usize) -> Vec<f32> {
        let Self::MpNet(far) = self else {
            return vec![];
        };
        (0..HEADS).flat_map(|head| (0..n).flat_map(move |i| (0..n).map(move |j| far.row(distance(i, j))[head]))).collect()
    }
}

/// Which of 32 distances: near ones each have a row, far ones share.
fn distance(from: usize, to: usize) -> usize {
    let n = from.abs_diff(to);
    let far = if n < 8 { n } else { (8 + ((n as f32 / 8.0).ln() / 16f32.ln() * 8.0) as usize).min(15) };
    far + if to > from { 16 } else { 0 }
}

/// The part every reader shares: it turns a message into rows of numbers.
struct Core {
    vocab: HashMap<String, u32>,
    words: Rows8,
    places: Matrix,
    kind: Kind,
    start: Norm,
    layers: Vec<Layer>,
    shape: Linear,
}

/// Marks the amounts, things and question of a message (`reader.rs`).
pub(crate) struct Encoder {
    core: Core,
    ends: Ends,
}

/// Judges how the amounts of a story combine (`stories.rs`). It is several
/// networks, trained apart, whose judgments are averaged.
pub(crate) struct Judges(Vec<Judge>);

struct Judge {
    core: Core,
    can: Linear,
    need: Linear,
    meet: Linear,
    how: Linear,
}

/// Says whether a sentence answers a question, and with which of its words (ADR 0254).
pub(crate) struct Checker {
    core: Core,
    can: Linear,
    place: Linear,
}

struct Ends {
    role: Linear,
    asks: Linear,
    start_from: Linear,
    end_from: Linear,
    start_to: Linear,
    end_to: Linear,
    no_item: Linear,
    question: Linear,
    no_question: Linear,
    distance: Matrix,
}

/// What the reader saw in a message. All are chances from 0 to 1.
pub(crate) struct Marks {
    /// For each word, how likely each role is.
    pub(crate) roles: Vec<Vec<f32>>,
    /// For each word, where its item starts. The last place means nowhere.
    pub(crate) starts: Vec<Vec<f32>>,
    pub(crate) ends: Vec<Vec<f32>>,
    pub(crate) asks: f32,
    pub(crate) question: Vec<f32>,
    pub(crate) question_end: Vec<f32>,
}

#[inline(always)]
fn dot(a: &[f32], b: &[f32]) -> f32 {
    let mut sums = [0f32; 16];
    let (a16, b16) = (a.chunks_exact(16), b.chunks_exact(16));
    let rest: f32 = a16.remainder().iter().zip(b16.remainder()).map(|(x, y)| x * y).sum();
    for (x, y) in a16.zip(b16) {
        for i in 0..16 {
            sums[i] += x[i] * y[i];
        }
    }
    sums.iter().sum::<f32>() + rest
}

impl Linear {
    fn on(&self, x: &[f32]) -> Vec<f32> {
        let mut out = vec![0f32; x.len() / self.weight.cols * self.weight.rows];
        #[cfg(target_arch = "x86_64")]
        if is_x86_feature_detected!("avx2") {
            // SAFETY: the processor was just asked whether it has these instructions.
            unsafe { self.fill_wide(x, &mut out) };
            return out;
        }
        self.fill(x, &mut out);
        out
    }

    #[inline(always)]
    fn fill(&self, x: &[f32], out: &mut [f32]) {
        // Each row meets every word before the next row: the table is too large to
        // be read again for each word.
        for r in 0..self.weight.rows {
            let (row, more) = (self.weight.row(r), self.bias[r]);
            for (x, out) in x.chunks_exact(self.weight.cols).zip(out.chunks_exact_mut(self.weight.rows)) {
                out[r] = dot(row, x) + more;
            }
        }
    }

    /// The same sums in the same order, eight at a time, so the same result.
    #[cfg(target_arch = "x86_64")]
    #[target_feature(enable = "avx2")]
    fn fill_wide(&self, x: &[f32], out: &mut [f32]) {
        self.fill(x, out);
    }
}

impl Norm {
    fn on(&self, x: &mut [f32]) {
        let wide = self.scale.len();
        for x in x.chunks_exact_mut(wide) {
            let mean = x.iter().sum::<f32>() / wide as f32;
            let spread = x.iter().map(|v| (v - mean) * (v - mean)).sum::<f32>() / wide as f32;
            let by = 1.0 / (spread + self.least).sqrt();
            for (i, v) in x.iter_mut().enumerate() {
                *v = (*v - mean) * by * self.scale[i] + self.shift[i];
            }
        }
    }
}

fn share(x: &mut [f32]) {
    let top = x.iter().copied().fold(f32::MIN, f32::max);
    x.iter_mut().for_each(|v| *v = (*v - top).exp());
    let sum: f32 = x.iter().sum();
    x.iter_mut().for_each(|v| *v /= sum);
}

/// The error function to seven digits, as the training library has it.
fn erf(x: f32) -> f32 {
    let x64 = f64::from(x);
    let t = 1.0 / (1.0 + 0.5 * x64.abs());
    let poly = [
        -1.265_512_23, 1.000_023_68, 0.374_091_96, 0.096_784_18, -0.186_288_06, 0.278_868_07, -1.135_203_98,
        1.488_515_87, -0.822_152_23, 0.170_872_77,
    ];
    let tail = t * (-x64 * x64 + poly.iter().rev().fold(0.0, |s, c| s * t + c)).exp();
    (if x64 >= 0.0 { 1.0 - tail } else { tail - 1.0 }) as f32
}

impl Layer {
    fn on(&self, h: &mut [f32], leanings: &[f32]) {
        let size = self.last.scale.len();
        let (n, each) = (h.len() / size, size / HEADS);
        let (q, k, v) = (self.query.on(h), self.key.on(h), self.value.on(h));
        let at = |i: usize, head: usize| i * size + head * each..i * size + (head + 1) * each;
        let mut mixed = vec![0f32; h.len()];
        let mut near = vec![0f32; n];
        for head in 0..HEADS {
            for i in 0..n {
                let from = &q[at(i, head)];
                for (j, near) in near.iter_mut().enumerate() {
                    *near = dot(from, &k[at(j, head)]) / (each as f32).sqrt();
                }
                if !leanings.is_empty() {
                    let row = (head * n + i) * n;
                    near.iter_mut().zip(&leanings[row..row + n]).for_each(|(near, more)| *near += more);
                }
                share(&mut near);
                for (j, weight) in near.iter().enumerate() {
                    for (o, x) in mixed[at(i, head)].iter_mut().zip(&v[at(j, head)]) {
                        *o += weight * x;
                    }
                }
            }
        }
        let add = |h: &mut [f32], x: &[f32]| h.iter_mut().zip(x).for_each(|(h, x)| *h += x);
        add(h, &self.mix.on(&mixed));
        self.mixed.on(h);
        let mut wide = self.wide.on(h);
        for x in &mut wide {
            *x *= 0.5 * (1.0 + erf(*x * std::f32::consts::FRAC_1_SQRT_2));
        }
        add(h, &self.narrow.on(&wide));
        self.last.on(h);
    }
}

struct Bytes<'a>(&'a [u8]);

impl<'a> Bytes<'a> {
    fn take(&mut self, n: usize) -> Option<&'a [u8]> {
        let (a, b) = self.0.split_at_checked(n)?;
        self.0 = b;
        Some(a)
    }
    fn int(&mut self) -> Option<usize> {
        Some(u32::from_le_bytes(self.take(4)?.try_into().ok()?) as usize)
    }
    fn floats(&mut self, n: usize) -> Option<Vec<f32>> {
        Some(self.take(n.checked_mul(4)?)?.chunks_exact(4).map(|b| f32::from_le_bytes([b[0], b[1], b[2], b[3]])).collect())
    }
    /// Whole numbers from -127 to 127, with one scale for each row.
    fn small(&mut self) -> Option<(usize, usize, Rows8)> {
        let (rows, cols) = (self.int()?, self.int()?);
        let scales = self.floats(rows)?;
        let cells = self.take(rows.checked_mul(cols)?)?.iter().map(|&b| b as i8).collect();
        Some((rows, cols, Rows8 { cells, scales }))
    }
    fn matrix(&mut self) -> Option<Matrix> {
        let (rows, cols, small) = self.small()?;
        let cells = small.cells.chunks_exact(cols).zip(&small.scales).flat_map(|(r, s)| r.iter().map(move |&c| f32::from(c) * s)).collect();
        Some(Matrix { rows, cols, cells })
    }
    fn linear(&mut self) -> Option<Linear> {
        let weight = self.matrix()?;
        let bias = self.floats(weight.rows)?;
        Some(Linear { weight, bias })
    }
    fn norm(&mut self, wide: usize, least: f32) -> Option<Norm> {
        Some(Norm { scale: self.floats(wide)?, shift: self.floats(wide)?, least })
    }
}

impl Judges {
    pub(crate) fn load(job: &str, path: &Path) -> Option<Self> {
        let raw = Model::of(job).read(path)?;
        let b = &mut Bytes(&raw);
        let mut all = vec![];
        while !b.0.is_empty() {
            let core = Core::load(b)?;
            all.push(Judge { core, can: b.linear()?, need: b.linear()?, meet: b.linear()?, how: b.linear()? });
        }
        Some(Self(all))
    }

    /// Can this be answered, is each amount needed, and how does each pair
    /// combine: a+b, a-b, b-a, a*b, a/b, b/a. All are chances. `at` gives the
    /// word each amount starts at.
    pub(crate) fn read(&self, words: &[String], shapes: &[[f32; SHAPES]], at: &[usize]) -> Option<(f32, Vec<f32>, Vec<Vec<[f32; 6]>>)> {
        let n = at.len();
        let mut out = (0.0, vec![0.0; n], vec![vec![[0.0; 6]; n]; n]);
        let part = 1.0 / self.0.len() as f32;
        let likely = |x: f32| 1.0 / (1.0 + (-x).exp());
        let read: Vec<_> = std::thread::scope(|s| {
            let runs: Vec<_> = self.0.iter().map(|j| s.spawn(|| j.core.read(words, shapes))).collect();
            runs.into_iter().map(|r| r.join().ok().flatten()).collect()
        });
        for (judge, read) in self.0.iter().zip(read) {
            let (whole, h) = read?;
            out.0 += part * likely(judge.can.on(&whole)[0]);
            let row = |i: usize| &h[at[i] * whole.len()..(at[i] + 1) * whole.len()];
            for i in 0..n {
                out.1[i] += part * likely(judge.need.on(row(i))[0]);
                for j in i + 1..n {
                    let (a, b) = (row(i), row(j));
                    let mut both = [a, b].concat();
                    both.extend(a.iter().zip(b).map(|(a, b)| a * b));
                    both.extend(&whole);
                    let mut meet = judge.meet.on(&both);
                    meet.iter_mut().for_each(|x| *x = x.tanh());
                    let mut how = judge.how.on(&meet);
                    share(&mut how);
                    out.2[i][j].iter_mut().zip(how).for_each(|(o, p)| *o += part * p);
                }
            }
        }
        Some(out)
    }
}

impl Checker {
    pub(crate) fn load(job: &str, path: &Path) -> Option<Self> {
        let raw = Model::of(job).read(path)?;
        let b = &mut Bytes(&raw);
        let all = Self { core: Core::load(b)?, can: b.linear()?, place: b.linear()? };
        b.0.is_empty().then_some(all)
    }

    /// How far it leans to yes, and the first and last word of the answer in the sentence.
    /// The shapes are those of `example` in `experiments/answer_reader.py`.
    pub(crate) fn read(&self, question: &[String], title: &str, sentence: &str) -> Option<(f32, usize, usize)> {
        let (title, written) = (crate::reader::tokens(title), crate::reader::cut(sentence));
        let (q, t) = (question.len(), title.len());
        let words: Vec<String> = question.iter().cloned().chain(["|".to_owned()]).chain(title).chain([":".to_owned()]).chain(written.iter().map(|w| w.to_lowercase())).collect();
        if written.is_empty() || words.len() > 112 {
            return None;
        }
        let begin = q + t + 2;
        let shapes: Vec<[f32; SHAPES]> = words
            .iter()
            .enumerate()
            .map(|(i, w)| {
                let side = [i < q, i > q && i <= q + t, i >= begin];
                let shared = side[0] && (words[q + 1..q + 1 + t].contains(w) || words[begin..].contains(w)) || (side[1] || side[2]) && words[..q].contains(w);
                let c = w.chars().next().unwrap_or(' ');
                let big = side[2] && written[i - begin].chars().next().is_some_and(char::is_uppercase);
                [side[0], side[1], side[2], shared && c.is_alphanumeric(), c.is_ascii_digit(), crate::reader::number(w).is_some(), !c.is_alphanumeric(), big, false, false].map(|x| f32::from(u8::from(x)))
            })
            .collect();
        let (whole, h) = self.core.read(&words, &shapes)?;
        let place = self.place.on(&h[begin * whole.len()..]);
        let top = |from: usize, end: usize| (from..written.len()).max_by(|a, b| place[2 * a + end].total_cmp(&place[2 * b + end])).unwrap_or(from);
        let first = top(0, 0);
        Some((self.can.on(&whole)[0], first, top(first, 1)))
    }
}

impl Encoder {
    pub(crate) fn load(path: &Path) -> Option<Self> {
        let raw = Model::of("counting").read(path)?;
        let b = &mut Bytes(&raw);
        let core = Core::load(b)?;
        let ends = Ends {
            role: b.linear()?,
            asks: b.linear()?,
            start_from: b.linear()?,
            end_from: b.linear()?,
            start_to: b.linear()?,
            end_to: b.linear()?,
            no_item: b.linear()?,
            question: b.linear()?,
            no_question: b.linear()?,
            distance: b.matrix()?,
        };
        b.0.is_empty().then_some(Self { core, ends })
    }


    /// None when the message is longer than the encoder reads.
    pub(crate) fn read(&self, words: &[String], shapes: &[[f32; SHAPES]]) -> Option<Marks> {
        let (whole, h) = self.core.read(words, shapes)?;
        let (n, e) = (words.len(), &self.ends);
        let point = |from: &Linear, to: &Linear, end: usize| -> Vec<Vec<f32>> {
            let (from, to, wide) = (from.on(&h), to.on(&h), from.weight.rows);
            (0..n)
                .map(|i| {
                    (0..n)
                        .map(|j| {
                            let far = (j + REACH).saturating_sub(i).min(2 * REACH);
                            dot(&from[i * wide..(i + 1) * wide], &to[j * wide..(j + 1) * wide]) / 8.0 + e.distance.row(far)[end]
                        })
                        .collect()
                })
                .collect()
        };
        let shared = |mut v: Vec<f32>| {
            share(&mut v);
            v
        };
        let none = e.no_item.on(&h);
        let starts = point(&e.start_from, &e.start_to, 0).into_iter().zip(none).map(|(mut v, no)| {
            v.push(no);
            shared(v)
        });
        let question = e.question.on(&h);
        let mut from: Vec<f32> = question.iter().step_by(2).copied().collect();
        from.extend(e.no_question.on(&whole));
        Some(Marks {
            roles: e.role.on(&h).chunks_exact(e.role.weight.rows).map(|r| shared(r.to_vec())).collect(),
            starts: starts.collect(),
            ends: point(&e.end_from, &e.end_to, 1).into_iter().map(shared).collect(),
            asks: 1.0 / (1.0 + (-e.asks.on(&whole)[0]).exp()),
            question: shared(from),
            question_end: shared(question.iter().skip(1).step_by(2).copied().collect()),
        })
    }
}

impl Core {
    fn load(b: &mut Bytes) -> Option<Self> {
        let old = match b.take(4)? {
            b"CRE1" => true,
            b"CRE2" => false,
            _ => return None,
        };
        let least = if old { 1e-12 } else { 1e-5 };
        let (count, size) = (b.int()?, b.int()?);
        let size = b.take(size)?;
        let vocab: HashMap<String, u32> =
            std::str::from_utf8(size).ok()?.split('\n').zip(0..).map(|(w, i)| (w.to_owned(), i)).collect();
        let layers = b.int()?;
        let (rows, wide, words) = b.small()?;
        if rows != count || wide % HEADS != 0 {
            return None;
        }
        let (places, more, start) = (b.matrix()?, b.matrix()?, b.norm(wide, least)?);
        let kind = if old { Kind::MiniLm(more) } else { Kind::MpNet(more) };
        let layers = (0..layers)
            .map(|_| {
                Some(Layer {
                    query: b.linear()?,
                    key: b.linear()?,
                    value: b.linear()?,
                    mix: b.linear()?,
                    mixed: b.norm(wide, least)?,
                    wide: b.linear()?,
                    narrow: b.linear()?,
                    last: b.norm(wide, least)?,
                })
            })
            .collect::<Option<_>>()?;
        let shape = b.linear()?;
        Some(Self { vocab, words, places, kind, start, layers, shape })
    }

    fn mark(&self, name: &str) -> u32 {
        self.vocab.get(name).copied().unwrap_or(0)
    }

    /// "don't" is three words to the core.
    fn pieces(&self, word: &str) -> Vec<u32> {
        let mut parts: Vec<String> = vec![];
        let mut open = false;
        for c in word.chars() {
            let letter = c.is_alphanumeric() || c == '_';
            match parts.last_mut() {
                Some(last) if open && letter => last.push(c),
                _ => parts.push(c.to_string()),
            }
            open = letter;
        }
        parts.iter().flat_map(|p| self.longest(p)).take(60).collect()
    }

    /// The longest known pieces, left to right.
    fn longest(&self, word: &str) -> Vec<u32> {
        let chars: Vec<char> = word.chars().collect();
        let (mut out, mut i) = (vec![], 0);
        while i < chars.len() {
            let found = (i + 1..=chars.len()).rev().find_map(|j| {
                let part: String = chars[i..j].iter().collect();
                let key = if i > 0 { format!("##{part}") } else { part };
                self.vocab.get(&key).map(|&id| (id, j))
            });
            let Some((id, j)) = found else {
                return vec![self.mark("[UNK]")];
            };
            out.push(id);
            i = j;
        }
        out
    }

    fn run(&self, ids: &[u32], shapes: &[(usize, [f32; SHAPES])]) -> Vec<f32> {
        let wide = self.places.cols;
        let mut h = Vec::with_capacity(ids.len() * wide);
        for (i, &id) in ids.iter().enumerate() {
            let id = id as usize;
            let (scale, place) = (self.words.scales[id], self.places.row(i));
            h.extend(self.words.cells[id * wide..(id + 1) * wide].iter().zip(place).map(|(&w, p)| f32::from(w) * scale + p));
        }
        if let Kind::MiniLm(same) = &self.kind {
            h.chunks_exact_mut(wide).for_each(|h| h.iter_mut().zip(same.row(0)).for_each(|(h, k)| *h += k));
        }
        for (at, shape) in shapes {
            let more = self.shape.on(shape);
            h[at * wide..(at + 1) * wide].iter_mut().zip(more).for_each(|(h, m)| *h += m);
        }
        self.start.on(&mut h);
        let leanings = self.kind.leanings(ids.len());
        for layer in &self.layers {
            layer.on(&mut h, &leanings);
        }
        h
    }

    /// The message as a whole and each of its words. None when it is too long.
    fn read(&self, words: &[String], shapes: &[[f32; SHAPES]]) -> Option<(Vec<f32>, Vec<f32>)> {
        let (open, close) = self.kind.marks();
        let (mut ids, mut at) = (vec![self.mark(open)], vec![]);
        for (word, shape) in words.iter().zip(shapes) {
            at.push((ids.len(), *shape));
            ids.extend(self.pieces(word));
        }
        ids.push(self.mark(close));
        if words.is_empty() || ids.len() > 256 {
            return None;
        }
        let (all, wide) = (self.run(&ids, &at), self.places.cols);
        Some((all[..wide].to_vec(), at.iter().flat_map(|(i, _)| all[i * wide..(i + 1) * wide].iter().copied()).collect()))
    }
}

/// The published core alone: a sentence as one point of length 1.
pub(crate) struct Points(Core);

impl Points {
    /// A file that `setup.rs` made here. Nothing is claimed about its bytes.
    pub(crate) fn load(path: &Path) -> Option<Self> {
        let raw = std::fs::read(path).ok()?;
        let b = &mut Bytes(&raw);
        let core = Core::load(b)?;
        b.0.is_empty().then_some(Self(core))
    }

    pub(crate) fn of(&self, text: &str) -> Vec<f32> {
        let core = &self.0;
        let (open, close) = core.kind.marks();
        let mut ids = vec![core.mark(open)];
        let low = text.to_lowercase().replace(['\u{2019}', '\u{2018}'], "'");
        for word in low.split_whitespace() {
            ids.extend(core.pieces(word));
        }
        ids.truncate(127);
        ids.push(core.mark(close));
        let h = core.run(&ids, &[]);
        let wide = core.places.cols;
        let mut sum = vec![0f32; wide];
        h.chunks_exact(wide).for_each(|r| sum.iter_mut().zip(r).for_each(|(s, x)| *s += x));
        let size = sum.iter().map(|x| x * x).sum::<f32>().sqrt().max(1e-9);
        sum.iter_mut().for_each(|x| *x /= size);
        sum
    }
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn distances_match_training() {
        // From `buckets(40)` in `experiments/story_second.py`.
        let row: Vec<_> = [0, 1, 7, 8, 11, 12, 16, 22, 23, 31, 32, 39].iter().map(|&j| distance(0, j)).collect();
        assert_eq!(row, [0, 17, 23, 24, 24, 25, 26, 26, 27, 27, 28, 28]);
        assert_eq!((distance(5, 5), distance(9, 1), distance(39, 0)), (0, 8, row[11] - 16));
    }

    #[test]
    fn wider_instructions_change_nothing() {
        let cells: Vec<f32> = (0..35 * 7).map(|i| ((i * 37 % 101) as f32 - 50.0) / 13.0).collect();
        let line = Linear { weight: Matrix { rows: 7, cols: 35, cells: cells.clone() }, bias: vec![0.3; 7] };
        let mut plain = vec![0.0; 7 * 7];
        line.fill(&cells, &mut plain);
        assert_eq!(line.on(&cells), plain);
    }
}
