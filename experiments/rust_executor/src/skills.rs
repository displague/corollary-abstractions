//! One shape for every skill the session calls (ADR 0241).
//!
//! A skill reads a message, keeps whatever it needs for the next one, and may
//! propose a reply. It never replies by itself. The session decides which
//! proposal to give, in one place, `admits`.
use crate::{
    carry::Carry,
    proofs::{Proof as Checked, Proofs},
    personal::Personal,
    counting::{self, Counting},
    language::Resources,
    predicates::Predicates,
    rates::{self, Rates},
    joint::Policy,
    scaling::{Carried, Scaling},
    session::{Kind, Reply},
    standalone::{Standalone, asks_why},
    stories::{self, Story},
    tally::Tally,
};
use std::fmt::Write as _;

/// One message and everything a skill may look at.
pub(crate) struct Heard<'a> {
    pub(crate) turn: usize,
    pub(crate) raw: &'a str,
    /// The message in plain lower case: "why" for "Why?".
    pub(crate) command: &'a str,
    /// Every message so far, this one last.
    pub(crate) turns: &'a [&'a str],
    pub(crate) resources: &'a Resources,
    pub(crate) lexicon: &'a Predicates,
    /// Ask skills that would not be needed too, so that they can be compared.
    pub(crate) all: bool,
}

impl Heard<'_> {
    fn why(&self) -> bool {
        asks_why(self.command)
    }
}

/// What stands behind a proposal, to go into the reply's evidence.
#[derive(Clone, Debug)]
pub(crate) enum Proof {
    Exact(Standalone),
    Law(Scaling),
    Checked(Checked),
    Rate(Option<Rates>),
    Count(Option<Counting>),
    Story(Story),
    /// A reader that writes its own evidence.
    Whole(Box<Reply>),
}

#[derive(Clone, Debug)]
pub struct Proposal {
    pub skill: &'static str,
    pub kind: Kind,
    pub text: String,
    /// How sure a trained reader is, out of a thousand. None for fixed rules.
    pub sure: Option<u32>,
    /// The amounts it used, as exact text. Empty when it cannot say.
    pub uses: Vec<String>,
    /// Made only so that it can be compared. The session never gives it.
    pub aside: bool,
    /// The session gave it.
    pub given: bool,
    proof: Proof,
}

impl Proposal {
    fn new(skill: &'static str, kind: Kind, text: String, proof: Proof) -> Self {
        Self { skill, kind, text, sure: None, uses: vec![], aside: false, given: false, proof }
    }

    /// The reply it stands for. Counts reported earlier stay in the evidence,
    /// whichever skill answers.
    pub(crate) fn reply(&self, before: &mut Reply) -> Reply {
        let observations = before.observations.take();
        let mut reply = match &self.proof {
            Proof::Whole(whole) => (**whole).clone(),
            _ => Reply::new(self.kind, self.text.clone()),
        };
        reply.observations = observations;
        match self.proof.clone() {
            Proof::Exact(x) => reply.expression = Some(x),
            Proof::Law(x) => reply.scaling = Some(x),
            Proof::Checked(x) => reply.proof = Some(x),
            Proof::Rate(x) => {
                reply.tally = before.tally.take();
                reply.rates = x;
            }
            Proof::Count(x) => reply.counting = x,
            Proof::Story(x) => reply.story = Some(x),
            Proof::Whole(_) => {}
        }
        reply
    }

    pub fn json(&self) -> String {
        let uses: Vec<_> = self.uses.iter().map(|u| format!("{u:?}")).collect();
        format!(
            r#"{{"skill":"{}","kind":"{}","text":{},"sure":{},"uses":[{}],"aside":{},"given":{}}}"#,
            self.skill,
            self.kind.name(),
            Reply::new(self.kind, self.text.clone()).quoted_text(),
            self.sure.map_or("null".into(), |s| s.to_string()),
            uses.join(","),
            self.aside,
            self.given,
        )
    }
}

pub(crate) trait Skill: Send {
    fn name(&self) -> &'static str;
    /// Read the message. `so_far` is the reply that stands without this skill.
    fn propose(&mut self, m: &Heard, so_far: &Reply) -> Option<Proposal>;
    /// A follow-up to this skill's own last answer: "why?", "the second one".
    fn resume(&mut self, _: &Heard) -> Option<Proposal> {
        None
    }
    /// The session gave this skill's proposal.
    fn given(&mut self, _: &Proposal) {}
    fn forget(&mut self) {}
    /// What it remembers, for the replay checksum.
    fn state(&self, _: &mut String) {}
}

