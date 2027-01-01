//! "Suppose x is 4." A letter stands for a number until it gets another one.
use crate::carry::Ratio;

#[derive(Clone, Debug, Default)]
pub(crate) struct Letters(Vec<(char, String)>);

pub(crate) enum Put {
    /// Nothing here is about a letter.
    No,
    Said(String),
    /// The message with the numbers in place of their letters.
    Message(String),
}

/// "x is 4", "a = 3, b = 5" and "a equals 3 and b equals 5".
fn given(text: &str) -> Option<Vec<(char, String)>> {
    let text = text.trim().trim_end_matches(['.', '?', '!', ',', ' ']).replace('=', " = ").replace(" equal to ", " = ").replace(" equals ", " = ").replace(" is = ", " = ").replace(" is ", " = ").replace(" be ", " = ").replace(" and ", ", ");
    text.split(',')
        .filter(|p| !p.trim().is_empty())
        .map(|p| {
            let (a, b) = p.split_once(" = ")?;
            let (mut a, b) = (a.trim().chars(), b.trim());
            let (letter, None) = (a.next()?, a.next()) else { return None };
            (letter.is_ascii_alphabetic() && Ratio::parse(b.strip_prefix('-').unwrap_or(b)).is_some()).then(|| (letter.to_ascii_lowercase(), b.to_owned()))
        })
        .collect::<Option<Vec<_>>>()
        .filter(|g| !g.is_empty())
}

/// The numbers, where the letters are part of a sum. None when there are none.
fn put(text: &str, all: &[(char, String)]) -> Option<String> {
    let c: Vec<char> = text.chars().collect();
    let (mut out, mut i, mut any) = (String::new(), 0, false);
    while i < c.len() {
        if !c[i].is_ascii_alphanumeric() {
            out.push(c[i]);
            i += 1;
            continue;
        }
        let from = i;
        while i < c.len() && (c[i].is_ascii_alphanumeric() || c[i] == '\'') {
            i += 1;
        }
        let word = &c[from..i];
        let letters: Vec<char> = word.iter().copied().skip_while(char::is_ascii_digit).collect();
        let near = |at: Option<char>| at.is_some_and(|c| "+-*/^=<>≤≥()²³".contains(c));
        let sum = near(c[..from].iter().rev().copied().find(|c| *c != ' ')) || near(c[i..].iter().copied().find(|c| *c != ' ')) || letters.len() < word.len();
        let values: Option<Vec<&str>> = letters.iter().map(|l| all.iter().find(|a| a.0 == l.to_ascii_lowercase()).map(|a| a.1.as_str())).collect();
        match values.filter(|v| !v.is_empty() && v.len() <= 3 && (sum || v.len() == 1 && !matches!(letters[0], 'a' | 'A' | 'i' | 'I'))) {
            Some(v) => {
                any = true;
                let mut parts: Vec<String> = v.iter().map(|v| if v.starts_with('-') || v.contains('/') { format!("({v})") } else { (*v).to_owned() }).collect();
                if letters.len() < word.len() {
                    parts.insert(0, word[..word.len() - letters.len()].iter().collect());
                }
                // "1/ab" is one over both.
                let under = out.trim_end().ends_with(['/', '^']) && parts.len() > 1;
                out.push_str(&if under { format!("({})", parts.join("*")) } else { parts.join("*") });
            }
            None => out.extend(word),
        }
    }
    any.then_some(out)
}

