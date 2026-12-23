//! Open-data replay of proposal retention. The fixture contains no target grades.
use corollary_executor::v1::adjudication::{Binding, Branch, Hypothesis, Specialist, decide};
use std::collections::{BTreeMap, BTreeSet};

const STREAM: &str = include_str!("../../results/historical_proposals.tsv");
const ARMS: [&str; 6] = [
    "v028",
    "composed",
    "scope",
    "ordered",
    "words",
    "open_quorum",
];
const FULL: u8 = 0b11_1111;
const FOUR: u8 = 0b11_0011;

#[derive(Clone, Copy, Debug, Eq, Ord, PartialEq, PartialOrd)]
struct Proposal<'a> {
    reply: &'a str,
    // The archived worker validates canonical typed tokens. Only equality
    // matters here, with absence distinguished from a supplied typed value.
    value: Option<&'a str>,
}

fn selected<'a>(row: [Proposal<'a>; 6], mask: u8) -> impl Iterator<Item = (usize, Proposal<'a>)> {
    row.into_iter()
        .enumerate()
        .filter(move |(i, _)| mask & (1 << *i) != 0)
}

fn groups<'a>(row: [Proposal<'a>; 6], mask: u8) -> BTreeMap<Proposal<'a>, Vec<usize>> {
    let mut result = BTreeMap::<_, Vec<_>>::new();
    for (source, proposal) in selected(row, mask) {
        result.entry(proposal).or_default().push(source);
    }
    result
}

fn controls<'a>(sources: impl Iterator<Item = Proposal<'a>>) -> [Option<&'a str>; 2] {
    let mut all_present = true;
    let mut values = BTreeSet::new();
    for proposal in sources {
        all_present &= proposal.value.is_some();
        values.extend(proposal.value);
    }
    let available = (values.len() == 1).then(|| *values.first().unwrap());
    [available, available.filter(|_| all_present)]
}

fn nonmissing_multiplicity(groups: &BTreeMap<Proposal<'_>, Vec<usize>>) -> usize {
    groups
        .iter()
        .filter(|(p, _)| p.value.is_some())
        .map(|(_, sources)| sources.len())
        .sum()
}

// Exercise the same public adjudication kernel as historical_agreement. Distinct
// reply hashes remain separate proposals even when their typed values agree.
fn kernel_decision<'a>(
    input: &'a str,
    proposals: impl Iterator<Item = (Proposal<'a>, Vec<usize>)>,
) -> Option<&'a str> {
    let binding = Binding {
        alternatives: proposals
            .filter_map(|(proposal, sources)| {
                proposal.value.map(|interpretation| Hypothesis {
                    interpretation,
                    citations: sources
                        .into_iter()
                        .map(|source| (input, proposal.reply, source))
                        .collect(),
                    reader: Specialist::Learned,
                    lineage: 1,
                    confidence: None,
                })
            })
            .collect(),
    };
    if binding.alternatives.is_empty() {
        return None;
    }
    let branches: Vec<_> = binding
        .support()
        .into_keys()
        .map(|value| Branch {
            inputs: vec![(0, *value)],
        })
        .collect();
    decide(
        &[binding],
        &branches,
        1,
        |branch| Ok(branch.inputs[0].1),
        |_, _| None,
    )
    .accepted
}