/// Whether a proposal may take the place of the reply that stands. This is
/// the whole order of precedence between skills.
pub(crate) fn admits(so_far: &Reply, p: &Proposal) -> bool {
    use Kind::{Answer, Clarify, Defer, Observe};
    if p.aside {
        return false;
    }
    match (so_far.kind, p.skill, p.kind) {
        (Defer, ..) => true,
        // An answer says more than "noted".
        (Observe, "rates" | "stories", Answer | Clarify) | (Observe, "counting", Answer) => true,
        // "I wash 14 windows an hour" reports no 14 windows.
        (Answer, "rates", Answer) => so_far.tally.is_some(),
        // Asked only where the list of things answered with another amount.
        (Answer, "stories", Answer) => true,
        _ => false,
    }
}

/// An explicit calculation: "12 * (3 + 4)".
#[derive(Default)]
struct Exact(Option<Standalone>);

impl Skill for Exact {
    fn name(&self) -> &'static str {
        "exact"
    }
    fn propose(&mut self, m: &Heard, _: &Reply) -> Option<Proposal> {
        let before = self.0.take();
        let (text, proof) = if m.why() {
            let turns: Vec<_> = m.turns.iter().map(|t| (*t).to_owned()).collect();
            before.and_then(|x| Some((x.explanation(&turns)?, x)))?
        } else {
            Standalone::resolve(m.turn, m.raw).map(|x| (x.text(), x))?
        };
        Some(Proposal::new(self.name(), Kind::Answer, text, Proof::Exact(proof)))
    }
    fn given(&mut self, p: &Proposal) {
        if let Proof::Exact(x) = &p.proof {
            self.0 = Some(x.clone());
        }
    }
    fn state(&self, out: &mut String) {
        remember(out, &self.0);
    }
}

/// "If mass doubles, what happens to density?" It says nothing of the reports.
#[derive(Default)]
struct Laws(Option<Scaling>);

impl Skill for Laws {
    fn name(&self) -> &'static str {
        "laws"
    }
    fn propose(&mut self, m: &Heard, _: &Reply) -> Option<Proposal> {
        let before = self.0.take();
        let lexical = Some((m.resources, m.lexicon));
        let (text, proof) = if m.why() {
            before.map(|x| (x.explanation(), x))?
        } else if let Some(x) = Scaling::resolve(m.turn, m.raw, lexical) {
            (x.text(), x)
        } else {
            let before = before?;
            match before.edited(m.turn, m.raw, lexical).map(|x| Carried::Works(x.clone(), x.text())).or_else(|| before.carried(m.turn, m.raw, lexical))? {
                Carried::Works(x, text) => (text, x),
                Carried::Not(text) => {
                    self.0 = Some(before);
                    let whole = Box::new(Reply { carried: Some(text.clone()), ..Reply::new(Kind::Answer, text.clone()) });
                    return Some(Proposal::new(self.name(), Kind::Answer, text, Proof::Whole(whole)));
                }
            }
        };
        Some(Proposal::new(self.name(), Kind::Answer, text, Proof::Law(proof)))
    }
    fn given(&mut self, p: &Proposal) {
        if let Proof::Law(x) = &p.proof {
            self.0 = Some(x.clone());
        }
    }
    fn state(&self, out: &mut String) {
        remember(out, &self.0);
    }
}

/// "Prove that the sum of two even numbers is even." Lean decides.
impl Skill for Proofs {
    fn name(&self) -> &'static str {
        "proofs"
    }
    fn propose(&mut self, m: &Heard, _: &Reply) -> Option<Proposal> {
        let (proof, kind, text) = self.hear(m.raw, m.command)?;
        Some(Proposal::new(self.name(), kind, text, Proof::Checked(proof)))
    }
}

/// One claim for each reported amount. It reads every message, so that a later
/// question can use an earlier report.
#[derive(Default)]
struct Claims(Option<Tally>);

impl Skill for Claims {
    fn name(&self) -> &'static str {
        "claims"
    }
    fn propose(&mut self, m: &Heard, _: &Reply) -> Option<Proposal> {
        let (tally, read) = Tally::step(self.0.take(), m.turns, m.resources, m.lexicon);
        self.0 = tally;
        let reply = read.filter(|_| m.lexicon.policy == Policy::Joint)?;
        let uses = reply
            .tally
            .iter()
            .flat_map(|t| t.selected.iter().map(|&i| t.claims[i].value.to_string()))
            .collect();
        let whole = Proof::Whole(Box::new(reply.clone()));
        Some(Proposal { uses, ..Proposal::new(self.name(), reply.kind, reply.text, whole) })
    }
}

/// An amount per period. It reads every message, so that a change made before
/// a question counts.
#[derive(Default)]
struct Pace(Option<Rates>);

