//! A small JSON reader and writer. Shared with `build.rs`, so it uses nothing
//! else from the crate.

#[derive(Clone, Debug, PartialEq)]
pub enum Json {
    Null,
    Bool(bool),
    /// As written.
    Number(String),
    Text(String),
    List(Vec<Json>),
    /// In the order written.
    Map(Vec<(String, Json)>),
}

#[allow(dead_code)]
impl Json {
    pub fn read(text: &str) -> Result<Self, String> {
        let mut r = Reader { text, at: 0 };
        let value = r.value(0)?;
        r.space();
        if r.at == text.len() { Ok(value) } else { Err(format!("unexpected text at byte {}", r.at)) }
    }
    pub fn get(&self, key: &str) -> Option<&Json> {
        match self {
            // The last one wins, as in most readers.
            Self::Map(m) => m.iter().rev().find(|(k, _)| k == key).map(|(_, v)| v),
            _ => None,
        }
    }
    pub fn text(&self) -> Option<&str> {
        if let Self::Text(t) = self { Some(t) } else { None }
    }
    pub fn list(&self) -> Option<&[Json]> {
        if let Self::List(l) = self { Some(l) } else { None }
    }
}

/// `text` as a JSON string.
#[allow(dead_code)]
pub fn quoted(text: &str) -> String {
    let mut out = String::with_capacity(text.len() + 2);
    out.push('"');
    for c in text.chars() {
        match c {
            '"' => out.push_str("\\\""),
            '\\' => out.push_str("\\\\"),
            '\n' => out.push_str("\\n"),
            '\r' => out.push_str("\\r"),
            '\t' => out.push_str("\\t"),
            c if u32::from(c) < 0x20 => out.push_str(&format!("\\u{:04x}", u32::from(c))),
            c => out.push(c),
        }
    }
    out.push('"');
    out
}

struct Reader<'a> {
    text: &'a str,
    at: usize,
}

impl Reader<'_> {
    fn peek(&self) -> Option<u8> {
        self.text.as_bytes().get(self.at).copied()
    }
    fn space(&mut self) {
        while matches!(self.peek(), Some(b' ' | b'\n' | b'\r' | b'\t')) {
            self.at += 1;
        }
    }
    fn take(&mut self, want: &str) -> bool {
        let yes = self.text.as_bytes()[self.at..].starts_with(want.as_bytes());
        self.at += if yes { want.len() } else { 0 };
        yes
    }
    fn bad<T>(&self) -> Result<T, String> {
        Err(format!("unexpected text at byte {}", self.at))
    }

    fn value(&mut self, deep: usize) -> Result<Json, String> {
        // A request cannot run the stack out.
        if deep > 100 {
            return Err("nested too deeply".into());
        }
        self.space();
        match self.peek() {
            Some(b'{') => {
                self.at += 1;
                let mut out = vec![];
                self.space();
                if self.take("}") {
                    return Ok(Json::Map(out));
                }
                loop {
                    self.space();
                    let key = self.string()?;
                    self.space();
                    if !self.take(":") {
                        return self.bad();
                    }
                    out.push((key, self.value(deep + 1)?));
                    self.space();
                    if self.take("}") {
                        return Ok(Json::Map(out));
                    }
                    if !self.take(",") {
                        return self.bad();
                    }
                }
            }
            Some(b'[') => {
                self.at += 1;
                let mut out = vec![];
                self.space();
                if self.take("]") {
                    return Ok(Json::List(out));
                }
                loop {
                    out.push(self.value(deep + 1)?);
                    self.space();
                    if self.take("]") {
                        return Ok(Json::List(out));
                    }
                    if !self.take(",") {
                        return self.bad();
                    }
                }
            }
            Some(b'"') => self.string().map(Json::Text),
            Some(b'-' | b'0'..=b'9') => {
                let from = self.at;
                while matches!(self.peek(), Some(b'-' | b'+' | b'.' | b'e' | b'E' | b'0'..=b'9')) {
                    self.at += 1;
                }
                let n = &self.text[from..self.at];
                if n.parse::<f64>().is_ok() { Ok(Json::Number(n.into())) } else { self.bad() }
            }
            _ if self.take("null") => Ok(Json::Null),
            _ if self.take("true") => Ok(Json::Bool(true)),
            _ if self.take("false") => Ok(Json::Bool(false)),
            _ => self.bad(),
        }
    }

    fn four(&mut self) -> Result<u32, String> {
        let hex = self.text.get(self.at..self.at + 4).filter(|h| h.chars().all(|c| c.is_ascii_hexdigit()));
        let Some(code) = hex.and_then(|h| u32::from_str_radix(h, 16).ok()) else { return self.bad() };
        self.at += 4;
        Ok(code)
    }

    fn string(&mut self) -> Result<String, String> {
        if !self.take("\"") {
            return self.bad();
        }
        let mut out = String::new();
        loop {
            let Some(c) = self.text[self.at..].chars().next() else { return self.bad() };
            self.at += c.len_utf8();
            match c {
                '"' => return Ok(out),
                '\\' => {
                    let Some(e) = self.peek() else { return self.bad() };
                    self.at += 1;
                    out.push(match e {
                        b'n' => '\n',
                        b't' => '\t',
                        b'r' => '\r',
                        b'b' => '\u{8}',
                        b'f' => '\u{c}',
                        b'"' | b'\\' | b'/' => char::from(e),
                        b'u' => {
                            let mut code = self.four()?;
                            if (0xD800..0xDC00).contains(&code) && self.take("\\u") {
                                let low = self.four()?;
                                if !(0xDC00..0xE000).contains(&low) {
                                    return self.bad();
                                }
                                code = 0x10000 + ((code - 0xD800) << 10) + (low - 0xDC00);
                            }
                            char::from_u32(code).unwrap_or('\u{fffd}')
                        }
                        _ => return self.bad(),
                    });
                }
                c if u32::from(c) < 0x20 => return self.bad(),
                c => out.push(c),
            }
        }
    }
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn it_reads_what_it_writes_and_refuses_the_rest() {
        let hard = "a \"b\" \\ \n\t\u{1} é 😀";
        assert_eq!(Json::read(&quoted(hard)), Ok(Json::Text(hard.into())));
        assert_eq!(Json::read(r#""\ud83d\ude00\u00e9""#), Ok(Json::Text("😀é".into())));
        let v = Json::read(r#" {"a": [1, -2.5e3, true, null], "b": {}} "#).unwrap();
        assert_eq!(v.get("a").and_then(Json::list).map(<[Json]>::len), Some(4));
        for bad in ["", "{", "[1,]", "{\"a\" 1}", "1 2", "\"\\x\"", "nul", "-", "\"a", "\"\\u12", "\"\\ud83d\\u0041\""] {
            assert!(Json::read(bad).is_err(), "{bad}");
        }
        assert!(Json::read(&"[".repeat(100_000)).is_err());
    }
}
