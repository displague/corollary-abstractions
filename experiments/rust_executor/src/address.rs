//! CPU inference for one frozen train_addresses.Reader, consuming encode_one.
//! Predict identical legal programs and masks, absolute errors below 1e-4 on
//! finite logits, and a median below 150 µs on one prepared 16-token request.
//! Text, decoding and the signed arithmetic stay outside this kernel.

const WIDTH: usize = 128;
const SLOTS: usize = 10;
const VOCAB: usize = 231;
const NUM: u32 = 2;
const CHANNELS: usize = 32;
const HIDDEN: usize = 40;
const OPS: usize = 4;

#[repr(C)]
struct Kernel<const C: usize> {
    weight: [[[f32; 5]; C]; CHANNELS],
    bias: [f32; CHANNELS],
}

#[repr(C)]
struct Linear<const I: usize, const O: usize> {
    weight: [[f32; I]; O],
    bias: [f32; O],
}

/// Contiguous f32 tensors in Reader.parameters() order. All layers are
/// output-major, with convolution taps contiguous inside each input channel.
#[repr(C)]
pub struct AddressWeights {
    embed: [[f32; 16]; VOCAB],
    local: Kernel<26>,
    context: Kernel<CHANNELS>,
    question: Linear<64, HIDDEN>,
    left: Linear<CHANNELS, HIDDEN>,
    right: Linear<CHANNELS, HIDDEN>,
    relations: Linear<5, HIDDEN>,
    head: Linear<HIDDEN, OPS>,
}

#[repr(C)]
pub struct AddressInputs {
    pub ids: [u32; WIDTH],
    pub features: [[f32; 10]; WIDTH],
    pub pos: [i32; SLOTS],
    pub links: [[u32; 2]; SLOTS],
}

/// Axes are operation, left mention, right mention. Illegal logits are -inf.
#[repr(C)]
pub struct AddressScores {
    pub status: i32,
    pub scores: [[[f32; SLOTS]; SLOTS]; OPS],
}

const _: () = assert!(size_of::<AddressWeights>() == 18_684 * size_of::<f32>());

impl AddressInputs {
    // A nonzero link is the first position (one-based) of the neighboring
    // lexical token. Distinct spellings can share the unknown vocabulary ID.
    fn valid_link(&self, neighbor: Option<usize>, link: u32) -> bool {
        let Some(i) = neighbor.filter(|&i| i < WIDTH && !matches!(self.ids[i], 0 | NUM)) else {
            return link == 0;
        };
        let Some(first) = link.checked_sub(1).map(|p| p as usize) else {
            return false;
        };
        let id = self.ids[i];
        first <= i && self.ids[first] == id && (id == 1 || !self.ids[..first].contains(&id))
    }

    fn shape(&self) -> Option<(usize, usize, usize)> {
        let n = self.ids.iter().position(|&id| id == 0).unwrap_or(WIDTH);
        let mut slots = 0;
        let mut boundary = n;
        for (i, (&id, row)) in self.ids.iter().zip(&self.features).enumerate() {
            if i >= n {
                if id != 0 || *row != [0.; 10] {
                    return None;
                }
                continue;
            }
            if id as usize >= VOCAB
                || row[0] != i as f32 / n as f32
                || row[1] != (n - i) as f32 / WIDTH as f32
                || row[2..8].iter().any(|&x| x != 0. && x != 1.)
                || row[3] != f32::from(id == NUM)
                || row[8..].iter().any(|x| !(0.0..=1.0).contains(x))
            {
                return None;
            }
            if row[2] == 1. {
                boundary = boundary.min(i);
            } else if i >= boundary {
                return None;
            }
            if (i >= boundary || row[6] == 0.) && row[8..] != [0., 0.] {
                return None;
            }
            if id == NUM {
                if slots == SLOTS
                    || self.pos[slots] != i as i32
                    || row[4..] != [0.; 6]
                    || !self.valid_link(i.checked_sub(1), self.links[slots][0])
                    || !self.valid_link(Some(i + 1), self.links[slots][1])
                {
                    return None;
                }
                slots += 1;
            }
        }
        (boundary < n
            && slots >= 2
            && self.pos[slots..].iter().all(|&p| p == -1)
            && self.links[slots..].iter().all(|&a| a == [0; 2]))
        .then_some((n, slots, boundary))
    }
}

