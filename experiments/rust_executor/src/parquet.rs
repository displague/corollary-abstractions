//! Reads text columns from a Parquet file, one block of rows at a time
//! (ADR 0253). Only what the pinned file uses: Snappy, format 1 pages, and
//! texts that are plain or from a dictionary.
use std::{collections::HashMap, fs::File, io::{Read, Seek, SeekFrom}};

/// The compact Thrift notation that Parquet writes its notes in.
enum Note {
    Whole(i64),
    Raw(Vec<u8>),
    List(Vec<Note>),
    Map(HashMap<i16, Note>),
}

impl Note {
    fn at(&self, i: i16) -> Option<&Note> {
        if let Self::Map(m) = self { m.get(&i) } else { None }
    }
    fn whole(&self, i: i16) -> Option<i64> {
        if let Some(Self::Whole(n)) = self.at(i) { Some(*n) } else { None }
    }
    fn list(&self, i: i16) -> Option<&[Note]> {
        if let Some(Self::List(l)) = self.at(i) { Some(l) } else { None }
    }
}

struct Bytes<'a> {
    raw: &'a [u8],
    at: usize,
}

impl<'a> Bytes<'a> {
    fn byte(&mut self) -> Option<u8> {
        self.at += 1;
        self.raw.get(self.at - 1).copied()
    }
    fn take(&mut self, n: usize) -> Option<&'a [u8]> {
        let out = self.raw.get(self.at..self.at.checked_add(n)?)?;
        self.at += n;
        Some(out)
    }
    fn number(&mut self) -> Option<u64> {
        let (mut out, mut shift) = (0u64, 0);
        loop {
            let b = self.byte()?;
            out |= u64::from(b & 127).checked_shl(shift)?;
            if b < 128 {
                return Some(out);
            }
            shift += 7;
        }
    }
    fn signed(&mut self) -> Option<i64> {
        let n = self.number()?;
        Some((n >> 1) as i64 ^ -((n & 1) as i64))
    }
    fn note(&mut self, kind: u8, deep: usize) -> Option<Note> {
        if deep > 20 {
            return None;
        }
        Some(match kind {
            1 | 2 => Note::Whole(i64::from(kind == 1)),
            3 => Note::Whole(i64::from(self.byte()? as i8)),
            4..=6 => Note::Whole(self.signed()?),
            7 => Note::Raw(self.take(8)?.to_vec()),
            8 => {
                let n = self.number()? as usize;
                Note::Raw(self.take(n)?.to_vec())
            }
            9 | 10 => {
                let b = self.byte()?;
                let n = if b >> 4 == 15 { self.number()? as usize } else { usize::from(b >> 4) };
                let truth = b & 15 <= 2;
                Note::List((0..n).map(|_| if truth { self.byte().map(|b| Note::Whole(i64::from(b == 1))) } else { self.note(b & 15, deep + 1) }).collect::<Option<_>>()?)
            }
            12 => {
                let (mut all, mut last) = (HashMap::new(), 0i16);
                loop {
                    let b = self.byte()?;
                    if b == 0 {
                        break Note::Map(all);
                    }
                    last = if b >> 4 == 0 { self.signed()? as i16 } else { last + i16::from(b >> 4) };
                    let v = self.note(b & 15, deep + 1)?;
                    all.insert(last, v);
                }
            }
            _ => return None,
        })
    }
}

fn unsnap(raw: &[u8], most: usize) -> Option<Vec<u8>> {
    let mut b = Bytes { raw, at: 0 };
    let full = b.number()? as usize;
    if full > most {
        return None;
    }
    let mut out = Vec::with_capacity(full);
    while b.at < raw.len() {
        let tag = b.byte()?;
        let small = |b: &mut Bytes, n: usize| b.take(n).map(|r| r.iter().rev().fold(0usize, |a, &x| a << 8 | usize::from(x)));
        let (long, back) = match tag & 3 {
            0 => {
                let n = usize::from(tag >> 2);
                let n = if n < 60 { n } else { small(&mut b, n - 59)? } + 1;
                out.extend_from_slice(b.take(n)?);
                continue;
            }
            1 => (usize::from(tag >> 2 & 7) + 4, usize::from(tag >> 5) << 8 | usize::from(b.byte()?)),
            2 => (usize::from(tag >> 2) + 1, small(&mut b, 2)?),
            _ => (usize::from(tag >> 2) + 1, small(&mut b, 4)?),
        };
        let from = out.len().checked_sub(back).filter(|_| back > 0)?;
        for i in from..from + long {
            out.push(out[i]);
        }
    }
    (out.len() == full).then_some(out)
}

