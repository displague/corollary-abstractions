//! Knowledge of the world (ADR 0253). Simple English Wikipedia (CC BY-SA 3.0
//! and GFDL) stays in the Hugging Face cache. A small index says which article
//! has which title and opening words. A question finds articles, and the
//! sentence nearest to it is quoted with the article's name. Nothing is made up.
use crate::{encoder::Checker, meaning, parquet::{self, Piece}, store};
use std::{
    collections::{HashMap, HashSet},
    fs::File,
    path::PathBuf,
    sync::{Mutex, OnceLock},
};

pub(crate) const FILE: &str = "ordinary-world-v1.bin";
const MAGIC: &[u8] = b"CRW1";
const SIZE: u64 = 156_885_218;
/// How much of an article's opening is in the index.
const OPENING: usize = 1500;

/// The article file in the cache, if it is the pinned one.
pub(crate) fn articles() -> Option<PathBuf> {
    store::cached("datasets--wikimedia--wikipedia", Some("b04c8d1ceb2f5cd4588862100d08de323dccfbaa"), "20231101.simple/train-00000-of-00001.parquet").filter(|p| p.metadata().is_ok_and(|m| m.len() == SIZE))
}

const EMPTY: &[&str] = &[
    "a", "an", "the", "of", "in", "on", "at", "to", "for", "by", "with", "from", "and", "or", "is", "are", "was", "were", "be", "been", "it", "its", "he", "she", "they", "his", "her", "their", "this", "that", "these", "those", "as", "has", "have", "had", "who", "what", "when", "where", "which", "why", "how", "do", "does", "did", "can", "could", "will", "would", "not", "but", "also",
    "there", "one", "than", "then", "some", "many", "much", "into", "about", "after", "before", "only", "very", "i", "you", "me", "my", "we", "us", "so", "if", "no", "yes", "whose", "whom", "any", "all", "most", "more", "other", "may", "might", "should", "tell", "please", "ever", "actually", "really", "true", "called", "name", "names", "get", "got", "s", "t", "d", "ll", "re", "ve",
    "kind", "type", "sort", "thing", "something", "someone", "people", "person", "ok", "like",
];

fn plain(c: char) -> char {
    match c {
        'á' | 'à' | 'â' | 'ä' | 'ã' | 'å' | 'ā' => 'a',
        'é' | 'è' | 'ê' | 'ë' | 'ē' | 'ę' | 'ě' => 'e',
        'í' | 'ì' | 'î' | 'ï' | 'ī' => 'i',
        'ó' | 'ò' | 'ô' | 'ö' | 'õ' | 'ø' | 'ō' | 'ő' => 'o',
        'ú' | 'ù' | 'û' | 'ü' | 'ū' | 'ů' => 'u',
        'ç' | 'ć' | 'č' => 'c',
        'ñ' | 'ń' => 'n',
        'ł' => 'l',
        'š' | 'ś' => 's',
        'ž' | 'ź' | 'ż' => 'z',
        'ý' => 'y',
        '’' => '\'',
        c => c,
    }
}

pub(crate) fn pieces(text: &str) -> Vec<String> {
    let low: String = text.chars().flat_map(char::to_lowercase).map(plain).collect();
    low.split(|c: char| !c.is_alphanumeric() && c != '\'').map(|w| w.trim_matches('\'')).map(|w| w.strip_suffix("'s").unwrap_or(w)).filter(|w| !w.is_empty()).map(str::to_owned).collect()
}

/// "Invented", "inventor" and "invention" meet in "invent".
pub(crate) fn stem(w: &str) -> String {
    let same = match w {
        "tallest" | "tall" | "height" | "higher" | "highest" => "high",
        "biggest" | "bigger" | "big" | "larger" | "largest" => "large",
        "wrote" | "written" | "writer" | "author" | "writes" => "writ",
        "died" | "dies" | "death" | "dead" => "die",
        "born" | "birth" | "birthday" | "birthplace" => "born",
        "mice" => "mouse",
        "man" | "men" | "human" | "humans" | "person" | "persons" => "person",
        "feet" => "foot",
        "teeth" => "tooth",
        "won" | "winner" | "wins" | "winning" => "win",
        "began" | "begun" | "start" | "started" | "starts" => "begin",
        "built" | "building" | "builder" => "build",
        "discoverer" | "discovery" => "discover",
        "longest" | "length" => "long",
        "fastest" | "faster" | "speed" => "fast",
        "made" | "maker" | "makes" | "making" => "make",
        "ate" | "eaten" | "eats" | "eating" => "eat",
        "founded" | "founder" | "founding" => "found",
        "hottest" | "hotter" => "hot",
        "coldest" | "colder" => "cold",
        "smallest" | "smaller" => "small",
        "foundation" | "foundations" => "foundation",
        "ended" | "ends" | "ending" => "end",
        _ => "",
    };
    if !same.is_empty() {
        return same.into();
    }
    if w.chars().any(|c| c.is_ascii_digit()) {
        return w.into();
    }
    for (end, put) in [("ations", ""), ("ation", ""), ("ions", ""), ("ion", ""), ("ings", ""), ("ing", ""), ("ies", "y"), ("ors", ""), ("ers", ""), ("or", ""), ("er", ""), ("ed", ""), ("es", ""), ("s", ""), ("e", ""), ("ly", "")] {
        if let Some(s) = w.strip_suffix(end).filter(|s| s.chars().count() >= if end.len() > 2 { 4 } else { 3 }) {
            return if end == "s" && s.ends_with('s') { w.into() } else { format!("{}{put}", s.strip_suffix('e').unwrap_or(s)) };
        }
    }
    w.into()
}

/// "Mercury (planet)" is called Mercury.
pub(crate) fn spoken(title: &str) -> &str {
    title.split(" (").next().unwrap_or(title)
}

fn key(title: &str) -> String {
    let p = pieces(title);
    if p.len() > 1 && p[0] == "the" { p[1..].join(" ") } else { p.join(" ") }
}

/// An article that only lists others.
fn lists(text: &str) -> bool {
    let first: String = text.chars().take(160).collect();
    ["may mean", "may refer", "can mean", "could mean", "can refer", "could refer", "might mean", "may also"].iter().any(|k| first.contains(k))
}