// The two convolutions have radii two and four. Keep zero borders on both
// inputs and never propagate a padded position's bias into the next layer.
const BORDER: usize = 4;
const TILE: usize = 16;
type Plane = [f32; WIDTH + 2 * BORDER];
type Map = [Plane; CHANNELS];
const _: () = assert!(WIDTH.is_multiple_of(TILE));

impl<const C: usize> Kernel<C> {
    fn finite(&self) -> bool {
        self.weight
            .iter()
            .flatten()
            .flatten()
            .chain(&self.bias)
            .all(|x| x.is_finite())
    }

    fn convolve<const STEP: usize>(
        &self,
        x: &[Plane; C],
        n: usize,
        skip: Option<&Map>,
    ) -> Option<Map> {
        const { assert!(STEP == 1 || STEP == 2) };
        let mut out = [[0.; WIDTH + 2 * BORDER]; CHANNELS];
        for (o, channel) in out.iter_mut().enumerate() {
            for start in (0..n).step_by(TILE) {
                // Each lane accumulates one time position in kernel order.
                let mut sums = [0.; TILE];
                for (input, kernel) in x.iter().zip(&self.weight[o]) {
                    for (tap, &w) in kernel.iter().enumerate() {
                        let offset = start + BORDER - 2 * STEP + tap * STEP;
                        for (sum, &a) in sums.iter_mut().zip(&input[offset..offset + TILE]) {
                            *sum += w * a;
                        }
                    }
                }
                for (j, sum) in sums.into_iter().take(n - start).enumerate() {
                    let t = start + BORDER + j;
                    let value = sum + self.bias[o] + skip.map_or(0., |h| h[o][t]);
                    if !value.is_finite() {
                        return None;
                    }
                    channel[t] = value.max(0.);
                }
            }
        }
        Some(out)
    }
}

impl<const I: usize, const O: usize> Linear<I, O> {
    fn finite(&self) -> bool {
        self.weight
            .iter()
            .flatten()
            .chain(&self.bias)
            .all(|x| x.is_finite())
    }

    fn apply(&self, x: &[f32; I]) -> [f32; O] {
        std::array::from_fn(|j| {
            let product = x
                .iter()
                .zip(&self.weight[j])
                .map(|(a, b)| a * b)
                .sum::<f32>();
            product + self.bias[j]
        })
    }
}

impl AddressWeights {
    fn finite(&self) -> bool {
        self.embed.iter().flatten().all(|x| x.is_finite())
            && self.local.finite()
            && self.context.finite()
            && self.question.finite()
            && self.left.finite()
            && self.right.finite()
            && self.relations.finite()
            && self.head.finite()
    }

    fn forward(&self, input: &AddressInputs) -> Option<AddressScores> {
        let (n, slots, boundary) = input.shape()?;
        if !self.finite() {
            return None;
        }
        let mut x = [[0.; WIDTH + 2 * BORDER]; 26];
        for i in 0..n {
            let embedding = &self.embed[input.ids[i] as usize];
            for (plane, &v) in x.iter_mut().zip(embedding.iter().chain(&input.features[i])) {
                plane[BORDER + i] = v;
            }
        }
        let h = self.local.convolve::<1>(&x, n, None)?;
        let h = self.context.convolve::<2>(&h, n, Some(&h))?;
        // Empty statement pools to zero. Both maps are already rectified.
        let mut pooled = [0.; 64];
        for (j, plane) in h.iter().enumerate() {
            let (statement, query) = plane[BORDER..BORDER + n].split_at(boundary);
            pooled[j] = statement.iter().copied().fold(0., f32::max);
            pooled[CHANNELS + j] = query.iter().copied().fold(0., f32::max);
        }
        let question = self.question.apply(&pooled);
        let mut left = [[0.; HIDDEN]; SLOTS];
        let mut right = [[0.; HIDDEN]; SLOTS];
        for k in 0..slots {
            let point = std::array::from_fn(|j| h[j][BORDER + input.pos[k] as usize]);
            left[k] = self.left.apply(&point);
            right[k] = self.right.apply(&point);
        }

        let mut scores = [[[f32::NEG_INFINITY; SLOTS]; SLOTS]; OPS];
        for (i, l) in left[..slots].iter().enumerate() {
            for (j, r) in right[..slots].iter().enumerate() {
                if i == j {
                    continue;
                }
                let mut flags = [0.; 5];
                flags[0] = f32::from(i < j);
                for (u, &a) in input.links[i].iter().enumerate() {
                    for (v, &b) in input.links[j].iter().enumerate() {
                        flags[1 + u * 2 + v] = f32::from(a != 0 && a == b);
                    }
                }
                let relation = self.relations.apply(&flags);
                let mut state = [0.; HIDDEN];
                for k in 0..HIDDEN {
                    let y = question[k] + l[k] + r[k] + relation[k];
                    if !y.is_finite() {
                        return None;
                    }
                    state[k] = y.max(0.);
                }
                for (op, value) in self.head.apply(&state).into_iter().enumerate() {
                    if !value.is_finite() {
                        return None;
                    }
                    // Add and multiply use one canonical operand order.
                    if i < j || op == 1 || op == 3 {
                        scores[op][i][j] = value;
                    }
                }
            }
        }
        Some(AddressScores { status: 0, scores })
    }
}

