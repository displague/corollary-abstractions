//! Extract source-addressed candidates from a bounded, two-quantity dialogue.
//! The pairs expose their two sides in textual order; they do not assert bindings.

#[derive(Clone, Copy, Debug, PartialEq, Eq, Hash, Ord, PartialOrd)]
/// Zero-based message index and half-open Unicode scalar offsets in that message.
pub struct Span {
    pub turn: usize,
    pub start: usize,
    pub end: usize,
}

impl Span {
    pub fn text<'a>(&self, turns: &[&'a str]) -> Option<&'a str> {
        let turn = turns.get(self.turn)?;
        let start = byte_at(turn, self.start)?;
        let end = byte_at(turn, self.end)?;
        turn.get(start..end)
    }
}

fn byte_at(text: &str, scalar: usize) -> Option<usize> {
    text.char_indices()
        .map(|(byte, _)| byte)
        .chain(std::iter::once(text.len()))
        .nth(scalar)
}

#[derive(Clone, Copy, Debug, PartialEq, Eq)]
pub struct Pair {
    pub left: [Span; 2],
    pub right: [Span; 2],
}

#[derive(Clone, Debug, PartialEq, Eq)]
pub struct Scene {
    pub target: Span,
    pub unit: Span,
    pub divisor: Span,
    pub output: Span,
    pub source: Span,
    pub answer_unit: Span,
    pub measured_units: [Span; 2],
    pub amounts: Pair,
    pub owners: Pair,
    pub lesson: Option<Pair>,
}

#[derive(Clone, Copy, Debug, PartialEq, Eq)]
pub enum Gap {
    Missing(Span),
    Ambiguous,
    Unsupported,
}

#[derive(Debug, Clone, PartialEq, Eq)]
pub struct Token {
    pub span: Span,
    pub key: String,
    pub word: bool,
    pub digit: bool,
    pub titlecase: bool,
}

pub fn tokenize(turn: usize, text: &str) -> Vec<Token> {
    let mut tokens = Vec::new();
    let mut start = None;
    for (scalar, (byte, character)) in text
        .char_indices()
        .chain(std::iter::once((text.len(), ' ')))
        .enumerate()
    {
        if character.is_alphanumeric() {
            start.get_or_insert((scalar, byte));
        } else if let Some((start_scalar, start_byte)) = start.take() {
            let raw = &text[start_byte..byte];
            let word = raw.chars().all(char::is_alphabetic);
            let mut chars = raw.chars();
            let titlecase = word
                && chars.next().is_some_and(char::is_uppercase)
                && chars.clone().next().is_some()
                && chars.all(char::is_lowercase);
            tokens.push(Token {
                span: Span {
                    turn,
                    start: start_scalar,
                    end: scalar,
                },
                key: raw.to_lowercase(),
                word,
                digit: raw.chars().all(|c| c.is_ascii_digit()),
                titlecase,
            });
        }
    }
    tokens
}

// This reader promises positive unsigned integers only. Token splitting
// must not silently reinterpret signed, grouped or fractional quantities.
pub fn unsupported_literal(text: &str) -> bool {
    // Require a bare unsigned token and whitespace before the unit.
    // Check the next nonspace character too, so a separated sign or
    // magnitude suffix cannot vanish during tokenization.
    let mut previous = None;
    let mut visible = None;
    let mut chars = text.chars().peekable();
    while let Some(c) = chars.next() {
        if c.is_numeric() {
            if !c.is_ascii_digit() {
                return true;
            }
            let boundary = |x: char| matches!(x, '(' | '[' | '{' | ':' | '“' | '"');
            if previous.is_some_and(|x: char| !x.is_whitespace() && !boundary(x))
                || visible.is_some_and(|x: char| {
                    !x.is_alphabetic() && !boundary(x) && !matches!(x, ',' | '.' | ';' | '?' | '!')
                })
            {
                return true;
            }
            while chars.next_if(char::is_ascii_digit).is_some() {}
            if !chars.peek().is_some_and(|x| x.is_whitespace()) {
                return true;
            }
            while chars.next_if(|x| x.is_whitespace()).is_some() {}
            if !chars.peek().is_some_and(|x| x.is_alphabetic()) {
                return true;
            }
        }
        if !c.is_whitespace() {
            visible = Some(c);
        }
        previous = Some(c);
    }
    false
}