/// The index, made once.
pub(crate) fn make() -> Option<Vec<u8>> {
    let path = articles()?;
    let blocks = parquet::blocks(&mut File::open(&path).ok()?, &["title", "text"])?;
    struct Row {
        title: String,
        long: u32,
        terms: Vec<(String, bool)>,
    }
    let threads = std::thread::available_parallelism().map_or(4, |n| n.get().div_ceil(2));
    let rows: Vec<Row> = std::thread::scope(|s| {
        let runs: Vec<_> = blocks
            .chunks(blocks.len().div_ceil(threads))
            .map(|c| {
                let path = &path;
                s.spawn(move || -> Option<Vec<Row>> {
                    let mut file = File::open(path).ok()?;
                    let mut out = vec![];
                    for b in c {
                        for (title, text) in parquet::column(&mut file, b[0])?.into_iter().zip(parquet::column(&mut file, b[1])?) {
                            let listed = lists(&text);
                            let opening: String = text.chars().take(if text.len() > 6000 { OPENING * 4 } else { OPENING }).collect();
                            let named: HashSet<String> = pieces(&title).iter().filter(|w| !EMPTY.contains(&w.as_str())).map(|w| stem(w)).collect();
                            let mut terms: Vec<(String, bool)> = named.iter().map(|w| (w.clone(), true)).collect();
                            if listed {
                                terms.clear();
                            } else {
                                let more: HashSet<String> = pieces(&opening).iter().filter(|w| !EMPTY.contains(&w.as_str())).map(|w| stem(w)).filter(|w| !named.contains(w)).collect();
                                terms.extend(more.into_iter().map(|w| (w, false)));
                            }
                            out.push(Row { title: title.replace('\n', " "), long: if listed { 0 } else { text.len() as u32 }, terms });
                        }
                    }
                    Some(out)
                })
            })
            .collect();
        runs.into_iter().map(|r| r.join().ok()?).collect::<Option<Vec<_>>>()
    })?
    .into_iter()
    .flatten()
    .collect();
    let mut all: HashMap<&str, Vec<u32>> = HashMap::new();
    for (i, r) in rows.iter().enumerate() {
        for (t, named) in &r.terms {
            all.entry(t).or_default().push((i as u32) << 1 | u32::from(*named));
        }
    }
    let mut terms: Vec<(&str, Vec<u32>)> = all.into_iter().collect();
    terms.sort_unstable();
    let whole = |n: usize| (n as u32).to_le_bytes();
    let mut out = [MAGIC, &whole(blocks.len())].concat();
    for p in blocks.iter().flatten() {
        out.extend(p.at.to_le_bytes());
        out.extend(whole(p.long));
        out.extend(whole(p.rows));
    }
    let titles = rows.iter().map(|r| r.title.as_str()).collect::<Vec<_>>().join("\n");
    out.extend([whole(rows.len()), whole(titles.len())].concat());
    out.extend(titles.as_bytes());
    rows.iter().for_each(|r| out.extend(r.long.to_le_bytes()));
    let names = terms.iter().map(|t| t.0).collect::<Vec<_>>().join("\n");
    out.extend([whole(terms.len()), whole(names.len())].concat());
    out.extend(names.as_bytes());
    let (mut ends, mut body) = (vec![], vec![]);
    for (_, found) in &terms {
        let mut last = 0;
        for &f in found {
            let mut n = f - last;
            last = f & !1;
            while n > 127 {
                body.push(n as u8 | 128);
                n >>= 7;
            }
            body.push(n as u8);
        }
        ends.extend(whole(body.len()));
    }
    out.extend(ends);
    out.extend(body);
    Some(out)
}

pub(crate) struct World {
    blocks: Vec<(usize, Piece)>,
    titles: Vec<&'static str>,
    long: Vec<u32>,
    terms: Vec<&'static str>,
    ends: Vec<u32>,
    body: &'static [u8],
    called: HashMap<String, Vec<u32>>,
    /// "Mozart", to the one most is written about.
    surnames: HashMap<String, u32>,
    path: PathBuf,
    /// Articles just read.
    recent: Mutex<HashMap<u32, Vec<String>>>,
}

static WORLD: OnceLock<Option<World>> = OnceLock::new();

pub(crate) fn world() -> Option<&'static World> {
    WORLD.get_or_init(|| World::load(&std::fs::read(meaning::place(FILE)?).ok()?.leak()[..])).as_ref()
}

/// What a sentence must have to answer.
#[derive(Clone, Copy, Debug, PartialEq, Eq)]
enum Want {
    Who,
    When,
    Where,
    Count,
    Why,
    Any,
}

pub(crate) struct Found {
    pub(crate) title: &'static str,
    pub(crate) text: String,
    pub(crate) article: u32,
    /// The sentence after the last one quoted.
    pub(crate) next: usize,
    pub(crate) sure: f32,
    pub(crate) passes: bool,
    pub(crate) cover: f32,
    pub(crate) near: f32,
    /// Who it says, when that was asked.
    pub(crate) names: Option<String>,
}

impl World {
    fn load(raw: &'static [u8]) -> Option<Self> {
        let path = articles()?;
        let mut at = 4;
        (raw.get(..4)? == MAGIC).then_some(())?;
        let mut take = |n: usize| {
            at += n;
            raw.get(at - n..at)
        };
        let whole = |b: &[u8]| u32::from_le_bytes([b[0], b[1], b[2], b[3]]);
        let count = whole(take(4)?) as usize;
        let (mut blocks, mut first) = (vec![], 0);
        for _ in 0..count {
            take(16)?;
            let p = take(16)?;
            let piece = Piece { at: u64::from_le_bytes(p[..8].try_into().ok()?), long: whole(&p[8..]) as usize, rows: whole(&p[12..]) as usize };
            blocks.push((first, piece));
            first += piece.rows;
        }
        let (rows, size) = (whole(take(4)?) as usize, whole(take(4)?) as usize);
        let titles: Vec<&str> = std::str::from_utf8(take(size)?).ok()?.split('\n').collect();
        let long: Vec<u32> = take(rows * 4)?.chunks_exact(4).map(whole).collect();
        let (many, size) = (whole(take(4)?) as usize, whole(take(4)?) as usize);
        let terms: Vec<&str> = std::str::from_utf8(take(size)?).ok()?.split('\n').collect();
        let ends = take(many * 4)?.chunks_exact(4).map(whole).collect();
        (titles.len() == rows && terms.len() == many).then_some(())?;
        let mut called: HashMap<String, Vec<u32>> = HashMap::with_capacity(rows);
        for (i, t) in titles.iter().enumerate() {
            called.entry(key(spoken(t))).or_default().push(i as u32);
        }
        let mut surnames: HashMap<String, u32> = HashMap::new();
        for (i, t) in titles.iter().enumerate().filter(|(i, t)| long[*i] >= 4000 && !t.contains([' ', '(']) | (t.split(' ').count() <= 4 && !t.contains('(')) && t.split(' ').all(|w| w.starts_with(char::is_uppercase) || matches!(w, "van" | "von" | "de" | "da" | "del"))) {
            // "Cleopatra VII" goes by her first name.
            let crowned = t.split(' ').next_back().is_some_and(|l| l.len() > 1 && l.chars().all(|c| matches!(c, 'I' | 'V' | 'X')));
            let Some(last) = (if crowned { t.split(' ').next().filter(|_| t.split(' ').count() == 2) } else { t.split(' ').next_back() }).filter(|l| l.len() < t.len()) else { continue };
            let best = surnames.entry(key(last)).or_insert(i as u32);
            if long[*best as usize] < long[i] {
                *best = i as u32;
            }
        }
        Some(Self { surnames, blocks, titles, long, terms, ends, body: &raw[at..], called, path, recent: Mutex::default() })
    }

