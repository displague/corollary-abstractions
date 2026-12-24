//! Delivery decisions for the interactive prompt and the ordinary HTTP profile.
//! Both depend on the same successful session step. No I/O or legacy engine
//! is needed to decide whether that engine may receive this turn.
use crate::language::Resources;
use crate::relation_inputs::Span;
use crate::session::{Kind, Predicates, Reply, Session};

#[derive(Debug, Clone, Copy, PartialEq, Eq)]
pub enum Prompt {
    Native,
    Legacy,
    ResetBoth,
}

/// Necessary evidence for starting a new problem through the old
/// specialist. This is not a validated numerical conclusion.
#[derive(Clone, Debug, PartialEq, Eq)]
pub struct Opening {
    pub request: Span,
    pub amounts: Vec<(Span, u64)>,
    pub target: usize,
    /// Factor indices in ascending order and a divisor index (-1 for none).
    pub layouts: Vec<[i32; 3]>,
}

impl Opening {
    fn read(turn: usize, raw: &str, r: &Resources, lex: &Predicates) -> Option<Self> {
        use crate::relation_inputs::{tokenize, unsupported_literal};
        use crate::terms::{Witnesses, nominal};
        if unsupported_literal(raw) || raw.contains(['"', '“', '”', '«', '»']) {
            return None;
        }
        let tokens = tokenize(turn, raw);
        let mut indices = vec![];
        let mut amounts = vec![];
        for (i, t) in tokens.iter().enumerate() {
            let n = if t.digit {
                t.key.parse::<u64>().ok()?
            } else if let Some((n, _)) = lex
                .numbers
                .lookup(&t.key)
                .or_else(|| lex.numbers.alias(&t.key))
            {
                n
            } else {
                continue;
            };
            if amounts.len() >= 10 || n == 0 {
                return None;
            }
            indices.push(i);
            amounts.push((t.span, n));
        }
        if amounts.len() < 2 {
            return None;
        }
        // The old specialist has no representation of who performed a
        // placement or which objects were moved. Do not bypass a failed
        // action check by handing it the very same distributive product.
        use crate::predicates::{DISTRIBUTIVE, FILLING, INDIVIDUAL, PLACEMENT};
        // An unresolved group subject may be reported, hypothetical,
        // or scoped to a different object. The product-only reader
        // cannot distinguish those readings.
        if tokens[indices[0] + 1..indices[1]]
            .iter()
            .any(|t| lex.inventory(t).is_some())
            && tokens.iter().any(|t| {
                lex.lexical(&t.key, DISTRIBUTIVE).is_some()
                    || lex.lexical(&t.key, INDIVIDUAL).is_some()
            })
        {
            return None;
        }
        // An explicit locative partitive carries scope that the
        // legacy product cannot check (modality, role and request).
        if tokens.windows(3).any(|triple| {
            r.cues.location(&triple[0].key).is_some()
                && r.cues.universal.contains_key(&triple[1].key)
                && lex.lexical(&triple[1].key, DISTRIBUTIVE).is_some()
                && r.cues.partitive(&triple[2].key).is_some()
        }) {
            return None;
        }
        if indices[0]
            .checked_sub(1)
            .is_some_and(|i| lex.sense(&tokens[i], &[FILLING, PLACEMENT]).is_some())
            && tokens.iter().any(|t| {
                lex.lexical(&t.key, DISTRIBUTIVE).is_some()
                    || lex.lexical(&t.key, INDIVIDUAL).is_some()
            })
        {
            return None;
        }
        // A question mark alone says nothing about what the user wants
        // counted. Preserve requests without terminal punctuation.
        let mut questions = tokens.windows(3).enumerate().filter(|(_, w)| {
            r.cues.degrees.contains_key(&w[0].key)
                && r.cues.question_modifiers.contains_key(&w[1].key)
                && lex
                    .lexical(&w[1].key, crate::predicates::QUANTITY)
                    .is_some()
        });
        let (at, words) = questions.next()?;
        if questions.next().is_some()
            || at > 0
                && !words[0].titlecase
                && !raw
                    .chars()
                    .take(words[0].span.start)
                    .filter(|c| !c.is_whitespace())
                    .last()
                    .is_some_and(|c| matches!(c, '.' | ',' | ';' | ':' | '!'))
        {
            return None;
        }
        let request = nominal(&words[2..], r, lex, &mut Witnesses::default())?;
        let mut matches = indices.iter().enumerate().filter_map(|(slot, &i)| {
            let unit = tokens.get(i + 1)?;
            (unit.key == words[2].key && unit.span != request).then_some(slot)
        });
        let target = matches.next()?;
        if matches.next().is_some() {
            return None;
        }
        // Retain a potential input even if the utterance mentions other
        // numbers. A repeated unit supplies a possible divisor and source.
        // A distributive determiner on one of those counts discriminates
        // the denominator. Never multiply across that explicit boundary.
        let marked = |slot: usize| {
            indices[slot]
                .checked_sub(1)
                .and_then(|i| tokens.get(i))
                .is_some_and(|d| {
                    r.cues.universal.contains_key(&d.key)
                        && lex
                            .lexical(&d.key, crate::predicates::DISTRIBUTIVE)
                            .is_some()
                })
        };
        let unit = |slot: usize| {
            tokens
                .get(indices[slot] + 1)
                .filter(|t| t.word)
                .map(|t| &t.key)
        };
        let mut layouts = vec![];
        let others: Vec<_> = (0..indices.len()).filter(|&i| i != target).collect();
        let marked_count = others.iter().filter(|&&i| marked(i)).count();
        if marked_count > 1 || marked(target) {
            return None;
        }
        for &i in &others {
            if marked(i) {
                continue;
            }
            for &d in &others {
                if i != d
                    && unit(i).is_some()
                    && unit(i) == unit(d)
                    && (marked_count == 0 || marked(d))
                {
                    layouts.push([target.min(i) as i32, target.max(i) as i32, d as i32]);
                }
            }
        }
        if layouts.is_empty() && marked_count == 0 {
            for i in others {
                layouts.push([target.min(i) as i32, target.max(i) as i32, -1]);
            }
        }
        if layouts.is_empty() {
            return None;
        }
        Some(Self {
            request,
            amounts,
            target,
            layouts,
        })
    }

