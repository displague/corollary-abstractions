//! Equivariant report scope probe. Scores are hypotheses only.
const WIDTH: usize = 512;
const HIDDEN: usize = 8;
const SIZE: usize = WIDTH * HIDDEN + HIDDEN * 2 + 1;
const HEAD: usize = WIDTH * HIDDEN;
const C: usize = HEAD + HIDDEN;
const VERSION: &str = "corollary.report-scope/1";
type Row = Vec<(usize, f64)>;

#[derive(Clone)]
pub struct Features {
    left: Row,
    right: Row,
}
fn encode(text: &str) -> Option<Row> {
    if text.len() > 4096 {
        return None;
    }
    let mut x = [0.; WIDTH];
    for w in text
        .split(|c: char| !c.is_alphabetic())
        .filter(|s| !s.is_empty())
    {
        let lower = w.to_lowercase();
        let mut put = |key: &[u8], scale: f64| {
            let h = key
                .iter()
                .fold(2166136261u32, |a, &v| (a ^ v as u32).wrapping_mul(16777619));
            x[h as usize % WIDTH] += if h >> 31 == 0 { scale } else { -scale };
        };
        put(lower.as_bytes(), 1.);
        let bounded = format!("^{lower}$");
        for gram in bounded.as_bytes().windows(4) {
            put(gram, 0.35)
        }
    }
    let norm = x.iter().map(|v| v * v).sum::<f64>().sqrt();
    (norm > 0.).then(|| {
        x.into_iter()
            .enumerate()
            .filter(|(_, v)| *v != 0.)
            .map(|(i, v)| (i, v / norm))
            .collect()
    })
}
impl Features {
    pub fn pair(first: &str, second: &str) -> Option<Self> {
        Some(Self {
            left: encode(first)?,
            right: encode(second)?,
        })
    }
    pub fn reverse(&self) -> Self {
        Self {
            left: self.right.clone(),
            right: self.left.clone(),
        }
    }
    pub fn similarity(&self, other: &Self) -> f64 {
        let sim = |x: &Row, y: &Row| {
            x.iter()
                .map(|&(i, v)| {
                    y.binary_search_by_key(&i, |p| p.0)
                        .map_or(0., |j| y[j].1 * v)
                })
                .sum::<f64>()
        };
        (sim(&self.left, &other.left) + sim(&self.right, &other.right)) / 2.
    }
}

