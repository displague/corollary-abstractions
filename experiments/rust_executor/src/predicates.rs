//! Addressed OEWN senses, used only as necessary evidence. Related
//! meanings may fit other readings too. A hit never authorizes a write.
use crate::{
    grammar::{Upos, fingerprint},
    joint::{Attachment, Policy, Relation},
    language::{Resources, Transcript},
    relation_inputs::{Span, Token},
};
use std::{
    collections::{BTreeMap, BTreeSet},
    fs,
    path::Path,
};

// Positive custody, acquisition, containment, production, equivalence
// and denotation relations in Open English WordNet 2025.
const CUSTODY: &[u32] = &[2208144, 2209474, 2207166, 2208626, 2288169, 2307200];
// The two immediate parent relations are acquisition and reciprocal transfer.
const TRADE: &[u32] = &[2215637, 2262178];
// Source withdrawal and disavowal. A possible reading can require
// clarification even when no repeated owner or label identifies the source.
const REVOKE: &[u32] = &[800379, 800738, 801045];
const GET: &[u32] = &[2215637, 2214901, 2240906, 2293158, 2364339, 2360592];
// Necessity and material requirements in OEWN 2025.
pub(crate) const REQUIRE: &[u32] = &[2634015];
// Event classes for conditional resource estimates. Material creation,
// preparation, assembly, assumption and desire in OEWN 2025.
pub(crate) const ACTIVITY: &[u32] = &[
    1620211, 1624592, 1656555, 1667644, 1668067, 407168, 1485079, 1660471,
];
// Putting material into service for a purpose (OEWN 2025). Unlike
// necessity, this can support an observed usage ratio only.
pub(crate) const EMPLOY: &[u32] = &[1161188];
// Personal need supplies an independent lexical check on ambiguous
// material predicates, which also include interrogative and speech acts.
const PERSONAL_NEED: &[u32] = &[1191258];
pub(crate) const ASSUME: &[u32] = &[633898];
pub(crate) const DESIRE: &[u32] = &[1829179];
const CONTAIN: &[u32] = &[2635616, 2706727, 2707070];
// OEWN 2025. Actual containment under an explicit conditional reading.
// A capacity-only sense cannot support this operation. Interior adverbs
// require an independent UD locative case witness to license the link.
pub(crate) const CONTENTS: &[u32] = &[2706727];
pub(crate) const INTERIOR: &[&str] = &["00504204-r", "00111558-r"];
const PRODUCE: &[u32] = &[1624592, 1632192, 1756303, 1756692, 2332196, 2344167];
// Causative completion ("make full"), distinct from consuming a quantity.
const COMPLETE: &[u32] = &[453467];
// OEWN 2025. Packing, loading, putting, filling or storing objects.
// A possible placement sense is never sufficient to attach an amount.
pub(crate) const FILLING: &[u32] = &[1485079, 1492646, 453467];
pub(crate) const PLACEMENT: &[u32] = &[1496967, 2287351];
// Substitution and explicit contrast. Regret alone does not amend a rate.
pub(crate) const SUBSTITUTE: &[&str] = &["00099264-r", "06440207-n"];
// Cardinal distribution over individuals (OEWN 2025 adverb).
pub(crate) const INDIVIDUAL: &[&str] = &["00241635-r"];
pub(crate) const REGRET: &[&str] = &["01153978-a"];
pub(crate) const TOTAL: &[&str] = &["00064168-r"];
// Constituting the full quantity (OEWN adjective).
pub(crate) const WHOLE_AMOUNT: &[&str] = &["00517305-s"];
// "In addition", "and nothing more" and "exactly". None changes a count.
pub(crate) const ADDITIVE: &[&str] = &["00048072-r"];
// Approximate, unrealized, possible, reported and former amounts or events.
pub(crate) const HEDGE: &[&str] = &[
    "00007414-r",
    "00073433-r",
    "00119861-r",
    "00139421-r",
    "00155440-r",
    "00155582-r",
    "00301501-r",
];
/// Leave something behind, on purpose or not.
pub(crate) const LEAVING: &[u32] = &[615374];
/// Combine numbers ("add up", "sum up").
pub(crate) const ADDING: &[u32] = &[642490, 951320];
/// "Combined" and "overall".
pub(crate) const UNITED: &[&str] = &["01332782-a", "01587354-s"];
/// Determine the number of.
pub(crate) const COUNTING: &[u32] = &[950103];
pub(crate) const MANY: &[&str] = &["01555990-a"];
/// Hold an opinion or a guess ("reckon").
pub(crate) const OPINION: &[u32] = &[633399, 713964];
pub(crate) const AGAIN: &[&str] = &["00040777-r"];
/// "Then", a later event in a sequence.
pub(crate) const SEQUEL: &[&str] = &["00118799-r"];
/// The sign of addition. It joins amounts only where it is a conjunction.
pub(crate) const PLUS: &[&str] = &["06824844-n"];
/// "Number" and "total" as countable amounts, "piece" as an instance.
pub(crate) const NUMBER_OF: u32 = 5128718;
pub(crate) const SUM: u32 = 5869651;
pub(crate) const INSTANCE: u32 = 3938737;
pub(crate) const EXACT: &[&str] = &["00005103-r", "00159432-r"];
// Quantify individual members, distinct from the collective senses.
pub(crate) const DISTRIBUTIVE: &[&str] = &["02277394-s", "02277553-s", "02277945-s"];
pub(crate) const VALUE: &[&str] = &["02511965-s"];
pub(crate) const QUANTITY: &[&str] = &["01555990-a", "01557986-a"];
// A sum as subject denotes purchasing power. A person as subject
// instead acquires the object of a purchase. Do not conflate senses.
pub(crate) const POWER: &[u32] = &[2652841];
pub(crate) const PURCHASE: &[u32] = &[2211988];
pub(crate) const BARTER: &[u32] = &[2262178, 2263812, 2262040];
pub(crate) const EQUIVALENT: &[u32] = &[2670846];
const EQUAL: &[u32] = &[2670846, 2639615, 2705339];
const DENOTE: &[u32] = &[933814, 933429, 934123];