    fn having(&self, term: &str) -> Vec<(u32, bool)> {
        let Ok(i) = self.terms.binary_search(&term) else { return vec![] };
        let from = if i == 0 { 0 } else { self.ends[i - 1] as usize };
        let (mut out, mut last, mut n, mut shift) = (vec![], 0u32, 0u32, 0);
        for b in &self.body[from..self.ends[i] as usize] {
            n |= u32::from(b & 127) << shift;
            shift += 7;
            if *b < 128 {
                let v = last + n;
                out.push((v >> 1, v & 1 == 1));
                last = v & !1;
                (n, shift) = (0, 0);
            }
        }
        out
    }

    /// "1912", "April 14", "2008 in film".
    fn dated(title: &str) -> bool {
        const MONTHS: &str = "january february march april may june july august september october november december";
        let p = pieces(title);
        p.len() <= 2 && p.iter().all(|w| w.chars().all(|c| c.is_ascii_digit() || c == 's') || MONTHS.split(' ').any(|m| m == w)) || p.len() > 1 && p[1] == "in"
    }

    /// A word one slip away that many articles have.
    fn meant(&self, t: &str) -> Option<String> {
        let c: Vec<char> = t.chars().collect();
        if c.len() < 5 {
            return None;
        }
        let size = |i: usize| self.ends[i] - if i == 0 { 0 } else { self.ends[i - 1] };
        let near = |w: &str| {
            let d: Vec<char> = w.chars().collect();
            if d.len().abs_diff(c.len()) > 1 || d.first() != c.first() {
                return false;
            }
            let same = c.iter().zip(&d).take_while(|(a, b)| a == b).count();
            let (a, b) = (&c[same..], &d[same..]);
            match a.len().cmp(&b.len()) {
                std::cmp::Ordering::Less => a == &b[1..],
                std::cmp::Ordering::Greater => &a[1..] == b,
                std::cmp::Ordering::Equal => a.get(1..) == b.get(1..) || a.len() > 1 && a[0] == b[1] && a[1] == b[0] && a[2..] == b[2..],
            }
        };
        let i = (0..self.terms.len()).filter(|&i| size(i) > 12 && near(self.terms[i])).max_by_key(|&i| size(i))?;
        Some(self.terms[i].to_owned())
    }

    /// The best-known article of this name: the one with most to say.
    pub(crate) fn named(&self, name: &str) -> Option<u32> {
        let k = key(name);
        let one = |k: &str| {
            // The plain title comes before "(film)" and the like.
            let show = |i: u32| ["film", "movie", "band", "album", "song", "channel", "TV", "series", "game", "novel", "magazine"].iter().any(|k| self.titles[i as usize].split_once(" (").is_some_and(|(_, r)| r.contains(k)));
            self.called.get(k)?.iter().copied().filter(|&i| self.long[i as usize] > 0 && !(show(i) && !k.contains(' '))).max_by_key(|&i| self.long[i as usize] as usize * if self.titles[i as usize].contains(" (") { 1 } else { 6 })
        };
        one(&k).or_else(|| one(k.strip_suffix("es")?)).or_else(|| one(k.strip_suffix('s')?)).or_else(|| one(&format!("{}y", k.strip_suffix("ies")?))).or_else(|| self.surnames.get(&k).copied().filter(|_| k.len() > 3))
    }

    /// Titles named in the question, the longest first.
    fn titles_in(&self, words: &[String]) -> Vec<(usize, u32)> {
        let mut out: Vec<(usize, u32)> = vec![];
        let mut used = vec![false; words.len()];
        for n in (1..=6.min(words.len())).rev() {
            for i in 0..=words.len() - n {
                let w = &words[i..i + n];
                if used[i..i + n].iter().any(|&u| u) || EMPTY.contains(&w[0].as_str()) || EMPTY.contains(&w[n - 1].as_str()) {
                    continue;
                }
                if let Some(a) = self.named(&w.join(" ")) {
                    used[i..i + n].iter_mut().for_each(|u| *u = true);
                    out.push((n, a));
                }
            }
        }
        out
    }

    /// The sentences of an article, without lists of sources.
    fn sentences(&self, article: u32) -> Option<Vec<String>> {
        if let Some(s) = self.recent.lock().ok()?.get(&article) {
            return Some(s.clone());
        }
        let i = article as usize;
        let &(first, piece) = self.blocks.iter().rev().find(|b| b.0 <= i)?;
        // The whole block was unpacked, so its neighbours cost nothing more.
        let texts = parquet::column(&mut File::open(&self.path).ok()?, piece)?;
        let out = split(texts.get(i - first)?);
        let mut recent = self.recent.lock().ok()?;
        if recent.len() > 300 {
            recent.clear();
        }
        recent.insert(article, out.clone());
        Some(out)
    }

    /// The opening of the article with this name.
    pub(crate) fn about(&self, name: &str) -> Option<Found> {
        self.told(self.named(name)?, 0)
    }

    /// The next things an article says.
    pub(crate) fn told(&self, article: u32, from: usize) -> Option<Found> {
        let all = self.sentences(article)?;
        let (mut text, mut next) = (all.get(from)?.clone(), from + 1);
        while let Some(s) = all.get(next).filter(|s| next < from + 3 && text.len() + s.len() < 320) {
            text = format!("{text} {s}");
            next += 1;
        }
        Some(Found { title: self.titles[article as usize], text, article, next, sure: 1.0, passes: true, cover: 1.0, near: 1.0, names: None })
    }