impl Skill for Pace {
    fn name(&self) -> &'static str {
        "rates"
    }
    fn propose(&mut self, m: &Heard, _: &Reply) -> Option<Proposal> {
        let (plan, said) = Rates::step(self.0.take(), m.raw);
        self.0 = plan;
        let (kind, text) = match said? {
            rates::Said::Answer(x) => (Kind::Answer, x),
            rates::Said::Clarify(x) => (Kind::Clarify, x),
            rates::Said::Noted(x) => (Kind::Observe, x),
        };
        let uses = self.0.as_ref().map(Rates::uses).unwrap_or_default();
        Some(Proposal { uses, ..Proposal::new(self.name(), kind, text, Proof::Rate(self.0.clone())) })
    }
    fn resume(&mut self, m: &Heard) -> Option<Proposal> {
        let why = self.0.as_ref().filter(|_| m.why())?.explanation()?.to_owned();
        Some(Proposal::new(self.name(), Kind::Answer, why, Proof::Rate(self.0.clone())))
    }
    fn state(&self, out: &mut String) {
        remember(out, &self.0);
    }
}

/// A list of things, what happened to them, and a question naming some.
#[derive(Default)]
struct Lists(Option<Counting>);

impl Skill for Lists {
    fn name(&self) -> &'static str {
        "counting"
    }
    fn propose(&mut self, m: &Heard, _: &Reply) -> Option<Proposal> {
        let (list, said) = Counting::step(self.0.take(), m.raw, m.lexicon);
        self.0 = list;
        let (kind, text) = match said? {
            counting::Said::Answer(x) => (Kind::Answer, x),
            counting::Said::Clarify(x) => (Kind::Clarify, x),
            counting::Said::Noted(x) => (Kind::Observe, x),
        };
        let proof = Proof::Count(self.0.clone().filter(|_| kind == Kind::Answer));
        let (sure, uses) = self.0.as_ref().map(|c| (c.sure(), c.uses())).unzip();
        Some(Proposal { sure, uses: uses.unwrap_or_default(), ..Proposal::new(self.name(), kind, text, proof) })
    }
    fn forget(&mut self) {
        self.0 = None;
    }
    fn state(&self, out: &mut String) {
        remember(out, &self.0);
    }
}

/// Every calculation the amounts allow, compared by answer.
#[derive(Default)]
struct Tales(Option<Story>);

impl Tales {
    fn proposal(&self, story: Story, kind: Kind, text: String) -> Proposal {
        let (sure, uses) = (Some(story.sure()), story.uses());
        Proposal { sure, uses, ..Proposal::new(self.name(), kind, text, Proof::Story(story)) }
    }
}

impl Skill for Tales {
    fn name(&self) -> &'static str {
        "stories"
    }
    fn propose(&mut self, m: &Heard, so_far: &Reply) -> Option<Proposal> {
        let stories = &m.lexicon.stories;
        let told = match so_far.kind {
            Kind::Defer | Kind::Observe => stories.step(m.turns),
            Kind::Answer if so_far.text.starts_with("From your ") => stories.instead(m.raw, &so_far.text),
            _ => None,
        };
        let aside = told.is_none() && m.all;
        let (story, said) = told.or_else(|| stories.step(m.turns).filter(|_| aside))?;
        let (kind, text) = match said {
            stories::Said::Answer(x) => (Kind::Answer, x),
            stories::Said::Clarify(x) => (Kind::Clarify, x),
        };
        Some(Proposal { aside, ..self.proposal(story, kind, text) })
    }
    /// Two readings of a story were offered, or one was given.
    fn resume(&mut self, m: &Heard) -> Option<Proposal> {
        let story = self.0.take()?;
        let (told, text) = if m.why() {
            let text = story.explanation()?;
            (story, text)
        } else {
            let told = story.choose(m.raw).or_else(|| story.corrected(m.raw))?;
            let text = told.settled()?;
            (told, text)
        };
        Some(self.proposal(told, Kind::Answer, text))
    }
    fn given(&mut self, p: &Proposal) {
        if let Proof::Story(x) = &p.proof {
            self.0 = Some(x.clone());
        }
    }
    fn state(&self, out: &mut String) {
        remember(out, &self.0);
    }
}

fn remember<T: std::fmt::Debug>(out: &mut String, x: &Option<T>) {
    if let Some(x) = x {
        let _ = write!(out, "{x:?}");
    }
}

/// The skills, in the order they are asked. A new one is added here, and to
/// `admits` if it may replace more than silence.
pub(crate) struct Skills {
    /// These need nothing from the chat and are asked before it is read.
    pub(crate) alone: Vec<Box<dyn Skill>>,
    pub(crate) after: Vec<Box<dyn Skill>>,
    /// What the person said about themselves. Asked before the reports are read.
    pub(crate) personal: Personal,
    /// The last result, carried on. Asked when nothing else answers.
    pub(crate) carry: Carry,
    /// Every proposal made for the last message.
    pub(crate) heard: Vec<Proposal>,
}

