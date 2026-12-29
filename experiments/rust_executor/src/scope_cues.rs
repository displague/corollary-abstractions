//! Train-only, source-addressed grammatical cues. Absence of a cue never licenses a write.
use std::collections::BTreeMap;
mod frames;
mod nominal;

#[derive(Default)]
struct Counts {
    seen: usize,
    examples: BTreeMap<usize, usize>,
}

impl Counts {
    fn add(&mut self, sentence: usize, line: usize, supports: bool) {
        self.seen += 1;
        if supports {
            self.examples.entry(sentence).or_insert(line);
        }
    }

    fn witness(&self) -> Option<usize> {
        (self.examples.len() >= 8 && self.examples.len() * 2 >= self.seen)
            .then(|| *self.examples.first_key_value().unwrap().1)
    }

    fn witnessed_usage(&self) -> Option<usize> {
        (self.examples.len() >= 8).then(|| *self.examples.first_key_value().unwrap().1)
    }
}

#[derive(Default)]
pub struct Cues {
    pub(crate) frames: frames::Frames,
    pub(crate) nominal_uses: nominal::NominalUses,
    pub(crate) arguments: crate::arguments::Usage,
    pub(crate) arcs: crate::object_arc::Reader,
    pub(crate) reader: crate::request_head::Reader,
    caution: BTreeMap<String, Counts>,
    present: BTreeMap<String, usize>,
    pub(crate) first_aux: BTreeMap<String, usize>,
    pub(crate) existential: BTreeMap<(String, String), [usize; 2]>,
    pub(crate) shared_counts: BTreeMap<String, [usize; 3]>,
    /// Cardinal, first noun, coordinator, second cardinal, second noun.
    pub(crate) counted_pair: BTreeMap<String, [usize; 5]>,
    // Overt cardinal on a common-noun pivot in an existential clause.
    pub(crate) counted_subjects: BTreeMap<(String, String), [usize; 4]>,
    pub(crate) singular_verbs: BTreeMap<String, usize>,
    pub(crate) degree_or_participle: BTreeMap<String, usize>,
    pub(crate) gerunds: BTreeMap<String, usize>,
    articles: BTreeMap<String, Counts>,
    subjects: BTreeMap<String, Counts>,
    agreement: BTreeMap<String, BTreeMap<&'static str, Counts>>,
    singular: BTreeMap<String, Counts>,
    nominal_cases: BTreeMap<String, Counts>,
    possessors: BTreeMap<String, Counts>,
    complements: BTreeMap<String, Counts>,
    coordinate: BTreeMap<String, Counts>,
    prices: BTreeMap<String, Counts>,
    places: BTreeMap<String, Counts>,
    goals: BTreeMap<String, Counts>,
    loci: BTreeMap<String, Counts>,
    // Possessive modifier and the nominal it modifies. Grammatical
    // person is evidence for a reference, never for an action.
    pub(crate) personal: BTreeMap<String, [usize; 2]>,
    adjectival: BTreeMap<String, Counts>,
    wholes: BTreeMap<String, Counts>,
    manners: BTreeMap<String, Counts>,
    verbal_themes: BTreeMap<String, Counts>,
    pub(crate) degrees: BTreeMap<String, usize>,
    pub(crate) question_modifiers: BTreeMap<String, usize>,
    pub(crate) genitives: BTreeMap<String, usize>,
    pub(crate) universal: BTreeMap<String, usize>,
    pub(crate) definite: BTreeMap<String, usize>,
    instruments: BTreeMap<String, Counts>,
    pub(crate) capacity: BTreeMap<String, usize>,
    pub(crate) copulas: BTreeMap<String, usize>,
    adjunct_after_comma: BTreeMap<String, Counts>,
    negatives: BTreeMap<String, Counts>,
    first_subjects: BTreeMap<String, Counts>,
    indefinites: BTreeMap<String, Counts>,
}

