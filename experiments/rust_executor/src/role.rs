//! Batch-one linked role_reader.Reader. Consume the same prepared features
//! as the Torch kernel. No text, literal values, executable plans or votes.

const WIDTH: usize = 128;
const ROWS: usize = 1239; // Pinned third roster, including pad and unknown.
const SLOTS: usize = 10;
const H: usize = 32;
const STATE: usize = 40;
const MISSING: usize = 4 * SLOTS * SLOTS;

// The Python snapshot moves output channels to the contiguous dimension.
// Each product advances all outputs in the original channel/tap order.
#[repr(C)]
struct Conv<const I: usize> {
    weights: [[[f32; H]; 5]; I],
    bias: [f32; H],
}

#[repr(C)]
struct Linear<const I: usize, const O: usize> {
    weights: [[f32; O]; I],
    bias: [f32; O],
}

#[repr(C)]
pub struct Weights {
    rows: u32,
    embedding: [[f32; 16]; ROWS],
    local: Conv<28>,
    context: Conv<H>,
    anchor: Linear<64, H>,
    request: Linear<64, STATE>,
    left: Linear<H, STATE>,
    right: Linear<H, STATE>,
    order: Linear<1, STATE>,
    head: Linear<STATE, 4>,
    missing: Linear<STATE, 1>,
}

#[repr(C)]
pub struct Input {
    length: u32,
    start: u32,
    count: u32,
    ids: [i64; WIDTH],
    features: [[f32; 12]; WIDTH],
    positions: [i64; SLOTS],
    edges: [[f32; WIDTH]; SLOTS],
}

type Scores = [f32; MISSING + 1];

impl Input {
    fn valid(&self, rows: usize) -> bool {
        let n = self.length as usize;
        let k = self.count as usize;
        let start = self.start as usize;
        if !(3..=ROWS).contains(&rows)
            || !(2..=SLOTS).contains(&k)
            || !(k..=WIDTH).contains(&n)
            || start >= n
            || self.ids[n..].iter().any(|&v| v != 0)
            || self.positions[k..].iter().any(|&v| v != -1)
            || self.features[n..].iter().flatten().any(|&v| v != 0.)
            || self.edges[k..].iter().flatten().any(|&v| v != 0.)
        {
            return false;
        }
        let mut positions = self.positions[..k].iter();
        for (i, &id) in self.ids[..n].iter().enumerate() {
            let f = &self.features[i];
            if !(1..rows as i64).contains(&id)
                || (id == 2 && positions.next().copied() != Some(i as i64))
                || f.iter().any(|&x| !(0.0..=1.0).contains(&x))
                || f[2] != u8::from(i >= start) as f32
                || f[3] != u8::from(id == 2) as f32
                || f[6] != u8::from(i == start) as f32
                || f[7] != u8::from(i + 1 == n) as f32
            {
                return false;
            }
        }
        positions.next().is_none()
            && self.edges[..k].iter().all(|row| {
                row[..n].iter().all(|x| (0.0..=1.0).contains(x))
                    && row[n..].iter().all(|&v| v == 0.)
            })
    }
}

fn bounded(v: &f32) -> bool {
    v.abs() <= 64.
}

fn add<const N: usize>(sum: &mut [f32; N], x: f32, weights: &[f32; N]) {
    for (v, w) in sum.iter_mut().zip(weights) {
        *v += x * w;
    }
}

impl<const I: usize> Conv<I> {
    fn run<const D: usize>(
        &self,
        input: &[[f32; I]],
        residual: Option<&[[f32; H]]>,
    ) -> Option<[[f32; H]; WIDTH]> {
        if !self
            .weights
            .iter()
            .flatten()
            .flatten()
            .chain(&self.bias)
            .all(bounded)
        {
            return None;
        }
        let mut out = [[0.; H]; WIDTH];
        for (i, row) in out[..input.len()].iter_mut().enumerate() {
            let taps: [_; 5] = std::array::from_fn(|k| {
                input
                    .get((i + k * D).wrapping_sub(2 * D))
                    .unwrap_or(&[0.; I])
            });
            let mut sum = [0.; H];
            for (channel, kernel) in self.weights.iter().enumerate() {
                for (src, weights) in taps.iter().zip(kernel) {
                    add(&mut sum, src[channel], weights);
                }
            }
            for j in 0..H {
                let v = sum[j] + self.bias[j];
                row[j] = (v + residual.map_or(0., |r| r[i][j])).max(0.);
            }
        }
        Some(out)
    }
}

impl<const I: usize, const O: usize> Linear<I, O> {
    fn valid(&self) -> bool {
        self.weights.iter().flatten().chain(&self.bias).all(bounded)
    }

