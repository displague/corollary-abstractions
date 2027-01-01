//! Whole short sentences matched against written patterns. Nothing may be left
//! over, so a pattern never answers half of what was said.
use std::ops::Range;

#[derive(Clone, Debug, PartialEq, Eq)]
pub(crate) struct Word {
    pub(crate) key: String,
    /// As typed. Empty for the second half of "I'm".
    pub(crate) shown: String,
}

/// What "I'm" and "whats" stand for.
fn whole(key: &str) -> Option<(&'static str, &'static str)> {
    Some(match key {
        "i'm" | "im" => ("i", "am"),
        "i've" | "ive" => ("i", "have"),
        "i'd" => ("i", "would"),
        "i'll" => ("i", "will"),
        "it's" | "its" => ("it", "is"),
        "that's" | "thats" => ("that", "is"),
        "what's" | "whats" | "wat's" => ("what", "is"),
        "where's" | "wheres" | "where'd" => ("where", "is"),
        "there's" | "theres" => ("there", "is"),
        "who's" | "whos" => ("who", "is"),
        "how's" | "hows" => ("how", "is"),
        "name's" => ("name", "is"),
        "favorite's" | "favourite's" => ("favorite", "is"),
        "you're" | "youre" => ("you", "are"),
        "don't" | "dont" => ("do", "not"),
        "didn't" | "didnt" => ("did", "not"),
        "isn't" | "isnt" => ("is", "not"),
        "can't" | "cant" | "cannot" => ("can", "not"),
        "let's" | "lets" => ("let", "us"),
        _ => return None,
    })
}

fn usual(key: &str) -> &str {
    match key {
        "u" => "you",
        "wat" | "wot" | "waht" => "what",
        "wich" | "whitch" => "which",
        "avg" => "average",
        "yrs" => "years",
        "ur" => "your",
        "favourite" | "fav" | "fave" => "favorite",
        "favourites" | "favorites" | "faves" => "favorite",
        "r" => "are",
        "colour" => "color",
        "wanna" => "want",
        "really" | "absolutely" | "totally" | "honestly" | "literally" | "definitely" | "truly" => "really",
        k => k,
    }
}

/// A sentence, and whether it asks. Commas are words of their own.
pub(crate) fn sentences(raw: &str) -> Vec<(Vec<Word>, bool)> {
    let mut raw = raw.to_owned();
    for face in [":)", ":-)", ";)", ":(", ":-(", ":D", ":P", "<3", "xD"] {
        if raw.ends_with(face) || raw.contains(&format!("{face} ")) {
            raw = raw.replace(face, " ");
        }
    }
    let text: String = raw.chars().map(|c| if matches!(c, '’' | '‘') { '\'' } else { c }).collect();
    let chars: Vec<char> = text.chars().collect();
    let (mut out, mut words, mut word) = (vec![], vec![], String::new());
    let push = |word: &mut String, words: &mut Vec<Word>| {
        if word.is_empty() {
            return;
        }
        let shown = std::mem::take(word);
        let key = shown.to_lowercase();
        if let Some((a, b)) = whole(&key) {
            words.push(Word { key: a.into(), shown });
            words.push(Word { key: b.into(), shown: String::new() });
        } else {
            words.push(Word { key: usual(&key).into(), shown });
        }
    };
    for (i, &c) in chars.iter().enumerate() {
        let inside = i > 0
            && chars[i - 1].is_alphanumeric()
            && chars.get(i + 1).is_some_and(|c| c.is_alphanumeric());
        match c {
            // "3.5", "1,200", "O'Neill", "Anne-Marie"
            '.' | ',' if inside && chars[i - 1].is_ascii_digit() && chars[i + 1].is_ascii_digit() => word.push(c),
            '\'' | '-' if inside && chars[i - 1].is_alphabetic() => word.push(c),
            '.' | '!' | '?' | ';' => {
                push(&mut word, &mut words);
                if !words.is_empty() {
                    out.push((std::mem::take(&mut words), c == '?'));
                } else if c == '?' && let Some(last) = out.last_mut() {
                    last.1 = true;
                }
            }
            ',' | ':' if c == ',' || chars.get(i + 1).is_some_and(|c| c.is_whitespace()) => {
                push(&mut word, &mut words);
                words.push(Word { key: ",".into(), shown: ",".into() });
            }
            c if c.is_whitespace() => push(&mut word, &mut words),
            c if c.is_alphanumeric() || c == '\'' => {
                // "30%" and "x2" stay apart.
                if !c.is_alphanumeric() && word.is_empty() {
                    continue;
                }
                word.push(c);
            }
            // Smileys say nothing. Signs do.
            c if c.is_ascii_punctuation() || matches!(c, '×' | '÷' | '−') => {
                push(&mut word, &mut words);
                words.push(Word { key: c.to_string(), shown: c.to_string() });
            }
            _ => push(&mut word, &mut words),
        }
    }
    push(&mut word, &mut words);
    if !words.is_empty() {
        out.push((words, false));
    }
    out
}