fn softmax(m: f64, c: f64) -> [f64; 3] {
    let top = m.abs().max(c);
    let p = [m, -m, c].map(|v| (v - top).exp());
    let z = p.iter().sum::<f64>();
    p.map(|v| v / z)
}
fn dot(row: &Row, w: &[f64]) -> f64 {
    row.iter().map(|&(i, v)| w[i] * v).sum()
}
fn add(row: &Row, w: &mut [f64], scale: f64) {
    for &(i, v) in row {
        w[i] += scale * v;
    }
}
/// One score for the contrast and one for unresolved reports.
/// Swapping the two texts exchanges A and B but preserves C.
pub struct Reader {
    weights: Vec<f64>,
}
impl Reader {
    fn hidden(&self, row: &Row) -> [f64; HIDDEN] {
        std::array::from_fn(|i| dot(row, &self.weights[i * WIDTH..]).tanh())
    }
    fn output(&self, a: [f64; HIDDEN], b: [f64; HIDDEN]) -> [f64; 3] {
        let mut m = 0.;
        let mut c = self.weights[SIZE - 1];
        for i in 0..HIDDEN {
            m += self.weights[HEAD + i] * (a[i] - b[i]);
            c += self.weights[C + i] * (a[i] + b[i]);
        }
        softmax(m, c)
    }
    /// Uncalibrated softmax over first, second, both still live.
    pub fn scores(&self, x: &Features) -> [f64; 3] {
        self.output(self.hidden(&x.left), self.hidden(&x.right))
    }
    pub fn checkpoint(&self) -> String {
        let mut out = format!("{VERSION}\n");
        for x in &self.weights {
            out.push_str(&format!("{:016x}\n", x.to_bits()))
        }
        out
    }
    pub fn load(data: &str) -> Option<Self> {
        if data.len() > SIZE * 18 + 64 {
            return None;
        }
        let mut lines = data.lines();
        if lines.next()? != VERSION {
            return None;
        }
        let weights = lines
            .map(|s| {
                if s.len() != 16 || !s.bytes().all(|b| b.is_ascii_hexdigit()) {
                    return None;
                }
                let v = f64::from_bits(u64::from_str_radix(s, 16).ok()?);
                (v.is_finite() && v.abs() <= 32.).then_some(v)
            })
            .collect::<Option<Vec<_>>>()?;
        (weights.len() == SIZE).then_some(Self { weights })
    }
}
/// Linear control over the same features, without the hidden units.
pub struct Linear {
    w: Vec<f64>,
}
impl Linear {
    pub fn scores(&self, x: &Features) -> [f64; 3] {
        softmax(
            dot(&x.left, &self.w) - dot(&x.right, &self.w),
            dot(&x.left, &self.w[WIDTH..]) + dot(&x.right, &self.w[WIDTH..]) + self.w[2 * WIDTH],
        )
    }
}
/// Deterministic single-example cross entropy updates.
pub fn fit(
    data: &[(Features, usize)],
    mut seed: u64,
    shuffle_labels: bool,
) -> Option<(Reader, Linear)> {
    if data.is_empty() || data.iter().any(|(_, y)| *y > 2) {
        return None;
    }
    let mut draw = || {
        seed = seed
            .wrapping_mul(6364136223846793005)
            .wrapping_add(1442695040888963407);
        (seed >> 32) as usize
    };
    let mut neural = Reader {
        weights: (0..SIZE)
            .map(|_| ((draw() as f64) / 4294967296. - 0.5) * 0.3)
            .collect(),
    };
    let mut linear = Linear {
        w: vec![0.; 2 * WIDTH + 1],
    };
    let mut order: Vec<_> = (0..data.len()).collect();
    let mut labels = data.iter().map(|p| p.1).collect::<Vec<_>>();
    for k in (1..labels.len()).rev() {
        let j = draw() % (k + 1);
        if shuffle_labels {
            labels.swap(k, j)
        }
    }
    for _ in 0..45 {
        for k in (1..order.len()).rev() {
            order.swap(k, draw() % (k + 1))
        }
        for &k in &order {
            let x = &data[k].0;
            let gradient = |mut p: [f64; 3]| {
                p[labels[k]] -= 1.;
                ((p[1] - p[0]) * 0.065, -p[2] * 0.065)
            };
            let (m, c) = gradient(linear.scores(x));
            add(&x.left, &mut linear.w, m);
            add(&x.right, &mut linear.w, -m);
            add(&x.left, &mut linear.w[WIDTH..], c);
            add(&x.right, &mut linear.w[WIDTH..], c);
            linear.w[2 * WIDTH] += c;
            let a = neural.hidden(&x.left);
            let b = neural.hidden(&x.right);
            let (m, c) = gradient(neural.output(a, b));
            let w = &mut neural.weights;
            for i in 0..HIDDEN {
                let u = m * w[HEAD + i];
                let v = c * w[C + i];
                add(&x.left, &mut w[i * WIDTH..], (u + v) * (1. - a[i] * a[i]));
                add(&x.right, &mut w[i * WIDTH..], (-u + v) * (1. - b[i] * b[i]));
                w[HEAD + i] += m * (a[i] - b[i]);
                w[C + i] += c * (a[i] + b[i]);
            }
            w[SIZE - 1] += c;
        }
    }
    Some((neural, linear))
}
#[cfg(test)]
mod tests {
    use super::*;
    #[test]
    fn exact_reversal_and_replay() {
        let x = Features::pair("a firm claim", "a disputed claim").unwrap();
        let y = x.reverse();
        let data = [(x.clone(), 0), (y.clone(), 1)];
        let (r, l) = fit(&data, 11, false).unwrap();
        for (p, q) in [(r.scores(&x), r.scores(&y)), (l.scores(&x), l.scores(&y))] {
            assert_eq!(p, [q[1], q[0], q[2]]);
            assert!(p[0] > p[1]);
        }
        let ck = r.checkpoint();
        assert_eq!(Reader::load(&ck).unwrap().scores(&x), r.scores(&x));
        assert!(Reader::load(&ck[..ck.len() - 8]).is_none());
        assert!(Reader::load(&ck.replacen(VERSION, "wrong", 1)).is_none());
        assert!(Reader::load(&(ck + "ffffffffffffffff\n")).is_none());
    }
    #[test]
    fn ties_reveal_nothing_and_bad_input_declines() {
        let x = Features::pair("A B", "B A").unwrap();
        let (r, _) = fit(&[(x.clone(), 2)], 23, false).unwrap();
        let p = r.scores(&x);
        assert!((p[0] - p[1]).abs() < 1e-10);
        assert!(Features::pair("42", "??").is_none());
        assert!(Features::pair("ok", &"x".repeat(4097)).is_none());
        assert!(fit(&[(x, 3)], 1, true).is_none());
    }
}

impl Linear {
    pub fn checkpoint(&self) -> String {
        let mut out = String::from("corollary.report-linear/1\n");
        for x in &self.w {
            out.push_str(&format!("{:016x}\n", x.to_bits()))
        }
        out
    }
    pub fn load(data: &str) -> Option<Self> {
        if data.len() > (2 * WIDTH + 1) * 18 + 64 {
            return None;
        }
        let mut lines = data.lines();
        if lines.next()? != "corollary.report-linear/1" {
            return None;
        }
        let w = lines
            .map(|s| {
                if s.len() != 16 || !s.bytes().all(|b| b.is_ascii_hexdigit()) {
                    return None;
                }
                let v = f64::from_bits(u64::from_str_radix(s, 16).ok()?);
                (v.is_finite() && v.abs() <= 32.).then_some(v)
            })
            .collect::<Option<Vec<_>>>()?;
        (w.len() == 2 * WIDTH + 1).then_some(Self { w })
    }
}
