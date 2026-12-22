//! Batch interface to the scalar executor. No state passes between rows.
#![forbid(unsafe_code)]

use corollary_executor::{corollary_calculate, corollary_transition};
use std::io::{self, BufRead, BufWriter, Read, Write};

// Six signed decimal i64s, each up to 20 bytes, plus separators and LF.
const MAX_ROW_BYTES: u64 = 6 * 21;

fn parse_row(line: &str) -> Option<[i64; 6]> {
    let mut fields = line.strip_suffix('\n')?.split(' ');
    let mut values = [0; 6];
    for value in &mut values {
        *value = fields.next()?.parse().ok()?;
    }
    fields.next().is_none().then_some(values)
}

fn stream(mut input: impl BufRead, mut output: impl Write) -> io::Result<()> {
    let mut line = String::with_capacity(MAX_ROW_BYTES as usize);
    loop {
        line.clear();
        if input.by_ref().take(MAX_ROW_BYTES).read_line(&mut line)? == 0 {
            return output.flush();
        }
        let [op, a, b, tag, old, payload] = parse_row(&line)
            .ok_or_else(|| io::Error::new(io::ErrorKind::InvalidData, "malformed executor row"))?;
        let result = corollary_calculate(op, a, b);
        let next = corollary_transition(tag, old, payload);
        writeln!(output, "{result} {next}")?;
    }
}

fn main() -> io::Result<()> {
    stream(io::stdin().lock(), BufWriter::new(io::stdout().lock()))
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn ordered_rows_use_their_own_old_value_and_independent_error_sentinels() {
        let input = b"1 6 8 0 -1 5\n3 4 2 1 -1 9\n3 1 2 2 7 0\n2 3 4 9 1 1\n";
        let mut output = Vec::new();
        stream(&input[..], &mut output).unwrap();
        assert_eq!(
            output,
            b"-2 5\n2 -1\n-9223372036854775808 7\n12 -9223372036854775808\n"
        );
    }

    #[test]
    fn malformed_rows_stop_the_batch() {
        for bad in [
            "\n",
            "0 1 2 0 3\n",
            "0 1 2 0 3 4 5\n",
            "0 1 2 0 3 x\n",
            "0 1 2 0 3 9223372036854775808\n",
            "0 1 2 0 3 ４\n",
            "0  1 2 0 3 4\n",
            "0 1 2 0 3 4\r\n",
            "0 1 2 0 3 4",
        ] {
            let input = format!("0 1 2 0 3 4\n{bad}");
            let mut output = Vec::new();
            let err = stream(input.as_bytes(), &mut output).unwrap_err();
            assert_eq!(err.kind(), io::ErrorKind::InvalidData, "{bad:?}");
            assert_eq!(output, b"3 4\n");
        }
    }
}
