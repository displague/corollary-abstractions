//! Independent, intentionally weak text controls for the registered lesson study.
use std::cmp::Reverse;
use std::collections::{BinaryHeap, HashMap};

#[derive(Clone, Debug, PartialEq, Eq)]
pub struct Guess {
    pub amount: u64,
    pub output: u64,
    pub divisor: u64,
    pub unit: String,
}

#[derive(Clone, Debug)]
enum Kind {
    Word(String),
    Decimal(String),
}

#[derive(Clone, Debug)]
struct Token {
    kind: Kind,
    position: usize,
    clause: usize,
}

fn is_sentence_break(ch: char) -> bool {
    matches!(ch, ',' | '.' | '!' | '?' | '，' | '。' | '！' | '？')
}

fn tokenize(turns: &[&str]) -> Vec<Vec<Token>> {
    let mut position = 0;
    let mut clause = 0;
    turns
        .iter()
        .map(|turn| {
            let mut chars = turn.chars().peekable();
            let mut tokens = Vec::new();
            while let Some(ch) = chars.next() {
                let kind = if ch.is_alphabetic() {
                    let mut word = String::from(ch);
                    while let Some(&next) = chars.peek() {
                        if !next.is_alphabetic() {
                            break;
                        }
                        word.push(chars.next().unwrap());
                    }
                    Kind::Word(word.to_lowercase())
                } else if ch.is_ascii_digit() {
                    let mut digits = String::from(ch);
                    while let Some(&next) = chars.peek() {
                        if !next.is_ascii_digit() {
                            break;
                        }
                        digits.push(chars.next().unwrap());
                    }
                    Kind::Decimal(digits)
                } else {
                    if is_sentence_break(ch) {
                        clause += 1;
                    }
                    continue;
                };
                tokens.push(Token {
                    kind,
                    position,
                    clause,
                });
                position += 1;
            }
            clause += 1;
            tokens
        })
        .collect()
}

impl Token {
    fn word(&self) -> Option<&str> {
        match &self.kind {
            Kind::Word(word) => Some(word),
            Kind::Decimal(_) => None,
        }
    }

    fn number(&self) -> Option<u64> {
        match &self.kind {
            Kind::Decimal(digits) => digits.parse().ok(),
            Kind::Word(_) => None,
        }
    }

    fn is_decimal(&self) -> bool {
        matches!(self.kind, Kind::Decimal(_))
    }
}

struct Rate {
    turn: usize,
    output: u64,
    divisor: u64,
    unit: String,
}

fn find_rate(tokens: &[Vec<Token>]) -> Option<Rate> {
    for (turn, message) in tokens.iter().enumerate() {
        let numbers: Vec<_> = message
            .iter()
            .enumerate()
            .filter(|(_, token)| token.is_decimal())
            .collect();
        if let [(_, first), (output_index, second)] = numbers.as_slice() {
            let divisor = first.number()?;
            if divisor == 0 {
                return None;
            }
            return Some(Rate {
                turn,
                divisor,
                output: second.number()?,
                unit: message.get(output_index + 1)?.word()?.to_owned(),
            });
        }
    }
    None
}

fn amounts<'a>(tokens: &'a [Vec<Token>], rate: &Rate) -> Vec<&'a Token> {
    tokens
        .iter()
        .enumerate()
        .filter(|(i, _)| *i != rate.turn)
        .flat_map(|(_, message)| message.iter().filter(|token| token.is_decimal()))
        .collect()
}

fn guess(amount: &Token, rate: &Rate) -> Option<Guess> {
    Some(Guess {
        amount: amount.number()?,
        output: rate.output,
        divisor: rate.divisor,
        unit: rate.unit.clone(),
    })
}

/// The same occurrence can have multiple equal-cost paths. Only a tie
/// between different occurrences is ambiguous.
fn unique_min<'a>(choices: impl Iterator<Item = (&'a Token, usize)>) -> Option<&'a Token> {
    let mut best = None;
    let mut best_distance = usize::MAX;
    for (token, distance) in choices {
        if distance < best_distance {
            best = Some(token);
            best_distance = distance;
        } else if distance == best_distance {
            best = None;
        }
    }
    best
}

/// First, last, mentioned position, then nearest requested person.
/// Only the latter two consult the supplied pair of names and target.
pub fn predict(turns: &[&str], names: [&str; 2], target: &str) -> [Option<Guess>; 4] {
    let tokens = tokenize(turns);
    let Some(rate) = find_rate(&tokens) else {
        return [None, None, None, None];
    };
    let amounts = amounts(&tokens, &rate);
    let mut answers = [
        amounts.first().and_then(|token| guess(token, &rate)),
        amounts.last().and_then(|token| guess(token, &rate)),
        None,
        None,
    ];

    // The registered suffix is assignment, question, explanation request.
    let Some(assignment_index) = turns.len().checked_sub(3) else {
        return answers;
    };
    let assignment = &tokens[assignment_index];
    let names = names.map(str::to_lowercase);
    let target = target.to_lowercase();
    if names[0] == names[1] || !names.contains(&target) {
        return answers;
    }

    let first_mentions = names.each_ref().map(|name| {
        assignment
            .iter()
            .find(|token| token.word() == Some(name.as_str()))
    });
    if let [Some(a), Some(b)] = first_mentions {
        let first_name = if a.position < b.position {
            &names[0]
        } else {
            &names[1]
        };
        let index = usize::from(first_name != &target);
        answers[2] = amounts.get(index).and_then(|token| guess(token, &rate));
    }

    let mentions: Vec<_> = assignment
        .iter()
        .filter(|token| token.word() == Some(target.as_str()))
        .map(|token| token.position)
        .collect();
    answers[3] = unique_min(amounts.iter().filter_map(|&amount| {
        mentions
            .iter()
            .map(|position| amount.position.abs_diff(*position))
            .min()
            .map(|distance| (amount, distance))
    }))
    .and_then(|token| guess(token, &rate));
    answers
}

