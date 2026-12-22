//! ADR 0093. Frozen external participant GRUs only. Python owns the vote and evidence.
//! The bridge packs both recurrent matrices in input-major order once at binding.

const T: usize = 40;
const H: usize = 32;
const G: usize = 3 * H;
const VOCAB: usize = 155;
const MASK: f32 = -1e4;

#[repr(C)]
struct Direction {
    input: [[f32; G]; 40],
    hidden: [[f32; G]; H],
    bi: [f32; G],
    bh: [f32; G],
}

#[repr(C)]
pub struct Model {
    words: [[f32; 24]; VOCAB],
    gru: [Direction; 2],
    gate: [f32; 64],
    bias: f32,
    roles: [[f32; 64]; 6],
    offsets: [f32; 6],
}

#[repr(C)]
pub struct Input {
    // Token ID, capitalization and 15 WordNet domain flags.
    rows: [[u8; 17]; T],
}

#[repr(C)]
pub struct Scores {
    status: i32,
    // Gate followed by six addresses per position, including masked padding.
    logits: [[f32; 1 + 6 * T]; 3],
}

impl Input {
    fn valid(&self) -> bool {
        let n = self.rows.iter().position(|r| r[0] == 0).unwrap_or(T);
        self.rows[..n].iter().filter(|r| r[0] == 2).count() == 1
            && self.rows[..n]
                .iter()
                .all(|r| (r[0] as usize) < VOCAB && r[1..].iter().all(|&v| v <= 1))
            && self.rows[n..].iter().all(|r| *r == [0; 17])
    }
}

fn project<const N: usize>(weights: &[[f32; G]; N], x: &[f32; N], bias: &[f32; G]) -> [f32; G] {
    let mut y = [0.; G];
    for (row, &a) in weights.iter().zip(x) {
        for (out, b) in y.iter_mut().zip(row) {
            *out += a * b;
        }
    }
    for (v, b) in y.iter_mut().zip(bias) {
        *v += b;
    }
    y
}

fn sigmoid(x: f32) -> f32 {
    1. / (1. + (-x).exp())
}

impl Direction {
    fn run(&self, data: &[[f32; 40]; T], hidden: &mut [[f32; 64]; T], reverse: bool) {
        let start = if reverse { H } else { 0 };
        let mut state = [0.; H];
        // Biases advance the backward state even at all-zero padded positions.
        for t in 0..T {
            let p = if reverse { T - 1 - t } else { t };
            let x = project(&self.input, &data[p], &self.bi);
            let h = project(&self.hidden, &state, &self.bh);
            for i in 0..H {
                let reset = sigmoid(x[i] + h[i]);
                let update = sigmoid(x[H + i] + h[H + i]);
                let candidate = (x[2 * H + i] + reset * h[2 * H + i]).tanh();
                state[i] = (state[i] - candidate) * update + candidate;
            }
            hidden[p][start..start + H].copy_from_slice(&state);
        }
    }
}

fn dot(w: &[f32; 64], x: &[f32; 64]) -> f32 {
    w.iter().zip(x).map(|(a, b)| a * b).sum()
}

impl Model {
    fn valid(&self) -> bool {
        // The binding pins the exact parameter bytes. Also reject malformed
        // foreign inputs, including nonfinite values in unused embedding rows.
        self.words
            .iter()
            .flatten()
            .chain(&self.gate)
            .chain([&self.bias])
            .chain(self.roles.iter().flatten())
            .chain(&self.offsets)
            .all(|x| x.abs() <= 64.)
            && self.gru.iter().all(|d| {
                d.input
                    .iter()
                    .flatten()
                    .chain(d.hidden.iter().flatten())
                    .chain(&d.bi)
                    .chain(&d.bh)
                    .all(|x| x.abs() <= 64.)
            })
    }