type Indices = [usize; 2];

#[derive(Clone, Copy)]
struct Quantities {
    numbers: Indices,
    units: Indices,
}

fn quantities(tokens: &[Token]) -> Option<Quantities> {
    let mut numbers = tokens.iter().enumerate().filter(|(_, token)| token.digit);
    let first = numbers.next()?.0;
    let second = numbers.next()?.0;
    if numbers.next().is_some() {
        return None;
    }
    let unit1 = tokens.get(first + 1)?;
    let unit2 = tokens.get(second + 1)?;
    if !unit1.word || !unit2.word {
        return None;
    }
    Some(Quantities {
        numbers: [first, second],
        units: [first + 1, second + 1],
    })
}

fn unique(tokens: &[Token], key: &str) -> Option<usize> {
    let mut matches = tokens
        .iter()
        .enumerate()
        .filter(|(_, token)| token.key == key);
    let first = matches.next()?.0;
    matches.next().is_none().then_some(first)
}

fn spans(tokens: &[Token], indices: Indices) -> [Span; 2] {
    indices.map(|index| tokens[index].span)
}

fn sorted(first: usize, second: usize) -> Indices {
    [first.min(second), first.max(second)]
}

fn pairs(indices: &[usize]) -> impl Iterator<Item = Indices> + '_ {
    indices
        .iter()
        .enumerate()
        .flat_map(|(i, &first)| indices[i + 1..].iter().map(move |&second| [first, second]))
}

fn singleton_words(
    tokens: &[Token],
    excluded: &[&str],
    ignore: &dyn Fn(&str) -> bool,
) -> Vec<usize> {
    tokens
        .iter()
        .enumerate()
        .filter_map(|(index, token)| {
            let key = token.key.as_str();
            (token.word
                && !excluded.contains(&key)
                && !ignore(key)
                && unique(tokens, key) == Some(index))
            .then_some(index)
        })
        .collect()
}

// Find pairs of word identities shared by two turns. Each side is independently
// sorted, so reverse mentions and direct mentions have the same representation.
fn shared_pairs(
    left: &[Token],
    left_words: &[usize],
    right: &[Token],
    right_words: &[usize],
) -> Vec<(Indices, Indices)> {
    let shared: Vec<_> = left_words
        .iter()
        .filter_map(|&l| {
            right_words
                .iter()
                .find(|&&r| left[l].key == right[r].key)
                .map(|&r| (l, r))
        })
        .collect();
    let mut result = Vec::new();
    for (i, &(l1, r1)) in shared.iter().enumerate() {
        for &(l2, r2) in &shared[i + 1..] {
            result.push((sorted(l1, l2), sorted(r1, r2)));
        }
    }
    result
}

// Equal offsets and repeated surrounding words are evidence that two tokens
// occupy comparable positions. They are used only to identify the role spans.
// These checks neither emit nor commit a pairing of the spans.
fn parallel(pair: Indices, anchors: Indices) -> bool {
    let first = pair[0] as isize - anchors[0] as isize;
    let second = pair[1] as isize - anchors[1] as isize;
    first != 0 && first == second
}

fn repeated_context(tokens: &[Token], pair: Indices) -> bool {
    let [first, second] = pair;
    let preceding = first > 0 && second > 0 && tokens[first - 1].key == tokens[second - 1].key;
    let following = tokens
        .get(first + 1)
        .zip(tokens.get(second + 1))
        .is_some_and(|(a, b)| a.key == b.key);
    preceding || following
}

#[derive(Clone, Copy, PartialEq, Eq)]
struct Support([bool; 4]);

impl Support {
    fn from_roles(
        measurement: &[Token],
        marks: Indices,
        numbers: Indices,
        assignment: &[Token],
        labels: Indices,
        people: Indices,
    ) -> Self {
        Self([
            parallel(marks, numbers),
            repeated_context(measurement, marks),
            parallel(labels, people),
            repeated_context(assignment, labels),
        ])
    }

    fn dominates(self, other: Self) -> bool {
        self != other && self.0.iter().zip(other.0).all(|(&a, b)| a || !b)
    }
}

