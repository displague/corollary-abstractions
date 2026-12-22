//! LF-delimited interface to the shared expression interpreter.
#![forbid(unsafe_code)]

use corollary_executor::expression::{
    BYTES,
    Value::{Bool, Int},
    evaluate,
};
use std::io::{self, BufRead, Read, Write};

fn run(mut input: impl BufRead, mut output: impl Write) -> io::Result<()> {
    let mut line = Vec::with_capacity(BYTES + 2);
    loop {
        line.clear();
        if input
            .by_ref()
            .take((BYTES + 2) as u64)
            .read_until(b'\n', &mut line)?
            == 0
        {
            return Ok(());
        }
        if line.ends_with(b"\n") {
            line.pop();
            if line.ends_with(b"\r") {
                line.pop();
            }
        } else if line.len() > BYTES {
            input.skip_until(b'\n')?;
        }
        match evaluate(&line) {
            Some(Int(n)) => writeln!(output, "{n}")?,
            Some(Bool(true)) => writeln!(output, "True")?,
            Some(Bool(false)) => writeln!(output, "False")?,
            None => writeln!(output, "unsupported")?,
        }
        output.flush()?;
    }
}

fn main() -> io::Result<()> {
    run(io::stdin().lock(), io::stdout().lock())
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn line_limits_recover_on_next_request() {
        let input = format!(
            "{}3?\r\n{}1+1\nfalse?\n2+2",
            " ".repeat(1022),
            "x".repeat(4096)
        );
        let mut output = Vec::new();
        run(input.as_bytes(), &mut output).unwrap();
        assert_eq!(output, b"3\nunsupported\nFalse\n4\n");
    }
}
