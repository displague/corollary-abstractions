//! Sums of whole numbers too large for the rest: 2^200, 50!, and long products.
//! Every digit is worked out. A message with any other word in it is not one.

/// Parts of a billion, the smallest first.
#[derive(Clone, Debug, PartialEq, Eq)]
struct Big(Vec<u32>);

const PART: u64 = 1_000_000_000;
/// Nobody reads more digits than this, and nobody waits for them.
const LONGEST: usize = 4000;
const SHOWN: usize = 320;

impl Big {
    fn of(digits: &str) -> Self {
        let parts = digits.as_bytes().rchunks(9).map(|p| p.iter().fold(0, |n, d| n * 10 + u32::from(d - b'0'))).collect();
        Self(parts).trim()
    }

    fn trim(mut self) -> Self {
        while self.0.len() > 1 && self.0.last() == Some(&0) {
            self.0.pop();
        }
        self
    }

    fn text(&self) -> String {
        let mut out = self.0.last().map_or("0".into(), u32::to_string);
        self.0.iter().rev().skip(1).for_each(|p| out.push_str(&format!("{p:09}")));
        out
    }

    fn add(&self, o: &Self) -> Self {
        let (mut out, mut over) = (vec![], 0);
        for i in 0..self.0.len().max(o.0.len()) {
            let n = u64::from(*self.0.get(i).unwrap_or(&0)) + u64::from(*o.0.get(i).unwrap_or(&0)) + over;
            out.push((n % PART) as u32);
            over = n / PART;
        }
        out.push(over as u32);
        Self(out).trim()
    }

    /// None below zero.
    fn less(&self, o: &Self) -> Option<Self> {
        let (mut out, mut under) = (vec![], 0);
        for i in 0..self.0.len().max(o.0.len()) {
            let n = i64::from(*self.0.get(i).unwrap_or(&0)) - i64::from(*o.0.get(i).unwrap_or(&0)) - under;
            under = i64::from(n < 0);
            out.push((n + under * PART as i64) as u32);
        }
        (under == 0).then(|| Self(out).trim())
    }

    fn times(&self, o: &Self) -> Option<Self> {
        if (self.0.len() + o.0.len()) * 9 > LONGEST {
            return None;
        }
        let mut out = vec![0u64; self.0.len() + o.0.len() + 1];
        for (i, &a) in self.0.iter().enumerate() {
            let mut over = 0;
            for (j, &b) in o.0.iter().enumerate() {
                let n = out[i + j] + u64::from(a) * u64::from(b) + over;
                out[i + j] = n % PART;
                over = n / PART;
            }
            out[i + o.0.len()] += over;
        }
        Some(Self(out.into_iter().map(|n| n as u32).collect()).trim())
    }

    fn small(&self) -> Option<u32> {
        (self.0.len() == 1).then_some(self.0[0])
    }

    fn power(&self, n: &Self) -> Option<Self> {
        let n = n.small().filter(|n| *n <= 20_000)?;
        (0..n).try_fold(Self(vec![1]), |x, _| x.times(self))
    }

    fn factorial(&self) -> Option<Self> {
        let n = self.small().filter(|n| *n <= 1500)?;
        (2..=n).try_fold(Self(vec![1]), |x, k| x.times(&Self(vec![k])))
    }
}

