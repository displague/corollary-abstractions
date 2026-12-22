//! CPU inference for the six masked-binary-program-v1 operation readers.
//! Predict >=99% top-program agreement per checkpoint before comparison.
//! Float summation order may change nearly tied predictions.
#![forbid(unsafe_code)]

#[path = "reader/text.rs"]
mod text;

use std::hint::black_box;
use std::io::{self, BufWriter, Read, Write};
use std::time::Instant;
use std::{env, fs};

const WIDTH: usize = 128;
const SLOTS: usize = 10;
const VOCAB: usize = 2307;
const EMBED: usize = 16;
const FEATURES: usize = 4;
const H: usize = 32;
const KERNEL: usize = 5;
const ROW_BYTES: usize = 4 * (WIDTH * (1 + FEATURES) + 2 * SLOTS);
type Program = (usize, usize, usize);

fn invalid(message: &'static str) -> io::Error {
    io::Error::new(io::ErrorKind::InvalidData, message)
}

fn word(input: &mut &[u8]) -> io::Result<[u8; 4]> {
    let mut bytes = [0; 4];
    input.read_exact(&mut bytes)?;
    Ok(bytes)
}

fn number(input: &mut &[u8]) -> io::Result<f32> {
    let value = f32::from_le_bytes(word(input)?);
    if value.is_finite() {
        Ok(value)
    } else {
        Err(invalid("nonfinite float"))
    }
}

struct Row {
    ids: [usize; WIDTH],
    features: [[f32; FEATURES]; WIDTH],
    pos: [usize; SLOTS],
    addresses: [usize; SLOTS],
    words: usize,
    mentions: usize,
}

impl Row {
    fn read(bytes: &[u8; ROW_BYTES]) -> io::Result<Self> {
        let mut input = &bytes[..];
        let mut ids = [0; WIDTH];
        for id in &mut ids {
            *id = u32::from_le_bytes(word(&mut input)?) as usize;
            if *id >= VOCAB {
                return Err(invalid("word ID outside vocabulary"));
            }
        }
        let words = ids.iter().position(|&id| id == 0).unwrap_or(WIDTH);
        if ids[words..].iter().any(|&id| id != 0) {
            return Err(invalid("interior word padding"));
        }
        let mut features = [[0.; FEATURES]; WIDTH];
        for (i, row) in features.iter_mut().enumerate() {
            for x in row {
                *x = number(&mut input)?;
                if !(0.0..=1.0).contains(x) || (i >= words && *x != 0.) {
                    return Err(invalid("invalid word features"));
                }
            }
        }
        // The encoder marks each numeric mention with ID 2, in text order.
        let mentions = ids.iter().filter(|&&id| id == 2).count();
        if !(2..=SLOTS).contains(&mentions) {
            return Err(invalid("expected 2 to 10 mentions"));
        }
        let mut pos = [0; SLOTS];
        let mut expected = ids.iter().enumerate().filter(|&(_, &id)| id == 2);
        for p in &mut pos {
            let raw = i32::from_le_bytes(word(&mut input)?);
            if raw != expected.next().map_or(-1, |(i, _)| i as i32) {
                return Err(invalid("positions do not match masked mentions"));
            }
            *p = raw.max(0) as usize;
        }
        let mut addresses = [0; SLOTS];
        for (i, a) in addresses.iter_mut().enumerate() {
            *a = u32::from_le_bytes(word(&mut input)?) as usize;
            if *a > i + 1 || (i >= mentions && *a != 0) {
                return Err(invalid("invalid local address"));
            }
        }
        Ok(Self {
            ids,
            features,
            pos,
            addresses,
            words,
            mentions,
        })
    }
}

// Store adjacent output channels together so the inner loop can vectorize.
struct Layer<const I: usize, const O: usize, const K: usize = 1> {
    weights: [[[f32; O]; I]; K],
    bias: [f32; O],
}

impl<const I: usize, const O: usize, const K: usize> Layer<I, O, K> {
    fn read(input: &mut &[u8]) -> io::Result<Self> {
        // PyTorch serializes [output, input, kernel] followed by the bias.
        let mut weights = [[[0.; O]; I]; K];
        for o in 0..O {
            for i in 0..I {
                for kernel in &mut weights {
                    kernel[i][o] = number(input)?;
                }
            }
        }
        let mut bias = [0.; O];
        for b in &mut bias {
            *b = number(input)?;
        }
        Ok(Self { weights, bias })
    }
}

fn accumulate<const I: usize, const O: usize>(
    out: &mut [f32; O],
    weights: &[[f32; O]; I],
    input: &[f32; I],
) {
    for (w, &x) in weights.iter().zip(input) {
        for (y, &coefficient) in out.iter_mut().zip(w) {
            *y += coefficient * x;
        }
    }
}

