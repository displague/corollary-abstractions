//! Both APIs over a real socket (ADR 0251).
use corollary_executor::v1::{grammar::EWT_TRAIN_PIN as PIN, language::Resources, serve::Service, session::Predicates};
use std::{
    io::{Read, Write},
    net::{SocketAddr, TcpListener, TcpStream},
    path::Path,
    sync::Arc,
    thread,
};

fn start() -> SocketAddr {
    let root = Path::new(env!("CARGO_MANIFEST_DIR"));
    let text = std::fs::read_to_string(root.join("../..").join(PIN.source)).unwrap();
    let words = Predicates::load(&root.join("target/release/ordinary-senses-v9.tsv")).unwrap();
    let service = Arc::new(Service::new(Resources::from_pinned_conllu(PIN, &text).unwrap(), words));
    let listener = TcpListener::bind("127.0.0.1:0").unwrap();
    let at = listener.local_addr().unwrap();
    thread::spawn(move || service.run(&listener));
    at
}

fn ask(at: SocketAddr, head: &str, body: &str) -> String {
    let mut s = TcpStream::connect(at).unwrap();
    write!(s, "{head} HTTP/1.1\r\nHost: x\r\nConnection: close\r\nContent-Length: {}\r\n\r\n{body}", body.len()).unwrap();
    let mut out = String::new();
    s.read_to_string(&mut out).unwrap();
    out
}

#[test]
#[ignore = "needs the qualified word list"]
fn both_apis_say_what_the_session_says() {
    let at = start();
    let chat = |body: &str| ask(at, "POST /v1/chat/completions", body);
    let responses = |body: &str| ask(at, "POST /v1/responses", body);
    let turns = r#"[{"role":"system","content":"be brief"},{"role":"user","content":"What's 20% of 50?"},{"role":"assistant","content":"20% of 50 is 10."},{"role":"user","content":"times 3"}]"#;
    for said in [chat(&format!(r#"{{"model":"corollary/ordinary","messages":{turns}}}"#)), responses(&format!(r#"{{"model":"corollary/ordinary","input":{turns}}}"#))] {
        assert!(said.starts_with("HTTP/1.1 200") && said.contains("10 × 3 = 30.") && said.contains(r#""ignored":["system[0]"]"#), "{said}");
    }

    // A response can be carried on by its id.
    let first = responses(r#"{"model":"corollary/ordinary","input":"12*3"}"#);
    let id = first.split(r#""id":""#).nth(1).unwrap().split('"').next().unwrap();
    let next = responses(&format!(r#"{{"model":"corollary/ordinary","input":"times 2","previous_response_id":"{id}"}}"#));
    assert!(next.contains("36 × 2 = 72."), "{next}");

    // What Codex adds is not something the person said.
    let codex = responses(
        r#"{"model":"corollary/ordinary","stream":true,"input":[{"type":"message","role":"user","content":[{"type":"input_text","text":"<environment_context>I have 9 limes.</environment_context>"}]},{"type":"message","role":"user","content":[{"type":"input_text","text":"12*3"}]}]}"#,
    );
    let order = ["response.created", "output_item.added", "content_part.added", "output_text.delta", "output_text.done", "content_part.done", "output_item.done", "response.completed"];
    let places: Vec<_> = order.iter().map(|e| codex.find(&format!("event: {}{e}", if e.starts_with("response") { "" } else { "response." })).unwrap()).collect();
    assert!(places.is_sorted() && codex.ends_with("0\r\n\r\n") && codex.contains(r#""delta":"36""#), "{codex}");
    let stream = chat(r#"{"model":"corollary/ordinary","stream":true,"messages":[{"role":"user","content":"12*3"}]}"#);
    assert!(stream.contains(r#""content":"36""#) && stream.contains("data: [DONE]"), "{stream}");

    for (body, status, code) in [
        ("{", 400, "invalid_body"),
        (r#"{"model":"other","messages":[]}"#, 404, "model_not_found"),
        (r#"{"model":"corollary/ordinary","messages":[]}"#, 400, "missing_messages"),
        (r#"{"model":"corollary/ordinary","n":2,"messages":[{"role":"user","content":"hi"}]}"#, 400, "unsupported_n"),
        (r#"{"model":"corollary/ordinary","messages":[{"role":"user","content":"12*3"},{"role":"assistant","content":"37"},{"role":"user","content":"times 2"}]}"#, 409, "transcript_divergence"),
    ] {
        let said = chat(body);
        assert!(said.starts_with(&format!("HTTP/1.1 {status}")) && said.contains(code), "{body}: {said}");
    }
    let long = "a".repeat(2001);
    assert!(chat(&format!(r#"{{"model":"corollary/ordinary","messages":[{{"role":"user","content":"{long}"}}]}}"#)).starts_with("HTTP/1.1 400"));

    // A web page elsewhere may not use it through a browser.
    assert!(ask(at, "GET /v1/models HTTP/1.1\r\nOrigin: http://example.com\r\nX: ", "").starts_with("HTTP/1.1 403"));
    assert!(ask(at, "GET /v1/models", "").contains(r#""slug":"corollary/ordinary""#));
    assert!(ask(at, "GET /", "").starts_with("HTTP/1.1 404"));
}