#[derive(Clone, Copy, PartialEq, Eq)]
struct Frame {
    rate: usize,
    measure: usize,
    assignment: usize,
}

struct Candidate {
    frame: Frame,
    scene: Scene,
    support: Support,
}

struct MissingCandidate {
    frame: Frame,
    reference: Span,
    support: Support,
    identified_label: bool,
}

impl MissingCandidate {
    fn dominates(&self, other: &Self) -> bool {
        self.frame == other.frame
            && (self.identified_label || !other.identified_label)
            && (self.support.dominates(other.support)
                || (self.support == other.support
                    && self.identified_label
                    && !other.identified_label))
    }
}

/// Propose candidates using no vocabulary of function words.
pub fn propose(turns: &[&str]) -> Result<Scene, Gap> {
    propose_with(turns, &|_| false)
}

/// `ignore` is an optional external inventory for mark, label and alias
/// discovery. It receives the lowercase token identity, never a full turn.
pub fn propose_with(turns: &[&str], ignore: &dyn Fn(&str) -> bool) -> Result<Scene, Gap> {
    filtered(
        turns,
        Filter {
            ignore,
            owner_ok: &|_, _| true,
            targeted: false,
        },
        &mut Vec::new(),
    )
}

pub struct Filter<'a> {
    pub ignore: &'a dyn Fn(&str) -> bool,
    pub owner_ok: &'a dyn Fn(Span, &str) -> bool,
    pub targeted: bool,
}

/// Every complete role frame is copied out before structural comparison.
/// Missing and ambiguous are outcomes, never votes against another frame.
pub fn filtered(
    turns: &[&str],
    filter: Filter<'_>,
    proposed: &mut Vec<Scene>,
) -> Result<Scene, Gap> {
    filtered_using(turns, filter, proposed, tokenize)
}