/// Text as it was typed.
pub(crate) fn shown(words: &[Word]) -> String {
    let mut out = String::new();
    for w in words.iter().filter(|w| !w.shown.is_empty()) {
        if !out.is_empty() && w.shown != "," {
            out.push(' ');
        }
        out.push_str(&w.shown);
    }
    out
}

/// "my ?own name is *" : words, "a|b" for either, "?" for may be left out, "*"
/// for one word or more. Gives what each "*" stands for.
pub(crate) fn fit(pattern: &str, words: &[Word]) -> Option<Vec<Range<usize>>> {
    fn go(pattern: &[&str], words: &[Word], at: usize, found: &mut Vec<Range<usize>>) -> bool {
        let Some((first, rest)) = pattern.split_first() else {
            return at == words.len();
        };
        if *first == "*" {
            for end in at + 1..=words.len() {
                found.push(at..end);
                if go(rest, words, end, found) {
                    return true;
                }
                found.pop();
            }
            return false;
        }
        let (maybe, options) = first.strip_prefix('?').map_or((false, *first), |p| (true, p));
        if words.get(at).is_some_and(|w| options.split('|').any(|o| o == w.key)) && go(rest, words, at + 1, found) {
            return true;
        }
        maybe && go(rest, words, at, found)
    }
    let pattern: Vec<&str> = pattern.split_whitespace().collect();
    let mut found = vec![];
    go(&pattern, words, 0, &mut found).then_some(found)
}

/// The first pattern that fits, and what its stars stand for.
pub(crate) fn any<'a>(patterns: &[&str], words: &'a [Word]) -> Option<Vec<&'a [Word]>> {
    patterns.iter().find_map(|p| Some(fit(p, words)?.into_iter().map(|r| &words[r]).collect()))
}

/// Words that only open or close a sentence.
pub(crate) fn bare<'a>(mut words: &'a [Word], open: &[&str], close: &[&str]) -> &'a [Word] {
    loop {
        let before = words.len();
        if let Some((w, rest)) = words.split_first()
            && (w.key == "," || open.contains(&w.key.as_str()))
        {
            words = rest;
        }
        if let Some((w, rest)) = words.split_last()
            && (w.key == "," || close.contains(&w.key.as_str()))
        {
            words = rest;
        }
        if words.len() == before {
            return words;
        }
    }
}

#[cfg(test)]
mod tests {
    use super::*;

    fn one(text: &str) -> Vec<Word> {
        sentences(text).remove(0).0
    }

    #[test]
    fn a_pattern_fits_all_or_nothing() {
        let words = one("My name's Anne-Marie");
        assert_eq!(any(&["my name is *"], &words).map(|f| shown(f[0])).as_deref(), Some("Anne-Marie"));
        assert!(any(&["my name"], &words).is_none());
        assert!(any(&["my ?first|last name is anne-marie"], &words).is_some());
    }

    #[test]
    fn sentences_keep_numbers_and_questions() {
        let s = sentences("It's 3.5, or 1,200? Yes!! ok");
        assert_eq!(s.len(), 3);
        assert!(s[0].1 && !s[1].1);
        assert_eq!(shown(&s[0].0), "It's 3.5, or 1,200");
    }
}