/// Non-null pointers must address complete, aligned, immutable C-layout
/// objects for the call. Status 0 means success. Discard any other result.
// SAFETY: This crate owns the versioned symbol. Neither reference escapes.
#[unsafe(no_mangle)]
pub extern "C" fn corollary_address_v1(
    weights: Option<&AddressWeights>,
    inputs: Option<&AddressInputs>,
) -> AddressScores {
    weights
        .zip(inputs)
        .and_then(|(w, x)| w.forward(x))
        .unwrap_or(AddressScores {
            status: 1,
            scores: [[[0.; SLOTS]; SLOTS]; OPS],
        })
}

#[cfg(test)]
mod tests {
    use super::*;

    impl<const C: usize> Kernel<C> {
        const ZERO: Self = Self {
            weight: [[[0.; 5]; C]; CHANNELS],
            bias: [0.; CHANNELS],
        };
    }

    impl<const I: usize, const O: usize> Linear<I, O> {
        const ZERO: Self = Self {
            weight: [[0.; I]; O],
            bias: [0.; O],
        };
    }

    const fn zero() -> AddressWeights {
        AddressWeights {
            embed: [[0.; 16]; VOCAB],
            local: Kernel::ZERO,
            context: Kernel::ZERO,
            question: Linear::ZERO,
            left: Linear::ZERO,
            right: Linear::ZERO,
            relations: Linear::ZERO,
            head: Linear::ZERO,
        }
    }

    fn turn() -> AddressInputs {
        // A, number, B, C, number, A. Query A.
        let mut x = AddressInputs {
            ids: [0; WIDTH],
            features: [[0.; 10]; WIDTH],
            pos: [-1; SLOTS],
            links: [[0; 2]; SLOTS],
        };
        x.ids[..7].copy_from_slice(&[3, NUM, 4, 5, NUM, 3, 3]);
        x.pos[..2].copy_from_slice(&[1, 4]);
        x.links[..2].copy_from_slice(&[[1, 3], [4, 1]]);
        for (i, f) in x.features[..7].iter_mut().enumerate() {
            f[0] = i as f32 / 7.;
            f[1] = (7 - i) as f32 / WIDTH as f32;
            f[2] = f32::from(i == 6);
            f[3] = f32::from(x.ids[i] == NUM);
            if x.ids[i] == 3 {
                f[4..7].fill(1.);
                if i < 6 {
                    f[8..].fill(1.);
                }
            }
        }
        x.features[2][5] = 1.;
        x
    }

