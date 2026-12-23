//! Return all three gate and token decisions, or retry the whole panel.

use super::{Input, WIDTH, Weights, forward};

#[repr(C)]
pub struct Votes {
    status: i32,
    length: u8,
    gates: [u8; 3],
    tags: [[u8; WIDTH]; 3],
}

fn winner(scores: &[f32]) -> Option<u8> {
    let (mut best, mut next, mut index) = (f32::NEG_INFINITY, f32::NEG_INFINITY, 0);
    for (i, &x) in scores.iter().enumerate() {
        if x > best {
            (next, best, index) = (best, x, i);
        } else {
            next = next.max(x);
        }
    }
    // Match inventory_native._decide, including promotion before subtraction.
    (f64::from(best) - f64::from(next) > 0.0002).then_some(index as u8)
}

fn read(weights: &[Weights; 3], input: &Input) -> Option<Votes> {
    let n = input.ids.iter().position(|&id| id == 0).unwrap_or(WIDTH);
    let mut result = Votes {
        status: 0,
        length: n as u8,
        gates: [0; 3],
        tags: [[0; WIDTH]; 3],
    };
    for (i, w) in weights.iter().enumerate() {
        if w.rows != weights[0].rows {
            return None;
        }
        let scores = forward(w, input)?;
        // The original bridge checks this bound on padding scores too.
        if !scores
            .good
            .iter()
            .chain(scores.tags.iter().flatten())
            .all(|v| v.abs() <= 3e16)
        {
            return None;
        }
        result.gates[i] = winner(&scores.good)?;
        // A negative gate can still cast the deciding quantity or item tag.
        for (dst, logits) in result.tags[i][..n].iter_mut().zip(&scores.tags) {
            *dst = winner(logits)?;
        }
    }
    Some(result)
}

/// Non-null arguments must be complete, aligned, immutable C-layout buffers
/// for the call. The caller verifies a common vocabulary and encoding. On
/// nonzero status discard every vote and retry with the frozen Torch fits.
// SAFETY: Unique prefixed symbol. No allocation or retained caller memory.
#[unsafe(no_mangle)]
pub extern "C" fn corollary_inventory_panel_v1(
    weights: Option<&[Weights; 3]>,
    input: Option<&Input>,
) -> Votes {
    weights
        .zip(input)
        .and_then(|(w, x)| read(w, x))
        .unwrap_or(Votes {
            status: 1,
            length: 0,
            gates: [0; 3],
            tags: [[0; WIDTH]; 3],
        })
}

#[cfg(test)]
mod tests {
    use super::super::{BODY, EMBEDDING, ROWS};
    use super::{corollary_inventory_panel_v1 as run, *};

    #[test]
    fn rejects_ties_close_tags_on_declines_and_bad_inputs() {
        assert_eq!(size_of::<Votes>(), 296);
        let mut weights = std::array::from_fn(|i| {
            let mut w = Weights {
                rows: 3,
                embedding: [[0.; EMBEDDING]; ROWS],
                body: [0.; BODY],
            };
            w.body[BODY - 102 + i % 2] = 1.;
            w.body[BODY - 4 + i] = 1.;
            w
        });
        let mut input = Input { ids: [0; WIDTH] };
        input.ids[0] = 2;
        let votes = run(Some(&weights), Some(&input));
        assert_eq!(votes.status, 0);
        assert_eq!(votes.length, 1);
        assert_eq!(votes.gates, [0, 1, 0]);
        assert_eq!(votes.tags.map(|row| row[0]), [0, 1, 2]);
        assert!(votes.tags.iter().all(|row| row[1..] == [0; WIDTH - 1]));
        for margin in [0., 0.0001, 0.0002] {
            weights[2].body[BODY - 2] = margin;
            assert_ne!(run(Some(&weights), Some(&input)).status, 0);
            weights[2].body[BODY - 2] = 1.;
            weights[1].body[BODY - 101] = margin;
            assert_ne!(run(Some(&weights), Some(&input)).status, 0);
            weights[1].body[BODY - 101] = 1.;
        }
        assert_ne!(run(None, Some(&input)).status, 0);
        assert_ne!(run(Some(&weights), None).status, 0);
        weights[2].body[BODY - 1] = f32::NAN;
        assert_ne!(run(Some(&weights), Some(&input)).status, 0);
        weights[2].body[BODY - 1] = 0.;
        input.ids[2] = 1;
        assert_ne!(run(Some(&weights), Some(&input)).status, 0);
        input.ids.fill(1);
        assert_eq!(run(Some(&weights), Some(&input)).length, WIDTH as u8);
        weights[1].rows = 4;
        assert_ne!(run(Some(&weights), Some(&input)).status, 0);
    }
}