impl Cues {
    // Train on complete utterances. A boundary alone says nothing
    // about polarity. Demand independent witnesses with two finite
    // clauses, both subjects, punctuation and no modal, negator or
    // question. Keep at most one sentence of dependency arcs in memory.
    fn clauses(&mut self, sentence: usize, rows: &[(usize, Vec<&str>)]) {
        self.frames.observe(rows);
        self.nominal_uses.observe(rows);
        let find = |id: &str| rows.iter().find(|(_, r)| r[0] == id).map(|(_, r)| r);
        let finite = |id: &str| {
            rows.iter()
                .any(|(_, r)| r[6] == id && matches!(r[7], "nsubj" | "nsubj:pass"))
                && rows.iter().any(|(_, r)| {
                    (r[0] == id || r[6] == id && matches!(r[7], "cop" | "aux" | "aux:pass"))
                        && r[5].split('|').any(|f| f == "VerbForm=Fin")
                })
        };
        let positive = rows.iter().any(|(_, r)| r[1] == ",")
            && !rows
                .iter()
                .any(|(_, r)| r[4] == "MD" || r[1] == "?" || r[5].contains("=Neg"));
        let mut comma = false;
        for (line, r) in rows {
            comma |= r[1] == ",";
            // Independent UD edges, not observed sequences of spellings.
            // Require a proper or common noun possessor of a noun and
            // the *intact* clitic, excluding corrections of spelling.
            let word = || r[1].to_lowercase();
            if r[4] == "POS"
                && r[7] == "case"
                && !r[5].contains("Typo=Yes")
                && find(r[6]).is_some_and(|p| {
                    p[7] == "nmod:poss"
                        && matches!(p[3], "PROPN" | "NOUN")
                        && find(p[6]).is_some_and(|n| n[3] == "NOUN")
                })
            {
                self.genitives.entry(word()).or_insert(*line);
            }
            if r[7] == "aux"
                && r[3] == "AUX"
                && r[5].contains("Person=1")
                && r[5].contains("Number=Sing")
                && r[5].contains("Tense=Pres")
                && !r[5].contains("=Neg")
                && find(r[6]).is_some_and(|v| v[3] == "VERB" && v[5].contains("VerbForm=Inf"))
            {
                self.first_aux.entry(word()).or_insert(*line);
            }
            if r[7] == "expl"
                && r[4] == "EX"
                && let Some((vp, v)) = rows.iter().find(|(_, v)| v[0] == r[6])
                && v[2] == "be"
                && v[5].contains("VerbForm=Fin")
                && v[5].contains("Number=Plur")
                && !v[5].contains("=Neg")
                && let Some((np, n)) = rows
                    .iter()
                    .find(|(_, n)| n[6] == v[0] && n[7] == "nsubj" && n[3] == "NOUN")
                && let Some((num, _)) = rows.iter().find(|(_, t)| {
                    t[6] == n[0]
                        && t[7] == "nummod"
                        && t[3] == "NUM"
                        && t[5].contains("NumType=Card")
                })
                && line < vp
                && vp < num
                && num < np
            {
                self.counted_subjects
                    .entry((word(), v[1].to_lowercase()))
                    .or_insert([*line, *vp, *num, *np]);
            }
            if r[7] == "expl"
                && r[4] == "EX"
                && let Some((predicate, v)) = rows.iter().find(|(_, v)| v[0] == r[6])
                && v[5].contains("Tense=Pres")
                && v[5].contains("Number=Plur")
                && rows.iter().any(|(_, subject)| {
                    subject[6] == v[0] && subject[7] == "nsubj" && subject[3] == "NOUN"
                })
            {
                self.existential
                    .entry((word(), v[1].to_lowercase()))
                    .or_insert([*line, *predicate]);
            }
            if r[7] == "det"
                && r[5].split('|').any(|f| f == "PronType=Tot")
                && find(r[6]).is_some_and(|n| n[3] == "NOUN")
            {
                self.universal.entry(word()).or_insert(*line);
            }
            if r[7] == "det" && r[5].contains("Definite=Def") && r[5].contains("PronType=Art") {
                self.definite.entry(word()).or_insert(*line);
            }
            // Manually annotated modal senses on the pinned training
            // split (ADR 0197). A possible ability reading only.
            if matches!(*line, 49475 | 132981 | 165227 | 174508)
                && r[4] == "MD"
                && r[7] == "aux"
                && !r[5].contains("Polarity=Neg")
            {
                self.capacity.entry(word()).or_insert(*line);
            }
            if r[7] == "case"
                && r[3] == "ADP"
                && r[9].split('|').any(|x| x == "Supersense=p.Instrument")
            {
                self.instruments
                    .entry(word())
                    .or_default()
                    .add(sentence, *line, true);
            }
            if r[7] == "cop"
                && r[5].contains("Tense=Pres")
                && find(r[6]).is_some_and(|h| h[3] == "ADJ")
            {
                self.copulas.entry(word()).or_insert(*line);
            }
            if r[7] == "advmod"
                && r[5].contains("PronType=Int")
                && let Some(head) = find(r[6])
                && head[7] == "amod"
                && find(head[6]).is_some_and(|n| n[3] == "NOUN")
            {
                self.degrees.entry(word()).or_insert(*line);
                self.question_modifiers
                    .entry(head[1].to_lowercase())
                    .or_insert(*line);
            }
            if r[3] == "ADJ"
                && r[7] == "amod"
                && r[5].contains("Degree=Pos")
                && find(r[6]).is_some_and(|n| n[3] == "NOUN")
            {
                self.adjectival
                    .entry(word())
                    .or_default()
                    .add(sentence, *line, true);
            }
            if r[7] == "nmod:poss"
                && r[3] == "PRON"
                && r[5].contains("Poss=Yes")
                && (r[5].contains("Person=1") || r[5].contains("Person=2"))
                && !r[5].contains("Typo=Yes")
                && let Some((noun, _)) = rows.iter().find(|(_, h)| h[0] == r[6] && h[3] == "NOUN")
                && line < noun
            {
                self.personal.entry(word()).or_insert([*line, *noun]);
            }
            if r[3] == "ADP" && r[7] == "case" {
                for attr in r[9].split('|') {
                    if matches!(attr, "Supersense=p.Locus" | "Supersense=p.Goal") {
                        let channel = if attr == "Supersense=p.Locus" {
                            &mut self.loci
                        } else {
                            &mut self.goals
                        };
                        channel
                            .entry(word())
                            .or_default()
                            .add(sentence, *line, true);
                    }
                    let map = match attr {
                        "Supersense=p.Locus" | "Supersense=p.Goal" => &mut self.places,
                        "Supersense=p.Whole" => &mut self.wholes,
                        "Supersense=p.Characteristic" => &mut self.manners,
                        "Supersense=p.Theme"
                            if find(r[6])
                                .and_then(|n| find(n[6]))
                                .is_some_and(|v| v[3] == "VERB") =>
                        {
                            &mut self.verbal_themes
                        }
                        _ => continue,
                    };
                    map.entry(word()).or_default().add(sentence, *line, true);
                }
            }
            // A quantified currency oblique with an earlier direct
            // object. Keep one vote per sentence and the source line.
            if r[3] == "ADP" && r[7] == "case" {
                if let Some(amount) = find(r[6]) {
                    if amount[4] == "$"
                        && amount[7] == "obl"
                        && rows
                            .iter()
                            .any(|(n, t)| n < line && t[7] == "obj" && t[6] == amount[6])
                        && rows
                            .iter()
                            .any(|(_, t)| t[7] == "nummod" && t[6] == amount[0])
                    {
                        self.prices
                            .entry(r[2].to_lowercase())
                            .or_default()
                            .add(sentence, *line, true);
                    }
                }
            }
            if !matches!(r[7], "mark" | "cc") {
                continue;
            }
            let head = find(r[6]);
            let key = r[1].to_lowercase();
            if r[7] == "mark" {
                self.complements.entry(key.clone()).or_default().add(
                    sentence,
                    *line,
                    head.is_some_and(|x| x[7] == "ccomp"),
                );
            }
            let Some(clause) = head else { continue };
            // Full nominal coordination has two noun heads. The other
            // construction below has ellipsis and a numeral as its head.
            if r[7] == "cc"
                && clause[3] == "NOUN"
                && clause[7] == "conj"
                && clause[8].split('|').any(|a| a.ends_with(":conj:and"))
                && let Some((left, h)) = rows
                    .iter()
                    .find(|(_, x)| x[0] == clause[6] && x[3] == "NOUN")
                && let Some((right, _)) = rows.iter().find(|(_, x)| x[0] == clause[0])
            {
                let cardinal = |id: &str| {
                    rows.iter().find_map(|(l, x)| {
                        (x[6] == id
                            && x[7] == "nummod"
                            && x[3] == "NUM"
                            && x[5].contains("NumType=Card"))
                        .then_some(*l)
                    })
                };
                if let (Some(a), Some(b)) = (cardinal(h[0]), cardinal(clause[0]))
                    && a < *left
                    && *left + 1 == *line
                    && *line + 1 == b
                    && b < *right
                {
                    self.counted_pair
                        .entry(key.clone())
                        .or_insert([a, *left, *line, b, *right]);
                }
            }
            // Enhanced UD additive coordination with a counted first
            // conjunct and a numeral in the second. Alternatives and
            // adversatives cannot license an inherited nominal.
            if r[7] == "cc"
                && clause[3] == "NUM"
                && clause[7] == "conj"
                && find(clause[6]).is_some_and(|x| x[3] == "NOUN")
                && rows
                    .iter()
                    .any(|(_, x)| x[6] == clause[0] && x[7] == "nmod")
                && clause[8].split('|').any(|a| a.ends_with(":conj:and"))
                && let Some((n, _)) = rows
                    .iter()
                    .find(|(_, t)| t[6] == clause[6] && t[7] == "nummod")
                && let Some((m, _)) = rows.iter().find(|(_, t)| t[0] == clause[0])
                && n < line
                && line < m
            {
                self.shared_counts
                    .entry(key.clone())
                    .or_insert([*n, *line, *m]);
            }
            if !positive || !finite(clause[0]) || !finite(clause[6]) {
                continue;
            }
            match (r[7], clause[7]) {
                ("cc", "conj") => self
                    .coordinate
                    .entry(key)
                    .or_default()
                    .add(sentence, *line, true),
                ("mark", "advcl") if comma => self
                    .adjunct_after_comma
                    .entry(key)
                    .or_default()
                    .add(sentence, *line, true),
                _ => (),
            }
        }
    }

