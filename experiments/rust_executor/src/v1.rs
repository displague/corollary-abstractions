//! Versioned Rust interface for conditional decisions. No process, protocol,
//! model loading or permission to write session facts is implicit in this API.
//! This surface does not change the version of the separate C ABI.

/// Compare alternatives with shared lineage and explicit evidence checks.
pub mod adjudication {
    pub use crate::adjudication::*;
}
/// Attainable bounds and exact unions for two reported sets.
pub mod cardinality {
    pub use crate::cardinality::{Union, bounds, with_overlap};
}
/// Positive exact ratios and authority-checked single-slot transitions.
pub mod conditional {
    pub use crate::conditional::*;
}
/// Conversions with explicit unit and owner witnesses.
pub mod conversion {
    pub use crate::conversion::*;
}
/// Proposal extraction. Span offsets count Unicode scalars, never UTF-8 bytes.
pub mod relation_inputs {
    pub use crate::relation_inputs::*;
}

/// Bounded two-owner explanations under a proposed interpretation.
pub mod lessons {
    use crate::lesson_reasoning as kernel;
    use crate::relation_inputs::{Gap, Scene, propose};
    pub use kernel::{Answer, Assignment, Pool, Relation, Review, after_review};

    /// Keep the immutable evidence and derived plans together. Callers can
    /// inspect but cannot replace the links, alter a plan, or run it against
    /// a different history without building a new preparation.
    pub struct Prepared<'a> {
        scene: Scene,
        turns: &'a [&'a str],
        pool: Pool,
    }

    impl<'a> Prepared<'a> {
        /// Apply the same extractor used by the unassisted lesson worker.
        pub fn parse(turns: &'a [&'a str]) -> Result<Self, Gap> {
            Self::new(&propose(turns)?, turns).ok_or(Gap::Unsupported)
        }

        /// Use a scene from an external proposer. The caller owns its semantic
        /// interpretation. Validation of spans alone cannot establish truth.
        pub fn new(scene: &Scene, turns: &'a [&'a str]) -> Option<Self> {
            let valid =
                |s: crate::relation_inputs::Span| s.text(turns).is_some_and(|x| !x.is_empty());
            if ![
                scene.target,
                scene.answer_unit,
                scene.unit,
                scene.divisor,
                scene.output,
                scene.source,
            ]
            .into_iter()
            .chain(scene.measured_units)
            .all(valid)
            {
                return None;
            }
            Some(Self {
                scene: scene.clone(),
                turns,
                pool: kernel::prepare(scene, turns)?,
            })
        }

        pub fn scene(&self) -> &Scene {
            &self.scene
        }
        pub fn proposals(&self) -> &Pool {
            &self.pool
        }
        pub fn answer(&self, requests: usize) -> Review {
            kernel::answer(&self.scene, self.turns, &self.pool, requests)
        }
        pub fn ordered(&self) -> Review {
            kernel::ordered(&self.scene, self.turns, &self.pool)
        }
    }
}

/// Resume a source dispute under explicitly supplied scope evidence.
pub mod reports {
    pub use crate::reports::*;
}

/// Experimental three-way text probe. Never supplies verified scope.
pub mod source_scope {
    pub use crate::source_scope::*;
}

/// Evidence lookup and competing interpretations of two opposed reports.
pub mod agenda {
    pub use crate::agenda::*;
}

/// Return a candidate source and its exact scalar edit distance.
pub mod retrieval {
    pub use crate::retrieval::nearest;
}

/// Pinned observations about word usage, separate from an asserted meaning.
pub mod grammar {
    pub use crate::grammar::*;
}
/// Lexical proposals and document-level evidence for forms seen together.
pub mod unit_lexicon {
    pub use crate::unit_lexicon::*;
}
/// Frozen adjacent-word proposals from one shared grammatical evidence source.
pub mod unit_edges {
    pub use crate::unit_edges::{EdgeReader, study};
}
/// Low-level corpus cue counts. Use language::Resources to check input identity.
pub mod scope_cues {
    pub use crate::scope_cues::Cues;
}
/// Ordered lexical occurrences and contextual evidence.
pub mod language {
    pub use crate::language::*;
}

/// Verify only the independently grounded claims required by a projection.
pub mod claims {
    pub use crate::local_claims::*;
}

/// One bounded conversation over user turns.
pub mod session {
    pub use crate::distributed::BindingLink;
    pub use crate::grounding::{BindingSpans, Grounding};
    pub use crate::session::*;
}

/// Ordinary prompt selection and OpenAI-compatible response extension.
pub mod adapters {
    pub use crate::adapters::{Client, Delivery, Prompt};
}
/// Make the files that talk needs, once.
pub mod setup {
    pub use crate::setup::{done, run};
    pub use crate::store::made;
}
/// Both OpenAI-style APIs on this computer.
pub mod serve {
    pub use crate::serve::{MAX_CHARS, MODEL, Service, said};
}
