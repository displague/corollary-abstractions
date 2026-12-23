//! Three binary readouts. No tag projection or tag margin decisions.

use super::{Input, Weights, heads};

#[repr(C)]
pub struct Scores {
    status: i32,
    length: u32,
    good: [[f32; 2]; 3],
}

fn read(weights: &[Weights; 3], input: &Input) -> Option<Scores> {
    let mut scores = Scores {
        status: 0,
        length: 0,
        good: [[0.; 2]; 3],
    };
    for (dst, w) in scores.good.iter_mut().zip(weights) {
        if w.rows != weights[0].rows {
            return None;
        }
        let (good, n) = heads(w, input, None)?;
        scores.length = n as u32;
        *dst = good;
    }
    Some(scores)
}

/// Non-null arguments must be complete, aligned, immutable C-layout buffers.
/// The caller checks the shared vocabulary, length, logit bounds and margins.
/// On invalid status discard every logit.
// SAFETY: Unique versioned symbol. No caller buffers retained.
#[unsafe(no_mangle)]
pub extern "C" fn corollary_inquiry_v1(
    weights: Option<&[Weights; 3]>,
    input: Option<&Input>,
) -> Scores {
    weights
        .zip(input)
        .and_then(|(w, x)| read(w, x))
        .unwrap_or(Scores {
            status: 1,
            length: 0,
            good: [[0.; 2]; 3],
        })
}

#[cfg(test)]
mod tests {
    use super::super::{BODY, EMBEDDING, HIDDEN, ROWS, WIDTH};
    use super::{corollary_inquiry_v1 as run, *};

    #[test]
    fn reads_only_gates_and_checks_every_fit() {
        assert_eq!(size_of::<Scores>(), 32);
        const END: usize = BODY - 4 * (HIDDEN + 1);
        let mut weights = std::array::from_fn(|i| {
            let mut w = Weights {
                rows: 3,
                embedding: [[0.; EMBEDDING]; ROWS],
                body: [0.; BODY],
            };
            w.body[END - 2 + i % 2] = (i + 1) as f32;
            w.body[END..].fill(f32::NAN);
            w
        });
        let mut input = Input { ids: [1; WIDTH] };
        let out = run(Some(&weights), Some(&input));
        assert_eq!(out.status, 0);
        assert_eq!(out.length, WIDTH as u32);
        assert_eq!(out.good, [[1., 0.], [0., 2.], [3., 0.]]);
        assert_ne!(run(None, Some(&input)).status, 0);
        assert_ne!(run(Some(&weights), None).status, 0);
        input.ids[1] = 0;
        assert_ne!(run(Some(&weights), Some(&input)).status, 0);
        input.ids.fill(0);
        assert_ne!(run(Some(&weights), Some(&input)).status, 0);
        input.ids[0] = 3;
        assert_ne!(run(Some(&weights), Some(&input)).status, 0);
        input.ids[0] = 2;
        assert_eq!(run(Some(&weights), Some(&input)).length, 1);
        weights[1].rows = 4;
        assert_ne!(run(Some(&weights), Some(&input)).status, 0);
        weights[1].rows = 3;
        weights[2].body[END - 1] = f32::NAN;
        assert_ne!(run(Some(&weights), Some(&input)).status, 0);
    }
}