#[derive(Clone, Copy, Debug, PartialEq, Eq)]
pub struct Witness {
    pub span: Span,
    pub synset: u32,
    pub parent: Option<u32>,
}

// Report relations. Keep other parts of speech separate even if
// OEWN reuses the same numeric offset in another domain.
const REPORT: &[u32] = &[
    1011267, 1011848, 1018011, 1018787, 758383, 967067, 968841, 718950,
];
// Validation of truth and corroboration. Polarity and scope are
// checked separately on the original user utterance.
const VERIFY: &[u32] = &[666401, 667804, 1014100];
const DISAGREE: &[u32] = &[806464, 2724418];
const COPULA: &[u32] = &[2610777, 2622439];
const DISCOVER: &[u32] = &[2639962, 2640214];
pub(crate) const ACCOUNT: &[&str] = &["06694296-n", "07232584-n", "07233130-n", "06743312-n"];
pub(crate) const CONTAINER: &[&str] = &["03099154-n"];
pub(crate) const ACCURACY: &[&str] = &[
    "00021803-a",
    "00634232-a",
    "00636250-a",
    "02469730-a",
    "00634639-s",
];
pub(crate) const CONTRAST: &[&str] = &[
    "02076759-a",
    "00580585-s",
    "00647861-a",
    "02193977-s",
    "02194109-s",
    "02077592-s",
];

mod cargo_roles;
mod forms;

/// Paired-report ablations for independent library replay. No dispatch
/// on message content and no conversational setting.
#[derive(Clone, Copy, Debug, PartialEq, Eq)]
pub enum PairCheck {
    Required,
    Advisory,
    NoReview,
    /// Keep the verified observations but only allow the old exact query.
    ExactUnit,
    /// Require a verified site for every reported spatial modifier.
    WholeFrame,
    /// Hold the new local graph out of the existing operation.
    BeforeClaims,
}