    /// Call after the pinned EWT loader has verified the bytes.
    pub fn train(text: &str) -> Self {
        let mut result = Self::default();
        let mut sentence = 0;
        // Use the same line iterator and boundary test for both passes.
        // Splitting on two LF bytes loses head alignments on CRLF corpora.
        let mut heads = vec![BTreeMap::new()];
        let mut rows = Vec::new();
        for (i, line) in text.lines().enumerate() {
            if line.trim().is_empty() {
                result.clauses(heads.len(), &rows);
                rows.clear();
                heads.push(BTreeMap::new());
            } else if !line.starts_with('#') {
                let fields: Vec<_> = line.split('\t').collect();
                if fields.len() == 10 && fields[3] == "NOUN" {
                    heads
                        .last_mut()
                        .unwrap()
                        .insert(fields[0], fields[5].split('|').any(|x| x == "Number=Sing"));
                }
                if fields.len() == 10 && fields[0].parse::<usize>().is_ok() {
                    if fields[6].parse::<usize>().is_ok() {
                        result.reader.observe(&fields, i + 1);
                        result.arcs.observe(&fields);
                        result.arguments.observe(&fields, i + 1);
                    }
                    rows.push((i + 1, fields));
                }
            }
        }
        result.clauses(heads.len(), &rows);
        let mut block = 0;
        let mut case = None;
        for (i, line) in text.lines().enumerate() {
            if line.starts_with("# sent_id = ") {
                sentence = i + 1;
            }
            if line.trim().is_empty() {
                block += 1;
                case = None;
                continue;
            }
            if line.starts_with('#') {
                continue;
            }
            let fields: Vec<_> = line.split('\t').collect();
            if fields.len() != 10 || fields[0].parse::<usize>().is_err() {
                continue;
            }
            let form = fields[1].to_lowercase();
            let feature = |s| fields[5].split('|').any(|f| f == s);
            let dependency = fields[7];
            if feature("Degree=Cmp") || feature("Degree=Sup") || feature("VerbForm=Part") {
                result
                    .degree_or_participle
                    .entry(form.clone())
                    .or_insert(i + 1);
            }
            if dependency == "advmod" && feature("Polarity=Neg") {
                result
                    .negatives
                    .entry(form.clone())
                    .or_default()
                    .add(sentence, i + 1, true);
            }
            if fields[3] == "PRON"
                && feature("Person=1")
                && feature("Number=Sing")
                && matches!(dependency, "nsubj" | "nsubj:pass")
            {
                result
                    .first_subjects
                    .entry(form.clone())
                    .or_default()
                    .add(sentence, i + 1, true);
            }
            if feature("PronType=Ind") && matches!(dependency, "det" | "amod" | "advmod") {
                result
                    .indefinites
                    .entry(form.clone())
                    .or_default()
                    .add(sentence, i + 1, true);
            }
            if feature("Tense=Pres")
                && feature("VerbForm=Fin")
                && matches!(fields[3], "AUX" | "VERB")
            {
                result.present.entry(form.clone()).or_insert(i + 1);
                if fields[3] == "VERB" && feature("Number=Sing") && feature("Person=3") {
                    result.singular_verbs.entry(form.clone()).or_insert(i + 1);
                }
            }
            if fields[3] == "VERB" && feature("VerbForm=Ger") {
                result.gerunds.entry(form.clone()).or_insert(i + 1);
            }
            if fields[3] == "DET" {
                result.articles.entry(form.clone()).or_default().add(
                    sentence,
                    i + 1,
                    feature("PronType=Art") && fields[7] == "det",
                );
            }
            if fields[3] == "PRON" {
                // Grammatical agreement between user mentions. Never infer
                // this feature from an owner's name.
                if feature("Person=3") && feature("Number=Sing") {
                    for class in ["Gender=Masc", "Gender=Fem", "Gender=Neut"] {
                        if feature(class) {
                            result
                                .agreement
                                .entry(form.clone())
                                .or_default()
                                .entry(class)
                                .or_default()
                                .add(sentence, i + 1, true);
                        }
                    }
                }
                result.subjects.entry(form.clone()).or_default().add(
                    sentence,
                    i + 1,
                    feature("Person=3")
                        && feature("Number=Sing")
                        && matches!(fields[7], "nsubj" | "expl"),
                );
            }
            let cautious = fields[3] == "SCONJ"
                || fields[4] == "MD"
                || fields[5]
                    .split('|')
                    .any(|x| matches!(x, "Polarity=Neg" | "PronType=Neg"));
            result
                .caution
                .entry(form.clone())
                .or_default()
                .add(sentence, i + 1, cautious);
            // Learn the two edges independently. A case marker must have
            // shared a nominal head with a possessor. The exact word pair
            // need never have occurred. Do not store a phrase table.
            if heads.get(block).is_some_and(|h| h.contains_key(fields[6]))
                && fields[7] == "nmod:poss"
                && fields[3] == "PRON"
                && fields[5].split('|').any(|f| f == "Poss=Yes")
                && !fields[5].split('|').any(|f| f == "Typo=Yes")
            {
                if fields[5].split('|').any(|f| f == "Person=3") {
                    result
                        .possessors
                        .entry(form.clone())
                        .or_default()
                        .add(sentence, i + 1, true);
                }
                if let Some((key, head, line)) = case.take() {
                    if head == fields[6] {
                        result
                            .nominal_cases
                            .entry(key)
                            .or_default()
                            .add(sentence, line, true);
                    }
                }
            }
            case = (fields[7] == "case" && fields[3] == "ADP")
                .then(|| (form.clone(), fields[6], i + 1));
            // An indefinite or distributive determiner suggests a per-unit reading.
            // Number words alone cannot establish a multiplier.
            let candidate = fields[3] == "DET"
                && fields[5]
                    .split('|')
                    .any(|x| matches!(x, "Definite=Ind" | "PronType=Tot"))
                || fields[3] == "NUM";
            if let Some(singular) = heads.get(block).and_then(|row| row.get(fields[6])) {
                result.singular.entry(form).or_default().add(
                    sentence,
                    i + 1,
                    candidate && *singular,
                );
            }
        }
        result
    }
    pub fn nominal(&self, case: &str, possessor: &str) -> Option<[usize; 2]> {
        Some([
            self.nominal_cases.get(case)?.witness()?,
            self.possessors.get(possessor)?.witness()?,
        ])
    }
    pub(crate) fn possessive(&self, word: &str) -> bool {
        self.possessors
            .get(word)
            .is_some_and(|c| c.witness().is_some())
    }
    pub(crate) fn present(&self, word: &str) -> Option<usize> {
        self.present.get(word).copied()
    }
    pub(crate) fn article(&self, word: &str) -> Option<usize> {
        self.articles.get(word)?.witness()
    }
    pub(crate) fn agreement(&self, word: &str) -> Option<&'static str> {
        let mut classes = self
            .agreement
            .get(word)?
            .iter()
            .filter(|(_, c)| c.witness().is_some());
        let (&class, _) = classes.next()?;
        classes.next().is_none().then_some(class)
    }
    pub(crate) fn subject(&self, word: &str) -> Option<usize> {
        self.subjects.get(word)?.witness()
    }
    /// Learn complements only from the marker's own dependency distribution.
    pub(crate) fn complement(&self, word: &str) -> Option<usize> {
        let counts = self.complements.get(word)?;
        if counts.examples.len() * 2 <= counts.seen {
            return None;
        }
        counts.witnessed_usage()
    }
    pub(crate) fn partitive(&self, word: &str) -> Option<usize> {
        self.wholes.get(word)?.witnessed_usage()
    }
    // Require distinct sentences for sparse lexical roles in a
    // separately marked quantity. Preserve both source addresses.
    fn pair(map: &BTreeMap<String, Counts>, word: &str) -> Option<[usize; 2]> {
        let mut v = map.get(word)?.examples.values();
        Some([*v.next()?, *v.next()?])
    }
    pub(crate) fn location(&self, word: &str) -> Option<[usize; 2]> {
        Self::pair(&self.places, word)
    }
    pub(crate) fn locus(&self, word: &str) -> Option<[usize; 2]> {
        Self::pair(&self.loci, word)
    }
    pub(crate) fn goal(&self, word: &str) -> Option<[usize; 2]> {
        Self::pair(&self.goals, word)
    }
    pub(crate) fn adjective(&self, word: &str) -> Option<[usize; 2]> {
        Self::pair(&self.adjectival, word)
    }
    #[cfg(test)]
    pub(crate) fn withhold_themes(&mut self) {
        self.verbal_themes.clear();
    }
    pub(crate) fn theme(&self, word: &str) -> Option<usize> {
        self.verbal_themes.get(word)?.witnessed_usage()
    }
    pub(crate) fn characteristic(&self, word: &str) -> Option<usize> {
        self.manners.get(word)?.witnessed_usage()
    }
    pub(crate) fn price(&self, word: &str) -> Option<usize> {
        Self::majority(&self.prices, word)
    }
    pub(crate) fn instrument(&self, word: &str) -> Option<usize> {
        Self::majority(&self.instruments, word)
    }
    fn majority(cases: &BTreeMap<String, Counts>, word: &str) -> Option<usize> {
        let hits = &cases.get(word)?.examples;
        let total = cases.values().map(|s| s.examples.len()).sum::<usize>();
        (hits.len() >= 2 && hits.len() * 2 > total).then(|| *hits.first_key_value().unwrap().1)
    }
    pub(crate) fn coordination(&self, word: &str) -> Option<usize> {
        self.coordinate.get(word)?.witnessed_usage()
    }
    /// A marker used for complements cannot independently license an adjunct
    /// boundary. The comma witness describes corpus usage, not a parse here.
    pub(crate) fn connector(&self, word: &str) -> Option<usize> {
        if let Some(line) = self.coordination(word) {
            return Some(line);
        }
        if !self.complements.get(word)?.examples.is_empty() {
            return None;
        }
        self.adjunct_after_comma.get(word)?.witnessed_usage()
    }
    pub(crate) fn negative(&self, word: &str) -> Option<usize> {
        self.negatives.get(word)?.witnessed_usage()
    }
    pub(crate) fn first_subject(&self, word: &str) -> Option<usize> {
        self.first_subjects.get(word)?.witnessed_usage()
    }
    pub(crate) fn indefinite(&self, word: &str) -> Option<usize> {
        self.indefinites.get(word)?.witnessed_usage()
    }
    pub fn caution(&self, word: &str) -> Option<usize> {
        self.caution.get(word)?.witness()
    }
    pub fn singular(&self, word: &str) -> Option<usize> {
        let counts = self.singular.get(word)?;
        if counts.examples.len() * 3 < counts.seen * 2 {
            return None;
        }
        counts.witness()
    }
}

