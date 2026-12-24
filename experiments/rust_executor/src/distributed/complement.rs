//! A conditional interpretation for a quantity introduced by a case
//! marker with both characteristic and theme attestations. No choice
//! of an actual event follows from knowing its argument types.
use super::*;

#[derive(Clone, Copy, Debug, PartialEq, Eq)]
pub enum ObjectChoice {
    Container(Span),
    Item(Span),
}

/// Sentence spans are in the parent Distribution. Corpus lines are
/// one-based EWT train. Noun senses are OEWN offsets in the -n domain.
#[derive(Clone, Debug, PartialEq, Eq)]
pub struct Contents {
    pub selection: Option<ObjectChoice>,
    pub case: Span,
    pub characteristic: usize,
    pub theme: usize,
    pub container_path: Vec<u32>,
    pub item_senses: Vec<u32>,
    pub modifier_senses: Vec<u32>,
    pub group_plural: Vec<usize>,
    pub item_plural: Vec<usize>,
}

// This marker must match the OEWN case frame. Require an alternate
// transitive PP frame in the same sense too. Mere filling does not
// license the item as an object of the action in the question.
const FRAME: &str = "vtai-with";

impl Reader<'_> {
    fn root(&self, plural: &Token) -> Option<(String, Vec<usize>)> {
        let roles = &self.lex.roles;
        if !plural.word || plural.key.len() > 96 {
            return None;
        }
        let candidates: Vec<_> = plural
            .key
            .char_indices()
            .skip(2)
            .map(|(end, _)| &plural.key[..end])
            .filter(|x| roles.knows(x))
            .collect();
        let found = self.r.units(plural, &candidates);
        let choice = &found.proposals[found.selected?];
        let mut addresses = choice.exact.iter().map(|a| a.line).collect::<Vec<_>>();
        if addresses.len() < 2 {
            addresses.extend(choice.independent_examples.iter().map(|w| w.address.line));
        }
        Some((choice.lemma.clone(), addresses))
    }

    pub(super) fn compatible_contents(
        &self,
        body: &[Token],
        d: &Distribution,
        at: usize,
    ) -> Option<Contents> {
        let roles = &self.lex.roles;
        let case = body.get(at.checked_sub(1)?)?;
        let action = d.predicate.span.text(self.turns)?.to_lowercase();
        // An adjective could change this noun's material or its
        // existence. Wait for confirmation on multiword items.
        if d.units[1] != d.items.first
            || case.key != FRAME.split_once('-')?.1
            || !roles.frame(&action, d.predicate.synset)
        {
            return None;
        }
        let group = body.iter().find(|t| t.span.end == d.groups.2.end)?;
        let item = body.get(at + 1)?;
        if item.span != d.units[1] {
            return None;
        }
        // The head may have lost its container sense in a compound.
        // Only allow a modifier independently in the contents domain.
        let modifier_senses = if d.groups.2 == d.group.first {
            Vec::new()
        } else {
            roles.food(&d.group.first.text(self.turns)?.to_lowercase())?
        };
        let (container, group_plural) = self.root(group)?;
        let (content, item_plural) = self.root(item)?;
        Some(Contents {
            selection: None,
            case: case.span,
            characteristic: self.r.cues.characteristic(&case.key)?,
            theme: self.r.cues.theme(&case.key)?,
            container_path: roles.container(&container)?,
            item_senses: roles.food(&content)?,
            modifier_senses,
            group_plural,
            item_plural,
        })
    }
}

impl Contents {
    pub(super) fn json(&self, s: fn(Span) -> String) -> String {
        let selection = match self.selection {
            None => "null".to_owned(),
            Some(ObjectChoice::Container(at)) => {
                format!(r#"{{"role":"container","by":{}}}"#, s(at))
            }
            Some(ObjectChoice::Item(at)) => format!(r#"{{"role":"item","by":{}}}"#, s(at)),
        };
        format!(
            concat!(
                r#"{{"selection":{},"role":"possible_contents","alternatives":["characteristic","theme"],"by":{},"frames":["{}","vtai-pp"],"#,
                r#""characteristic_line":{},"theme_line":{},"container_path_n":{:?},"food_senses_n":{:?},"modifier_senses_n":{:?},"group_plural":{:?},"item_plural":{:?}}}"#
            ),
            selection,
            s(self.case),
            FRAME,
            self.characteristic,
            self.theme,
            self.container_path,
            self.item_senses,
            self.modifier_senses,
            self.group_plural,
            self.item_plural
        )
    }
}

#[cfg(test)]
mod controls {
    use super::*;
    use crate::session::Session;
    use std::{fs, path::Path};

    /// Compare the same raw histories. The permissive diagnostic only
    /// rechecks an unresolved question. It cannot alter any later turn.
    #[test]
    #[ignore = "requires EWT and ordinary OEWN"]
    fn conditional_contents_controls() {
        let root = Path::new(env!("CARGO_MANIFEST_DIR"));
        let pin = crate::grammar::EWT_TRAIN_PIN;
        let data = fs::read_to_string(root.join("../..").join(pin.source)).unwrap();
        let mut r = Resources::from_pinned_conllu(pin, &data).unwrap();
        let file = std::env::var_os("COROLLARY_CONTENT_PROBE");
        let sample = "I packed 3 boxes with 4 sandwiches each. How many sandwiches did I pack?\n\nI packed 3 boxes with 4 holes each. How many holes did I pack?\n\nI packed 3 boxes with 4 cookies each. How many cookies did I pack?";
        let raw = file
            .as_ref()
            .map(|f| fs::read_to_string(f).unwrap())
            .unwrap_or_else(|| sample.to_owned());
        for source in [
            "all",
            "structural",
            "frame",
            "container",
            "food",
            "conflicts",
            "theme",
        ] {
            let mut p =
                Predicates::load(&root.join("target/release/ordinary-senses-v7.tsv")).unwrap();
            match source {
                "all" => {}
                "structural" => p = p.with_policy(Policy::Structural),
                "theme" => r.cues.withhold_themes(),
                other => p.roles.withhold(other),
            }
            let mut session = Session::new(&r, &p);
            let mut history = Vec::new();
            let mut output = Vec::new();
            let mut permissive = Vec::new();
            for line in raw.lines() {
                if line.is_empty() {
                    session = Session::new(&r, &p);
                    history.clear();
                    continue;
                }
                history.push(line);
                let reply = session.reply(line).unwrap();
                let mut selected = 0;
                let mut loose = 0;
                if let Some(mut d) = reply.placement {
                    if matches!(d.attachment, Attachment::PossibleContents(_)) {
                        selected = d.application.as_ref().map_or(0, |a| a.value);
                    }
                    if d.needs_object()
                        && reply.kind == Kind::Clarify
                        && d.requested.is_some()
                        && reply.batches.is_none()
                    {
                        d.attachment = Attachment::Direct;
                        if d.answer(&history, 2).is_some() {
                            loose = d.application.map_or(0, |a| a.value)
                        }
                    }
                }
                output.push(selected);
                permissive.push(if selected != 0 { selected } else { loose });
            }
            if file.is_none() {
                match source {
                    "all" => {
                        assert_eq!(output, [12, 0, 0]);
                        assert_eq!(permissive, [12, 12, 12]);
                    }
                    "structural" => {}
                    "conflicts" => assert_eq!(output, [12, 0, 12]),
                    _ => assert_eq!(output, [0, 0, 0]),
                }
            }
            println!("contents {source} {output:?}");
            if source == "all" {
                println!("contents request {permissive:?}");
            }
        }
    }
}