/// Runs and packed bits, mixed.
fn packed(raw: &[u8], wide: u32, count: usize) -> Option<Vec<usize>> {
    let (mut b, mut out) = (Bytes { raw, at: 0 }, Vec::with_capacity(count));
    while out.len() < count {
        let head = b.number()? as usize;
        if head & 1 == 0 {
            let v = b.take(wide.div_ceil(8) as usize)?.iter().rev().fold(0, |a, &x| a << 8 | usize::from(x));
            out.extend(std::iter::repeat_n(v, (head >> 1).min(count - out.len())));
        } else {
            let all = b.take((head >> 1) * wide as usize)?;
            for i in 0..((head >> 1) * 8).min(count - out.len()) {
                let v = (0..wide as usize).fold(0, |v, k| {
                    let at = i * wide as usize + k;
                    v | usize::from(all[at / 8] >> (at % 8) & 1) << k
                });
                out.push(v);
            }
        }
        if head == 0 {
            return None;
        }
    }
    Some(out)
}

fn texts(raw: &[u8]) -> Option<Vec<&[u8]>> {
    let (mut b, mut out) = (Bytes { raw, at: 0 }, vec![]);
    while b.at < raw.len() {
        let n = u32::from_le_bytes(b.take(4)?.try_into().ok()?) as usize;
        out.push(b.take(n)?);
    }
    Some(out)
}

/// Where one column of one block lies.
#[derive(Clone, Copy, Debug, PartialEq, Eq)]
pub(crate) struct Piece {
    pub(crate) at: u64,
    pub(crate) long: usize,
    pub(crate) rows: usize,
}

/// For each block of rows, the pieces of these columns.
pub(crate) fn blocks(file: &mut File, columns: &[&str]) -> Option<Vec<Vec<Piece>>> {
    let size = file.seek(SeekFrom::End(0)).ok()?;
    file.seek(SeekFrom::Start(size.checked_sub(8)?)).ok()?;
    let mut end = [0; 8];
    file.read_exact(&mut end).ok()?;
    (&end[4..] == b"PAR1").then_some(())?;
    let long = u64::from(u32::from_le_bytes(end[..4].try_into().ok()?));
    file.seek(SeekFrom::Start(size.checked_sub(8 + long)?)).ok()?;
    let mut raw = vec![0; long as usize];
    file.read_exact(&mut raw).ok()?;
    let notes = Bytes { raw: &raw, at: 0 }.note(12, 0)?;
    let mut out = vec![];
    for block in notes.list(4)? {
        let mut pieces = vec![];
        for want in columns {
            let meta = block.list(1)?.iter().filter_map(|c| c.at(3)).find(|m| matches!(m.list(3), Some([Note::Raw(n)]) if n == want.as_bytes()))?;
            (meta.whole(4)? == 1).then_some(())?;
            let at = meta.whole(9)?.min(meta.whole(11).filter(|&d| d > 0).unwrap_or(i64::MAX));
            pieces.push(Piece { at: at as u64, long: meta.whole(7)? as usize, rows: meta.whole(5)? as usize });
        }
        out.push(pieces);
    }
    Some(out)
}

pub(crate) fn column(file: &mut File, p: Piece) -> Option<Vec<String>> {
    file.seek(SeekFrom::Start(p.at)).ok()?;
    let mut raw = vec![0; p.long];
    file.read_exact(&mut raw).ok()?;
    let mut b = Bytes { raw: &raw, at: 0 };
    let (mut book, mut out): (Vec<String>, Vec<String>) = (vec![], vec![]);
    let own = |t: &[u8]| String::from_utf8_lossy(t).into_owned();
    while out.len() < p.rows {
        let head = b.note(12, 0)?;
        let page = unsnap(b.take(head.whole(3)? as usize)?, head.whole(2)? as usize)?;
        match head.whole(1)? {
            2 => book = texts(&page)?.into_iter().map(own).collect(),
            0 => {
                let about = head.at(5)?;
                let count = about.whole(1)? as usize;
                let marks = u32::from_le_bytes(page.get(..4)?.try_into().ok()?) as usize;
                let there = packed(page.get(4..4 + marks)?, 1, count)?;
                let (body, full) = (page.get(4 + marks..)?, there.iter().sum());
                let mut found = match about.whole(2)? {
                    0 => texts(body)?.into_iter().map(own).collect::<Vec<_>>(),
                    2 | 8 => packed(&body[1..], u32::from(body[0]), full)?.into_iter().map(|i| book.get(i).cloned()).collect::<Option<_>>()?,
                    _ => return None,
                }
                .into_iter();
                for t in there {
                    out.push(if t == 1 { found.next()? } else { String::new() });
                }
            }
            _ => return None,
        }
    }
    Some(out)
}

#[cfg(test)]
mod tests {
    use super::*;
    #[test]
    fn small_parts_unpack() {
        // "abcd" and then four and eight letters back.
        assert_eq!(unsnap(&[12, 3 << 2, b'a', b'b', b'c', b'd', 1 | 4 << 2, 4], 99).unwrap(), b"abcdabcdabcd");
        assert!(unsnap(&[12, 0, b'a'], 99).is_none());
        assert_eq!(packed(&[6, 1, 3, 0b1000_1000, 0b1100_0110, 0b1111_1010], 3, 11).unwrap(), [1, 1, 1, 0, 1, 2, 3, 4, 5, 6, 7]);
        assert_eq!(texts(&[2, 0, 0, 0, b'h', b'i']).unwrap(), [b"hi"]);
    }
}
