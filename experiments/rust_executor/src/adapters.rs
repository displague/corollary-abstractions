//! Delivery decisions for the interactive prompt and the ordinary HTTP profile.
//! Both depend on the same successful session step. No I/O or legacy engine
//! is needed to decide whether that engine may receive this turn.
use crate::language::Resources;
use crate::session::{Kind, Predicates, Reply, Session};

#[derive(Debug, Clone, Copy, PartialEq, Eq)]
pub enum Prompt {
    Native,
    Legacy,
    ResetBoth,
}

pub struct Delivery {
    reply: Reply,
    prompt: Prompt,
}

impl Delivery {
    pub fn reply(&self) -> &Reply {
        &self.reply
    }
    pub fn prompt(&self) -> Prompt {
        self.prompt
    }

    /// An HTTP request for the ordinary profile can never invoke a historical
    /// engine. The prompt dispatch is intentionally absent from this view.
    pub fn http_status(&self) -> &'static str {
        match self.reply.kind {
            Kind::Answer => "conditional",
            Kind::Observe | Kind::Clarify => "waiting",
            Kind::Defer => "refused",
            Kind::Reset => "canceled",
        }
    }

    pub fn http_extension(&self) -> String {
        format!(
            concat!(
                r#"{{"schema":"corollary.chat/2","profile":"corollary/ordinary","#,
                r#""route":"ordinary_native","status":"{}","detail":"{}","#,
                r#""receipt":{{}},"reasoning":{}}}"#
            ),
            self.http_status(),
            self.reply.kind.name(),
            self.reply.reasoning_json()
        )
    }

    pub(crate) fn json(&self) -> String {
        let action = match self.prompt {
            Prompt::Legacy => "legacy",
            Prompt::ResetBoth => "reset",
            Prompt::Native => "native",
        };
        format!(
            r#"{{"prompt":"{}","text":{},"http":{}}}"#,
            action,
            self.reply.quoted_text(),
            self.http_extension()
        )
    }
}

pub struct Client<'a> {
    session: Session<'a>,
    engaged: bool,
}

impl<'a> Client<'a> {
    pub fn new(resources: &'a Resources, lexicon: &'a Predicates) -> Self {
        Self {
            session: Session::new(resources, lexicon),
            engaged: false,
        }
    }

    pub fn turn(&mut self, raw: &str) -> Result<Delivery, &'static str> {
        let reply = self.session.reply(raw)?;
        let prompt = match reply.kind {
            Kind::Reset => {
                self.engaged = false;
                Prompt::ResetBoth
            }
            Kind::Defer if !self.engaged => Prompt::Legacy,
            // Exact calculation leaves the preceding conversation available.
            Kind::Answer if reply.expression.is_some() => Prompt::Native,
            _ => {
                self.engaged = true;
                Prompt::Native
            }
        };
        Ok(Delivery { reply, prompt })
    }
}
