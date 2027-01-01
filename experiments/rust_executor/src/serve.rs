//! Both OpenAI-style APIs over the one session, on this computer only
//! (ADR 0251). Each request replays its own chat; nothing is kept but the
//! transcripts that `previous_response_id` names.
use crate::{
    adapters::Client,
    json::{Json, quoted},
    language::Resources,
    session::{MAX_TURNS, Predicates},
};
use std::{
    collections::VecDeque,
    hash::{DefaultHasher, Hash, Hasher},
    io::{self, BufRead, BufReader, Read, Write},
    net::{TcpListener, TcpStream},
    sync::{Arc, Mutex},
    thread,
    time::{Duration, SystemTime, UNIX_EPOCH},
};

pub const MODEL: &str = "corollary/ordinary";
const ABOUT: &str = "local Rust conversation reasoning with conditional answers, clarification and explicit deferral when evidence is insufficient";
const MAX_BODY: usize = 10 * 1024 * 1024;
const MAX_HEAD: u64 = 64 * 1024;
/// What one message may hold. The session enforces the number of turns.
pub const MAX_CHARS: usize = crate::session::MAX_CHARS;
const KEPT: usize = 256;
const KEPT_OPEN: usize = 64;

/// What Codex CLI puts in user messages of its own. Nobody typed these.
const HOST_CONTEXT: &[(&str, &str)] = &[
    ("# AGENTS.md instructions for ", "</INSTRUCTIONS>"),
    ("<environment_context>", "</environment_context>"),
    ("<turn_aborted>", "</turn_aborted>"),
];

pub struct Service {
    resources: &'static Resources,
    lexicon: &'static Predicates,
    made: u64,
    /// Chats that may go on, newest last, so that a long one is not replayed.
    open: Mutex<VecDeque<Open>>,
    /// (response id, its whole chat), oldest first.
    past: Mutex<VecDeque<(String, Vec<Message>)>>,
    /// For ids. They only have to differ.
    count: Mutex<u64>,
}

type Message = (String, String);

struct Open {
    /// Everything up to the last reply.
    messages: Vec<Message>,
    client: Client<'static>,
    last: Option<Turn>,
}

struct Refused {
    status: u16,
    message: String,
    code: &'static str,
    param: Option<&'static str>,
}

fn refused<T>(status: u16, code: &'static str, param: Option<&'static str>, message: impl Into<String>) -> Result<T, Refused> {
    Err(Refused { status, message: message.into(), code, param })
}

struct Request {
    messages: Vec<Message>,
    ignored: Vec<String>,
    stream: bool,
}

#[derive(Clone)]
struct Turn {
    text: String,
    extension: String,
}

fn now() -> u64 {
    SystemTime::now().duration_since(UNIX_EPOCH).map_or(0, |d| d.as_secs())
}

/// One line of chat, as the session takes it.
pub fn said(raw: &str) -> Result<String, String> {
    let text: String = raw.chars().map(|c| if c.is_control() { ' ' } else { c }).collect();
    if text.trim().is_empty() {
        return Err("a message needs some text".into());
    }
    if text.chars().count() > MAX_CHARS {
        return Err(format!("a message may have at most {MAX_CHARS} characters"));
    }
    Ok(text)
}

impl Service {
    pub fn new(resources: Resources, lexicon: Predicates) -> Self {
        // It lasts as long as the program, and so do the chats that use it.
        let (resources, lexicon) = (Box::leak(Box::new(resources)), Box::leak(Box::new(lexicon)));
        Self { resources, lexicon, open: Mutex::default(), made: now(), past: Mutex::default(), count: Mutex::new(0) }
    }