/// Raw-text graph rival. Repeated words merge across prior messages, but
/// each number occurrence is a separate vertex. The question contributes
/// starting vertices only, so it cannot introduce extra edges.
pub fn graph(turns: &[&str]) -> Option<Guess> {
    let question_index = turns.len().checked_sub(2)?;
    let tokens = tokenize(turns);
    let prior = &tokens[..question_index];
    let rate = find_rate(prior)?;
    let amounts = amounts(prior, &rate);

    let mut word_vertices = HashMap::new();
    let mut occurrence_vertices = HashMap::new();
    let mut edges: Vec<Vec<(usize, usize)>> = Vec::new();
    for message in prior {
        for (index, token) in message.iter().enumerate() {
            let vertex = if let Some(word) = token.word() {
                *word_vertices.entry(word).or_insert_with(|| {
                    edges.push(Vec::new());
                    edges.len() - 1
                })
            } else {
                edges.push(Vec::new());
                edges.len() - 1
            };
            occurrence_vertices.insert(token.position, vertex);
            for offset in 1..=3.min(index) {
                let previous = &message[index - offset];
                if previous.clause != token.clause {
                    break;
                }
                let other = occurrence_vertices[&previous.position];
                edges[vertex].push((other, offset));
                edges[other].push((vertex, offset));
            }
        }
    }

    // Multi-source Dijkstra computes the minimum over all question words.
    // Positive weights and strict improvements bound traversal to the graph.
    let mut distances = vec![usize::MAX; edges.len()];
    let mut queue = BinaryHeap::new();
    for token in &tokens[question_index] {
        if let Some(&vertex) = token.word().and_then(|word| word_vertices.get(word)) {
            if distances[vertex] != 0 {
                distances[vertex] = 0;
                queue.push(Reverse((0, vertex)));
            }
        }
    }
    while let Some(Reverse((distance, vertex))) = queue.pop() {
        if distance != distances[vertex] {
            continue;
        }
        for &(other, weight) in &edges[vertex] {
            let next_distance = distance + weight;
            if next_distance < distances[other] {
                distances[other] = next_distance;
                queue.push(Reverse((next_distance, other)));
            }
        }
    }

    unique_min(amounts.into_iter().filter_map(|amount| {
        let distance = distances[occurrence_vertices[&amount.position]];
        (distance != usize::MAX).then_some((amount, distance))
    }))
    .and_then(|amount| guess(amount, &rate))
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn literal_and_person_controls() {
        let turns = [
            "3 pieces yield 2 parts.",
            "8 alpha, 20 beta.",
            "Alex first; Blair second, Alex again.",
            "Blair?",
            "Why?",
        ];
        let answers = predict(&turns, ["Blair", "Alex"], "Blair");
        assert_eq!(answers[0].as_ref().unwrap().amount, 8);
        assert_eq!(answers[1].as_ref().unwrap().amount, 20);
        assert_eq!(answers[2].as_ref().unwrap().amount, 20);
        assert_eq!(answers[3].as_ref().unwrap().amount, 20);
        assert_eq!(answers[0].as_ref().unwrap().unit, "parts");
        assert_eq!(answers[0].as_ref().unwrap().divisor, 3);
        assert_eq!(answers[0].as_ref().unwrap().output, 2);
    }

    #[test]
    fn graph_joins_repeated_words_but_respects_clause_boundaries() {
        let turns = [
            "alpha gamma, beta delta.",
            "2 pieces yield 3 parts.",
            "8 gamma. 12 delta.",
            "June alpha. Kit beta.",
            "June?",
            "Why?",
        ];
        assert_eq!(graph(&turns).unwrap().amount, 8);
        let mut changed = turns;
        changed[0] = "alpha delta, beta gamma.";
        assert_eq!(graph(&changed).unwrap().amount, 12);
    }

    #[test]
    fn graph_withholds_on_tied_occurrences_and_unreachable_literals() {
        let ties = ["2 pieces yield 3 parts.", "8 x, x 8.", "x?", "Why?"];
        assert_eq!(graph(&ties), None);
        let unreachable = ["2 pieces yield 3 parts.", "8 x, y 10.", "z?", "Why?"];
        assert_eq!(graph(&unreachable), None);
        let multiple_paths = ["2 pieces yield 3 parts.", "a 8 b, c 10.", "a b?", "Why?"];
        assert_eq!(graph(&multiple_paths).unwrap().amount, 8);
    }

    #[test]
    fn all_controls_withhold_without_rate() {
        let no_rate = ["8 x.", "x?", "Why?"];
        assert_eq!(predict(&no_rate, ["x", "y"], "x"), [None, None, None, None]);
        assert_eq!(graph(&no_rate), None);
    }
}