    #[test]
    fn layout_convolution_conditioning_link_order_and_masks() {
        assert_eq!(size_of::<AddressInputs>(), 5752);
        assert_eq!(size_of::<AddressScores>(), 1604);
        static WEIGHTS: AddressWeights = {
            let mut w = zero();
            w.embed[2][0] = 7.;
            w.embed[3][0] = 2.;
            w.embed[4][0] = 3.;
            w.embed[5][0] = 5.;
            // Local at t reads t+1. The residual adds twice local[t+2].
            w.local.weight[0][0][3] = 1.;
            w.context.weight[0][0][3] = 2.;
            w.local.weight[1][18][2] = 3.;
            w.local.weight[2][25][2] = 1.;
            w.question.weight[0][0] = 1.;
            w.question.weight[0][33] = 1000.;
            w.question.weight[0][2] = 10000.;
            w.left.weight[0][0] = 10.;
            w.right.weight[0][0] = 1.;
            w.relations.weight[0] = [2., 3., 4., 5., 6.];
            w.head.weight[0][0] = 1.;
            w.head.weight[1][0] = 2.;
            w.head.weight[2][0] = 3.;
            w.head.weight[3][0] = 4.;
            w
        };
        let result = corollary_address_v1(Some(&WEIGHTS), Some(&turn()));
        assert_eq!(result.status, 0);
        // Channel zero is [17, 17, 9, 11, 2, 2, 0]. The name A appears
        // to the left of mention 0 and to the right of mention 1.
        let conditioned = 17. + 3000. + 10000.;
        let forward = conditioned + 170. + 2. + 2. + 4.;
        let reverse = conditioned + 20. + 17. + 5.;
        let mut expected = [[[f32::NEG_INFINITY; SLOTS]; SLOTS]; OPS];
        for (op, plane) in expected.iter_mut().enumerate() {
            plane[0][1] = (op + 1) as f32 * forward;
        }
        expected[1][1][0] = 2. * reverse;
        expected[3][1][0] = 4. * reverse;
        assert_eq!(result.scores, expected);
    }

    #[test]
    fn tile_edges_preserve_true_zero_padding_after_bias() {
        let mut local = Kernel::<1>::ZERO;
        local.bias[0] = 3.;
        let mut context = Kernel::<CHANNELS>::ZERO;
        context.weight[0][0][0] = 7.;
        context.weight[0][0][4] = 11.;
        for n in [2, 15, 16, 17, 127, WIDTH] {
            let h = local
                .convolve::<1>(&[[0.; WIDTH + 2 * BORDER]], n, None)
                .unwrap();
            let y = context.convolve::<2>(&h, n, Some(&h)).unwrap();
            for i in 0..n {
                let expected = 3. + 21. * f32::from(i >= 4) + 33. * f32::from(i + 4 < n);
                assert_eq!(y[0][BORDER + i], expected);
            }
            assert!(y[0][BORDER + n..].iter().all(|&v| v == 0.));
        }
    }

    #[test]
    fn reject_invalid_layout_content_and_nonfinite_math() {
        static EMPTY: AddressWeights = zero();
        assert_eq!(corollary_address_v1(None, Some(&turn())).status, 1);
        assert_eq!(corollary_address_v1(Some(&EMPTY), None).status, 1);
        let reject = |edit: fn(&mut AddressInputs)| {
            let mut x = turn();
            edit(&mut x);
            assert_eq!(corollary_address_v1(Some(&EMPTY), Some(&x)).status, 1);
        };
        reject(|x| x.ids[2] = VOCAB as u32);
        reject(|x| x.ids[3] = 0);
        reject(|x| x.pos[0] = -2);
        reject(|x| x.pos[1] = WIDTH as i32);
        reject(|x| x.pos[2] = 4);
        reject(|x| x.links[1][1] = 6);
        reject(|x| x.links[1][1] = u32::MAX);
        reject(|x| x.links[0][0] = 0);
        reject(|x| x.links[2][0] = 1);
        reject(|x| x.features[6][2] = 0.);
        reject(|x| x.features[4][3] = 0.);
        reject(|x| x.features[2][2] = 1.);
        reject(|x| x.features[3][7] = 0.5);
        reject(|x| x.features[0][9] = f32::NAN);
        reject(|x| x.features[WIDTH - 1][0] = 1.);
        static NONFINITE: AddressWeights = {
            let mut w = zero();
            w.embed[VOCAB - 1][0] = f32::NAN;
            w
        };
        static OVERFLOW: AddressWeights = {
            let mut w = zero();
            w.embed[NUM as usize][0] = 2.;
            w.local.weight[0][0][2] = -f32::MAX;
            w
        };
        for w in [&NONFINITE, &OVERFLOW] {
            assert_eq!(corollary_address_v1(Some(w), Some(&turn())).status, 1);
        }
    }
}