pub struct Predicates {
    pub(crate) forms: forms::Forms,
    pub(crate) pair_check: PairCheck,
    pub(crate) roles: cargo_roles::CargoRoles,
    pub(crate) judge: crate::kind_judge::Judge,
    pub(crate) reader: crate::reader::Reader,
    pub(crate) stories: crate::stories::Stories,
    pub(crate) policy: Policy,
    pub(crate) numbers: crate::cardinals::Lexicon,
    nominal: BTreeMap<String, Vec<&'static str>>,
    nouns: BTreeMap<String, u32>,
    entries: BTreeMap<String, Vec<u32>>,
    parents: BTreeMap<u32, Vec<u32>>,
    adjectives: BTreeSet<String>,
}
impl Predicates {
    /// Projected by the local qualification command, never supplied by a dialogue.
    pub fn load(path: &Path) -> Result<Self, &'static str> {
        const BYTES: u64 = 4_521_500;
        const PIN: u64 = 0x4fda5a3cf2fefc49;
        crate::meaning::lies(path);
        if fs::metadata(path)
            .map_err(|_| "missing lexical projection")?
            .len()
            != BYTES
        {
            return Err("unexpected lexical projection size");
        }
        let raw = fs::read_to_string(path).map_err(|_| "invalid lexical projection")?;
        if fingerprint(raw.as_bytes()) != PIN {
            return Err("lexical projection changed");
        }
        let mut forms = forms::Forms::default();
        let mut roles = cargo_roles::CargoRoles::default();
        let mut numbers = crate::cardinals::Lexicon::default();
        let mut nominal = BTreeMap::new();
        let mut nouns = BTreeMap::new();
        let mut entries = BTreeMap::new();
        let mut parents = BTreeMap::new();
        let mut adjectives = BTreeSet::new();
        for row in raw.lines() {
            let (word, id) = row.split_once('\t').ok_or("bad row")?;
            if forms.observe(word, id)? || roles.observe(word, id)? {
                continue;
            }
            if let Some(pair) = word.strip_prefix('=') {
                numbers.register(pair, id)?;
                continue;
            }
            if let Some(id) = id.strip_suffix("-n") {
                nouns
                    .entry(word.to_owned())
                    .or_insert(id.parse().map_err(|_| "bad nominal")?);
            }
            if !id.ends_with("-v") {
                if id.ends_with("-s") || id.ends_with("-a") {
                    adjectives.insert(word.to_owned());
                }
                if let Some(&code) = [
                    ACCOUNT,
                    CONTAINER,
                    ACCURACY,
                    CONTRAST,
                    VALUE,
                    QUANTITY,
                    DISTRIBUTIVE,
                    SUBSTITUTE,
                    INDIVIDUAL,
                    REGRET,
                    TOTAL,
                    WHOLE_AMOUNT,
                    ADDITIVE,
                    EXACT,
                    AGAIN,
                    SEQUEL,
                    PLUS,
                    HEDGE,
                    INTERIOR,
                    UNITED,
                ]
                .into_iter()
                .flatten()
                .find(|&&c| c == id)
                {
                    nominal
                        .entry(word.to_owned())
                        .or_insert_with(Vec::new)
                        .push(code);
                }
                continue;
            }
            let id = id
                .strip_suffix("-v")
                .ok_or("bad domain")?
                .parse::<u32>()
                .map_err(|_| "bad synset")?;
            if let Some(child) = word.strip_prefix('@') {
                if TRADE.contains(&id) {
                    let child = child
                        .strip_suffix("-v")
                        .ok_or("invalid edge")?
                        .parse::<u32>()
                        .map_err(|_| "bad child")?;
                    parents.entry(child).or_insert_with(Vec::new).push(id);
                }
                continue;
            }
            if parents.contains_key(&id)
                || [
                    CUSTODY,
                    GET,
                    CONTAIN,
                    REQUIRE,
                    PRODUCE,
                    COMPLETE,
                    PLACEMENT,
                    FILLING,
                    EQUAL,
                    DENOTE,
                    TRADE,
                    ACTIVITY,
                    ASSUME,
                    DESIRE,
                    PERSONAL_NEED,
                    EMPLOY,
                    REVOKE,
                    REPORT,
                    DISAGREE,
                    COPULA,
                    DISCOVER,
                    VERIFY,
                    POWER,
                    PURCHASE,
                    BARTER,
                    LEAVING,
                    OPINION,
                    ADDING,
                    COUNTING,
                ]
                .iter()
                .any(|s| s.contains(&id))
            {
                entries
                    .entry(word.to_owned())
                    .or_insert_with(Vec::new)
                    .push(id);
            }
        }
        numbers.index_aliases(&raw);
        Ok(Self {
            roles,
            judge: crate::kind_judge::Judge::load(),
            reader: crate::reader::Reader::beside(path),
            stories: crate::stories::Stories::beside(path),
            forms,
            policy: Policy::Joint,
            pair_check: PairCheck::Required,
            numbers,
            nouns,
            entries,
            parents,
            adjectives,
            nominal,
        })
    }

    /// The session as it was before stories were read, to check one older
    /// reader by itself.
    pub fn without_stories(mut self) -> Self {
        self.stories = crate::stories::Stories::beside(std::path::Path::new(""));
        self
    }

    /// Fixed ablation for independent Rust replay. Ordinary clients
    /// always use the installed policy.
    pub fn with_pair_check(mut self, mode: PairCheck) -> Self {
        self.pair_check = mode;
        // This measures one check alone, so the trained readers stay out.
        self.reader = crate::reader::Reader::beside(std::path::Path::new(""));
        self.without_stories()
    }

    pub fn with_policy(mut self, policy: Policy) -> Self {
        self.policy = policy;
        self
    }

    pub(crate) fn sense(&self, token: &Token, allowed: &[&[u32]]) -> Option<Witness> {
        let ids = self.entries.get(&token.key)?;
        let admits = |id: &u32| allowed.iter().any(|s| s.contains(id));
        if let Some(&synset) = ids.iter().find(|id| admits(id)) {
            return Some(Witness {
                span: token.span,
                synset,
                parent: None,
            });
        }
        ids.iter().find_map(|&synset| {
            let &parent = self.parents.get(&synset)?.iter().find(|id| admits(id))?;
            Some(Witness {
                span: token.span,
                synset,
                parent: Some(parent),
            })
        })
    }

    /// A material reading is a possible modifier. It does not license
    /// the head noun (e.g. a chemical group vs a hiking group).
    pub(crate) fn modifier_noun(&self, key: &str) -> Option<u32> {
        self.noun(key).or_else(|| self.noun(&format!("~{key}")))
    }
    pub(crate) fn noun(&self, key: &str) -> Option<u32> {
        self.nouns.get(key).copied()
    }
    /// Can the word describe a quality ("spare"), or only name a kind
    /// ("party")?
    /// The first sense is an idea, a message, a feeling or a possession.
    /// The dictionary numbers its nouns by these kinds. Later additions
    /// have numbers outside every range and are left alone.
    pub(crate) fn immaterial(&self, key: &str) -> bool {
        self.noun(key).is_some_and(
            |id| matches!(id, 5_619_057..7_298_069 | 7_495_066..7_571_428 | 13_261_412..13_444_578),
        )
    }
    pub(crate) fn adjective(&self, key: &str) -> bool {
        self.adjectives.contains(key)
    }
    pub(crate) fn lexical(&self, key: &str, class: &[&str]) -> Option<&'static str> {
        self.nominal
            .get(key)?
            .iter()
            .copied()
            .find(|k| class.contains(k))
    }
    // Count incidences under an explicit universal. Do not infer
    // possession from needs, requirements, capacity or production.
    pub(crate) fn inventory(&self, verb: &Token) -> Option<Witness> {
        self.sense(verb, &[CONTAIN])
            .or_else(|| self.possession(verb))
    }
    pub(crate) fn distributes(&self, verb: &Token) -> Option<Witness> {
        self.sense(verb, &[CONTAIN, REQUIRE, PRODUCE])
            .filter(|w| w.parent.is_none())
    }
    pub(crate) fn verification(&self, t: &Token) -> Option<Witness> {
        self.sense(t, &[VERIFY])
    }
    pub(crate) fn speech(&self, t: &Token) -> Option<Witness> {
        self.sense(t, &[REPORT])
    }
    pub(crate) fn possession(&self, t: &Token) -> Option<Witness> {
        self.sense(t, &[CUSTODY])
    }
    pub(crate) fn acquisition(&self, t: &Token) -> Option<Witness> {
        self.sense(t, &[GET])
    }
    pub(crate) fn copula(&self, t: &Token) -> Option<Witness> {
        self.sense(t, &[COPULA])
    }
    pub(crate) fn dispute(&self, t: &Token) -> Option<Witness> {
        self.sense(t, &[DISAGREE])
    }
    // Lookup the complete lexical predicate. A case particle belonging
    // to a multiword sense cannot also mark the denominator.
    pub(crate) fn requirement(&self, phrase: &[Token]) -> Option<Witness> {
        let first = phrase.first()?;
        if phrase.len() == 1 {
            self.sense(first, &[PERSONAL_NEED])?;
            return self.sense(first, &[REQUIRE]);
        }
        let key = phrase
            .iter()
            .map(|t| t.key.as_str())
            .collect::<Vec<_>>()
            .join(" ");
        let synset = *self
            .entries
            .get(&key)?
            .iter()
            .find(|id| REQUIRE.contains(id))?;
        Some(Witness {
            span: Span {
                end: phrase.last()?.span.end,
                ..first.span
            },
            synset,
            parent: None,
        })
    }
    pub(crate) fn evidential(&self, first: &Token, last: &Token) -> Option<Witness> {
        let key = format!("{} {}", first.key, last.key);
        let synset = *self
            .entries
            .get(&key)?
            .iter()
            .find(|id| DISCOVER.contains(id))?;
        Some(Witness {
            span: Span {
                end: last.span.end,
                ..first.span
            },
            synset,
            parent: None,
        })
    }

    pub(crate) fn revokes(&self, token: &Token) -> bool {
        self.sense(token, &[REVOKE]).is_some()
    }

    pub(crate) fn possible_revision(&self, token: &Token) -> bool {
        self.revokes(token) || self.sense(token, &[&[2262178]]).is_some()
    }

    // Initial context detection and final review use the same relation.
    fn rate(&self, tokens: &[Token], resources: &Resources) -> Option<(Span, Span, Relation)> {
        let mut numbers = tokens.iter().enumerate().filter(|(_, t)| t.digit);
        let (i, divisor) = numbers.next()?;
        let (j, output) = numbers.next()?;
        if numbers.next().is_some()
            || !tokens.get(i + 1)?.word
            || !tokens.get(j + 1)?.word
            || tokens[i + 1].key == tokens[j + 1].key
            || divisor.key.parse::<u64>().ok()? == 0
            || output.key.parse::<u64>().ok()? == 0
        {
            return None;
        }
        let between = &tokens[i + 2..j];
        if self.policy.rates()
            && i == 0
            && j + 2 == tokens.len()
            && let Some(extra) = Relation::extend(between, self, resources)
        {
            return Some((divisor.span, output.span, extra));
        }
        let predicate = match between {
            [adp]
                if i > 0
                    && predominant(resources, adp, &[Upos::Adp])
                    && resources.price(adp).is_some() =>
            {
                self.sense(&tokens[i - 1], &[&[2262178]])?
            }
            [verb] => self.sense(verb, &[PRODUCE, COMPLETE, EQUAL, TRADE])?,
            [verb, object] if predominant(resources, object, &[Upos::Pron]) => {
                self.sense(verb, &[PRODUCE, TRADE])?
            }
            _ => return None,
        };
        Some((divisor.span, output.span, Relation::ordinary(predicate)))
    }

    pub(crate) fn starts_calculation(
        &self,
        tokens: &[Token],
        raw: &str,
        resources: &Resources,
    ) -> bool {
        let Some((a, b, link)) = self.rate(tokens, resources) else {
            return false;
        };
        let written = [a, b]
            .iter()
            .any(|s| raw.chars().nth(s.start).is_some_and(char::is_alphabetic));
        !written || Self::complete_rate(tokens, a, b, link, resources)
    }

    // Use the same coverage check before claiming the prompt as at review.
    fn complete_rate(
        tokens: &[Token],
        a: Span,
        b: Span,
        link: Relation,
        resources: &Resources,
    ) -> bool {
        let Some(i) = tokens.iter().position(|t| t.span == a) else {
            return false;
        };
        let Some(j) = tokens.iter().position(|t| t.span == b) else {
            return false;
        };
        tokens.iter().enumerate().all(|(k, t)| {
            [i, i + 1, j, j + 1].contains(&k)
                || t.span == link.verb.span
                || link.extra() == Some(t.span)
                || (link.verb.span.end <= a.start
                    && k > i + 1
                    && k < j
                    && predominant(resources, t, &[Upos::Adp]))
        })
    }

    /// Require the predicate connecting each pair to be independently attested.
    fn link(
        &self,
        history: &Transcript<'_>,
        resources: &Resources,
        left: Span,
        right: Span,
        allowed: &[&[u32]],
    ) -> Option<Witness> {
        if left.turn != right.turn || left.end > right.start {
            return None;
        }
        let between = history.tokens().iter().filter(|t| {
            t.span.turn == left.turn && t.span.start >= left.end && t.span.end <= right.start
        });
        let mut predicate = None;
        for t in between {
            if let Some(w) = self.sense(t, allowed) {
                if predicate.replace(w).is_some() {
                    return None;
                }
            } else if !predominant(resources, t, &[Upos::Det, Upos::Noun, Upos::Adj]) {
                return None;
            }
        }
        predicate
    }
    pub(crate) fn inspect(
        &self,
        history: &Transcript<'_>,
        resources: &Resources,
        scene: &crate::relation_inputs::Scene,
        answer: &crate::lesson_reasoning::Answer,
    ) -> Option<(Vec<Witness>, Option<Attachment>)> {
        let source = history.tokens();
        let start = source.partition_point(|t| t.span.turn < scene.unit.turn);
        let end = source.partition_point(|t| t.span.turn <= scene.unit.turn);
        let (divisor, output, rate) = self.rate(&source[start..end], resources)?;
        if (divisor, output) != (scene.divisor, scene.output) {
            return None;
        }
        let mut joint = Attachment::propose(history, resources, self, scene, rate);
        // Extending the rate never licenses a previously unchecked
        // interpretation of the question, even with digit quantities.
        if rate.extended() && joint.is_none() && self.policy != Policy::RateOnly {
            return None;
        }
        // Infer a common nominal head only across all four references.
        // No single noun sense can establish the type of an object.
        if let Some(ref mut evidence) = joint {
            let marks = [scene.amounts.left, scene.owners.right].concat();
            let heads = marks
                .iter()
                .filter_map(|at| {
                    source
                        .iter()
                        .find(|t| t.span.turn == at.turn && t.span.start >= at.end)
                })
                .collect::<Vec<_>>();
            if let Some(head) = heads.first()
                && heads.len() == 4
                && heads.iter().all(|t| t.key == head.key)
                && let Some(&id) = self.nouns.get(&head.key)
            {
                evidence.nominal = Some((std::array::from_fn(|i| heads[i].span), id));
            }
        }
        let mut proof = vec![joint.as_ref().map_or(rate.verb, |e| e.rate)];
        for a in &answer.both {
            let owner = self.link(history, resources, a.person, a.reference, &[CUSTODY, GET])?;
            let mark = joint
                .as_ref()
                .and_then(|e| e.nominal)
                .and_then(|(heads, _)| {
                    scene
                        .amounts
                        .left
                        .iter()
                        .position(|&m| m == a.mark)
                        .map(|j| heads[j])
                })
                .unwrap_or(a.mark);
            let quantity = self.link(history, resources, mark, a.amount, &[CONTAIN, CUSTODY])?;
            if let Some(ref evidence) = joint {
                // Require present possession and positive containment, not
                // adjacent verbs from another event or an older assignment.
                if !CUSTODY.contains(&owner.synset)
                    || resources.present(history.at(owner.span)?).is_none()
                    || resources.present(history.at(quantity.span)?).is_none()
                    || !evidence.covers(history, resources, a, owner, quantity, scene)
                {
                    return None;
                }
            }
            proof.extend([owner, quantity]);
            if let Some((alias, mark)) = a.lesson {
                proof.push(self.link(history, resources, alias, mark, &[DENOTE, EQUAL])?);
            }
        }
        // A disjunction between ownership clauses cannot supply two
        // premises. Preserve punctuation that was lost in tokenization.
        let [left, right] = &answer.both;
        // The noun following a label can be an attested shared
        // head, e.g. two differently qualified envelopes.
        let common_head = |t: &Token| {
            scene.amounts.left.iter().all(|mark| {
                source
                    .iter()
                    .find(|u| u.span.turn == mark.turn && u.span.start >= mark.end)
                    .is_some_and(|next| next.key == t.key)
            })
        };
        for (end, start) in [
            (left.reference, right.person),
            (scene.measured_units[0], scene.amounts.left[1]),
        ] {
            if end.turn == start.turn && end.end <= start.start {
                let gap = history.text(Span {
                    turn: end.turn,
                    start: end.end,
                    end: start.start,
                })?;
                let mut join = source.iter().filter(|t| {
                    t.span.turn == end.turn && t.span.start >= end.end && t.span.end <= start.start
                });
                if join
                    .any(|t| !resources.article(t) && !resources.coordinated(t) && !common_head(t))
                    || gap.chars().any(|c| {
                        !c.is_alphanumeric() && !c.is_whitespace() && !matches!(c, ',' | ';' | '.')
                    })
                {
                    return None;
                }
            }
        }
        // Extra modifiers can change a nominal number. A lexical match
        // cannot license an unconsumed qualification or an internal question.
        if joint.is_some()
            || [
                scene.divisor,
                scene.output,
                scene.amounts.right[0],
                scene.amounts.right[1],
            ]
            .iter()
            .any(|&s| {
                history
                    .text(s)
                    .is_some_and(|raw| self.numbers.lookup(raw).is_some())
            })
        {
            if !Self::complete_rate(&source[start..end], divisor, output, rate, resources) {
                return None;
            }
            for turn in [scene.divisor.turn, left.amount.turn, left.person.turn] {
                let raw = history.raw(turn)?;
                if raw.chars().enumerate().any(|(i, c)| {
                    !c.is_alphanumeric()
                        && !c.is_whitespace()
                        && !matches!(c, '.' | ',' | ';')
                        && !(c == '-'
                            && source.iter().any(|t| {
                                t.digit && t.span.turn == turn && t.span.start < i && i < t.span.end
                            }))
                }) {
                    return None;
                }
            }
            for t in source.iter().filter(|t| t.span.turn == left.amount.turn) {
                let at = t.span;
                if answer
                    .both
                    .iter()
                    .any(|a| [a.amount, a.mark, a.measured_unit].contains(&at))
                    || proof.iter().any(|w| w.span == at)
                {
                    continue;
                }
                if !resources.coordinated(t)
                    && !common_head(t)
                    && !(resources.article(t)
                        && answer.both.iter().any(|a| {
                            a.mark.start >= at.end
                                && history
                                    .text(Span {
                                        turn: at.turn,
                                        start: at.end,
                                        end: a.mark.start,
                                    })
                                    .is_some_and(|x| x.trim().is_empty())
                        }))
                {
                    return None;
                }
            }
        }
        if let Some(ref evidence) = joint {
            proof.push(evidence.operation);
            return Some((proof, joint));
        }
        // A different operation on the same named object needs separate evidence.
        let rate = rate.verb;
        let operations: &[&[u32]] = if COMPLETE.contains(&rate.synset) {
            &[COMPLETE]
        } else if PRODUCE.contains(&rate.synset) {
            &[PRODUCE, GET, CUSTODY, TRADE]
        } else {
            &[GET, CUSTODY, TRADE]
        };
        let mut asked = history
            .tokens()
            .iter()
            .filter(|t| {
                t.span.turn == scene.answer_unit.turn
                    && t.span != scene.target
                    && t.span != scene.answer_unit
            })
            .filter_map(|t| self.sense(t, operations));
        proof.push(asked.next()?);
        if asked.next().is_some() {
            return None;
        }
        Some((proof, None))
    }
}

pub(crate) fn predominant(resources: &Resources, token: &Token, categories: &[Upos]) -> bool {
    let usage = resources.usage(token);
    let Some(stats) = usage.tags else {
        return false;
    };
    let count: u64 = stats
        .tags()
        .iter()
        .filter(|(pos, _)| categories.contains(pos))
        .map(|(_, v)| v.occurrences)
        .sum();
    usage.caution_line.is_none() && count * 10 >= stats.occurrences() * 9
}