pub(crate) fn filtered_using(
    turns: &[&str],
    filter: Filter<'_>,
    proposed: &mut Vec<Scene>,
    tokenize: impl Fn(usize, &str) -> Vec<Token>,
) -> Result<Scene, Gap> {
    let ignore = filter.ignore;
    const MAX_TURNS: usize = 12;
    const MAX_TURN_SCALARS: usize = 4096;
    const MAX_TURN_TOKENS: usize = 128;
    const MAX_CANDIDATES: usize = 512;

    if !(4..=MAX_TURNS).contains(&turns.len())
        || turns
            .iter()
            .any(|turn| turn.chars().count() > MAX_TURN_SCALARS || unsupported_literal(turn))
    {
        return Err(Gap::Unsupported);
    }
    let tokens: Vec<_> = turns
        .iter()
        .enumerate()
        .map(|(index, text)| tokenize(index, text))
        .collect();
    if tokens.iter().any(|turn| turn.len() > MAX_TURN_TOKENS) {
        return Err(Gap::Unsupported);
    }
    let question_index = turns.len() - 1;
    let question = &tokens[question_index];
    let counts: Vec<_> = tokens[..question_index]
        .iter()
        .map(|turn| quantities(turn))
        .collect();
    let mut candidates = Vec::new();
    let mut missing = Vec::new();
    let mut found_frame = false;

    for (rate_index, rate_counts) in counts.iter().enumerate() {
        let Some(rate_counts) = rate_counts else {
            continue;
        };
        let rate = &tokens[rate_index];
        let rate_keys = rate_counts.units.map(|index| rate[index].key.as_str());
        if rate_keys[0] == rate_keys[1] {
            continue;
        }
        for (measure_index, measure_counts) in counts.iter().enumerate() {
            let Some(measure_counts) = measure_counts else {
                continue;
            };
            if rate_index == measure_index {
                continue;
            }
            let measurement = &tokens[measure_index];
            let measure_keys = measure_counts
                .units
                .map(|index| measurement[index].key.as_str());
            if measure_keys[0] != measure_keys[1] {
                continue;
            }
            let Some(input_side) = rate_keys.iter().position(|&key| key == measure_keys[0]) else {
                continue;
            };
            let output_side = 1 - input_side;
            let Some(answer_unit_index) = unique(question, rate_keys[output_side]) else {
                continue;
            };

            for (assignment_index, assignment) in tokens[..question_index].iter().enumerate() {
                if assignment_index == measure_index || assignment_index == rate_index {
                    continue;
                }
                let names: Vec<_> = assignment
                    .iter()
                    .enumerate()
                    .filter_map(|(index, token)| {
                        (token.titlecase
                            && (filter.owner_ok)(token.span, &token.key)
                            && !rate_keys.contains(&token.key.as_str())
                            && unique(assignment, &token.key) == Some(index))
                        .then_some(index)
                    })
                    .collect();
                for people in pairs(&names) {
                    let people_keys = people.map(|index| assignment[index].key.as_str());
                    let target_mentions = people_keys.map(|key| unique(question, key));
                    let target_index = match target_mentions {
                        [Some(target), None]
                            if !question.iter().any(|t| t.key == people_keys[1]) =>
                        {
                            target
                        }
                        [None, Some(target)]
                            if !question.iter().any(|t| t.key == people_keys[0]) =>
                        {
                            target
                        }
                        _ => continue,
                    };
                    found_frame = true;
                    let frame = Frame {
                        rate: rate_index,
                        measure: measure_index,
                        assignment: assignment_index,
                    };
                    let excluded = [rate_keys[0], rate_keys[1], people_keys[0], people_keys[1]];
                    let mark_words = singleton_words(measurement, &excluded, ignore);
                    let label_words = singleton_words(assignment, &excluded, ignore);

                    let make_candidate = |marks, labels, lesson| Candidate {
                        frame,
                        scene: Scene {
                            target: question[target_index].span,
                            unit: rate[rate_counts.units[input_side]].span,
                            divisor: rate[rate_counts.numbers[input_side]].span,
                            output: rate[rate_counts.numbers[output_side]].span,
                            source: rate[rate_counts.units[output_side]].span,
                            answer_unit: question[answer_unit_index].span,
                            measured_units: spans(measurement, measure_counts.units),
                            amounts: Pair {
                                left: spans(measurement, marks),
                                right: spans(measurement, measure_counts.numbers),
                            },
                            owners: Pair {
                                left: spans(assignment, people),
                                right: spans(assignment, labels),
                            },
                            lesson,
                        },
                        support: Support::from_roles(
                            measurement,
                            marks,
                            measure_counts.numbers,
                            assignment,
                            labels,
                            people,
                        ),
                    };

                    for (marks, labels) in
                        shared_pairs(measurement, &mark_words, assignment, &label_words)
                    {
                        candidates.push(make_candidate(marks, labels, None));
                        if candidates.len() > MAX_CANDIDATES {
                            return Err(Gap::Ambiguous);
                        }
                    }
                    for (lesson_index, lesson) in tokens[..question_index].iter().enumerate() {
                        if [rate_index, measure_index, assignment_index].contains(&lesson_index) {
                            continue;
                        }
                        let lesson_words = singleton_words(lesson, &excluded, ignore);
                        let mark_pairs =
                            shared_pairs(measurement, &mark_words, lesson, &lesson_words);
                        let alias_pairs =
                            shared_pairs(assignment, &label_words, lesson, &lesson_words);
                        for &(marks, lesson_marks) in &mark_pairs {
                            for &(labels, lesson_aliases) in &alias_pairs {
                                if lesson_marks
                                    .iter()
                                    .any(|mark| lesson_aliases.contains(mark))
                                {
                                    continue;
                                }
                                candidates.push(make_candidate(
                                    marks,
                                    labels,
                                    Some(Pair {
                                        left: spans(lesson, lesson_aliases),
                                        right: spans(lesson, lesson_marks),
                                    }),
                                ));
                                if candidates.len() > MAX_CANDIDATES {
                                    return Err(Gap::Ambiguous);
                                }
                            }
                        }
                    }

                    for marks in pairs(&mark_words) {
                        if !parallel(marks, measure_counts.numbers)
                            && !repeated_context(measurement, marks)
                        {
                            continue;
                        }
                        for labels in pairs(&label_words) {
                            if !parallel(labels, people) && !repeated_context(assignment, labels) {
                                continue;
                            }
                            let known = labels.map(|label| {
                                marks
                                    .iter()
                                    .any(|&mark| assignment[label].key == measurement[mark].key)
                            });
                            let first_missing = match known {
                                [true, false] => labels[1],
                                [false, false] if filter.targeted => {
                                    labels[usize::from(target_mentions[1].is_some())]
                                }
                                [false, true] | [false, false] => labels[0],
                                [true, true] => continue,
                            };
                            missing.push(MissingCandidate {
                                frame,
                                reference: assignment[first_missing].span,
                                support: Support::from_roles(
                                    measurement,
                                    marks,
                                    measure_counts.numbers,
                                    assignment,
                                    labels,
                                    people,
                                ),
                                identified_label: known[0] || known[1],
                            });
                            if missing.len() > MAX_CANDIDATES {
                                return Err(Gap::Ambiguous);
                            }
                        }
                    }
                }
            }
        }
    }

    proposed.extend(candidates.iter().map(|candidate| candidate.scene.clone()));
    let mut maximal = candidates.iter().filter(|candidate| {
        !candidates.iter().any(|other| {
            candidate.frame == other.frame && other.support.dominates(candidate.support)
        }) && !missing.iter().any(|other| {
            // A common singleton shared by two turns can look like a
            // label. Prefer a missing-reference proposal only when the
            // structural evidence is strictly stronger on the same frame.
            candidate.frame == other.frame && other.support.dominates(candidate.support)
        })
    });
    if let Some(candidate) = maximal.next() {
        return if maximal.all(|other| candidate.scene == other.scene) {
            Ok(candidate.scene.clone())
        } else {
            Err(Gap::Ambiguous)
        };
    }

    let mut maximal_missing = missing
        .iter()
        .filter(|candidate| !missing.iter().any(|other| other.dominates(candidate)));
    if let Some(candidate) = maximal_missing.next() {
        return if maximal_missing.all(|other| other.reference == candidate.reference) {
            Err(Gap::Missing(candidate.reference))
        } else {
            Err(Gap::Ambiguous)
        };
    }
    Err(if found_frame {
        Gap::Ambiguous
    } else {
        Gap::Unsupported
    })
}