    /// The sentence that answers, if one comes near enough.
    pub(crate) fn answer(&self, question: &str, going_on: Option<u32>) -> Option<Found> {
        let Some((first, second)) = checker().zip(second()).filter(|_| !strict(&pieces(question))) else {
            return self.search(question, going_on, None).filter(|f| f.passes);
        };
        let (new, old) = (self.search(question, going_on, Some((first, second))), self.search(question, going_on, None));
        let asked = crate::reader::tokens(question);
        let read = |f: &Found| [first, second].map(|c| c.read(&asked, f.title, &f.text).map_or(-9.0, |r| r.0));
        if std::env::var_os("COROLLARY_WORLD_TRACE").is_some() {
            let show = |f: &Option<Found>| f.as_ref().map_or("none".into(), |f| format!("{} {:.3} {:.3} {:.3} {:.2?} {}: {}", f.passes, f.sure, f.cover, f.near, read(f), f.title, f.text));
            eprintln!("join: {question} || {} || {}", show(&new), show(&old));
        }
        // Two ways of choosing that come to one sentence are surer than either.
        let both = matches!((&new, &old), (Some(n), Some(o)) if n.text == o.text && n.article == o.article && o.passes && n.sure + o.sure >= BOTH);
        new.filter(|f| f.passes || both)
    }

