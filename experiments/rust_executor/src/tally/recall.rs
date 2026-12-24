//! Does a question that was not answered mention something that may have
//! changed the held amounts? "How many did I eat?" supposes that I ate some.
use super::*;

/// Another amount may exist beside the held ones.
const FURTHER: &[&str] = &[
    "more", "less", "fewer", "another", "other", "others", "else", "extra", "still", "instead",
];

impl Reader<'_> {
    fn verb_roots(&self, t: &Token) -> Vec<String> {
        let mut out = vec![t.key.clone()];
        out.extend(self.lex.forms.root(&t.key).map(String::from));
        out.extend(self.lex.forms.past(t, self.r).map(|(r, _, _)| r.to_owned()));
        out.extend(t.key.strip_suffix('s').map(String::from));
        out
    }

    /// Asking, counting, being, having, or an event already reported.
    fn familiar(&self, v: &Token, claims: &[Claim]) -> bool {
        let own = self.verb_roots(v);
        self.lex.copula(v).is_some()
            || self.lex.possession(v).is_some()
            || self.lex.speech(v).is_some()
            || self.lex.sense(v, &[ADDING, COUNTING, OPINION]).is_some()
            || claims
                .iter()
                .filter_map(|c| c.verb.as_ref())
                .any(|c| self.verb_roots(c).iter().any(|r| own.contains(r)))
    }

    /// The question names a further amount or an event nobody reported.
    pub(super) fn unsettles(&self, ts: &[Token], claims: &[Claim]) -> bool {
        let mut event = false;
        // "How many fewer on Sunday" compares amounts already held.
        let compared = |i: usize| {
            i > 1
                && self.r.cues.degrees.contains_key(&ts[i - 2].key)
                && self.lex.lexical(&ts[i - 1].key, QUANTITY).is_some()
                && (ts[i].key != "more" || ts.iter().any(|t| t.key == "than"))
        };
        for (i, t) in ts.iter().enumerate() {
            // "The three days" refers back.
            let back = i > 0 && self.r.cues.definite.contains_key(&ts[i - 1].key);
            if t.digit && !back
                || matches!(self.class(t), Some(Upos::Sconj)) && !self.referent(t)
                || self.lex.possible_revision(t)
                || FURTHER.contains(&t.key.as_str()) && !compared(i)
            {
                return true;
            }
            if self.class(t) == Some(Upos::Verb)
                || self.class(t) != Some(Upos::Aux) && self.lex.forms.past(t, self.r).is_some()
            {
                if !self.familiar(t, claims) {
                    return true;
                }
                event = true;
            }
            // "Did I do" repeats the reported event.
            event |= t.key == "do" && ts[..i].iter().any(|t| self.role(t, Role::PastAux));
        }
        // "Did they fall off": the tagger took the verb for a noun.
        !event && ts.iter().any(|t| self.role(t, Role::PastAux))
    }
}