#[cfg(test)]
mod tests {
    use super::*;
    fn fixture(n: usize, number: &str) -> String {
        (0..n).map(|i|format!(
            "# sent_id = s{i}\n1\tzix\tzix\tDET\tDT\tPronType=Tot\t2\tdet\t_\t_\n2\tnorp\tnorp\tNOUN\tNN\tNumber={number}\t0\troot\t_\t_\n3\txyt\txyt\tAUX\tMD\t_\t2\taux\t_\t_\n\n")).collect()
    }
    #[test]
    fn nominal_support_requires_shared_heads_and_independent_examples() {
        let make = |n: usize, head: &str, person: &str| {
            (0..n).map(|i|format!(
            "# sent_id = s{i}\n1\tfoo\tfoo\tADP\t_\t_\t{head}\tcase\t_\t_\n2\tbar\tbar\tPRON\t_\tPoss=Yes|Person={person}\t3\tnmod:poss\t_\t_\n3\tzux\tzux\tNOUN\t_\t_\t0\troot\t_\t_\n\n")).collect::<String>()
        };
        for (n, h, p) in [(7, "3", "3"), (8, "4", "3"), (8, "3", "1")] {
            assert_eq!(Cues::train(&make(n, h, p)).nominal("foo", "bar"), None);
        }
        let c = Cues::train(&make(8, "3", "3"));
        assert_eq!(c.nominal("foo", "bar"), Some([2, 3]));
        assert_eq!(c.nominal("bar", "foo"), None);
    }
    #[test]
    fn requires_independent_sentences_and_singular_heads() {
        let c = Cues::train(&fixture(7, "Sing"));
        assert!(c.caution("xyt").is_none() && c.singular("zix").is_none());
        let c = Cues::train(&fixture(8, "Sing"));
        assert_eq!(c.caution("xyt"), Some(4));
        assert_eq!(c.singular("zix"), Some(2));
        let c = Cues::train(&fixture(8, "Plur"));
        assert!(c.singular("zix").is_none());
        assert!(c.caution("norp").is_none());
    }