    /// The best sentence, by the trained readers or else by rules, and whether
    /// it is good enough.
    fn search(&self, question: &str, going_on: Option<u32>, readers: Option<(&Checker, &Checker)>) -> Option<Found> {
        let mut words = pieces(question);
        for i in 1..words.len() {
            // "World War Two" is "World War II" here.
            if words[i - 1] == "war" && let Some(n) = ["one 1 i", "two 2 ii"].iter().find(|n| n.split(' ').any(|n| n == words[i])) {
                words[i] = n.rsplit(' ').next().unwrap_or("i").to_owned();
            }
        }
        // Short names are short for these.
        let mut at = 0;
        while at < words.len() {
            let usa = words[at] == "usa" || words[at] == "us" && words.get(at + 1).is_some_and(|w| w.starts_with("president")) || words[at] == "us" && at > 0 && words[at - 1] == "the" || words[at] == "america";
            if usa || words[at] == "uk" {
                words.splice(at..=at, ["united".to_owned(), if usa { "states" } else { "kingdom" }.to_owned()]);
            }
            at += 1;
        }
        // Taste is nobody's article.
        if words.iter().any(|w| matches!(w.as_str(), "best" | "worst" | "favourite" | "favorite" | "should" | "better")) {
            return None;
        }
        // "What was thrown out?" names no thing. It is about something said here.
        let thing = |w: &String| crate::words::book().is_none_or(|b| b.base(w, 'n').is_some() || b.base(w, 'v').is_none());
        if !words.iter().any(|w| !EMPTY.contains(&w.as_str()) && w != "out" && thing(w)) {
            return None;
        }
        let want = wanted(&words);
        let lived = words.windows(3).any(|w| w[0] == "how" && w[1] == "many" && w[2] == "people") && words.iter().any(|w| matches!(w.as_str(), "live" | "lives" | "living"));
        let mut terms: Vec<(String, f32)> = vec![];
        let mut scores: HashMap<u32, f32> = HashMap::new();
        for w in words.iter().filter(|w| !EMPTY.contains(&w.as_str())) {
            let mut t = stem(w);
            if terms.iter().any(|x| x.0 == t) {
                continue;
            }
            let mut found = self.having(&t);
            if found.is_empty() {
                // A slip of the finger, or something nobody wrote about.
                t = self.meant(&t)?;
                found = self.having(&t);
            }
            let weight = ((self.titles.len() as f32 + 1.0) / (found.len() as f32 + 1.0)).ln().min(11.0);
            for (a, named) in found {
                *scores.entry(a).or_default() += weight * if named { 1.3 } else { 1.0 };
            }
            terms.push((t, weight));
        }
        let full: f32 = terms.iter().map(|t| t.1).sum();
        // One word and a question mark is too little to go by.
        if terms.len() < if want == Want::Count { 1 } else { 2 } {
            return None;
        }
        let titles = self.titles_in(&words);
        // "Four seasons" is not "the seasons".
        let whole: Vec<String> = titles.iter().filter(|t| t.0 > 1).map(|t| key(spoken(self.titles[t.1 as usize]))).collect();
        for &(n, a) in &titles {
            let weight: f32 = pieces(spoken(self.titles[a as usize])).iter().filter_map(|w| terms.iter().find(|t| t.0 == stem(w))).map(|t| t.1).sum();
            *scores.entry(a).or_default() += weight * 0.8 + n as f32;
        }
        let mut best: Vec<(f32, u32)> = scores.into_iter().map(|(a, s)| (s / full + 0.06 * (self.long[a as usize] as f32 + 1.0).ln(), a)).collect();
        best.sort_by(|a, b| b.0.total_cmp(&a.0));
        // A year has a line on everything.
        best.retain(|b| !Self::dated(self.titles[b.1 as usize]) || titles.iter().any(|t| t.1 == b.1));
        best.retain(|b| !self.titles[b.1 as usize].starts_with("List of "));
        // "The tallest animal" is a line in the article on that one.
        best.truncate(if words.iter().any(|w| w.len() > 5 && w.ends_with("est")) { 120 } else { 32 });
        if let Some(a) = going_on.filter(|a| !best.iter().any(|b| b.1 == *a)) {
            best.push((1.0, a));
        }
        // Yes or no, and why: these the reader has not practised.
        let strict = strict(&words);
        let checker = readers.map(|r| r.0);
        let rarest = terms.iter().max_by(|a, b| a.1.total_cmp(&b.1)).map(|t| t.0.clone())?;
        // Words first. Meaning is slower, and only for the likely ones.
        let asked_first = words.iter().any(|w| w == "first");
        let figures: Vec<&String> = words.iter().filter(|w| w.chars().all(|c| c.is_ascii_digit())).collect();
        let mut likely: Vec<(f32, f32, u32, usize, String)> = vec![];
        for &(s, a) in &best {
            let named: HashSet<String> = pieces(self.titles[a as usize]).iter().map(|w| stem(w)).collect();
            for (k, t) in self.sentences(a)?.into_iter().enumerate().take(250) {
                let mut has: HashSet<String> = pieces(&t).iter().map(|w| stem(w)).collect();
                // "(7 November 1867 – 4 July 1934)" says when somebody was born and died.
                if k == 0 && t.split_once('(').is_some_and(|(_, r)| r.contains('–') && r.split(|c: char| !c.is_ascii_digit()).filter(|d| d.len() == 4 || d.len() == 3).count() >= 2) {
                    has.extend(["born".to_owned(), "die".to_owned()]);
                    // And nothing about when the ship sank.
                    let rest = t.split_once(')').map_or("", |r| r.1);
                    if want == Want::When && !terms.iter().any(|t| matches!(t.0.as_str(), "born" | "die" | "liv")) && !meets(want, rest, &words) {
                        continue;
                    }
                }
                let cover = |has: &HashSet<String>| terms.iter().map(|(w, x)| if has.contains(w) { *x } else if named.contains(w) { 0.85 * x } else { 0.0 }).sum::<f32>() / full;
                let on = if going_on == Some(a) { 0.3 } else { 0.0 };
                if checker.is_some() {
                    let covered = cover(&has);
                    if covered > 0.2 {
                        likely.push((covered + 0.15 * s + on, covered, a, k, t));
                    }
                    continue;
                }
                if lived && !has.contains("popul") && !t.contains("people") {
                    continue;
                }
                if lived {
                    has.insert("liv".into());
                }
                // A question about a birth is not answered by a trip.
                if matches!(want, Want::When | Want::Where) && words.iter().map(|w| stem(w)).any(|w| DEEDS.contains(&w.as_str()) && !has.contains(&w)) {
                    continue;
                }
                let covered = cover(&has);
                let first = if k == 0 { 0.05 } else { 0.0 };
                if meets(want, &t, &words) && exact(&words, &t, &named) && figures.iter().all(|f| has.contains(*f) || named.contains(*f)) && (has.contains(&rarest) || named.contains(&rarest)) {
                    let by = if want == Want::Who && (t.contains(" by ") || asked_first && t.contains(" the first ")) { 0.15 } else { 0.0 };
                    likely.push((covered + 0.15 * s + first + on + by, covered, a, k, t));
                }
            }
        }
        likely.sort_by(|a, b| b.0.total_cmp(&a.0));
        likely.truncate(32);
        // What a reader would have to choose from (ADR 0254).
        if std::env::var("COROLLARY_WORLD_TRACE").is_ok_and(|v| v == "all") {
            eprintln!("asked: {question}");
            for l in &likely {
                eprintln!("  found: {}: {}", self.titles[l.2 as usize], l.4);
            }
        }
        if likely.is_empty() && std::env::var_os("COROLLARY_WORLD_TRACE").is_some() {
            eprintln!("world: {question} | nothing meets it in {:?}", best.iter().map(|b| self.titles[b.1 as usize]).collect::<Vec<_>>());
        }
        let asked = meaning::point(question)?;
        let scored: Vec<f32> = each(likely.len(), |i| meaning::point(&format!("{}: {}", spoken(self.titles[likely[i].2 as usize]), likely[i].4)).map_or(0.0, |p| meaning::near(&p, &asked)));
        let asked_stems: HashSet<String> = words.iter().map(|w| stem(w)).collect();
        let off = |l: &(f32, f32, u32, usize, String)| {
            let title = self.titles[l.2 as usize];
            // "Brown recluse spider" is not what "a spider" means.
            let more = pieces(title).iter().filter(|w| !EMPTY.contains(&w.as_str()) && !asked_stems.contains(&stem(w))).count().min(3) as f32;
            let text = key(&format!("{title} {}", l.4));
            let shares = pieces(title).iter().any(|w| asked_stems.contains(&stem(w)));
            let itself = titles.iter().any(|t| t.1 == l.2) && !title.contains(" (");
            (if shares { 0.05 * more } else { 0.04 }) - (if itself { 0.12 } else { 0.0 })
                // A year or a day has a line on everything. "This" and "but" lean on what is not quoted.
                + (if title.contains(|c: char| c.is_ascii_digit()) && Self::dated(title) { 0.35 } else { 0.0 })
                + (if ["This ", "That ", "These ", "Those ", "But ", "However", "Also", "Then ", "Another ", "The first ", "The following", "Following "].iter().any(|p| l.4.starts_with(p)) { 0.08 } else { 0.0 })
                + 0.0006 * l.4.len().saturating_sub(120) as f32
                + 0.25 * whole.iter().filter(|k| !text.contains(k.as_str())).count().min(2) as f32
        };
        if let Some(c) = checker {
            // Does it answer, and is it about the same thing? Either alone is too little.
            let asked = crate::reader::tokens(question);
            // The old rules, each of which the sentence may break at a price.
            let misfit = |l: &(f32, f32, u32, usize, String)| {
                let has: HashSet<String> = pieces(&l.4).iter().map(|w| stem(w)).collect();
                let named: HashSet<String> = pieces(self.titles[l.2 as usize]).iter().map(|w| stem(w)).collect();
                let here = |w: &String| has.contains(w) || named.contains(w);
                let deed = matches!(want, Want::When | Want::Where) && words.iter().map(|w| stem(w)).any(|w| DEEDS.contains(&w.as_str()) && !has.contains(&w)) && !(l.3 == 0 && l.4.contains('–'));
                [!meets(want, &l.4, &words), !exact(&words, &l.4, &named), !here(&rarest), deed, !figures.iter().all(|f| here(f))]
            };
            let ask = |c: &Checker, at: &[usize]| -> Vec<(f32, Option<String>, String)> {
                each(at.len(), |k| {
                    let (title, text) = (self.titles[likely[at[k]].2 as usize], &likely[at[k]].4);
                    c.read(&asked, title, text).map_or((-9.0, None, String::new()), |(r, a, b)| (r, name(text, a, b), crate::reader::cut(text)[a..=b].join(" ")))
                })
            };
            let read = ask(c, &(0..likely.len()).collect::<Vec<_>>());
            const PRICE: [f32; 5] = [0.2, 0.3, 0.2, 0.2, 0.3];
            let prices: Vec<f32> = likely.iter().map(|l| misfit(l).iter().zip(PRICE).map(|(&b, p)| if b { p } else { 0.0 }).sum()).collect();
            let first = |i: usize| read[i].0 * LEANS + 0.5 * likely[i].0 + scored[i] - off(&likely[i]) - prices[i];
            let mut order: Vec<usize> = (0..likely.len()).collect();
            order.sort_by(|&a, &b| first(b).total_cmp(&first(a)));
            order.truncate(AGAIN);
            // The second is slower, and reads what the first thinks most of.
            let again = ask(readers?.1, &order);
            // One odd sentence is less to go on than three that say the same.
            let held: Vec<HashSet<String>> = order.iter().map(|&i| pieces(&format!("{} {}", self.titles[likely[i].2 as usize], likely[i].4)).iter().map(|w| stem(w)).collect()).collect();
            let agree = |k: usize| {
                let part: Vec<String> = pieces(&again[k].2).iter().filter(|w| !EMPTY.contains(&w.as_str())).map(|w| stem(w)).filter(|w| !asked_stems.contains(w)).collect();
                let same = |o: &usize| *o != k && again[*o].0 >= 2.0 && likely[order[*o]].4 != likely[order[k]].4 && part.iter().filter(|w| held[*o].contains(*w)).count() * 5 >= part.len() * 3;
                if part.is_empty() || part.len() > 6 { 0 } else { (0..order.len()).filter(same).count().min(3) }
            };
            let sums: Vec<f32> = (0..order.len()).map(|k| first(order[k]) + again[k].0 * LEANS + agree(k) as f32 * AGREES).collect();
            if std::env::var("COROLLARY_WORLD_TRACE").is_ok_and(|v| v == "all") {
                for (k, &i) in order.iter().enumerate() {
                    eprintln!("  read: {:.2} first {:.2} second {:.2} agree {} \"{}\" | {}: {}", sums[k], read[i].0, again[k].0, agree(k), again[k].2, self.titles[likely[i].2 as usize], likely[i].4);
                }
            }
            let (best, sure) = sums.iter().copied().enumerate().max_by(|a, b| a.1.total_cmp(&b.1))?;
            let (at, who) = (order[best], again[best].1.clone());
            let (_, covered, a, k, t) = &likely[at];
            if std::env::var_os("COROLLARY_WORLD_TRACE").is_some() {
                eprintln!("reader: {question} | {sure:.2} reads {:.2} cover {covered:.2} near {:.2} | {}", read[at].0, scored[at], self.titles[*a as usize]);
            }
            return Some(Found { passes: sure >= SURE, cover: *covered, near: scored[at], title: self.titles[*a as usize], text: t.clone(), article: *a, next: k + 1, sure, names: who.filter(|_| want == Want::Who) });
        }
        let (at, sure) = likely.iter().zip(&scored).map(|(l, m)| 0.5 * l.0 + m - off(l)).enumerate().max_by(|a, b| a.1.total_cmp(&b.1))?;
        let (_, covered, a, k, t) = &likely[at];
        if std::env::var_os("COROLLARY_WORLD_TRACE").is_some() {
            eprintln!("world: {question} | {sure:.2} cover {covered:.2} near {:.2} | {}", scored[at], self.titles[*a as usize]);
        }
        // Yes or no, and why: near is not enough.
        let (cover, near) = if strict { (0.75, 0.6) } else { (COVER, NEAR) };
        let passes = *covered >= cover && scored[at] >= near;
        Some(Found { passes, cover: *covered, near: scored[at], title: self.titles[*a as usize], text: t.clone(), article: *a, next: k + 1, sure, names: None })
    }
}

