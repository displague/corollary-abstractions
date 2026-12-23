//! Cross-turn links. Only conditional readings of a bounded dialogue, never assertions.
use crate::{
    Evidence, Span, Token,
    conversion::{Quantity, Ratio, UnitId, UnitRef},
    grammar::Grammar,
    relation_inputs::{tokenize, unsupported_literal},
    scope_cues::Cues,
    unit_lexicon::Lexicon,
};

pub struct Knowledge {
    pub cues: Cues,
    pub grammar: Grammar,
    pub nouns: Lexicon,
}

#[derive(Clone, Debug)]
pub enum Missing {
    Quantity,
    Unit,
    Person,
    Reference,
    Scope(Span, usize),
}

#[derive(Clone, Debug)]
pub struct Link {
    pub left: [Span; 2],
    pub right: [Span; 2],
}

/// Only alternating mentions on a common turn propose a resolution.
/// The orientation must agree in both dyads. A grouped list is unresolved.
impl Link {
    pub fn preferred(&self) -> Option<usize> {
        let mut sorted = self
            .left
            .iter()
            .zip([0, 1])
            .chain(self.right.iter().zip([2, 3]))
            .collect::<Vec<_>>();
        sorted.sort();
        if sorted[0].0.turn != sorted[3].0.turn
            || sorted
                .windows(2)
                .any(|p| p[0].0.end > p[1].0.start || p[0].1 / 2 == p[1].1 / 2)
        {
            return None;
        }
        Some((sorted[0].1 ^ sorted[1].1) & 1)
    }
    pub fn spans(&self) -> Vec<Span> {
        [self.left, self.right].concat()
    }
}

#[derive(Clone, Debug)]
pub struct Reading<R = Ratio> {
    pub target: Span,
    pub who: usize,
    pub owners: [Span; 2],
    pub amounts: [Quantity; 2],
    pub rate: R,
    pub output: UnitRef,
    pub singular_line: usize,
    pub morphology: Vec<usize>,
    /// A repeated identifier independent of the unit, on each amount turn.
    pub marks: Option<[Span; 2]>,
    pub links: Vec<Link>,
    pub shared: Vec<[Span; 2]>,
    pub blocked: Option<Missing>,
}

fn only<T>(mut values: impl Iterator<Item = T>) -> Option<T> {
    let first = values.next()?;
    values.next().is_none().then_some(first)
}

fn reading(values: &[Token], unit: UnitId) -> Option<Quantity> {
    let pos = only(
        values
            .iter()
            .enumerate()
            .filter_map(|(i, t)| t.digit.then_some(i)),
    )?;
    let token = values.get(pos + 1).filter(|x| x.word)?;
    let amount = values[pos].key.parse().ok()?;
    (amount > 0).then_some(Quantity {
        amount,
        amount_evidence: values[pos].span,
        unit: UnitRef {
            id: unit,
            evidence: token.span,
        },
    })
}

fn pair_mentions<'a>(
    tokens: &'a [Token],
    other: &'a [Token],
    grammar: &'a Grammar,
) -> impl Iterator<Item = (&'a Token, &'a Token)> {
    tokens.iter().filter_map(move |t| {
        if !t.word
            || grammar.reference_distractor(&t.key)
            || tokens.iter().filter(|x| x.key == t.key).count() != 1
        {
            return None;
        }
        let u = only(other.iter().filter(|u| u.key == t.key))?;
        Some((t, u))
    })
}

fn attach(
    frame: &mut Reading,
    rows: &[Vec<Token>],
    lex: &Grammar,
    names: usize,
    via: Option<usize>,
) -> Option<()> {
    let owner = &rows[names];
    let labels = &rows[via.unwrap_or(names)];
    let turns = frame.amounts.map(|m| m.amount_evidence.turn);
    let match_mark = |i: usize| {
        only(
            pair_mentions(&rows[turns[i]], labels, lex).filter(|(s, t)| {
                !rows[turns[1 - i]].iter().any(|word| word.key == s.key)
                    && s.span != frame.amounts[i].unit.evidence
                    && !frame.owners.contains(&t.span)
            }),
        )
    };
    let [(a, ra), (b, rb)] = [match_mark(0)?, match_mark(1)?];
    let refs = [ra.span, rb.span];
    frame.marks = Some([a.span, b.span]);
    let right = if via.is_some() {
        frame.shared = pair_mentions(labels, owner, lex)
            .filter(|(s, t)| !refs.contains(&s.span) && !frame.owners.contains(&t.span))
            .map(|(s, t)| [s.span, t.span])
            .collect::<Vec<_>>();
        let mut viable = None;
        // Keep every shared mention, including unrelated lexical overlap.
        // With a spurious third mention, resolve only a unique joint alignment.
        if frame.shared.len() > 8 {
            return None;
        }
        for (i, &[s, x]) in frame.shared.iter().enumerate() {
            for &[t, y] in &frame.shared[i + 1..] {
                let first = Link {
                    left: [s, t],
                    right: refs,
                };
                let next = Link {
                    left: frame.owners,
                    right: [x, y],
                };
                if frame.shared.len() > 2
                    && (first.preferred().is_none() || next.preferred().is_none())
                {
                    continue;
                }
                if viable.replace((first, next.right)).is_some() {
                    return None;
                }
            }
        }
        let (lesson, aliases) = viable?;
        frame.links.push(lesson);
        aliases
    } else {
        refs
    };
    frame.links.push(Link {
        left: frame.owners,
        right,
    });
    Some(())
}

