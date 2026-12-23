//! Read only independent grammatical observations supplied before role selection.
//! This worker withholds conflicting complete frames, even when numbers agree.
use super::{
    Gap, Scene, Span,
    grammar::{EWT_TRAIN_PIN, Grammar},
    loc,
    relation_inputs::{Filter, filtered},
    render,
};
use std::collections::BTreeMap;
use std::io::{self, BufRead};

pub(crate) type Evidence = BTreeMap<Span, u8>;

pub(crate) fn decode(turns: &[&str], header: &str) -> Option<Evidence> {
    let mut scores = Evidence::new();
    if header.is_empty() {
        return Some(scores);
    }
    for item in header.split(';') {
        let mut fields = item.split(',');
        let at = Span {
            turn: fields.next()?.parse().ok()?,
            start: fields.next()?.parse().ok()?,
            end: fields.next()?.parse().ok()?,
        };
        let bits: u8 = fields.next()?.parse().ok()?;
        if fields.next().is_some()
            || bits > 7
            || at.text(turns)?.is_empty()
            || scores.insert(at, bits).is_some()
        {
            return None;
        }
    }
    Some(scores)
}

fn addresses(scene: &Scene) -> Vec<Span> {
    let mut spans = vec![
        scene.target,
        scene.answer_unit,
        scene.divisor,
        scene.unit,
        scene.output,
        scene.source,
    ];
    spans.extend(scene.measured_units);
    for pair in [Some(scene.owners), Some(scene.amounts), scene.lesson]
        .into_iter()
        .flatten()
    {
        spans.extend(pair.left);
        spans.extend(pair.right);
    }
    spans
}

fn compare(turns: &[&str], scores: &Evidence, grammar: &Grammar) -> String {
    let mut frames = BTreeMap::<Vec<Span>, u16>::new();
    let mut variants = Vec::new();
    // Reuse each score only at its own occurrence. Unknowns get no positive
    // score. The unfiltered variant remains available on every turn.
    for arm in 0..8 {
        let lexical = arm == 2 || arm == 7;
        let ignore = |key: &str| lexical && grammar.reference_distractor(key);
        let owner_ok = |s: Span, key: &str| {
            let votes = scores.get(&s).copied().unwrap_or(0);
            let neural = match arm {
                3..=5 => votes & (1u8 << (arm - 3)) != 0,
                6 | 7 => votes.count_ones() >= 2,
                _ => true,
            };
            neural && !(lexical && grammar.owner_distractor(key))
        };
        let mut candidates = vec![];
        let trial = filtered(
            turns,
            Filter {
                ignore: &ignore,
                owner_ok: &owner_ok,
                targeted: arm != 0,
            },
            &mut candidates,
        );
        for proposal in candidates {
            *frames.entry(addresses(&proposal)).or_default() |= 1 << arm;
        }
        variants.push(trial);
    }
    // Only break an ambiguity. Require the proposed replacement to come
    // from the original frame set. Do not replace a known missing premise.
    let tie = match (&variants[1], &variants[6]) {
        (Err(Gap::Ambiguous), Ok(s))
            if frames.get(&addresses(s)).is_some_and(|bits| bits & 2 != 0) =>
        {
            Ok(s.clone())
        }
        (value, _) => value.clone(),
    };
    variants.push(tie);
    let mut supported = variants.iter().filter_map(|v| v.as_ref().ok());
    let agreed = match supported.next() {
        Some(first) if supported.all(|v| v == first) => Ok(first.clone()),
        Some(_) => Err(Gap::Ambiguous),
        None => variants[1].clone(),
    };
    variants.push(agreed);
    // Serialize each distinct resolution only once and share across arms.
    let mut distinct = Vec::new();
    let mut indexes = Vec::new();
    for item in variants {
        let i = distinct.iter().position(|v| *v == item).unwrap_or_else(|| {
            distinct.push(item);
            distinct.len() - 1
        });
        indexes.push(i);
    }
    let readings = distinct
        .into_iter()
        .map(|v| render(turns, v, &mut String::new(), true))
        .collect::<Vec<_>>()
        .join(",");
    let candidates = frames
        .iter()
        .map(|(spans, producers)| {
            let sources = spans.iter().copied().map(loc).collect::<Vec<_>>().join(",");
            format!("[{producers},[{sources}]]")
        })
        .collect::<Vec<_>>()
        .join(",");
    format!(r#"{{"candidates":[{candidates}],"choices":{indexes:?},"readings":[{readings}]}}"#)
}

pub fn run() -> io::Result<()> {
    let text = std::fs::read_to_string(EWT_TRAIN_PIN.source)?;
    let grammar = Grammar::from_pinned_conllu(EWT_TRAIN_PIN, &text)
        .map_err(|_| io::ErrorKind::InvalidData)?;
    for line in io::stdin().lock().lines() {
        let row = line?;
        let (header, data) = row.split_once('\t').ok_or(io::ErrorKind::InvalidData)?;
        let turns = data.split('\t').collect::<Vec<_>>();
        let scores = decode(&turns, header).ok_or(io::ErrorKind::InvalidData)?;
        println!("{}", compare(&turns, &scores, &grammar));
    }
    Ok(())
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn votes_cannot_attach_to_empty_out_of_range_or_repeated_addresses() {
        for bogus in [
            "0,0,1,8",
            "0,2,2,1",
            "1,0,1,1",
            "0,0,3,2",
            "0,0,1,2;0,0,1,4",
            "0,0,1,1,8",
        ] {
            assert!(decode(&["Pi"], bogus).is_none());
        }
        let valid = decode(&["Λι", "Pi"], "0,0,2,5;1,0,2,4").unwrap();
        assert_eq!(valid.len(), 2);
    }

    #[test]
    fn new_target_control_asks_about_the_person_in_the_question() {
        let turns = [
            "3 crates yield 12 cups.",
            "Amber holds 6 crates and violet holds 9 crates.",
            "Alice has dax and Bob has zim.",
            "How many cups can Bob receive?",
        ];
        let mut candidates = vec![];
        let result = filtered(
            &turns,
            Filter {
                ignore: &|_| false,
                owner_ok: &|_, _| true,
                targeted: true,
            },
            &mut candidates,
        );
        let Err(Gap::Missing(s)) = result else {
            panic!("missing definition")
        };
        assert_eq!(s.text(&turns), Some("zim"));
    }

    #[test]
    fn a_rejected_name_does_not_overwrite_the_raw_frame() {
        let turns = [
            "3 crates yield 12 cups.",
            "Amber holds 6 crates and violet holds 9 crates.",
            "Alice has amber and Bob has violet.",
            "How many cups can Bob receive?",
        ];
        let mut original = vec![];
        let scene = filtered(
            &turns,
            Filter {
                ignore: &|_| false,
                owner_ok: &|_, _| true,
                targeted: true,
            },
            &mut original,
        )
        .unwrap();
        let filtered = filtered(
            &turns,
            Filter {
                ignore: &|_| false,
                owner_ok: &|s, _| s.start == 0,
                targeted: true,
            },
            &mut Vec::new(),
        );
        assert!(filtered.is_err());
        assert!(original.contains(&scene));
    }
}
