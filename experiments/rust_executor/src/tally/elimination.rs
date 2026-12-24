//! Match a question to held claims by ruling them out. Each content word
//! supports the claims it describes and excludes the rest. A word that
//! supports none ends the attempt, unless it only asks. Runs where the
//! word-by-word question reader declines.
use super::*;

/// A content word or a coordinated pair, and the claims it supports.
struct Decision {
    span: Span,
    kept: Vec<usize>,
}

struct Read {
    decisions: Vec<Decision>,
    total: bool,
    /// Asks about a present state.
    current: bool,
    /// Asks what was so. The state may have ended since.
    past: bool,
    item: Option<Token>,
    details: Vec<Word>,
    modifiers: Vec<Token>,
}

impl Read {
    fn decided(&self) -> Vec<(Span, Vec<usize>)> {
        self.decisions
            .iter()
            .map(|d| (d.span, d.kept.clone()))
            .collect()
    }
}

impl Reader<'_> {
    fn quantity(&self, ts: &[Token]) -> Option<usize> {
        let at = ts.windows(2).position(|w| {
            self.r.cues.degrees.contains_key(&w[0].key)
                && self.lex.lexical(&w[1].key, QUANTITY).is_some()
        })?;
        // "How much" asks for a price, a weight or a share.
        self.lex.lexical(&ts[at + 1].key, MANY).map(|_| at)
    }

    pub(super) fn referent(&self, t: &Token) -> bool {
        self.r.cues.nominal_uses.demonstratives.contains_key(&t.key)
            || matches!(t.key.as_str(), "it" | "they" | "them")
    }

    fn eliminate(&self, ts: &[Token], claims: &[Claim]) -> Option<Read> {
        if self.lex.numbers.lookup("one").is_none() || ts.len() > 24 {
            return None;
        }
        let n = claims.len();
        let all = || (0..n).collect::<Vec<_>>();
        let when =
            |f: &dyn Fn(&Claim) -> bool| (0..n).filter(|&i| f(&claims[i])).collect::<Vec<usize>>();
        let degree = self.quantity(ts);
        // Never negated, conditional, distributed, compared or unknown.
        if ts.iter().enumerate().any(|(i, t)| {
            self.r.negative(t).is_some()
                || matches!(self.class(t), None | Some(Upos::Sconj))
                    && i > 0
                    && !self.referent(t)
                    && !(i == 1 && matches!(ts[0].key.as_str(), "what" | "how"))
                || t.key == "than"
                || self.lex.lexical(&t.key, DISTRIBUTIVE).is_some() && t.key != "both"
                || self.lex.revokes(t)
                || self.contracted(t) && i != 1
                || self.r.cues.degrees.contains_key(&t.key)
                    && degree != Some(i)
                    && ts.get(i + 1).is_none_or(|n| i > 0 || n.key != "about")
        }) {
            return None;
        }
        let mut read = Read {
            decisions: vec![],
            total: false,
            current: false,
            past: false,
            item: None,
            details: vec![],
            modifiers: vec![],
        };
        // What the question is made of besides content words.
        let mut used = vec![false; ts.len()];
        let mut asks = degree.is_some();
        if let Some(at) = degree {
            used[at] = true;
            used[at + 1] = true;
        }
        // "What's", "what about", "how about", "which number".
        if let [w, next, ..] = ts
            && matches!(w.key.as_str(), "what" | "whats" | "how" | "which")
            && degree != Some(0)
        {
            used[0] = true;
            if self.contracted(next) || self.lex.copula(next).is_some() {
                used[1] = true;
            } else if next.key == "about" {
                used[1] = true;
                asks = true;
            }
        } else if ts.first().is_some_and(|t| self.and(t)) {
            asks = true;
        }
        if let Some(at) = degree
            && at > 0
            && (self.request(&ts[..at]) || self.class(&ts[0]) == Some(Upos::Sconj) && at == 1)
        {
            used[..at].fill(true);
        }
        // An opening request: "tell me", "remind me".
        if let Some(me) = ts
            .iter()
            .take(5)
            .position(|t| self.role(t, Role::Speaker) || self.role(t, Role::Group))
            && me > 0
            && self.class(&ts[me - 1]) == Some(Upos::Verb)
            && !self.finished(&ts[me - 1])
            && self.request(&ts[..=me])
        {
            used[..=me].fill(true);
        }
        let mut mark_total = |i: usize, k: usize, used: &mut Vec<bool>| {
            read.total = true;
            used[i..i + k].fill(true);
        };
        for i in 0..ts.len() {
            let t = &ts[i];
            if used[i] {
                continue;
            }
            if let Some(b) = ts.get(i + 1)
                && (self.lex.roles.whole(&format!("{} {}", t.key, b.key))
                    || t.key == "all" && b.key == "together")
            {
                mark_total(i, 2, &mut used);
                asks = true;
            } else if self.lex.sense(t, &[ADDING]).is_some()
                && ts.get(i + 1).is_some_and(|b| b.key == "up")
            {
                let to = ts.get(i + 2).is_some_and(|b| b.key == "to");
                mark_total(i, 2 + usize::from(to), &mut used);
                asks = true;
            } else if self.lex.lexical(&t.key, TOTAL).is_some()
                || self.lex.lexical(&t.key, WHOLE_AMOUNT).is_some()
                || self.lex.lexical(&t.key, UNITED).is_some()
                || self.lex.roles.names(&t.key, SUM)
            {
                mark_total(i, 1, &mut used);
                asks = true;
                // "In total" and "grand total".
                if i > 0
                    && !used[i - 1]
                    && (self.class(&ts[i - 1]) == Some(Upos::Adp)
                        || self.class(&ts[i - 1]) == Some(Upos::Adj)
                            && self.lex.roles.names(&t.key, SUM))
                {
                    used[i - 1] = true;
                }
            } else if self.lex.roles.names(&t.key, NUMBER_OF)
                || i > 0
                    && self.lex.sense(t, &[COUNTING]).is_some()
                    && (used[i - 1]
                        || self.nominal(&ts[i - 1])
                        || self.r.cues.definite.contains_key(&ts[i - 1].key))
            {
                used[i] = true;
                asks = true;
                if let Some(c) = ts.get(i + 1)
                    && self.class(c) == Some(Upos::Adp)
                {
                    used[i + 1] = true;
                }
            }
        }
        if !asks {
            return None;
        }
        // "Both days", "the three shelves": every group, if as many.
        for i in 0..ts.len() {
            let k = if ts[i].key == "both" {
                2
            } else if ts[i].digit {
                usize::try_from(
                    self.lex
                        .numbers
                        .lookup(&ts[i].key)
                        .map_or(ts[i].key.parse::<u64>().ok()?, |n| n.0),
                )
                .ok()?
            } else {
                continue;
            };
            let definite = ts[i].key == "both"
                || i > 0
                    && (self.r.cues.definite.contains_key(&ts[i - 1].key)
                        || ts[i - 1].key == "those"
                        || ts[i - 1].key == "all");
            let noun = ts.get(i + 1)?;
            if !definite || k != n || self.class(noun) != Some(Upos::Noun) {
                return None;
            }
            used[i] = true;
            used[i + 1] = true;
            read.total = true;
        }
        let verb = |i: usize| {
            self.class(&ts[i]) == Some(Upos::Verb)
                || self.lex.possession(&ts[i]).is_some() && self.role(&ts[i], Role::PresentAux)
                || i > 1
                    && self.speaker(&ts[i - 1])
                    && self.role(&ts[i - 2], Role::PastAux)
                    && self.class(&ts[i]) != Some(Upos::Adv)
        };
        let mut case: Option<&Token> = None;
        let mut subject: Option<Vec<Token>> = None;
        let mut speaker = false;
        let mut past = false;
        let mut verbs = 0;
        let mut i = 0;
        let mut pair: Option<Vec<usize>> = None;
        while i < ts.len() {
            let t = &ts[i];
            i += 1;
            if used[i - 1] {
                case = None;
                continue;
            }
            // Function words.
            if self.lex.lexical(&t.key, AGAIN).is_some()
                || self.lex.lexical(&t.key, EXACT).is_some()
                || self.r.cues.definite.contains_key(&t.key)
                || self.class(t) == Some(Upos::Intj)
                || self.class(t) == Some(Upos::Adv) && i <= 2
            {
                continue;
            }
            if self.class(t) == Some(Upos::Sconj) && self.referent(t) {
                continue;
            }
            if self.possessive(t) {
                if !self.role(t, Role::PossessiveFirst) {
                    return None;
                }
                let kept = when(&|c| {
                    c.dropped
                        || c.verb.is_none()
                        || c.subject.is_empty()
                        || c.subject.iter().any(|s| {
                            self.speaker(s)
                                || self.existential(s)
                                || self.role(s, Role::PossessiveFirst)
                        })
                });
                read.decisions.push(Decision { span: t.span, kept });
                continue;
            }
            if self.and(t) {
                // "Glue sticks and scissors", "Monday plus Wednesday".
                // A run of words before it names one group.
                while let Some(d) = read.decisions.pop() {
                    let run = pair.get_or_insert_with(all);
                    run.retain(|k| d.kept.contains(k));
                    let start = ts.iter().position(|t| t.span == d.span).unwrap_or(0);
                    if start == 0 || !self.nominal(&ts[start - 1]) || used[start - 1] {
                        break;
                    }
                }
                if pair.is_none() && i > 1 {
                    return None;
                }
                continue;
            }
            let next_content = |k: usize| {
                ts[k..]
                    .iter()
                    .find(|t| !self.r.cues.definite.contains_key(&t.key) && !self.possessive(t))
                    .is_some_and(|t| self.nominal(t))
            };
            if verb(i - 1) {
                if self.lex.speech(t).is_some()
                    && subject
                        .as_ref()
                        .is_some_and(|s| s.len() == 1 && self.speaker(&s[0]))
                {
                    subject = None;
                    continue;
                }
                verbs += 1;
                let who = subject.take().unwrap_or_default();
                let particle = ts.get(i).filter(|p| {
                    !used[i]
                        && self.class(p) == Some(Upos::Adp)
                        && !next_content(i + 1)
                        && !ts[i + 1..]
                            .iter()
                            .take(2)
                            .any(|t| t.digit || t.key == "both")
                });
                let held = self.lex.possession(t).is_some();
                read.current |= held && !past;
                let kept = when(&|c| {
                    let own = if who.is_empty() { &c.subject } else { &who };
                    let same = self.event(c, own, t, past)
                        || who.is_empty() && self.event(c, own, t, false);
                    same && particle.is_none_or(|p| {
                        c.verb.as_ref().is_some_and(|v| {
                            claims.iter().any(|d| {
                                d.verb.as_ref().is_some_and(|w| w.span == v.span)
                                    && self.follows(v, p)
                            })
                        })
                    })
                });
                if particle.is_some() {
                    i += 1;
                }
                read.decisions.push(Decision { span: t.span, kept });
                case = None;
                continue;
            }
            if self.lex.copula(t).is_some() {
                past = matches!(self.tense(t), Some(Ask::Past));
                // "How many is that", "which was it": not a state.
                let bare = ts
                    .get(i)
                    .is_some_and(|t| self.referent(t) && !self.existential(t))
                    || ts.get(i).is_none();
                if !bare {
                    read.current |= !past;
                    read.past |= past;
                }
                subject = Some(vec![]);
                continue;
            }
            match self.class(t) {
                Some(Upos::Aux) => {
                    if self.role(t, Role::PastAux) {
                        past = true;
                    } else if !self.role(t, Role::PresentAux) {
                        return None;
                    }
                    subject = Some(vec![]);
                    continue;
                }
                Some(Upos::Adp) => {
                    case = Some(t);
                    continue;
                }
                Some(Upos::Det) => continue,
                Some(Upos::Pron) => {
                    if self.speaker(t) {
                        speaker = true;
                        if let Some(s) = &mut subject {
                            s.push(t.clone());
                        }
                        continue;
                    }
                    if self.existential(t) || self.referent(t) && subject.is_none() {
                        continue;
                    }
                    if self.referent(t) && !(i..ts.len()).any(|k| !used[k] && verb(k)) {
                        continue;
                    }
                    return None;
                }
                Some(Upos::Noun | Upos::Propn | Upos::Adj) if self.modifier(t) => {}
                Some(Upos::Adv) if read.total && t.key == "together" => continue,
                _ => {
                    return None;
                }
            }
            if self.r.cues.nominal_uses.stand_in.contains_key(&t.key) {
                continue;
            }
            // A subject of a following verb: "did my sister get".
            if let Some(s) = &mut subject
                && case.is_none()
                && ts[i..]
                    .iter()
                    .take_while(|t| self.class(t) != Some(Upos::Adp))
                    .enumerate()
                    .any(|(k, _)| !used[i + k] && verb(i + k))
            {
                s.push(t.clone());
                let kept = when(&|c| c.subject.iter().any(|x| x.key == t.key));
                read.decisions.push(Decision { span: t.span, kept });
                continue;
            }
            let partitive = case.is_none_or(|c| self.r.cues.partitive(&c.key).is_some())
                || case.is_some_and(|c| c.key == "about");
            let spread = read.total
                && case.is_some_and(|c| matches!(c.key.as_str(), "over" | "across" | "between"));
            let next = ts.get(i);
            let before_item = next.is_some_and(|n| {
                self.r.cues.nominal_uses.stand_in.contains_key(&n.key)
                    || self.nominal(n) && claims.iter().any(|c| self.same_item(&c.head_key, n))
            });
            let item = when(&|c| partitive && self.same_item(&c.head_key, t));
            let kept = if !item.is_empty() && !before_item {
                read.item = Some(t.clone());
                item
            } else if before_item && self.class(t) == Some(Upos::Adj) {
                read.modifiers.push(t.clone());
                when(&|c| c.modifiers.iter().any(|m| m.key == t.key))
            } else {
                let w = Word {
                    token: t.clone(),
                    case: case.map(|c| c.key.clone()),
                };
                let kept = when(&|c| {
                    (partitive || spread)
                        && (c.modifiers.iter().any(|m| m.key == t.key)
                            || c.details.iter().any(|d| d.token.key == t.key)
                            || c.subject.iter().any(|s| s.key == t.key) && self.holds(c))
                        || self.described(c, &w)
                        || c.details
                            .iter()
                            .any(|d| d.token.key == t.key && d.case.is_none())
                });
                if kept.is_empty() {
                    read.modifiers.push(t.clone());
                } else {
                    read.details.push(w);
                }
                // "9 on the top shelf and 4 on the middle": the shelf is
                // left out of the second.
                match read.decisions.last() {
                    Some(d)
                        if i > 1
                            && d.span == ts[i - 2].span
                            && !kept.is_empty()
                            && d.kept.iter().all(|k| !kept.contains(k)) =>
                    {
                        d.kept.clone()
                    }
                    _ => kept,
                }
            };
            // A coordinated word widens the choice instead.
            let kept = match pair.take() {
                Some(first) => {
                    if kept.is_empty() || first.is_empty() || first.iter().any(|k| kept.contains(k))
                    {
                        return None;
                    }
                    read.total = true;
                    let mut both = first;
                    both.extend(kept);
                    both.sort_unstable();
                    both
                }
                None => kept,
            };
            read.decisions.push(Decision { span: t.span, kept });
        }
        if verbs > 1 || pair.is_some() || speaker && verbs == 0 {
            return None;
        }
        if read.decisions.is_empty() && read.total {
            read.decisions.push(Decision {
                span: ts[0].span,
                kept: all(),
            });
        }
        (!read.decisions.is_empty() && read.decisions.iter().all(|d| !d.kept.is_empty()))
            .then_some(read)
    }

    fn verbs_at(&self, span: Span, turns: &[&str]) -> bool {
        tokenize(span.turn, turns[span.turn])
            .iter()
            .any(|t| t.span == span && self.class(t) == Some(Upos::Verb))
    }

    /// Does the particle belong to this verb in the report?
    fn follows(&self, v: &Token, p: &Token) -> bool {
        self.particles
            .get(&v.span)
            .is_some_and(|k| k.contains(&p.key))
    }
}