impl Letters {
    pub(crate) fn hear(&mut self, raw: &str) -> Put {
        if !raw.is_ascii() && !raw.contains(['≤', '≥', '²', '³', '’']) || raw.contains('"') {
            return Put::No;
        }
        let low = raw.trim().to_ascii_lowercase();
        let asks = |t: &str| ["what", "how much", "calculate", "compute", "find", "evaluate", "work out", "is ", "check"].iter().any(|w| t.trim_start().starts_with(w));
        // "Suppose x is 4." and "Suppose x is 4. What is x + 1?"
        for start in ["suppose that ", "suppose ", "let's say ", "lets say ", "let ", "say ", "assume that ", "assume ", "given that ", "given ", "if ", "when "] {
            let Some(rest) = low.strip_prefix(start) else { continue };
            if !matches!(start, "if " | "when ") && let Some(all) = given(rest) {
                let text = all.iter().map(|(l, n)| format!("{l} = {n}")).collect::<Vec<_>>().join(" and ");
                self.0.retain(|old| !all.iter().any(|a| a.0 == old.0));
                self.0.extend(all);
                return Put::Said(format!("All right, {text}."));
            }
            for (i, _) in rest.match_indices([',', '.', ';']) {
                let (head, tail) = (&rest[..i], rest[i + 1..].trim_start_matches([' ', ',']));
                if asks(tail) && let Some(all) = given(head) {
                    self.0.retain(|old| !all.iter().any(|a| a.0 == old.0));
                    self.0.extend(all);
                    return self.within(tail);
                }
            }
            return Put::No;
        }
        // "Check a^2 + b^2 >= 2ab for a = 3, b = 5"
        for join in [" for ", " when ", " where ", " with ", " if ", " at "] {
            if let Some((head, tail)) = low.rsplit_once(join) && let Some(all) = given(tail) && let Some(text) = put(head, &all) {
                return Put::Message(text + if low.ends_with('?') { "?" } else { "" });
            }
        }
        // An equation is solved for its letter, and a claim about all x is about all.
        if self.0.is_empty() || !asks(&low) || low.contains(" all ") || low.contains(" every ") || low.contains("always") || low.contains("solve") || low.contains(" any ") {
            return Put::No;
        }
        self.within(&low)
    }

    fn within(&self, text: &str) -> Put {
        let plain = text.trim_end_matches(['?', '.', ' ']);
        for ask in ["what is ", "what's ", "whats "] {
            if let Some(l) = plain.strip_prefix(ask).filter(|l| l.len() == 1) && let Some(a) = self.0.iter().find(|a| l.starts_with(a.0)) {
                return Put::Said(format!("You said {} = {}.", a.0, a.1));
            }
        }
        put(text, &self.0).map_or(Put::No, Put::Message)
    }
}

#[cfg(test)]
mod tests {
    use super::*;

    fn run(chat: &[&str]) -> String {
        let mut l = Letters::default();
        let mut out = String::new();
        for m in chat {
            out = match l.hear(m) {
                Put::No => "-".into(),
                Put::Said(t) => t,
                Put::Message(t) => format!("> {t}"),
            };
        }
        out
    }

    #[test]
    fn letters_stand_for_numbers() {
        assert_eq!(run(&["Suppose x is 4."]), "All right, x = 4.");
        assert_eq!(run(&["Suppose x is 4.", "What is x plus 1?"]), "> what is 4 plus 1?");
        assert_eq!(run(&["let a = 3 and b = 5", "what is 2ab"]), "> what is 2*3*5");
        assert_eq!(run(&["let a = 3", "what is a hexagon?"]), "-");
        assert_eq!(run(&["If x is 4, what is x + 1?"]), "> what is 4 + 1?");
        assert_eq!(run(&["Check a^2+b^2>=2ab for a=3, b=5"]), "> check 3^2+5^2>=2*3*5");
        assert_eq!(run(&["say x = 2", "what is x?"]), "You said x = 2.");
        assert_eq!(run(&["say x = 2", "let x be 7", "what is x?"]), "You said x = 7.");
        for other in ["Suppose p is true.", "Suppose it is 4.", "If x = 4 then x^2 = 16", "what is x + 1?", "I waited for a = long time", "Let me think", "3x + 4 = 19, what is x?"] {
            assert_eq!(run(&[other]), "-", "{other}");
        }
        assert_eq!(run(&["suppose x = 2", "Is x^2 >= 0 for all x?"]), "-");
    }
}