    #[test]
    fn clause_cues_follow_head_roles_and_prior_commas() {
        let mut corpus = String::new();
        for i in 0..24 {
            let disputed_head = if i < 8 { "ccomp" } else { "advcl" };
            corpus.push_str(&format!(
                concat!(
                    "# sent_id = s{}\n",
                    "1\tflim\tflim\tSCONJ\t_\t_\t2\tmark\t_\t_\n",
                    "2\tplox\tplox\tVERB\t_\t_\t10\tadvcl\t_\t_\n",
                    "3\t,\t,\tPUNCT\t_\t_\t10\tpunct\t_\t_\n",
                    "4\tfrad\tfrad\tSCONJ\t_\t_\t5\tmark\t_\t_\n",
                    "5\tplox\tplox\tVERB\t_\tVerbForm=Fin\t10\tadvcl\t_\t_\n",
                    "6\tgex\tgex\tSCONJ\t_\t_\t7\tmark\t_\t_\n",
                    "7\tplox\tplox\tVERB\t_\t_\t10\tccomp\t_\t_\n",
                    "8\tdal\tdal\tSCONJ\t_\t_\t9\tmark\t_\t_\n",
                    "9\tplox\tplox\tVERB\t_\t_\t10\t{}\t_\t_\n",
                    "10\tplox\tplox\tVERB\t_\tVerbForm=Fin\t0\troot\t_\t_\n",
                    "11\tfen\tfen\tCCONJ\t_\t_\t12\tcc\t_\t_\n",
                    "12\tplox\tplox\tVERB\t_\tVerbForm=Fin\t10\tconj\t_\t_\n",
                    "13\ta\ta\tNOUN\t_\t_\t12\tnsubj\t_\t_\n",
                    "14\tb\tb\tNOUN\t_\t_\t10\tnsubj\t_\t_\n",
                    "15\tc\tc\tNOUN\t_\t_\t5\tnsubj\t_\t_\n\n"
                ),
                i, disputed_head
            ));
        }
        let cues = Cues::train(&corpus);
        assert_eq!(cues.complement("gex"), Some(7));
        assert_eq!(cues.connector("frad"), Some(5));
        assert_eq!(cues.connector("fen"), Some(12));
        for word in ["flim", "dal"] {
            assert_eq!(cues.complement(word), None);
            assert_eq!(cues.connector(word), None);
        }
        assert_eq!(cues.connector("gex"), None);
        assert_eq!(cues.complement("frad"), None);
        let modal = Cues::train(&corpus.replace("VERB\t_", "VERB\tMD"));
        let absent = Cues::train(&corpus.replace("nsubj", "obj"));
        for excluded in [modal, absent] {
            assert_eq!(excluded.connector("frad"), None);
            assert_eq!(excluded.connector("fen"), None);
        }
    }