impl<const I: usize, const O: usize> Layer<I, O> {
    fn project(&self, x: &[f32; I]) -> [f32; O] {
        let mut out = self.bias;
        accumulate(&mut out, &self.weights[0], x);
        out
    }
}

impl<const I: usize> Layer<I, H, KERNEL> {
    fn convolve(&self, input: &[[f32; I]], p: usize, dilation: usize) -> [f32; H] {
        let mut out = self.bias;
        for (k, w) in self.weights.iter().enumerate() {
            let offset = (p + k * dilation).checked_sub((KERNEL / 2) * dilation);
            if let Some(x) = offset.and_then(|i| input.get(i)) {
                accumulate(&mut out, w, x);
            }
        }
        out
    }
}

struct Model {
    embedding: Vec<[f32; EMBED]>,
    local: Layer<{ EMBED + FEATURES }, H, KERNEL>,
    context: Layer<H, H, KERNEL>,
    left: Layer<H, H>,
    right: Layer<H, H>,
    summary: Layer<H, H>,
    pair: Layer<2, H>,
    head: Layer<H, 4>,
}

impl Model {
    fn read(mut input: &[u8]) -> io::Result<Self> {
        let mut embedding = vec![[0.; EMBED]; VOCAB];
        for x in embedding.iter_mut().flatten() {
            *x = number(&mut input)?;
        }
        if embedding[0] != [0.; EMBED] {
            return Err(invalid("nonzero embedding for padding"));
        }
        let model = Self {
            embedding,
            local: Layer::read(&mut input)?,
            context: Layer::read(&mut input)?,
            left: Layer::read(&mut input)?,
            right: Layer::read(&mut input)?,
            summary: Layer::read(&mut input)?,
            pair: Layer::read(&mut input)?,
            head: Layer::read(&mut input)?,
        };
        if !input.is_empty() {
            return Err(invalid("trailing model bytes"));
        }
        Ok(model)
    }

    fn predict(&self, row: &Row) -> io::Result<Program> {
        // Trim only validated zero padding. Both convolutions see zeros
        // outside the active text, including after the first ReLU.
        let mut x = [[0.; EMBED + FEATURES]; WIDTH];
        for (p, token) in x[..row.words].iter_mut().enumerate() {
            token[..EMBED].copy_from_slice(&self.embedding[row.ids[p]]);
            token[EMBED..].copy_from_slice(&row.features[p]);
        }
        let mut local = [[0.; H]; WIDTH];
        for (p, y) in local[..row.words].iter_mut().enumerate() {
            *y = self
                .local
                .convolve(&x[..row.words], p, 1)
                .map(|v| v.max(0.));
        }
        let mut pooled = [0.0_f32; H];
        let mut hidden = [[0.; H]; WIDTH];
        for (p, y) in hidden[..row.words].iter_mut().enumerate() {
            let context = self.context.convolve(&local[..row.words], p, 2);
            for h in 0..H {
                y[h] = (local[p][h] + context[h]).max(0.);
                pooled[h] = pooled[h].max(y[h]);
            }
        }
        let summary = self.summary.project(&pooled);
        let mut left = [[0.; H]; SLOTS];
        let mut right = [[0.; H]; SLOTS];
        for (m, &p) in row.pos[..row.mentions].iter().enumerate() {
            left[m] = self.left.project(&hidden[p]);
            right[m] = self.right.project(&hidden[p]);
        }

        let mut best = f32::NEG_INFINITY;
        let mut choice = (0, 0, 0);
        for (i, a) in left[..row.mentions].iter().enumerate() {
            for (j, b) in right[..row.mentions].iter().enumerate() {
                if i == j {
                    continue;
                }
                let before = row.pos[i] < row.pos[j];
                let shared = row.addresses[i] != 0 && row.addresses[i] == row.addresses[j];
                let pair = self.pair.project(&[f32::from(before), f32::from(shared)]);
                let combined =
                    std::array::from_fn(|h| (a[h] + b[h] + summary[h] + pair[h]).max(0.));
                for (op, score) in self.head.project(&combined).into_iter().enumerate() {
                    if !before && matches!(op, 0 | 2) {
                        continue;
                    }
                    if !score.is_finite() {
                        return Err(invalid("nonfinite score"));
                    }
                    // PyTorch takes the first maximum in flattened (op, i, j) order.
                    if score > best || (score == best && (op, i, j) < choice) {
                        best = score;
                        choice = (op, i, j);
                    }
                }
            }
        }
        Ok(choice)
    }
}

fn read_rows(raw: &[u8]) -> io::Result<Vec<Row>> {
    let (rows, tail) = raw.as_chunks::<ROW_BYTES>();
    if rows.is_empty() || !tail.is_empty() {
        return Err(invalid("expected complete encoded rows"));
    }
    rows.iter().map(Row::read).collect()
}