/// "How many legs" wants a number of legs, "how tall" a length, and "the
/// tallest mountain" one mountain.
fn exact(asked: &[String], t: &str, named: &HashSet<String>) -> bool {
    let p = pieces(t);
    let number = |w: &str| w.starts_with(|c: char| c.is_ascii_digit()) || COUNTED.contains(&w) || w == "one";
    let after = |k: &str| asked.iter().position(|w| w == "how").and_then(|i| asked.get(i + 1).filter(|w| *w == k).and(asked.get(i + 2)));
    if let Some(noun) = after("many") {
        let s = stem(noun);
        return noun == "people" || (0..p.len()).any(|i| number(&p[i]) && (i == 0 || !["first", "last", "front", "other", "only", "least"].contains(&p[i - 1].as_str())) && p[i + 1..].iter().take(3).any(|w| stem(w) == s) && (noun == "pairs" || !p[i + 1..].iter().take(2).any(|w| w == "pairs" || w == "times")));
    }
    const LONG: &[&str] = &["m", "metres", "meters", "metre", "meter", "feet", "foot", "ft", "km", "kilometres", "kilometers", "miles", "mi", "cm", "centimetres", "centimeters", "inches", "mm", "light"];
    const TIME: &[&str] = &["seconds", "minutes", "minute", "hours", "hour", "days", "day", "weeks", "months", "month", "years", "year", "centuries"];
    const MASS: &[&str] = &["kg", "kilograms", "kilogrammes", "grams", "g", "pounds", "lb", "lbs", "tonnes", "tons", "ton", "tonne"];
    const SPEED: &[&str] = &["h", "hour", "mph", "s", "second", "kph"];
    let how = asked.iter().position(|w| w == "how").and_then(|i| asked.get(i + 1)).map_or("", String::as_str);
    let units: Vec<&str> = match how {
        "tall" | "high" | "far" | "deep" | "wide" => LONG.to_vec(),
        "long" => [LONG, TIME].concat(),
        "old" => TIME.to_vec(),
        "heavy" => MASS.to_vec(),
        "fast" => SPEED.to_vec(),
        "much" if asked.iter().any(|w| w.starts_with("weigh")) => MASS.to_vec(),
        "hot" | "cold" => vec!["c", "f", "k", "degrees", "celsius"],
        _ => vec![],
    };
    if !units.is_empty() {
        let takes = how == "long" && asked.iter().any(|w| matches!(w.as_str(), "take" | "takes" | "last" | "live" | "did"));
        let low = t.to_lowercase();
        // A height, and not just any length.
        if matches!(how, "tall" | "high" | "fast") && !p.iter().any(|w| stem(w) == stem(how)) {
            return false;
        }
        return (0..p.len()).any(|i| {
            let end = p[i].trim_start_matches(|c: char| c.is_ascii_digit());
            number(&p[i]) && p[i + 1..].iter().take(3).map(String::as_str).chain([end]).any(|w| units.contains(&w) && !(takes && LONG.contains(&w)))
        }) || how == "hot" && low.contains('°');
    }
    // "The first president", and not somebody's first day.
    if let Some(i) = asked.iter().position(|w| matches!(w.as_str(), "first" | "second" | "third" | "last"))
        && let Some(what) = asked[i + 1..].iter().find(|w| !EMPTY.contains(&w.as_str()) || matches!(w.as_str(), "person" | "people"))
    {
        let alike = |w: &String| stem(w) == stem(what) || matches!(what.as_str(), "person" | "man" | "human" | "people") && matches!(w.as_str(), "human" | "humans" | "man" | "person" | "people" | "men");
        let acts = what.ends_with("ed") || matches!(what.as_str(), "land" | "walk");
        if !acts && !(0..p.len()).any(|k| p[k] == asked[i] && p[k + 1..].iter().take(3).any(alike)) {
            return false;
        }
    }
    // "Which is bigger?" needs the two compared.
    if asked.iter().any(|w| w == "or") && let Some(more) = asked.iter().find(|w| w.len() > 4 && w.ends_with("er") && !stem(w).is_empty() && !stem(w).ends_with("er") && asked.iter().position(|x| x == *w).is_some_and(|i| i < 4)) {
        return p.iter().any(|w| stem(w) == stem(more) && (w.ends_with("er")));
    }
    let best = |w: &str| w.len() > 5 && w.ends_with("est") && !["forest", "interest", "harvest", "protest", "budapest", "request", "southwest", "northwest", "conquest"].contains(&w);
    if let Some(i) = asked.iter().position(|w| best(w)) {
        let s = stem(&asked[i]);
        let noun = asked[i + 1..].iter().find(|w| !EMPTY.contains(&w.as_str()) && !matches!(w.as_str(), "known" | "natural" | "single" | "living"));
        // One of them is not the one.
        let among = |k: usize| k > 1 && matches!(p[k - 1].as_str(), "the" | "its" | "their") && p[k - 2] == "of" && k > 2 && matches!(p[k - 3].as_str(), "some" | "one" | "many" | "two" | "three" | "most" | "several" | "list");
        return (0..p.len()).any(|k| best(&p[k]) && !among(k) && stem(&p[k]) == s && (k == 0 || !["second", "third", "fourth", "fifth", "sixth", "seventh"].contains(&p[k - 1].as_str()) || asked.contains(&p[k - 1])) && noun.is_none_or(|n| p[k + 1..].iter().take(4).any(|w| stem(w) == stem(n)) || named.contains(&stem(n)) && named.iter().all(|t| asked.iter().any(|w| stem(w) == *t)) && !p.iter().any(|w| stem(w) == stem(n))));
    }
    true
}