impl Tally {
    pub(super) fn choose(
        &mut self,
        reader: &Reader<'_>,
        words: &[Token],
        turns: &[&str],
    ) -> Option<Reply> {
        self.selected.clear();
        self.excluded.clear();
        let read = reader.eliminate(words, &self.claims)?;
        let kept: Vec<usize> = (0..self.claims.len())
            .filter(|i| read.decisions.iter().all(|d| d.kept.contains(i)))
            .collect();
        let first = *kept.first()?;
        if self.doubt
            && (read.total
                || read.current
                || read.past
                || !read.decisions.iter().any(|d| {
                    words
                        .iter()
                        .any(|t| t.span == d.span && reader.class(t) == Some(Upos::Verb))
                }))
        {
            return None;
        }
        // An event after a state may have changed it.
        let changed = self
            .claims
            .iter()
            .skip_while(|c| !reader.state(c))
            .filter(|c| !reader.state(c))
            // Hanging up 5 brushes does not move the hinges.
            .any(|c| {
                c.inherited
                    || kept.iter().any(|&i| {
                        let k = &self.claims[i].head_key;
                        reader.alike(&c.head_key, k)
                            || reader.kind(&c.head_key, k)
                            || reader.kind(k, &c.head_key)
                    })
            });
        if (read.current || read.past) && changed {
            return None;
        }
        if read.current && kept.iter().any(|&i| !reader.state(&self.claims[i])) {
            return None;
        }
        // "How many were in the bowl?" asks about a state, not an event.
        if read.past
            && kept.iter().any(|&i| {
                let c = &self.claims[i];
                !reader.placed(c)
                    && !reader.holds(c)
                    && c.verb.as_ref().is_some_and(|v| {
                        reader.lex.copula(v).is_none()
                            && !read
                                .decisions
                                .iter()
                                .any(|d| reader.verbs_at(d.span, turns))
                    })
            })
        {
            return None;
        }
        // Priya's cookies are not my brownies.
        if let Some(h) = &read.item
            && self
                .claims
                .iter()
                .any(|c| reader.kind(&c.head_key, &h.key) && !reader.same_item(&c.head_key, h))
        {
            return None;
        }
        // Modifiers of an omitted noun are unknown.
        if !read.modifiers.is_empty()
            && read.details.is_empty()
            && self
                .claims
                .iter()
                .any(|c| c.inherited && c.modifiers.is_empty())
        {
            return None;
        }
        if read.total {
            let same = kept
                .iter()
                .all(|&i| self.claims[i].head_key == self.claims[first].head_key);
            let named = kept.iter().all(|&i| {
                read.decisions
                    .iter()
                    .any(|d| reader.names_item(d.span, turns, &self.claims[i]))
            });
            if !same && !named {
                return None;
            }
            let reply = self.sum(reader, kept, false, turns)?;
            self.decided = read.decided();
            return Some(reply);
        }
        let [i] = kept[..] else { return None };
        let c = &self.claims[i];
        // "8 extra pieces" does not answer for all the pieces.
        if read.item.is_some()
            && !words.iter().any(|w| c.details.iter().any(|d| d.token.key == w.key))
            // "9 party hats" answers for hats. "8 extra hats" does not.
            && c.modifiers.iter().any(|m| {
                (reader.class(m) != Some(Upos::Noun) || reader.lex.adjective(&m.key))
                    && !words.iter().any(|w| w.key == m.key)
            })
        {
            return None;
        }
        // "The bowl" need not be the only bowl, the red one.
        if self.claims.len() == 1
            && c.details.iter().any(|d| {
                d.case.is_some()
                    && read.details.iter().any(|w| w.case == d.case)
                    && !read.details.iter().any(|w| w.token.key == d.token.key)
            })
        {
            return None;
        }
        // "4 in the shed and 1 spare": the spare may be there too.
        if !read.details.is_empty()
            && self.claims[i + 1..].iter().any(|d| {
                d.details.is_empty()
                    && (read.item.is_none() || d.head_key == c.head_key)
                    && d.subject == c.subject
            })
        {
            return None;
        }
        if self.claims[i + 1..]
            .iter()
            .skip_while(|d| d.joined)
            .any(|d| d.head_key == c.head_key && !reader.separate(c, d))
        {
            return None;
        }
        self.decided = read.decided();
        self.selected = vec![i];
        self.excluded = (0..self.claims.len()).filter(|&k| k != i).collect();
        self.checked = self.claims.len();
        self.part(i, turns)
    }
}