#[test]
fn all_historical_subsets_and_shared_provenance() {
    assert!(STREAM.ends_with('\n')); // Git checkouts may use CRLF. str::lines accepts either.
    let mut response_sets = [true; 64];
    let mut value_sets = [true; 64];
    let mut available_controls = [true; 64];
    let mut all_controls = [true; 64];
    let mut unique_responses = [0; 6];
    let mut unique_values = [0; 6];
    let mut unique_nonmissing_values = [0; 6];
    let mut changed_multiplicity = 0;
    let mut control_answers = [0; 2];
    let mut rows = 0;
    for line in STREAM.lines() {
        rows += 1;
        let mut fields = line.split('\t');
        let input = fields.next().unwrap();
        let row: [Proposal<'_>; 6] = std::array::from_fn(|_| {
            let (reply, value) = fields.next().unwrap().split_once(':').unwrap();
            Proposal {
                reply,
                value: (value != "-").then_some(value),
            }
        });
        assert!(fields.next().is_none());
        let full = groups(row, FULL);
        let expected_values = row.iter().map(|p| p.value).collect::<BTreeSet<_>>();
        let expected_controls = controls(row.into_iter());
        for (count, answer) in control_answers.iter_mut().zip(expected_controls) {
            *count += usize::from(answer.is_some());
        }
        for (arm, proposal) in row.iter().enumerate() {
            if full[proposal].len() == 1 {
                unique_responses[arm] += 1;
            }
            if row.iter().filter(|p| p.value == proposal.value).count() == 1 {
                unique_values[arm] += 1;
                unique_nonmissing_values[arm] += usize::from(proposal.value.is_some());
            }
        }
        for mask in 1..=FULL {
            let distinct = selected(row, mask).map(|(_, p)| p).collect::<BTreeSet<_>>();
            response_sets[usize::from(mask)] &= distinct.iter().eq(full.keys());
            value_sets[usize::from(mask)] &=
                distinct.iter().map(|p| p.value).collect::<BTreeSet<_>>() == expected_values;
            let [available, all] = controls(selected(row, mask).map(|(_, p)| p));
            available_controls[usize::from(mask)] &= available == expected_controls[0];
            all_controls[usize::from(mask)] &= all == expected_controls[1];
        }
        let four = groups(row, FOUR);
        changed_multiplicity +=
            usize::from(nonmissing_multiplicity(&four) != nonmissing_multiplicity(&full));

        // Keeping four readers removes two sources on every row. Sharing identical
        // proposals keeps all six citations, including refusal slots. This open-data
        // comparison does not establish interchangeability on unseen conversations.
        let mut restored: Vec<_> = full
            .iter()
            .flat_map(|(p, sources)| sources.iter().map(|source| (*source, *p)))
            .collect();
        restored.sort_unstable();
        assert!(restored.into_iter().eq(row.into_iter().enumerate()));
        let independent = row.into_iter().enumerate().map(|(i, p)| (p, vec![i]));
        assert_eq!(kernel_decision(input, independent), expected_controls[0]);
        assert_eq!(
            kernel_decision(input, selected(row, FOUR).map(|(i, p)| (p, vec![i]))),
            expected_controls[0]
        );
        assert_eq!(
            kernel_decision(input, full.into_iter()),
            expected_controls[0]
        );
    }
    assert_eq!(rows, 1_750);
    let passing = |matches: [bool; 64]| {
        (1..=FULL)
            .filter(|&mask| matches[usize::from(mask)])
            .collect::<Vec<_>>()
    };
    for result in [response_sets, value_sets, available_controls] {
        assert_eq!(passing(result), vec![FOUR, 55, 59, FULL]);
    }
    assert_eq!(
        passing(all_controls),
        vec![7, 15, 23, 31, 39, 43, 47, FOUR, 55, 59, FULL]
    );
    assert_eq!(
        ARMS.into_iter()
            .enumerate()
            .filter(|(index, _)| FOUR & (1 << *index) != 0)
            .map(|(_, arm)| arm)
            .collect::<Vec<_>>(),
        vec!["v028", "composed", "words", "open_quorum"]
    );
    assert_eq!(control_answers, [1_299, 674]);
    assert_eq!(unique_responses, [366, 793, 0, 0, 8, 199]);
    assert_eq!(unique_values, [232, 385, 0, 0, 8, 193]);
    assert_eq!(unique_nonmissing_values, [34, 343, 0, 0, 8, 193]);
    assert_eq!(changed_multiplicity, 1_358);
}