/// The number, or that it is too long. None when the message is anything else.
pub(crate) fn hear(raw: &str) -> Option<String> {
    let mut text = raw.trim().to_lowercase().replace(['’', '‘'], "'");
    for start in ["what is ", "what's ", "whats ", "calculate ", "compute ", "work out ", "how much is ", "evaluate ", "find ", "what does ", "the value of "] {
        text = text.strip_prefix(start).map(str::to_owned).unwrap_or(text);
    }
    let text = text.trim_end_matches(['?', '.', ' ', '=']).trim_end_matches(" equal").trim_end_matches(" exactly");
    let text = [("**", "^"), ("raised to the power of", "^"), ("to the power of", "^"), ("to the power", "^"), ("raised to", "^"), ("multiplied by", "*"), ("times", "*"), ("plus", "+"), ("minus", "-"), ("×", "*"), ("·", "*"), (" x ", "*"), ("squared", "^2"), ("cubed", "^3"), ("factorial", "!")]
        .iter()
        .fold(text.to_owned(), |t, (a, b)| t.replace(a, b));
    let c: Vec<char> = text.chars().filter(|c| !c.is_whitespace()).collect();
    if !c.iter().all(|c| c.is_ascii_digit() || "+-*^!(),".contains(*c)) || !c.iter().any(|c| "+-*^!".contains(*c)) {
        return None;
    }
    // "3,4" is a list, and "1,200" a number.
    let text: String = c.iter().collect();
    for (i, _) in text.match_indices(',') {
        let after = &text[i + 1..];
        let digits = after.chars().take_while(char::is_ascii_digit).count();
        if digits != 3 || !text[..i].ends_with(|c: char| c.is_ascii_digit()) {
            return None;
        }
    }
    // Two numbers with only a space between them are not one.
    if raw.split_whitespace().collect::<Vec<_>>().windows(2).any(|w| w[0].ends_with(|c: char| c.is_ascii_digit()) && w[1].starts_with(|c: char| c.is_ascii_digit())) {
        return None;
    }
    let c: Vec<char> = text.chars().filter(|c| *c != ',').collect();
    let mut at = 0;
    let mut long = false;
    let n = sum(&c, &mut at, &mut long);
    if long {
        return Some("That number has thousands of digits, more than I write out.".into());
    }
    let digits = n.filter(|_| at == c.len())?.text();
    Some(if digits.len() > SHOWN { format!("That has {} digits. It starts with {}... and ends with ...{}.", digits.len(), &digits[..30], &digits[digits.len() - 12..]) } else { format!("{digits}.") })
}

fn sum(c: &[char], at: &mut usize, long: &mut bool) -> Option<Big> {
    let mut a = product(c, at, long)?;
    while let Some(op @ ('+' | '-')) = c.get(*at) {
        *at += 1;
        let b = product(c, at, long)?;
        a = if *op == '+' { a.add(&b) } else { a.less(&b)? };
    }
    Some(a)
}

fn product(c: &[char], at: &mut usize, long: &mut bool) -> Option<Big> {
    let mut a = power(c, at, long)?;
    while c.get(*at) == Some(&'*') {
        *at += 1;
        let b = power(c, at, long)?;
        a = a.times(&b).or_else(|| { *long = true; None })?;
    }
    Some(a)
}

/// 2^3^2 is 2^9.
fn power(c: &[char], at: &mut usize, long: &mut bool) -> Option<Big> {
    let mut a = if c.get(*at) == Some(&'(') {
        *at += 1;
        let a = sum(c, at, long)?;
        (c.get(*at) == Some(&')')).then(|| *at += 1)?;
        a
    } else {
        let from = *at;
        while c.get(*at).is_some_and(char::is_ascii_digit) {
            *at += 1;
        }
        (*at > from && *at - from < 400).then(|| Big::of(&c[from..*at].iter().collect::<String>()))?
    };
    if c.get(*at) == Some(&'!') && c.get(*at + 1) != Some(&'!') {
        *at += 1;
        a = a.factorial().or_else(|| { *long = true; None })?;
    }
    if c.get(*at) == Some(&'^') {
        *at += 1;
        let n = power(c, at, long)?;
        a = if a.small().is_some_and(|a| a < 2) { if n.small() == Some(0) { Big(vec![1]) } else { a } } else { a.power(&n).or_else(|| { *long = true; None })? };
    }
    Some(a)
}

#[cfg(test)]
mod tests {
    use super::hear;

    #[test]
    fn every_digit_is_right() {
        for (ask, want) in [
            ("What is 2^200?", "1606938044258990275541962092341162602522202993782792835301376."),
            ("3^50", "717897987691852588770249."),
            ("what is 2 to the power of 64", "18446744073709551616."),
            ("12345678901234567890 * 98765432109876543210", "1219326311370217952237463801111263526900."),
            ("calculate 25!", "15511210043330985984000000."),
            ("2^3^2", "512."),
            ("(2+3)*10^20 - 1", "499999999999999999999."),
            ("0^0", "1."),
            ("1,000,000 times 1,000,000", "1000000000000."),
        ] {
            assert_eq!(hear(ask).as_deref(), Some(want), "{ask}");
        }
        assert!(hear("what is 10^400").unwrap().starts_with("That has 401 digits."));
        assert!(hear("9^99999").unwrap().contains("more than I write out"));
        for other in ["I have 5!", "3, 4", "what is 2", "3 4 + 1", "5 - 9", "2^", "call 555-1234 now", "1.5 * 2", "2^-1"] {
            assert_eq!(hear(other), None, "{other}");
        }
    }
}