    fn forward(&self, input: &Input, logits: &mut [f32; 1 + 6 * T]) {
        let mut data = [[0.; 40]; T];
        for (x, row) in data.iter_mut().zip(&input.rows) {
            x[..24].copy_from_slice(&self.words[row[0] as usize]);
            for (v, &flag) in x[24..].iter_mut().zip(&row[1..]) {
                *v = f32::from(flag);
            }
        }
        let mut hidden = [[0.; 64]; T];
        self.gru[0].run(&data, &mut hidden, false);
        self.gru[1].run(&data, &mut hidden, true);
        let mut pooled = [MASK; 64];
        for (i, h) in hidden.iter().enumerate() {
            if input.rows[i][0] == 0 {
                break;
            }
            for (p, &v) in pooled.iter_mut().zip(h) {
                *p = p.max(v);
            }
            for j in 0..6 {
                logits[1 + i * 6 + j] = dot(&self.roles[j], h) + self.offsets[j];
            }
        }
        logits[0] = dot(&self.gate, &pooled) + self.bias;
    }
}

/// Non-null inputs must be complete, aligned immutable C-layout buffers
/// for the duration of this call. Discard all scores on nonzero status.
// SAFETY: This crate owns the versioned symbol. No borrowed data escapes.
#[unsafe(no_mangle)]
pub extern "C" fn corollary_participants_v1(
    models: Option<&[Model; 3]>,
    input: Option<&Input>,
) -> Scores {
    let mut result = Scores {
        status: 1,
        logits: [[MASK; 1 + 6 * T]; 3],
    };
    if let (Some(models), Some(input)) = (models, input)
        && input.valid()
        && models.iter().all(Model::valid)
    {
        for (m, row) in models.iter().zip(&mut result.logits) {
            m.forward(input, row);
        }
        result.status = 0;
    }
    result
}

#[cfg(test)]
mod tests {
    use super::*;

    static MODELS: [Model; 3] = {
        let mut m = [const {
            Model {
                words: [[0.; 24]; VOCAB],
                gru: [const {
                    Direction {
                        input: [[0.; G]; 40],
                        hidden: [[0.; G]; H],
                        bi: [0.; G],
                        bh: [0.; G],
                    }
                }; 2],
                gate: [0.; 64],
                bias: 0.,
                roles: [[0.; 64]; 6],
                offsets: [0.; 6],
            }
        }; 3];
        m[0].gru[1].bh[2 * H] = 2.;
        m[0].gate[H] = 1.;
        m[1].offsets[5] = 7.;
        m[2].bias = -1.;
        m
    };

    #[test]
    fn layout_mask_and_reverse_bias() {
        assert_eq!(size_of::<Model>(), 18383 * 4);
        assert_eq!(size_of::<Input>(), 680);
        assert_eq!(size_of::<Scores>(), 2896);
        let mut input = Input { rows: [[0; 17]; T] };
        input.rows[0][0] = 2;
        let s = corollary_participants_v1(Some(&MODELS), Some(&input));
        assert_eq!(s.status, 0);
        assert!((s.logits[0][0] - 1_f32.tanh()).abs() < 1e-6);
        assert_eq!(s.logits[1][6], 7.);
        assert_eq!(s.logits[1][7], MASK);
        assert_eq!(s.logits[2][0], -1.);
    }

    #[test]
    fn invalid_inputs() {
        let mut input = Input { rows: [[0; 17]; T] };
        let reject =
            |x: &Input| assert_eq!(corollary_participants_v1(Some(&MODELS), Some(x)).status, 1);
        reject(&input);
        input.rows[0][0] = 2;
        assert_eq!(corollary_participants_v1(None, Some(&input)).status, 1);
        assert_eq!(corollary_participants_v1(Some(&MODELS), None).status, 1);
        for bad in [2, 155, 255] {
            input.rows[1][0] = bad;
            reject(&input);
        }
        input.rows[1][0] = 0;
        input.rows[2][0] = 1;
        reject(&input);
        input.rows[1][0] = 1;
        input.rows[2][16] = 2;
        reject(&input);
    }
}