pub fn propose(
    turns: &[&str],
    k: &Knowledge,
    scores: &Evidence,
    neural: bool,
) -> Result<Reading, Missing> {
    if turns.len() < 5
        || turns.len() > 12
        || turns
            .iter()
            .any(|s| s.chars().count() > 512 || unsupported_literal(s))
    {
        return Err(Missing::Quantity);
    }
    let rows: Vec<_> = turns
        .iter()
        .enumerate()
        .map(|(i, s)| tokenize(i, s))
        .collect();
    let (question, context) = rows.split_last().ok_or(Missing::Person)?;
    if question.iter().any(|x| x.digit) {
        return Err(Missing::Quantity);
    }
    let (measured, events): (Vec<_>, Vec<_>) =
        (0..context.len()).partition(|&i| rows[i].iter().any(|x| x.digit));
    if measured.len() != 3 || !(1..=2).contains(&events.len()) {
        return Err(Missing::Quantity);
    }
    let get = |s: Span| s.text(turns).unwrap().to_lowercase();
    let output = UnitId(1);
    let input = UnitId(0);
    let measured = measured
        .iter()
        .map(|&i| reading(&rows[i], output))
        .collect::<Option<Vec<_>>>()
        .ok_or(Missing::Quantity)?;
    let answer_unit = only(question.iter().filter(|t| {
        t.word
            && measured
                .iter()
                .filter(|m| get(m.unit.evidence) == t.key)
                .count()
                == 2
    }))
    .ok_or(Missing::Unit)?;
    let mut source = *only(
        measured
            .iter()
            .filter(|m| get(m.unit.evidence) != answer_unit.key),
    )
    .ok_or(Missing::Unit)?;
    source.unit.id = input;
    let plural = get(source.unit.evidence);
    let possibilities = measured
        .iter()
        .filter(|m| m.unit.id == output && get(m.unit.evidence) == answer_unit.key)
        .filter_map(|m| {
            let row = &rows[m.amount_evidence.turn];
            let forms = row
                .iter()
                .filter(|x| x.word)
                .map(|x| x.key.as_str())
                .collect::<Vec<_>>();
            let matches = k.nouns.lookup(&plural, &forms);
            let p = &matches.proposals[matches.selected?];
            let pair = only(row.windows(2).filter(|p2| p2[1].key == p.lemma))?;
            let line = k.cues.singular(&pair[0].key)?;
            let witnesses = p
                .exact
                .iter()
                .map(|e| e.line)
                .chain(p.independent_examples.iter().map(|e| e.address.line))
                .collect::<Vec<_>>();
            let left = Quantity {
                amount: 1,
                amount_evidence: pair[0].span,
                unit: UnitRef {
                    id: input,
                    evidence: pair[1].span,
                },
            };
            Some((Ratio { left, right: *m }, line, witnesses))
        });
    let (rate, singular_line, morphology) = only(possibilities).ok_or(Missing::Unit)?;
    let literal = *only(measured.iter().filter(|m| {
        m.unit.evidence != source.unit.evidence && m.unit.evidence != rate.right.unit.evidence
    }))
    .ok_or(Missing::Unit)?;
    let mut amounts = [literal, source];
    amounts.sort_by_key(|m| m.amount_evidence);

    let target = only(question.iter().filter(|t| {
        t.titlecase
            && events
                .iter()
                .any(|&i| rows[i].iter().any(|u| u.titlecase && u.key == t.key))
    }))
    .ok_or(Missing::Person)?;
    let event = only(
        events
            .iter()
            .copied()
            .filter(|&i| rows[i].iter().any(|x| x.key == target.key)),
    )
    .ok_or(Missing::Person)?;
    let row = &rows[event];
    let mut names = row
        .iter()
        .filter(|t| t.titlecase && (t.key == target.key || !k.grammar.owner_distractor(&t.key)))
        .collect::<Vec<_>>();
    if neural && names.len() > 2 {
        names.retain(|t| {
            t.key == target.key || scores.get(&t.span).is_some_and(|v| v.count_ones() >= 2)
        });
    }
    let [first, second] = names.as_slice() else {
        return Err(Missing::Person);
    };
    if [first, second]
        .iter()
        .any(|t| row.iter().filter(|x| x.key == t.key).count() != 1)
    {
        return Err(Missing::Person);
    }
    let who = usize::from(second.key == target.key);
    let owners = [first.span, second.span];
    let via = events.into_iter().find(|&turn| turn != event);
    let mut frame = Reading {
        target: target.span,
        who,
        owners,
        amounts,
        rate,
        singular_line,
        morphology,
        output: UnitRef {
            id: output,
            evidence: answer_unit.span,
        },
        marks: None,
        links: vec![],
        shared: vec![],
        blocked: None,
    };
    if attach(&mut frame, &rows, &k.grammar, event, via).is_none() {
        frame.blocked = Some(Missing::Reference);
    }
    if let Some((s, line)) = context
        .iter()
        .flatten()
        .find_map(|t| k.cues.caution(&t.key).map(|l| (t.span, l)))
    {
        frame.blocked = Some(Missing::Scope(s, line));
    }
    Ok(frame)
}