const COVER: f32 = 0.6;
const NEAR: f32 = 0.64;
/// How much a reader's leaning counts beside nearness.
const LEANS: f32 = 0.1;
/// What each other sentence with the same answer adds, for three at most.
const AGREES: f32 = 0.25;
/// Chosen on 98 opened questions: 65 right and 6 wrong, where nearness alone had 42 and 21.
const SURE: f32 = 2.0;
/// How many sentences the second reader gets.
const AGAIN: usize = 14;

/// The words of an answer, if they are somebody's name.
fn name(sentence: &str, first: usize, last: usize) -> Option<String> {
    let words = crate::reader::cut(sentence);
    let part = words.get(first..=last).filter(|p| p.len() <= 7 && p[0].starts_with(char::is_uppercase) && p.iter().all(|w| w == "." || w == "-" || w.chars().all(char::is_alphabetic)))?;
    Some(part.join(" ").replace(" .", ".").replace(" - ", "-"))
}

/// The work for each number below `n`, shared out as the processors come free.
fn each<T: Send>(n: usize, work: impl Fn(usize) -> T + Sync) -> Vec<T> {
    let next = std::sync::atomic::AtomicUsize::new(0);
    let hands = std::thread::available_parallelism().map_or(4, usize::from).min(n);
    let mut out: Vec<(usize, T)> = std::thread::scope(|s| {
        let take = || {
            let mut done = vec![];
            loop {
                let i = next.fetch_add(1, std::sync::atomic::Ordering::Relaxed);
                if i >= n {
                    return done;
                }
                done.push((i, work(i)));
            }
        };
        let runs: Vec<_> = (0..hands).map(|_| s.spawn(take)).collect();
        runs.into_iter().flat_map(|r| r.join().expect("no reader panics")).collect()
    });
    out.sort_by_key(|o| o.0);
    out.into_iter().map(|o| o.1).collect()
}

/// The trained reader of ADR 0254. Without it, the rules below choose.
/// Yes or no, and why.
fn strict(words: &[String]) -> bool {
    wanted(words) == Want::Why || words.first().is_some_and(|w| matches!(w.as_str(), "is" | "are" | "can" | "do" | "does" | "did" | "was" | "were" | "could" | "has" | "have"))
}

fn checker() -> Option<&'static Checker> {
    static READ: OnceLock<Option<Checker>> = OnceLock::new();
    READ.get_or_init(|| loaded("answers")).as_ref()
}

fn second() -> Option<&'static Checker> {
    static READ: OnceLock<Option<Checker>> = OnceLock::new();
    READ.get_or_init(|| loaded("answers-second")).as_ref()
}

fn loaded(job: &str) -> Option<Checker> {
    Checker::load(job, &meaning::place(crate::models::Model::of(job).file)?)
}

/// How sure the readers and the rules must be together, where they agree.
const BOTH: f32 = 3.1;

const DEEDS: &[&str] = &["born", "die", "begin", "end", "invent", "discover", "found", "marry", "marri", "liv", "sink"];

fn wanted(words: &[String]) -> Want {
    let has = |k: &[&str]| words.iter().any(|w| k.contains(&w.as_str()));
    let pair = |a: &str, k: &[&str]| words.windows(2).any(|w| w[0] == a && k.contains(&w[1].as_str()));
    if pair("how", &["many", "much", "tall", "high", "far", "long", "old", "big", "fast", "heavy", "deep", "large", "wide", "hot", "cold"]) {
        Want::Count
    } else if has(&["when"]) || pair("what", &["year", "date", "century", "day"]) || pair("which", &["year", "century"]) {
        Want::When
    } else if has(&["who", "whom", "whose"]) {
        Want::Who
    } else if has(&["where"]) || pair("what", &["country", "city", "continent"]) || pair("which", &["country", "city", "continent"]) {
        Want::Where
    } else if has(&["why"]) {
        Want::Why
    } else {
        Want::Any
    }
}