impl Default for Skills {
    fn default() -> Self {
        Self {
            alone: vec![Box::<Exact>::default(), Box::<Laws>::default(), Box::<Proofs>::default()],
            after: vec![Box::<Claims>::default(), Box::<Pace>::default(), Box::<Lists>::default(), Box::<Tales>::default()],
            personal: Personal::default(),
            carry: Carry::default(),
            heard: vec![],
        }
    }
}

impl Skills {
    pub(crate) fn state(&self, out: &mut String) {
        for skill in self.alone.iter().chain(&self.after) {
            skill.state(out);
        }
        self.personal.state(out);
    }

    /// The first follow-up to an earlier answer, before anything else is read.
    pub(crate) fn resume(&mut self, m: &Heard) -> Option<Reply> {
        for skill in &mut self.after {
            if let Some(p) = skill.resume(m) {
                skill.given(&p);
                let reply = p.reply(&mut Reply::defer());
                self.heard.push(Proposal { given: true, ..p });
                return Some(reply);
            }
        }
        None
    }

    pub(crate) fn alone(&mut self, m: &Heard) -> Option<Reply> {
        for skill in &mut self.alone {
            if let Some(p) = skill.propose(m, &Reply::defer()) {
                skill.given(&p);
                let reply = p.reply(&mut Reply::defer());
                self.heard.push(Proposal { given: true, ..p });
                return Some(reply);
            }
        }
        None
    }

    /// Ask the rest in turn. `free` is false while the session waits for an
    /// answer of its own: they still read the message, but cannot reply.
    pub(crate) fn after(&mut self, m: &Heard, mut reply: Reply, free: bool) -> Reply {
        for at in 0..self.after.len() {
            let Some(mut p) = self.after[at].propose(m, &reply) else {
                continue;
            };
            if free && admits(&reply, &p) {
                if p.skill == "stories" && reply.kind == Kind::Answer {
                    // Overruled, so "why?" is about the story.
                    self.after.iter_mut().filter(|s| s.name() == "counting").for_each(|s| s.forget());
                }
                reply = p.reply(&mut reply);
                self.after[at].given(&p);
                // Only the last one is what the person reads.
                self.heard.iter_mut().for_each(|p| p.given = false);
                p.given = true;
            }
            self.heard.push(p);
        }
        reply
    }
}

#[cfg(test)]
mod tests {
    use super::*;

    fn offer(skill: &'static str, kind: Kind) -> Proposal {
        Proposal::new(skill, kind, "That's 7.".into(), Proof::Rate(None))
    }

    #[test]
    fn silence_gives_way_to_any_skill_and_a_note_only_to_some() {
        let (silent, noted) = (Reply::defer(), Reply::new(Kind::Observe, "Noted."));
        for skill in ["claims", "rates", "counting", "stories", "a new one"] {
            assert!(admits(&silent, &offer(skill, Kind::Observe)));
        }
        assert!(admits(&noted, &offer("rates", Kind::Clarify)));
        assert!(admits(&noted, &offer("counting", Kind::Answer)));
        assert!(!admits(&noted, &offer("counting", Kind::Clarify)));
        assert!(!admits(&noted, &offer("claims", Kind::Answer)));
        assert!(!admits(&noted, &offer("a new one", Kind::Answer)));
    }

    #[test]
    fn an_answer_is_not_replaced_by_a_skill_without_leave() {
        let answer = Reply::new(Kind::Answer, "That's 14.");
        for skill in ["claims", "rates", "counting", "a new one"] {
            assert!(!admits(&answer, &offer(skill, Kind::Answer)));
        }
        let claimed = Reply { tally: Some(Tally::default()), ..answer };
        assert!(admits(&claimed, &offer("rates", Kind::Answer)));
        assert!(!admits(&claimed, &offer("rates", Kind::Clarify)));
    }

    #[test]
    fn an_offer_made_only_to_compare_is_never_given() {
        let aside = Proposal { aside: true, ..offer("stories", Kind::Answer) };
        assert!(!admits(&Reply::defer(), &aside));
        assert!(aside.json().contains(r#""aside":true,"given":false"#));
    }

    #[test]
    fn every_skill_has_its_own_name() {
        let skills = Skills::default();
        let names: Vec<_> = skills.alone.iter().chain(&skills.after).map(|s| s.name()).collect();
        assert_eq!(names, ["exact", "laws", "proofs", "claims", "rates", "counting", "stories"]);
    }
}