    #[test]
    fn scope_cues_require_independent_role_specific_examples() {
        let corpus = |n: usize| {
            (0..n)
                .map(|i| {
                    format!(
                        concat!(
                            "# sent_id = s{}\n",
                            "1\tnez\tnez\tPART\t_\tPolarity=Neg\t9\tadvmod\t_\t_\n",
                            "2\tplip\tplip\tPRON\t_\tPerson=1|Number=Sing\t9\tnsubj\t_\t_\n",
                            "3\tzel\tzel\tDET\t_\tPronType=Ind\t9\tdet\t_\t_\n",
                            "4\tjor\tjor\tPART\t_\tPolarity=Neg\t9\tdiscourse\t_\t_\n",
                            "5\tmel\tmel\tPRON\t_\tPerson=1|Number=Sing\t9\tobj\t_\t_\n",
                            "6\tser\tser\tPRON\t_\tPerson=1|Number=Plur\t9\tnsubj\t_\t_\n",
                            "7\tvas\tvas\tDET\t_\tPronType=Art|Definite=Ind\t9\tdet\t_\t_\n",
                            "8\tnem\tnem\tADV\t_\tPronType=Ind\t9\tadvmod\t_\t_\n",
                            "9\trux\trux\tVERB\t_\t_\t0\troot\t_\t_\n\n"
                        ),
                        i
                    )
                })
                .collect::<String>()
        };
        let scarce = Cues::train(&corpus(7));
        assert_eq!(scarce.negative("nez"), None);
        assert_eq!(scarce.first_subject("plip"), None);
        assert_eq!(scarce.indefinite("zel"), None);
        let cues = Cues::train(&corpus(8));
        assert_eq!(cues.negative("nez"), Some(2));
        assert_eq!(cues.first_subject("plip"), Some(3));
        assert_eq!(cues.indefinite("zel"), Some(4));
        assert_eq!(cues.indefinite("nem"), Some(9));
        assert_eq!(cues.negative("jor"), None);
        assert_eq!(cues.first_subject("mel"), None);
        assert_eq!(cues.first_subject("ser"), None);
        assert_eq!(cues.indefinite("vas"), None);
    }
}