/// "Hamlet is a play by Shakespeare" says who wrote it.
const MAKING: &[&str] = &["wrote", "painted", "composed", "made", "created", "sang", "sings", "designed", "built", "directed", "recorded", "invented", "discovered", "drew", "writes", "published", "produced"];
const COUNTED: &[&str] = &["two", "three", "four", "five", "six", "seven", "eight", "nine", "ten", "twelve", "hundred", "thousand", "million", "billion", "dozen", "once", "twice", "half"];

fn meets(want: Want, t: &str, asked: &[String]) -> bool {
    let digits = |n: usize| t.split(|c: char| !c.is_ascii_digit()).any(|d| d.len() >= n);
    // A name that the question did not have.
    let new = |from: usize| t.split(' ').skip(from).any(|w| w.starts_with(char::is_uppercase) && pieces(w).first().is_some_and(|p| p.len() > 1 && !asked.contains(p) && !EMPTY.contains(&p.as_str())));
    match want {
        Want::Who => {
            // "Who composed it?" needs the deed, or "by" somebody.
            let deed = asked.iter().position(|w| w == "who").and_then(|i| asked.get(i + 1)).filter(|w| !EMPTY.contains(&w.as_str()));
            new(0) && deed.is_none_or(|d| t.contains(" by ") && MAKING.contains(&d.as_str()) || pieces(t).iter().any(|w| stem(w) == stem(d)))
        }
        Want::When => digits(3) || ["January", "February", "March", "April", "June", "July", "August", "September", "October", "November", "December", "century", "ago"].iter().any(|m| t.contains(m)),
        Want::Where => new(1) && [" in ", " at ", " near ", " on ", " from ", " of "].iter().any(|p| t.contains(p)),
        Want::Count => digits(1) || pieces(t).iter().any(|w| COUNTED.contains(&w.as_str())),
        Want::Why => ["because", "due to", "so that", "cause", "result", "reason", "in order", "since ", "to help", "helps"].iter().any(|k| t.contains(k)),
        Want::Any => true,
    }
}

/// What is left of a sentence when a number or name was taken out.
fn torn(s: &str) -> bool {
    ["The is ", "The was ", "the is ", "The are ", "area is ,", "area of ,", " is , ", " at , ", " of ,", " of .", " is .", " as and ", " about ,", " about .", "denoted by ,", "is and ", " exactly by ", " is about and", " and ."].iter().any(|k| s.contains(k))
}

/// Sentences. The text has lost its formulas and sounds, which leaves marks.
fn split(text: &str) -> Vec<String> {
    let mut out: Vec<String> = vec![];
    for line in text.lines().map(str::trim) {
        if matches!(line, "References" | "Related pages" | "Other websites" | "Notes" | "Further reading" | "Sources" | "Bibliography" | "Gallery" | "More reading" | "See also" | "Footnotes") {
            break;
        }
        // Headings and lists are no sentences.
        if !line.ends_with(['.', '!', '?', '"', ')']) || line.len() < 12 {
            continue;
        }
        let c: Vec<char> = line.chars().collect();
        let mut from = 0;
        for i in 0..c.len() {
            let end = matches!(c[i], '.' | '!' | '?') && (i + 1 == c.len() || c[i + 1] == ' ' && c[i + 2..].iter().find(|x| **x != ' ').is_some_and(|x| x.is_uppercase() || x.is_ascii_digit() || *x == '"'));
            let last: String = c[from..i].iter().rev().take_while(|x| x.is_alphanumeric() || **x == '.').collect::<Vec<_>>().into_iter().rev().collect();
            let short = c[i] == '.' && i + 1 < c.len() && (last.chars().count() == 1 && last.chars().all(char::is_alphabetic) || last.contains('.') && !last.contains(|c: char| c.is_ascii_digit()) || ["Mr", "Mrs", "Dr", "St", "Jr", "Sr", "No", "Prof", "Gen", "Col", "Lt", "Mt", "vs", "ca", "approx", "Ft"].contains(&last.as_str()));
            if end && !short || i + 1 == c.len() {
                let s = c[from..=i].iter().collect::<String>().split_whitespace().collect::<Vec<_>>().join(" ");
                from = i + 1;
                let torn = torn(&s);
                let s = clean(&s);
                if !torn && !s.ends_with('?') && s.chars().count() >= 15 && s.chars().count() <= 450 {
                    out.push(s);
                }
            }
        }
    }
    out
}

fn clean(s: &str) -> String {
    let mut s = s.split_whitespace().collect::<Vec<_>>().join(" ");
    for (a, b) in [("( ;", "("), ("(;", "("), ("(,", "("), ("( ", "("), (" )", ")"), ("()", ""), ("(or )", ""), (" ,", ","), (" .", "."), ("  ", " ")] {
        while s.contains(a) {
            s = s.replace(a, b);
        }
    }
    // How a name sounds is no help in writing.
    let mut out = String::new();
    let mut rest = s.as_str();
    while let Some((a, b)) = rest.split_once('(') {
        let Some((inside, after)) = b.split_once(')') else { break };
        out.push_str(a);
        let sound = |t: &&str| !(t.contains('[') || t.contains("IPA") || t.contains("pronounc") || !t.contains(char::is_alphanumeric));
        let kept = inside.split(';').map(str::trim).filter(sound).collect::<Vec<_>>().join("; ");
        if kept.is_empty() {
            out.truncate(out.trim_end().len());
        } else {
            out.push_str(&format!("({kept})"));
        }
        // "The capital is(pronounced so)Ottawa" keeps its space.
        if after.starts_with(char::is_alphanumeric) {
            out.push(' ');
        }
        rest = after;
    }
    (out + rest).trim().to_owned()
}

#[cfg(test)]
mod tests {
    use super::*;
    #[test]
    fn words_meet_in_a_stem() {
        assert_eq!(stem("inventor"), stem("invented"));
        assert_eq!(stem("countries"), stem("country"));
        assert_ne!(stem("glass"), stem("glad"));
    }
    #[test]
    fn articles_split_into_sentences() {
        let s = split("J. S. Bach (; 1685) was a composer of the St. Thomas school. He died in 1750.\n\nLife\nHe had 20 children.\n\nReferences\nA book about him by someone.");
        assert_eq!(s, ["J. S. Bach (1685) was a composer of the St. Thomas school.", "He died in 1750.", "He had 20 children."]);
    }
    #[test]
    fn a_question_says_what_it_wants() {
        let w = |t: &str| wanted(&pieces(t));
        assert_eq!((w("How tall is it?"), w("what year was that"), w("Who wrote it?"), w("can they fly")), (Want::Count, Want::When, Want::Who, Want::Any));
    }
}