    pub fn client(&self) -> Client<'static> {
        Client::new(self.resources, self.lexicon)
    }

    /// Answer until the program ends.
    pub fn run(self: Arc<Self>, listener: &TcpListener) -> io::Result<()> {
        for stream in listener.incoming() {
            let Ok(stream) = stream else { continue };
            let service = Arc::clone(&self);
            thread::spawn(move || {
                // A client that hangs up is not a fault of the server.
                let _ = service.connection(stream);
            });
        }
        Ok(())
    }

    fn id(&self, kind: &str) -> String {
        let mut n = self.count.lock().unwrap_or_else(|e| e.into_inner());
        *n += 1;
        let mut h = DefaultHasher::new();
        (self.made, *n, SystemTime::now()).hash(&mut h);
        format!("{kind}{:016x}{:08x}", h.finish(), *n)
    }

    fn connection(&self, stream: TcpStream) -> io::Result<()> {
        stream.set_read_timeout(Some(Duration::from_secs(120)))?;
        stream.set_nodelay(true)?;
        let mut out = stream.try_clone()?;
        let mut input = BufReader::new(stream);
        loop {
            let mut head = (&mut input).take(MAX_HEAD);
            let mut first = String::new();
            if head.read_line(&mut first)? == 0 {
                return Ok(());
            }
            let mut words = first.split_whitespace();
            let (method, path) = (words.next().unwrap_or("").to_owned(), words.next().unwrap_or("").to_owned());
            let (mut length, mut close, mut foreign, mut wait, mut ended) = (Some(0usize), first.contains("HTTP/1.0"), false, false, false);
            loop {
                let mut line = String::new();
                if head.read_line(&mut line)? == 0 {
                    break;
                }
                let line = line.trim_end();
                if line.is_empty() {
                    ended = true;
                    break;
                }
                let Some((name, value)) = line.split_once(':') else { continue };
                let value = value.trim();
                match name.to_ascii_lowercase().as_str() {
                    "content-length" => length = value.parse().ok(),
                    "transfer-encoding" => length = None,
                    "connection" => close |= value.eq_ignore_ascii_case("close"),
                    "expect" => wait = value.eq_ignore_ascii_case("100-continue"),
                    // A web page elsewhere must not read answers through a
                    // browser on this computer.
                    "origin" => foreign = !local(value),
                    _ => {}
                }
            }
            if !ended {
                let e = refused::<()>(400, "invalid_body", None, "the request headers are too long or cut short");
                return reply_error(&mut out, e.err(), true);
            }
            let Some(length) = length.filter(|&n| n <= MAX_BODY) else {
                let e = refused::<()>(400, "invalid_body", None, format!("send Content-Length, at most {MAX_BODY} bytes"));
                return reply_error(&mut out, e.err(), true);
            };
            if wait {
                out.write_all(b"HTTP/1.1 100 Continue\r\n\r\n")?;
            }
            let mut body = vec![0; length];
            input.read_exact(&mut body)?;
            if foreign {
                let e = refused::<()>(403, "foreign_origin", None, "this server answers programs on this computer only");
                return reply_error(&mut out, e.err(), true);
            }
            self.route(&mut out, &method, &path, &body, close)?;
            if close {
                return Ok(());
            }
        }
    }

    fn route(&self, out: &mut TcpStream, method: &str, path: &str, body: &[u8], close: bool) -> io::Result<()> {
        let path = path.split('?').next().unwrap_or("").trim_end_matches('/');
        let done = match (method, path) {
            ("GET", "/v1/models") => Ok((self.models(), None)),
            ("GET", "/v1/capabilities") => Ok((self.capabilities(), None)),
            ("POST", "/v1/chat/completions") => self.chat(body),
            ("POST", "/v1/responses") => self.responses(body),
            _ => refused(404, "not_found", None, format!("unknown path {path:?}; this server serves /v1/chat/completions, /v1/responses, /v1/models and /v1/capabilities")),
        };
        match done {
            Ok((_, Some(events))) => {
                out.write_all(b"HTTP/1.1 200 OK\r\nContent-Type: text/event-stream; charset=utf-8\r\nCache-Control: no-cache\r\nTransfer-Encoding: chunked\r\n\r\n")?;
                for event in events {
                    write!(out, "{:X}\r\n{event}\r\n", event.len())?;
                }
                out.write_all(b"0\r\n\r\n")?;
                out.flush()
            }
            Ok((text, None)) => reply(out, 200, &text, close),
            Err(e) => reply_error(out, Some(e), close),
        }
    }

    fn body(body: &[u8]) -> Result<Json, Refused> {
        let text = std::str::from_utf8(body).map_err(|e| e.to_string());
        match text.and_then(Json::read) {
            Ok(v @ Json::Map(_)) => Ok(v),
            Ok(_) => refused(400, "invalid_body", None, "request body must be a JSON object"),
            Err(e) => refused(400, "invalid_body", None, format!("malformed JSON body: {e}")),
        }
    }

    fn check(body: &Json) -> Result<(), Refused> {
        match body.get("model").and_then(Json::text) {
            Some(MODEL) => {}
            Some(other) => return refused(404, "model_not_found", Some("model"), format!("model {other:?} does not exist; this server serves {MODEL:?}")),
            None => return refused(400, "missing_model", Some("model"), "'model' is required and must be a string"),
        }
        match body.get("n") {
            None | Some(Json::Null) => Ok(()),
            Some(Json::Number(n)) if n == "1" => Ok(()),
            _ => refused(400, "unsupported_n", Some("n"), "n must be 1: nothing here is sampled, so there is nothing to sample twice"),
        }
    }

    fn request(body: &Json, messages: Vec<Message>) -> Result<Request, Refused> {
        if !messages.iter().any(|m| m.0 == "user") {
            return refused(400, "missing_user_turn", Some("messages"), "no user turn: there is nothing to answer");
        }
        let mut ignored: Vec<String> = messages.iter().enumerate().filter(|(_, m)| !matches!(m.0.as_str(), "user" | "assistant")).map(|(i, m)| format!("{}[{i}]", m.0)).collect();
        if let Json::Map(m) = body {
            let mut keys: Vec<&str> = m.iter().map(|(k, _)| k.as_str()).filter(|k| !matches!(*k, "model" | "messages" | "input" | "previous_response_id" | "stream" | "stream_options" | "n")).collect();
            keys.sort_unstable();
            keys.dedup();
            ignored.extend(keys.into_iter().map(str::to_owned));
        }
        Ok(Request { messages, ignored, stream: body.get("stream") == Some(&Json::Bool(true)) })
    }

    /// Replay the chat. An assistant turn that this session would not have
    /// said cannot be carried on from.
    fn serve(&self, request: &Request) -> Result<Turn, Refused> {
        let known = {
            let mut open = self.open.lock().unwrap_or_else(|e| e.into_inner());
            let fits = |o: &Open| request.messages.len() > o.messages.len() && request.messages.starts_with(&o.messages);
            (0..open.len()).filter(|&i| fits(&open[i])).max_by_key(|&i| open[i].messages.len()).and_then(|i| open.remove(i))
        };
        let (done, mut client, mut last) = known.map_or_else(|| (0, self.client(), None), |o| (o.messages.len(), o.client, o.last));
        for (role, content) in &request.messages[done..] {
            if role == "user" {
                let done = said(content).and_then(|t| client.turn(&t).map_err(str::to_owned));
                match done {
                    Ok(d) => last = Some(Turn { text: d.reply().text.clone(), extension: d.http_extension() }),
                    Err(e) => return refused(400, "invalid_message", Some("messages"), e),
                }
            } else if role == "assistant" {
                let same = |a: &str, b: &str| a.split_whitespace().eq(b.split_whitespace());
                if !last.as_ref().is_some_and(|t| same(&t.text, content)) {
                    return refused(409, "transcript_divergence", Some("messages"), "assistant transcript diverges from the replayed session: this server replays your user turns, so a claimed turn that it did not produce cannot be continued");
                }
            }
        }
        {
            let mut open = self.open.lock().unwrap_or_else(|e| e.into_inner());
            if open.len() >= KEPT_OPEN {
                open.pop_front();
            }
            open.push_back(Open { messages: request.messages.clone(), client, last: last.clone() });
        }
        let Some(mut turn) = last else { return refused(400, "missing_user_turn", Some("messages"), "no user turn") };
        let mut h = DefaultHasher::new();
        request.messages.hash(&mut h);
        let ignored: Vec<_> = request.ignored.iter().map(|i| quoted(i)).collect();
        turn.extension.pop();
        turn.extension.push_str(&format!(r#","ignored":[{}],"session":{{"profile_session_id":"{:016x}"}}}}"#, ignored.join(","), h.finish()));
        Ok(turn)
    }

    fn chat(&self, body: &[u8]) -> Result<(String, Option<Vec<String>>), Refused> {
        let body = Self::body(body)?;
        Self::check(&body)?;
        let Some(list) = body.get("messages").and_then(Json::list).filter(|l| !l.is_empty()) else {
            return refused(400, "missing_messages", Some("messages"), "'messages' must be a non-empty array");
        };
        let mut messages = vec![];
        for (i, m) in list.iter().enumerate() {
            let Some(role) = m.get("role").and_then(Json::text) else {
                return refused(400, "invalid_message", Some("messages"), format!("messages[{i}].role must be a string"));
            };
            if role == "tool" {
                return refused(400, "invalid_message", Some("messages"), format!("messages[{i}] is a tool result, and {MODEL} asks for none"));
            }
            let content = match m.get("content") {
                Some(Json::Text(t)) => t.clone(),
                Some(Json::List(parts)) => text_parts(parts, &["text"]).ok_or(()).or_else(|()| refused(400, "invalid_message", Some("messages"), format!("messages[{i}].content may hold text only")))?,
                _ => return refused(400, "invalid_message", Some("messages"), format!("messages[{i}].content must be text")),
            };
            messages.push((role.to_owned(), content));
        }
        let request = Self::request(&body, messages)?;
        let turn = self.serve(&request)?;
        let (id, made, text) = (self.id("chatcmpl-"), now(), quoted(&turn.text));
        if !request.stream {
            return Ok((
                format!(r#"{{"id":"{id}","object":"chat.completion","created":{made},"model":"{MODEL}","choices":[{{"index":0,"message":{{"role":"assistant","content":{text}}},"finish_reason":"stop"}}],"x_corollary":{}}}"#, turn.extension),
                None,
            ));
        }
        let chunk = |choice: &str, more: &str| format!("data: {{\"id\":\"{id}\",\"object\":\"chat.completion.chunk\",\"created\":{made},\"model\":\"{MODEL}\",\"choices\":[{{\"index\":0,{choice}}}]{more}}}\n\n");
        let mut events = vec![];
        for (i, line) in turn.text.split('\n').enumerate() {
            let delta = if i == 0 { format!(r#"{{"role":"assistant","content":{}}}"#, quoted(line)) } else { format!(r#"{{"content":{}}}"#, quoted(&format!("\n{line}"))) };
            events.push(chunk(&format!(r#""delta":{delta},"finish_reason":null"#), ""));
        }
        events.push(chunk(r#""delta":{},"finish_reason":"stop""#, &format!(r#","x_corollary":{}"#, turn.extension)));
        events.push("data: [DONE]\n\n".into());
        Ok((String::new(), Some(events)))
    }

    fn responses(&self, body: &[u8]) -> Result<(String, Option<Vec<String>>), Refused> {
        let body = Self::body(body)?;
        Self::check(&body)?;
        let mut messages = match body.get("previous_response_id") {
            None | Some(Json::Null) => vec![],
            Some(Json::Text(id)) if !id.is_empty() => {
                let past = self.past.lock().unwrap_or_else(|e| e.into_inner());
                match past.iter().find(|(p, _)| p == id) {
                    Some((_, m)) => m.clone(),
                    None => return refused(404, "previous_response_not_found", Some("previous_response_id"), format!("previous response {id:?} is not available in this process")),
                }
            }
            _ => return refused(400, "invalid_previous_response_id", Some("previous_response_id"), "'previous_response_id' must be a non-empty string"),
        };
        let prior = messages.len();
        match body.get("input") {
            Some(Json::Text(t)) => messages.push(("user".into(), t.clone())),
            Some(Json::List(items)) if !items.is_empty() => {
                for (i, item) in items.iter().enumerate() {
                    let kind = item.get("type").map_or(Some("message"), Json::text);
                    let (Some("message"), Some(role)) = (kind, item.get("role").and_then(Json::text)) else {
                        return refused(400, "invalid_input_item", Some("input"), format!("input[{i}] must be a message with a role; this server takes no tool, reasoning or picture items"));
                    };
                    let mut role = role.to_owned();
                    let content = match item.get("content") {
                        Some(Json::Text(t)) => Some(t.clone()),
                        Some(Json::List(parts)) if !parts.is_empty() => {
                            let typed: Vec<Json> = parts.iter().filter(|p| role != "user" || !p.get("text").and_then(Json::text).is_some_and(added)).cloned().collect();
                            if typed.is_empty() {
                                role = "developer".into();
                                text_parts(parts, &["input_text", "output_text"])
                            } else {
                                text_parts(&typed, &["input_text", "output_text"])
                            }
                        }
                        _ => None,
                    };
                    let Some(content) = content else {
                        return refused(400, "invalid_input_item", Some("input"), format!("input[{i}].content must be text or a list of text parts"));
                    };
                    messages.push((role, content));
                }
            }
            _ => return refused(400, "missing_input", Some("input"), "'input' must be a string or a non-empty array of message items"),
        }
        if !messages[prior..].iter().any(|(r, c)| r == "user" && !c.is_empty()) {
            return refused(400, "missing_user_text", Some("input"), "the input must add new text from the user");
        }
        let request = Self::request(&body, messages)?;
        let turn = self.serve(&request)?;
        let (id, item, made, text) = (self.id("resp_"), self.id("msg_"), now(), quoted(&turn.text));
        {
            let mut messages = request.messages;
            while messages.last().is_some_and(|m| m.0 != "user") {
                messages.pop();
            }
            messages.push(("assistant".into(), turn.text.clone()));
            let mut past = self.past.lock().unwrap_or_else(|e| e.into_inner());
            past.push_back((id.clone(), messages));
            while past.len() > KEPT {
                past.pop_front();
            }
        }
        let part = |text: &str| format!(r#"{{"type":"output_text","text":{text},"annotations":[],"logprobs":[]}}"#);
        let full = part(&text);
        let message = |status: &str, content: &str| format!(r#"{{"id":"{item}","type":"message","status":"{status}","role":"assistant","content":[{content}]}}"#);
        let whole = |status: &str, output: &str| {
            format!(
                r#"{{"id":"{id}","object":"response","created_at":{made},"status":"{status}","error":null,"incomplete_details":null,"model":"{MODEL}","output":[{output}],"parallel_tool_calls":false,"tool_choice":"auto","tools":[],"x_corollary":{}}}"#,
                turn.extension
            )
        };
        let (finished, done) = (message("completed", &full), whole("completed", &message("completed", &full)));
        if !request.stream {
            return Ok((done, None));
        }
        let at = format!(r#""output_index":0,"content_index":0"#);
        let events = [
            ("response.created", format!(r#""response":{}"#, whole("in_progress", ""))),
            ("response.output_item.added", format!(r#""output_index":0,"item":{}"#, message("in_progress", ""))),
            ("response.content_part.added", format!(r#"{at},"part":{}"#, part("\"\""))),
            ("response.output_text.delta", format!(r#"{at},"item_id":"{item}","delta":{text},"logprobs":[]"#)),
            ("response.output_text.done", format!(r#"{at},"item_id":"{item}","text":{text},"logprobs":[]"#)),
            ("response.content_part.done", format!(r#"{at},"part":{full}"#)),
            ("response.output_item.done", format!(r#""output_index":0,"item":{finished}"#)),
            ("response.completed", format!(r#""response":{done}"#)),
        ];
        let events = events.iter().enumerate().map(|(n, (name, rest))| format!("event: {name}\ndata: {{\"type\":\"{name}\",\"sequence_number\":{n},{rest}}}\n\n")).collect();
        Ok((String::new(), Some(events)))
    }

    fn models(&self) -> String {
        // The second list is what Codex CLI reads.
        format!(
            concat!(
                r#"{{"object":"list","data":[{{"id":"{m}","object":"model","created":{made},"owned_by":"corollary","description":"{about}"}}],"#,
                r#""models":[{{"slug":"{m}","display_name":"{m}","description":"{about}","default_reasoning_level":"medium","#,
                r#""supported_reasoning_levels":[{{"effort":"medium","description":"Reasoning effort changes nothing here"}}],"#,
                r#""shell_type":"disabled","visibility":"list","supported_in_api":true,"priority":1,"#,
                r#""model_messages":{{"instructions_template":"","instructions_variables":null}},"#,
                r#""include_skills_usage_instructions":false,"include_plugin_usage_instructions":false,"include_apps_usage_instructions":false,"#,
                r#""support_verbosity":false,"truncation_policy":{{"mode":"tokens","limit":10000}},"supports_parallel_tool_calls":false,"#,
                r#""context_window":1000000,"experimental_supported_tools":[],"input_modalities":["text"]}}]}}"#
            ),
            m = MODEL,
            made = self.made,
            about = ABOUT,
        )
    }

    fn capabilities(&self) -> String {
        let works: Vec<_> = self.works().into_iter().map(|(what, on)| format!(r#"{{"what":{},"on":{on}}}"#, quoted(&what))).collect();
        format!(r#"{{"schema":"corollary.capabilities/3","profiles":{{"{MODEL}":{{"description":"{ABOUT}","max_turns":{MAX_TURNS},"max_chars":{MAX_CHARS},"works":[{}]}}}}}}"#, works.join(","))
    }

    /// What works here. Each was just tried.
    pub fn works(&self) -> Vec<(String, bool)> {
        let last = |turns: &[&str]| {
            let mut c = self.client();
            turns.iter().filter_map(|t| c.turn(t).ok().map(|d| (d.reply().text.clone(), d.http_extension()))).last().unwrap_or_default()
        };
        let mut out: Vec<(String, bool)> = [
            ("amounts you tell it", &["I have 9 lemons and 4 limes.", "How many lemons do I have?"][..], "9"),
            ("everyday maths, and carrying a result on", &["What's 20% of 50?", "times 3"], "30"),
            ("rates", &["I wash 14 windows an hour. How many in 3 hours?"], "42"),
            ("word problems (trained readers)", &["I have 3 boxes with 12 eggs each. How many eggs do I have?"], "36"),
            ("the library of formulas and laws", &["What is density?"], "volume"),
            ("names, tastes and greetings", &["My name is Sam.", "What's my name?"], "Sam"),
            ("facts about the world", &["Who wrote Pride and Prejudice?"], "Austen"),
            ("talk, roles, and what words mean", &["What does \"lucid\" mean?"], "ucid:"),
        ]
        .iter()
        .map(|(what, turns, want)| {
            let on = last(turns).0.contains(want);
            let how = match *what {
                w if on => w.to_owned(),
                w if w.starts_with("the library") => format!("{w} (COROLLARY_LIBRARY=off is set)"),
                w if w.starts_with("talk") || w.starts_with("facts") => format!("{w} (run \"corollary setup\" once)"),
                w if w.starts_with("names") => format!("{w} (COROLLARY_NAMES=off is set)"),
                w => w.to_owned(),
            };
            (how, on)
        })
        .collect();
        let proof = last(&["Prove that p or not p"]).1;
        out.push(match proof.split(r#""lean":""#).nth(1).and_then(|p| p.split('"').next()) {
            Some(version) => (format!("proofs, checked by Lean {version}"), true),
            None => ("proofs: Lean is not installed here. Counterexamples still work".into(), false),
        });
        out
    }
}

fn local(origin: &str) -> bool {
    let host = origin.split("://").nth(1).unwrap_or("").split('/').next().unwrap_or("");
    let host = host.rsplit_once(':').filter(|(_, p)| p.chars().all(|c| c.is_ascii_digit())).map_or(host, |(h, _)| h);
    matches!(host, "localhost" | "127.0.0.1" | "[::1]")
}

fn added(text: &str) -> bool {
    HOST_CONTEXT.iter().any(|(start, end)| text.starts_with(start) && text.trim_end().ends_with(end))
}

fn text_parts(parts: &[Json], kinds: &[&str]) -> Option<String> {
    parts.iter().map(|p| p.get("text").and_then(Json::text).filter(|_| p.get("type").and_then(Json::text).is_some_and(|k| kinds.contains(&k)))).collect()
}

fn reply(out: &mut TcpStream, status: u16, body: &str, close: bool) -> io::Result<()> {
    let reason = match status {
        200 => "OK",
        400 => "Bad Request",
        403 => "Forbidden",
        404 => "Not Found",
        _ => "Conflict",
    };
    let end = if close { "Connection: close\r\n" } else { "" };
    out.write_all(format!("HTTP/1.1 {status} {reason}\r\nContent-Type: application/json; charset=utf-8\r\nContent-Length: {}\r\n{end}\r\n{body}", body.len()).as_bytes())?;
    out.flush()
}

fn reply_error(out: &mut TcpStream, e: Option<Refused>, close: bool) -> io::Result<()> {
    let Some(e) = e else { return Ok(()) };
    let param = e.param.map_or("null".into(), quoted);
    reply(out, e.status, &format!(r#"{{"error":{{"message":{},"type":"invalid_request_error","param":{param},"code":"{}"}}}}"#, quoted(&e.message), e.code), close)
}
