//! Rank legal plans for a confirmed opening collision (ADR 0145).

const INVALID: i32 = -2;
const RETRY: i32 = -1;
const TOLERANCE: f32 = 1e-4; // quantity_native.TOLERANCE per logit

#[repr(C)]
pub struct RatioInput {
    pub length: u32,
    pub nonzero: u32, // Bit i permits address i as a divisor.
    pub factors: [f32; 10],
    pub divisors: [f32; 11], // Slot zero means no division.
    pub units: [f32; 10],
}

/// Supply a complete, aligned, immutable input. Return -2 for invalid data,
/// -1 for a Torch retry, 0 to abstain, or 1 + i + 10*j + 100*d + 1000*target.
// SAFETY: This crate owns the versioned symbol. No borrow escapes the call.
#[unsafe(no_mangle)]
pub extern "C" fn corollary_ratio_v1(input: Option<&RatioInput>) -> i32 {
    let Some(x) = input else { return INVALID };
    let n = x.length as usize;
    if !(3..=10).contains(&n)
        || x.nonzero >> n != 0
        || !x
            .factors
            .iter()
            .chain(&x.divisors)
            .chain(&x.units)
            .all(|v| v.abs() <= 1e4)
    {
        return INVALID;
    }

    let mut best = f32::NEG_INFINITY;
    let mut second = f32::NEG_INFINITY;
    let mut winner = (0, 0, 0);
    for i in 0..n {
        for j in i + 1..n {
            let pair = x.factors[i] + x.factors[j];
            let eligible = x.nonzero & !(1 << i | 1 << j);
            for (slot, &divisor) in x.divisors[..=n].iter().enumerate() {
                if slot != 0 && eligible & (1 << (slot - 1)) == 0 {
                    continue;
                }
                // Preserve the two float32 additions in legal_reader.decide.
                let score = pair + divisor;
                if score > best {
                    second = best;
                    best = score;
                    winner = (i, j, slot);
                } else if score > second {
                    second = score;
                }
            }
        }
    }

    // Six logits can move the gap. For magnitude M, each plan rounds sums
    // of size <= 2M and 3M. Allow 3 eps*M for each of two plans in each
    // backend, including headroom for the reference logit differences.
    let scale = x.factors[..n]
        .iter()
        .chain(&x.divisors[..=n])
        .fold(1_f32, |m, v| m.max(v.abs()));
    if best - second <= 6. * TOLERANCE + 12. * f32::EPSILON * scale {
        return RETRY;
    }
    let (i, j, slot) = winner;
    if slot == 0 {
        return 0;
    }
    if (x.units[i] - x.units[j]).abs() <= 2. * TOLERANCE {
        return RETRY;
    }
    let target = if x.units[i] > x.units[j] { i } else { j };
    (1 + i + 10 * j + 100 * (slot - 1) + 1000 * target) as i32
}

#[cfg(test)]
mod tests {
    use super::{corollary_ratio_v1 as run, *};

    fn collision() -> RatioInput {
        let mut x = RatioInput {
            length: 3,
            nonzero: 0b111,
            factors: [-1e4; 10],
            divisors: [-1e4; 11],
            units: [-1e4; 10],
        };
        x.factors[..3].copy_from_slice(&[5., 4., 0.]);
        x.divisors[..4].copy_from_slice(&[0., 8., 4., 1.]);
        x.units[..3].copy_from_slice(&[3., 1., 2.]);
        x
    }

    #[test]
    fn can_replace_a_factor_or_divisor_and_use_zero_as_a_factor() {
        let mut x = collision();
        assert_eq!(run(Some(&x)), 2022); // 1,2 / 0, target 2
        x.units[1] = 4.;
        assert_eq!(run(Some(&x)), 1022);
        x.divisors[3] = 5.;
        assert_eq!(run(Some(&x)), 1211); // 0,1 / 2, target 1
        x.nonzero = 0b011;
        assert_eq!(run(Some(&x)), 1022);
    }

    #[test]
    fn no_division_competes_and_can_win_even_with_tied_units() {
        let mut x = collision();
        x.units[0] = x.units[1];
        x.divisors[0] = 4.;
        assert_eq!(run(Some(&x)), 0);
        for delta in [-0.0005, 0., 0.0005] {
            x.divisors[0] = 3. + delta;
            assert_eq!(run(Some(&x)), RETRY);
        }
        x.divisors[0] = 2.999;
        assert_eq!(run(Some(&x)), 2022);
    }

    #[test]
    fn retry_close_divisions_and_repaired_unit_only() {
        let mut x = collision();
        x.divisors[3] = 3.0005;
        assert_eq!(run(Some(&x)), RETRY);
        x.divisors[3] = 3.001;
        assert_eq!(run(Some(&x)), 211);
        x.units[0] = 0.;
        x.units[1] = 2. * TOLERANCE;
        assert_eq!(run(Some(&x)), RETRY);
        x.units[1] = 3. * TOLERANCE;
        assert_eq!(run(Some(&x)), 1211);
    }

    #[test]
    fn last_address_and_large_sum_rounding() {
        let mut x = collision();
        x.length = 10;
        x.nonzero |= 1 << 9;
        x.factors[3..].fill(-1.);
        x.divisors[4..].fill(-1.);
        x.units[3..].fill(0.);
        x.divisors[10] = 5.;
        assert_eq!(run(Some(&x)), 911);
        x.factors[0] = 9999.;
        x.divisors[0] = 4.999;
        assert_eq!(run(Some(&x)), RETRY);
    }

    #[test]
    fn reject_invalid_shape_mask_and_logits_including_padding() {
        assert_eq!(run(None), INVALID);
        let mut x = collision();
        for n in [0, 2, 11, u32::MAX] {
            x.length = n;
            assert_eq!(run(Some(&x)), INVALID);
        }
        x.length = 3;
        x.nonzero = 1 << 3;
        assert_eq!(run(Some(&x)), INVALID);
        x.nonzero = 7;
        x.factors[9] = f32::NAN;
        assert_eq!(run(Some(&x)), INVALID);
        x.factors[9] = -1e4;
        x.divisors[0] = f32::INFINITY;
        assert_eq!(run(Some(&x)), INVALID);
        x.divisors[0] = 0.;
        x.units[1] = -10001.;
        assert_eq!(run(Some(&x)), INVALID);
    }
}