#[cfg(test)]
mod tests {
    use super::*;

    fn words<'a>(spans: [Span; 2], turns: &'a [&str]) -> [&'a str; 2] {
        spans.map(|span| span.text(turns).unwrap())
    }

    #[test]
    fn unsupported_numbers_cannot_become_a_positive_quantity() {
        for n in [
            "-6", "- 6", "−6", "+6", "²", ".6", "2.6", "6%", "6/7", "1,006", "6e1", "6₀", "6 %",
            "＋6", "＋ 6", "6 ‰", "6 .5", "6 / 2", "6.2",
        ] {
            let observation = format!("Amber holds {n} crates and violet holds 9 crates.");
            let turns = [
                "3 crates yield 12 cups.",
                &observation,
                "Alice has amber and Bob has violet.",
                "How many cups for Alice?",
            ];
            assert_eq!(propose(&turns), Err(Gap::Unsupported), "{n}");
        }
        assert!(!unsupported_literal("3 crates, 12 cups. 6 crates."));
    }

    #[test]
    fn direct_references_with_reversed_mentions() {
        let turns = [
            "3 crates yield 12 cups.",
            "Amber holds 6 crates and violet holds 9 crates.",
            "Íris has violet and Noel has amber.",
            "How many cups can Noel receive?",
        ];
        let scene = propose(&turns).unwrap();
        assert_eq!(scene.target.text(&turns), Some("Noel"));
        assert_eq!(scene.unit.text(&turns), Some("crates"));
        assert_eq!(scene.divisor.text(&turns), Some("3"));
        assert_eq!(scene.output.text(&turns), Some("12"));
        assert_eq!(scene.source.text(&turns), Some("cups"));
        assert_eq!(scene.answer_unit.text(&turns), Some("cups"));
        assert_eq!(words(scene.amounts.left, &turns), ["Amber", "violet"]);
        assert_eq!(words(scene.amounts.right, &turns), ["6", "9"]);
        assert_eq!(words(scene.measured_units, &turns), ["crates", "crates"]);
        assert_eq!(words(scene.owners.left, &turns), ["Íris", "Noel"]);
        assert_eq!(words(scene.owners.right, &turns), ["violet", "amber"]);
        assert_eq!(scene.lesson, None);
    }

    #[test]
    fn shared_lesson_roles_without_binding_their_order() {
        let turns = [
            "4 lamps require 2 cells.",
            "Sable holds 16 cells and coral holds 22 cells.",
            "Dax denotes coral and zim denotes sable.",
            "Mina has zim and Tomás has dax.",
            "How many lamps can Mina use?",
        ];
        let scene = propose(&turns).unwrap();
        assert_eq!(scene.divisor.text(&turns), Some("2"));
        assert_eq!(scene.output.text(&turns), Some("4"));
        assert_eq!(words(scene.amounts.left, &turns), ["Sable", "coral"]);
        assert_eq!(words(scene.owners.right, &turns), ["zim", "dax"]);
        let lesson = scene.lesson.unwrap();
        assert_eq!(words(lesson.left, &turns), ["Dax", "zim"]);
        assert_eq!(words(lesson.right, &turns), ["coral", "sable"]);
    }

    #[test]
    fn irrelevant_lesson_leaves_unknown_reference() {
        let turns = [
            "3 crates yield 12 cups.",
            "Amber holds 6 crates and violet holds 9 crates.",
            "Kiv denotes wood and zen denotes steel.",
            "Alice has dax and Bob has zim.",
            "How many cups can Alice receive?",
        ];
        let Err(Gap::Missing(reference)) = propose(&turns) else {
            panic!("expected unknown assignment reference");
        };
        assert_eq!(reference.text(&turns), Some("dax"));
    }

    #[test]
    fn unknown_reference_with_one_direct_mark() {
        let turns = [
            "3 crates yield 12 cups.",
            "Amber holds 6 crates and violet holds 9 crates.",
            "Alice has amber and Bob has zim.",
            "How many cups can Bob receive?",
        ];
        let Err(Gap::Missing(reference)) = propose(&turns) else {
            panic!("expected unknown assignment reference");
        };
        assert_eq!(reference.text(&turns), Some("zim"));
    }

    #[test]
    fn direct_references_survive_irrelevant_lesson() {
        let turns = [
            "3 crates yield 12 cups.",
            "Amber holds 6 crates and violet holds 9 crates.",
            "Kiv denotes wood and zen denotes steel.",
            "Alice has amber and Bob has violet.",
            "How many cups can Bob receive?",
        ];
        let scene = propose(&turns).unwrap();
        assert_eq!(scene.lesson, None);
        assert_eq!(words(scene.owners.right, &turns), ["amber", "violet"]);
    }

    #[test]
    fn external_inventory_only_filters_candidate_words() {
        let turns = [
            "3 crates yield 12 cups.",
            "Amber holds 6 crates and violet holds 9 crates.",
            "Alice has amber and Bob has violet.",
            "How many cups can Alice receive?",
        ];
        let scene = propose_with(&turns, &|key| key == "and" || key == "crates").unwrap();
        assert_eq!(scene.unit.text(&turns), Some("crates"));
        assert_eq!(words(scene.owners.right, &turns), ["amber", "violet"]);
    }

    #[test]
    fn alternatives_with_two_rates_are_ambiguous() {
        let turns = [
            "3 crates yield 12 cups.",
            "2 crates yield 8 cups.",
            "Amber holds 6 crates and violet holds 9 crates.",
            "Alice has amber and Bob has violet.",
            "How many cups can Alice receive?",
        ];
        assert_eq!(propose(&turns), Err(Gap::Ambiguous));
    }

    #[test]
    fn spans_are_unicode_scalar_offsets() {
        let turns = ["🌱 Élise!"];
        assert_eq!(
            Span {
                turn: 0,
                start: 2,
                end: 7
            }
            .text(&turns),
            Some("Élise")
        );
        assert_eq!(
            Span {
                turn: 0,
                start: 8,
                end: 8
            }
            .text(&turns),
            Some("")
        );
        assert_eq!(
            Span {
                turn: 0,
                start: 9,
                end: 9
            }
            .text(&turns),
            None
        );
        assert_eq!(
            Span {
                turn: 0,
                start: 7,
                end: 2
            }
            .text(&turns),
            None
        );
        assert_eq!(
            Span {
                turn: 1,
                start: 0,
                end: 1
            }
            .text(&turns),
            None
        );
    }
}