    fn run(&self, x: &[f32; I]) -> [f32; O] {
        let mut sum = [0.; O];
        for (&value, row) in x.iter().zip(&self.weights) {
            add(&mut sum, value, row);
        }
        std::array::from_fn(|i| sum[i] + self.bias[i])
    }
}

fn forward(w: &Weights, x: &Input) -> Option<Scores> {
    if !w.anchor.valid()
        || !w.request.valid()
        || !w.left.valid()
        || !w.right.valid()
        || !w.order.valid()
        || !w.head.valid()
        || !w.missing.valid()
    {
        return None;
    }
    let n = x.length as usize;
    let k = x.count as usize;
    let mut tokens = [[0.; 28]; WIDTH];
    for (i, row) in tokens[..n].iter_mut().enumerate() {
        let word = &w.embedding[x.ids[i] as usize];
        if !word.iter().all(bounded) {
            return None;
        }
        row[..16].copy_from_slice(word);
        row[16..].copy_from_slice(&x.features[i]);
    }
    let local = w.local.run::<1>(&tokens[..n], None)?;
    let hidden = w.context.run::<2>(&local[..n], Some(&local[..n]))?;
    let mut pooled = [0f32; 2 * H];
    for (i, h) in hidden[..n].iter().enumerate() {
        let offset = if i < x.start as usize { 0 } else { H };
        for (v, &y) in pooled[offset..].iter_mut().zip(h) {
            *v = v.max(y);
        }
    }
    let query = w.request.run(&pooled);
    let mut left = [[0.; STATE]; SLOTS];
    let mut right = [[0.; STATE]; SLOTS];
    for i in 0..k {
        let mut linked = [0.; H];
        for (&edge, h) in x.edges[i].iter().zip(&hidden[..n]) {
            if edge != 0. {
                add(&mut linked, edge, h);
            }
        }
        let mut pair = [0.; 2 * H];
        pair[..H].copy_from_slice(&hidden[x.positions[i] as usize]);
        pair[H..].copy_from_slice(&linked);
        let context = w.anchor.run(&pair).map(|y| y.max(0.));
        left[i] = w.left.run(&context);
        right[i] = w.right.run(&context);
    }
    let order = [w.order.bias, w.order.run(&[1.])];
    let mut scores = [f32::NEG_INFINITY; MISSING + 1];
    let mut maxima = [0f32; STATE];
    for (i, a) in left[..k].iter().enumerate() {
        for (j, b) in right[..k].iter().enumerate() {
            if i == j {
                continue;
            }
            let direction = &order[usize::from(i < j)];
            let state = std::array::from_fn(|t| {
                let v = (query[t] + a[t] + b[t] + direction[t]).max(0.);
                // ReLU commutes with maximum over nonempty distinct pairs.
                maxima[t] = maxima[t].max(v);
                v
            });
            for (op, y) in w.head.run(&state).into_iter().enumerate() {
                if i < j || op == 1 || op == 3 {
                    scores[(op * SLOTS + i) * SLOTS + j] = y;
                }
            }
        }
    }
    scores[MISSING] = w.missing.run(&maxima)[0];
    Some(scores)
}

fn infer(weights: &[Weights; 3], x: &Input) -> Option<[Scores; 3]> {
    let rows = weights[0].rows;
    if !x.valid(rows as usize) || weights.iter().any(|w| w.rows != rows) {
        return None;
    }
    Some([
        forward(&weights[0], x)?,
        forward(&weights[1], x)?,
        forward(&weights[2], x)?,
    ])
}

/// The caller supplies complete, aligned, immutable inputs and an exclusive
/// output for the duration of the call. Nonzero status invalidates all rows.
// SAFETY: Unique versioned symbol with fixed C-layout buffers.
#[unsafe(no_mangle)]
pub extern "C" fn corollary_role_v1(
    weights: Option<&[Weights; 3]>,
    input: Option<&Input>,
    output: Option<&mut [Scores; 3]>,
) -> i32 {
    let Some(out) = output else { return 1 };
    if let Some(scores) = weights.zip(input).and_then(|(w, x)| infer(w, x)) {
        *out = scores;
        return 0;
    }
    out.fill([f32::NEG_INFINITY; MISSING + 1]);
    1
}

#[cfg(test)]
mod tests {
    use super::{corollary_role_v1 as run, *};

    fn conv<const I: usize>() -> Conv<I> {
        Conv {
            weights: [[[0.; H]; 5]; I],
            bias: [0.; H],
        }
    }

    fn linear<const I: usize, const O: usize>() -> Linear<I, O> {
        Linear {
            weights: [[0.; O]; I],
            bias: [0.; O],
        }
    }