    fn wire(&self) -> String {
        let values = self.amounts.iter().map(|(_, v)| *v).collect::<Vec<_>>();
        format!("[{},{values:?},{:?}]", self.target, self.layouts)
    }
}

pub struct Delivery {
    opening: Option<Opening>,
    reply: Reply,
    prompt: Prompt,
}

impl Delivery {
    pub fn reply(&self) -> &Reply {
        &self.reply
    }
    pub fn opening(&self) -> Option<&Opening> {
        self.opening.as_ref()
    }
    pub fn prompt(&self) -> Prompt {
        self.prompt
    }

    /// An HTTP request for the ordinary profile can never invoke a historical
    /// engine. The prompt dispatch is intentionally absent from this view.
    pub fn http_status(&self) -> &'static str {
        match self.reply.kind {
            Kind::Answer => "conditional",
            Kind::Observe | Kind::Clarify => "waiting",
            Kind::Defer => "refused",
            Kind::Reset => "canceled",
        }
    }

    pub fn http_extension(&self) -> String {
        format!(
            concat!(
                r#"{{"schema":"corollary.chat/2","profile":"corollary/ordinary","#,
                r#""route":"ordinary_native","status":"{}","detail":"{}","#,
                r#""receipt":{{}},"reasoning":{}}}"#
            ),
            self.http_status(),
            self.reply.kind.name(),
            self.reply.reasoning_json()
        )
    }

    pub(crate) fn json(&self) -> String {
        let action = match self.prompt {
            Prompt::Legacy => "legacy",
            Prompt::ResetBoth => "reset",
            Prompt::Native => "native",
        };
        format!(
            r#"{{"prompt":"{}","opening":{},"text":{},"http":{}}}"#,
            action,
            self.opening
                .as_ref()
                .map_or_else(|| "[]".to_owned(), Opening::wire),
            self.reply.quoted_text(),
            self.http_extension()
        )
    }
}

pub struct Client<'a> {
    session: Session<'a>,
    resources: &'a Resources,
    lexicon: &'a Predicates,
    engaged: bool,
}

impl<'a> Client<'a> {
    pub fn new(resources: &'a Resources, lexicon: &'a Predicates) -> Self {
        Self {
            session: Session::new(resources, lexicon),
            resources,
            lexicon,
            engaged: false,
        }
    }

    pub fn turn(&mut self, raw: &str) -> Result<Delivery, &'static str> {
        let reply = self.session.reply(raw)?;
        let prompt = match reply.kind {
            Kind::Reset => {
                self.engaged = false;
                Prompt::ResetBoth
            }
            Kind::Defer if !self.engaged => Prompt::Legacy,
            // Exact calculation leaves the preceding conversation available.
            Kind::Answer if reply.expression.is_some() => Prompt::Native,
            _ => {
                self.engaged = true;
                Prompt::Native
            }
        };
        let opening = if prompt == Prompt::Legacy {
            Opening::read(
                self.session.history().len() - 1,
                raw,
                self.resources,
                self.lexicon,
            )
        } else {
            None
        };
        Ok(Delivery {
            reply,
            prompt,
            opening,
        })
    }
}