fn main() -> io::Result<()> {
    let args: Vec<_> = env::args_os().collect();
    let [_, weights, input] = args.as_slice() else {
        return Err(invalid("usage: reader WEIGHTS INPUT"));
    };
    if weights == "--text" {
        return text::run(input.as_ref());
    }
    let model = Model::read(&fs::read(weights)?)?;
    let rows = read_rows(&fs::read(input)?)?;
    let mut predictions = vec![(0, 0, 0); rows.len()];
    for round in 0..=5 {
        let start = Instant::now();
        for (output, row) in predictions.iter_mut().zip(black_box(&rows)) {
            *output = model.predict(row)?;
        }
        black_box(&predictions);
        let elapsed = start.elapsed();
        if round != 0 {
            eprintln!("elapsed_ns={}", elapsed.as_nanos());
        }
    }
    let mut stdout = BufWriter::new(io::stdout().lock());
    for (op, i, j) in predictions {
        writeln!(stdout, "{op} {i} {j}")?;
    }
    stdout.flush()
}

#[cfg(test)]
mod tests {
    use super::*;

    const PARAM_BYTES: usize = 48_692 * 4;
    const POS: usize = WIDTH * (1 + FEATURES);

    fn example() -> [u8; ROW_BYTES] {
        let mut data = [0; ROW_BYTES];
        for (i, id) in [2, 3, 2, 4, 2, 4].into_iter().enumerate() {
            data[4 * i] = id;
        }
        for (i, p) in [0_i32, 2, 4, -1, -1, -1, -1, -1, -1, -1]
            .into_iter()
            .enumerate()
        {
            data[4 * (POS + i)..4 * (POS + i + 1)].copy_from_slice(&p.to_le_bytes());
        }
        data
    }

    #[test]
    fn ties_and_local_identity() {
        let mut model = Model::read(&vec![0; PARAM_BYTES]).unwrap();
        let mut row = Row::read(&example()).unwrap();
        assert_eq!(model.predict(&row).unwrap(), (0, 0, 1));
        model.pair.weights[0][1][0] = 1.;
        model.head.weights[0][0][2] = 1.;
        // Two absent addresses are not a match.
        assert_eq!(model.predict(&row).unwrap(), (0, 0, 1));
        row.addresses[..3].copy_from_slice(&[1, 2, 2]);
        assert_eq!(model.predict(&row).unwrap(), (2, 1, 2));
    }

    #[test]
    fn dilation_residual_and_reverse_mask() {
        let mut model = Model::read(&vec![0; PARAM_BYTES]).unwrap();
        let row = Row::read(&example()).unwrap();
        // Word 3 follows the first mention. The dilated filter copies
        // that signal to a different channel at the second mention.
        model.embedding[3][0] = 1.;
        model.local.weights[3][0][0] = 1.;
        model.context.weights[1][0][1] = 1.;
        model.left.weights[0][1][0] = 1.;
        model.right.weights[0][0][0] = 1.;
        model.head.weights[0][0][2] = 1.5;
        model.head.weights[0][0][3] = 1.;
        // Multiplication scores higher on the reverse pair but is illegal there.
        assert_eq!(model.predict(&row).unwrap(), (3, 1, 0));
        model.head.weights[0][0][3] = 0.;
        assert_eq!(model.predict(&row).unwrap(), (2, 1, 2));
    }

    #[test]
    fn reject_invalid_weights_and_rows_before_inference() {
        let mut weights = vec![0; PARAM_BYTES + 1];
        assert!(Model::read(&weights).is_err());
        assert!(Model::read(&weights[..PARAM_BYTES - 1]).is_err());
        weights[PARAM_BYTES - 4..PARAM_BYTES].copy_from_slice(&f32::NAN.to_le_bytes());
        assert!(Model::read(&weights[..PARAM_BYTES]).is_err());
        let good = example();
        assert!(read_rows(&[]).is_err());
        assert!(read_rows(&good[..ROW_BYTES - 1]).is_err());
        assert_eq!(read_rows(&good).unwrap().len(), 1);
        for (index, value) in [
            (0, VOCAB as u32),
            (1, 0),
            (WIDTH, f32::INFINITY.to_bits()),
            (WIDTH + FEATURES * 6, 1_f32.to_bits()),
            (POS, WIDTH as u32),
            (POS + 1, 0),
            (POS + 3, 0),
            (POS + SLOTS, SLOTS as u32 + 1),
            (POS + SLOTS + 3, 1),
        ] {
            let mut data = good;
            data[4 * index..4 * (index + 1)].copy_from_slice(&value.to_le_bytes());
            assert!(read_rows(&data).is_err(), "word index {index}");
        }
    }
}