    fn setup() -> (Vec<Weights>, Input) {
        let mut models = Vec::with_capacity(3);
        for voter in 0..3 {
            let mut w = Weights {
                rows: 3,
                embedding: [[0.; 16]; ROWS],
                local: conv(),
                context: conv(),
                anchor: linear(),
                request: linear(),
                left: linear(),
                right: linear(),
                order: linear(),
                head: linear(),
                missing: linear(),
            };
            w.embedding[2][0] = 1.;
            w.local.weights[0][0][0] = 2.;
            w.context.weights[0][0][0] = 3.;
            w.anchor.weights[0][0] = 1.;
            w.anchor.weights[H][0] = 1.;
            w.request.weights[0][0] = 1.;
            w.request.weights[H][0] = 2.;
            w.left.weights[0][0] = 2.;
            w.right.weights[0][0] = 3.;
            w.order.weights[0][0] = 4.;
            w.head.weights[0] = [1., 2., 3., 4.];
            w.head.bias = [voter as f32; 4];
            w.missing.weights[0][0] = -1.;
            models.push(w);
        }
        let mut x = Input {
            length: 7,
            start: 4,
            count: 2,
            ids: [0; WIDTH],
            features: [[0.; 12]; WIDTH],
            positions: [-1; SLOTS],
            edges: [[0.; WIDTH]; SLOTS],
        };
        x.ids[..7].copy_from_slice(&[2, 1, 1, 1, 1, 1, 2]);
        x.positions[..2].copy_from_slice(&[0, 6]);
        x.features[0][3] = 1.;
        x.features[6][3] = 1.;
        x.features[4][6] = 1.;
        x.features[6][7] = 1.;
        for row in &mut x.features[4..7] {
            row[2] = 1.;
        }
        x.edges[0][2] = 0.25;
        x.edges[1][6] = 0.5;
        (models, x)
    }

    #[test]
    fn planted_shift_dilation_fractional_edges_order_and_missing() {
        assert_eq!(size_of::<[Weights; 3]>(), 445128);
        assert_eq!(size_of::<Input>(), 12384);
        let (models, x) = setup();
        let mut result = [[0.; MISSING + 1]; 3];
        assert_eq!(run(models.first_chunk(), Some(&x), Some(&mut result)), 0);
        // h[2] = 2 from the residual and h[6] = 6 after dilation.
        // The pooled request is 2 + 2*6 = 14. Anchors are 0.5 and 9.
        // Forward 14+1+27+4 = 46, reverse 14+18+1.5 = 33.5.
        // The illegal self-pair at slot 1 would have raised the maximum to 59.
        for (voter, got) in result.into_iter().enumerate() {
            let mut expected = [f32::NEG_INFINITY; MISSING + 1];
            for op in 0..4 {
                expected[100 * op + 1] = 46. * (op + 1) as f32 + voter as f32;
                if op == 1 || op == 3 {
                    expected[100 * op + 10] = 33.5 * (op + 1) as f32 + voter as f32;
                }
            }
            expected[MISSING] = -46.;
            assert_eq!(got, expected);
        }
    }

    #[test]
    fn malformed_buffers_invalidate_all_voters() {
        let (mut models, mut x) = setup();
        let w = models.first_chunk_mut().unwrap();
        let mut out = [[0.; MISSING + 1]; 3];
        assert_ne!(run(None, Some(&x), Some(&mut out)), 0);
        assert_ne!(run(Some(w), None, Some(&mut out)), 0);
        assert_ne!(run(Some(w), Some(&x), None), 0);
        for bad in [0, 1, 8, 11, u32::MAX] {
            x.count = bad;
            assert!(!x.valid(3));
        }
        x.count = 2;
        x.length = u32::MAX;
        assert!(!x.valid(3));
        x.length = 7;
        for bad in [-1, 0, 3, i64::MAX] {
            x.ids[2] = bad;
            assert!(!x.valid(3));
        }
        x.ids[2] = 1;
        x.positions[1] = 0;
        assert!(!x.valid(3));
        x.positions[1] = 6;
        for (i, j, value) in [(2, 0, 1.), (0, 7, 1.), (1, 2, -0.1), (1, 2, f32::NAN)] {
            x.edges[i][j] = value;
            assert!(!x.valid(3));
            x.edges[i][j] = 0.;
        }
        x.features[6][11] = f32::INFINITY;
        assert!(!x.valid(3));
        x.features[6][11] = 0.;
        w[2].rows = 4;
        assert!(infer(w, &x).is_none());
        w[2].rows = 3;
        assert_eq!(run(Some(w), Some(&x), Some(&mut out)), 0);
        w[2].context.bias[1] = f32::NAN;
        assert_ne!(run(Some(w), Some(&x), Some(&mut out)), 0);
        assert!(out.iter().flatten().all(|&v| v == f32::NEG_INFINITY));
    }
}
