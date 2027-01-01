//! Reads the files of a zip archive, so that the pinned word data needs no
//! other program (RFC 1951 and the zip directory; no encryption, no zip64).

/// Every file in the archive, by name.
pub(crate) fn files(raw: &[u8]) -> Option<Vec<(String, Vec<u8>)>> {
    let n16 = |at: usize| Some(usize::from(u16::from_le_bytes(raw.get(at..at + 2)?.try_into().ok()?)));
    let n32 = |at: usize| Some(u32::from_le_bytes(raw.get(at..at + 4)?.try_into().ok()?) as usize);
    let end = (0..=raw.len().checked_sub(22)?).rev().take(66_000).find(|&i| raw[i..].starts_with(b"PK\x05\x06"))?;
    let (count, mut at) = (n16(end + 10)?, n32(end + 16)?);
    let mut out = Vec::with_capacity(count);
    for _ in 0..count {
        raw.get(at..)?.starts_with(b"PK\x01\x02").then_some(())?;
        let (how, packed, full) = (n16(at + 10)?, n32(at + 20)?, n32(at + 24)?);
        let (name, extra, note, local) = (n16(at + 28)?, n16(at + 30)?, n16(at + 32)?, n32(at + 42)?);
        let title = std::str::from_utf8(raw.get(at + 46..at + 46 + name)?).ok()?.to_owned();
        let from = local + 30 + n16(local + 26)? + n16(local + 28)?;
        let body = raw.get(from..from + packed)?;
        let text = match how {
            0 => body.to_vec(),
            8 => inflate(body, full)?,
            _ => return None,
        };
        (text.len() == full).then_some(())?;
        out.push((title, text));
        at += 46 + name + extra + note;
    }
    Some(out)
}

struct Bits<'a> {
    raw: &'a [u8],
    at: usize,
    held: u64,
    have: u32,
}

impl Bits<'_> {
    fn fill(&mut self) {
        while self.have <= 56 && self.at < self.raw.len() {
            self.held |= u64::from(self.raw[self.at]) << self.have;
            self.at += 1;
            self.have += 8;
        }
    }
    fn take(&mut self, n: u32) -> Option<usize> {
        self.fill();
        (self.have >= n).then_some(())?;
        let v = self.held & ((1u64 << n) - 1);
        self.held >>= n;
        self.have -= n;
        Some(v as usize)
    }
}

/// How many codes there are of each length, and their symbols in order.
struct Codes {
    counts: [usize; 16],
    symbols: Vec<u16>,
}

impl Codes {
    fn new(lengths: &[u8]) -> Self {
        let mut counts = [0; 16];
        lengths.iter().for_each(|&l| counts[usize::from(l)] += 1);
        counts[0] = 0;
        let mut symbols: Vec<u16> = (0..lengths.len() as u16).filter(|&s| lengths[usize::from(s)] > 0).collect();
        symbols.sort_by_key(|&s| lengths[usize::from(s)]);
        Self { counts, symbols }
    }
    fn next(&self, bits: &mut Bits) -> Option<usize> {
        let (mut code, mut first, mut index) = (0usize, 0usize, 0usize);
        for &count in &self.counts[1..] {
            code |= bits.take(1)?;
            if code < first + count {
                return self.symbols.get(index + code - first).map(|&s| usize::from(s));
            }
            index += count;
            first = (first + count) << 1;
            code <<= 1;
        }
        None
    }
}

fn inflate(raw: &[u8], full: usize) -> Option<Vec<u8>> {
    const LENGTHS: [(usize, u32); 29] = [
        (3, 0), (4, 0), (5, 0), (6, 0), (7, 0), (8, 0), (9, 0), (10, 0), (11, 1), (13, 1), (15, 1), (17, 1), (19, 2), (23, 2), (27, 2), (31, 2),
        (35, 3), (43, 3), (51, 3), (59, 3), (67, 4), (83, 4), (99, 4), (115, 4), (131, 5), (163, 5), (195, 5), (227, 5), (258, 0),
    ];
    const ORDER: [usize; 19] = [16, 17, 18, 0, 8, 7, 9, 6, 10, 5, 11, 4, 12, 3, 13, 2, 14, 1, 15];
    let mut bits = Bits { raw, at: 0, held: 0, have: 0 };
    let mut out: Vec<u8> = Vec::with_capacity(full);
    loop {
        let last = bits.take(1)? == 1;
        let (near, far) = match bits.take(2)? {
            0 => {
                let odd = bits.have % 8;
                bits.take(odd)?;
                let n = bits.take(16)?;
                bits.take(16)?;
                for _ in 0..n {
                    out.push(bits.take(8)? as u8);
                }
                if last {
                    return Some(out);
                }
                continue;
            }
            1 => {
                let mut l = [8u8; 288];
                l[144..256].fill(9);
                l[256..280].fill(7);
                (Codes::new(&l), Codes::new(&[5; 30]))
            }
            2 => {
                let (n, d, c) = (bits.take(5)? + 257, bits.take(5)? + 1, bits.take(4)? + 4);
                let mut l = [0u8; 19];
                for &at in &ORDER[..c] {
                    l[at] = bits.take(3)? as u8;
                }
                let codes = Codes::new(&l);
                let mut all: Vec<u8> = vec![];
                while all.len() < n + d {
                    let (what, times) = match codes.next(&mut bits)? {
                        16 => (*all.last()?, 3 + bits.take(2)?),
                        17 => (0, 3 + bits.take(3)?),
                        18 => (0, 11 + bits.take(7)?),
                        s => (s as u8, 1),
                    };
                    all.extend(std::iter::repeat_n(what, times));
                }
                (Codes::new(&all[..n]), Codes::new(&all[n..n + d]))
            }
            _ => return None,
        };
        loop {
            match near.next(&mut bits)? {
                s @ 0..=255 => out.push(s as u8),
                256 => break,
                s => {
                    let (base, more) = *LENGTHS.get(s - 257)?;
                    let n = base + bits.take(more)?;
                    let d = far.next(&mut bits)?;
                    let back = if d < 4 { d + 1 } else {
                        let more = d as u32 / 2 - 1;
                        ((2 + d % 2) << more) + bits.take(more)? + 1
                    };
                    let from = out.len().checked_sub(back)?;
                    for i in from..from + n {
                        out.push(out[i]);
                    }
                }
            }
        }
        if last {
            return Some(out);
        }
    }
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn it_unpacks() {
        // Made by zlib: a fixed block, and "abc" five times over.
        assert_eq!(inflate(&[0x4b, 0x4c, 0x4a, 0x4e, 0x44, 0x42, 0x00], 15).unwrap(), b"abcabcabcabcabc");
        assert!(inflate(&[0x07], 1).is_none());
        assert!(files(b"not a zip").is_none());
    }
}
