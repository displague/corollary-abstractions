//! Bounded, copied ABI for replaying one raw user transcript.
use crate::{
    adapters::Client, grammar::EWT_TRAIN_PIN, language::Resources, predicates::Predicates,
};
use std::{fs::File, io::Read, panic::catch_unwind, path::Path, sync::OnceLock};

const MAX_TURNS: usize = 12;
const TURN_BYTES: usize = 600 * 4;
const PATH_BYTES: usize = 8192;
const REPLY_BYTES: usize = 65536;
const INVALID: u64 = 1;
const UNAVAILABLE: u64 = 2;
const FAILED: u64 = 3;

static RESOURCES: OnceLock<(Resources, Predicates)> = OnceLock::new();

#[repr(C)]
pub struct CorpusPath {
    size: u64,
    bytes: [u8; PATH_BYTES],
}

#[repr(C)]
pub struct Transcript {
    count: u64,
    // One extra slot permits a reset request after a full transcript.
    sizes: [u64; MAX_TURNS + 1],
    bytes: [[u8; TURN_BYTES]; MAX_TURNS + 1],
}

#[repr(C)]
pub struct WireReply {
    status: u64,
    size: u64,
    bytes: [u8; REPLY_BYTES],
}

impl WireReply {
    fn new(status: u64, text: &str) -> Self {
        let mut result = Self {
            status,
            size: 0,
            bytes: [0; REPLY_BYTES],
        };
        if text.len() > REPLY_BYTES {
            result.status = FAILED;
        } else {
            result.size = text.len() as u64;
            result.bytes[..text.len()].copy_from_slice(text.as_bytes());
        }
        result
    }
}

fn load(path: CorpusPath) -> u64 {
    let Ok(size) = usize::try_from(path.size) else {
        return INVALID;
    };
    let Some(bytes) = path.bytes.get(..size) else {
        return INVALID;
    };
    let Ok(text) = std::str::from_utf8(bytes) else {
        return INVALID;
    };
    let Some((corpus_path, lexicon_path)) = text.split_once('\0') else {
        return INVALID;
    };
    let corpus_path = Path::new(corpus_path);
    if !corpus_path.is_absolute()
        || !Path::new(lexicon_path).is_absolute()
        || lexicon_path.contains('\0')
    {
        return INVALID;
    }
    if RESOURCES.get().is_some() {
        return 0;
    }
    // Bound the read before making an owned string or constructing indexes.
    let mut corpus = String::new();
    let Ok(file) = File::open(corpus_path) else {
        return UNAVAILABLE;
    };
    if file
        .take(EWT_TRAIN_PIN.bytes as u64 + 1)
        .read_to_string(&mut corpus)
        .is_err()
    {
        return UNAVAILABLE;
    }
    let Ok(resources) = Resources::from_pinned_conllu(EWT_TRAIN_PIN, &corpus) else {
        return UNAVAILABLE;
    };
    let Ok(predicates) = Predicates::load(Path::new(lexicon_path)) else {
        return UNAVAILABLE;
    };
    // Racing valid callers may construct equivalent resources. Keep one.
    let _ = RESOURCES.set((resources, predicates));
    0
}

/// The host additionally authenticates both resource pins with SHA-256.
// SAFETY: The prefixed exported symbol is unique. All data crosses by value.
#[unsafe(no_mangle)]
pub extern "C" fn corollary_session_init_v1(path: CorpusPath) -> u64 {
    catch_unwind(|| load(path)).unwrap_or(FAILED)
}

fn replay(transcript: Transcript, deliver: bool) -> WireReply {
    let Some((resources, predicates)) = RESOURCES.get() else {
        return WireReply::new(UNAVAILABLE, "Session resources unavailable");
    };
    let Ok(count) = usize::try_from(transcript.count) else {
        return WireReply::new(INVALID, "Invalid turn count");
    };
    if !(1..=MAX_TURNS + 1).contains(&count) {
        return WireReply::new(INVALID, "Invalid turn count");
    }
    let mut session = Client::new(resources, predicates);
    for i in 0..count {
        let Ok(size) = usize::try_from(transcript.sizes[i]) else {
            return WireReply::new(INVALID, "Invalid turn size");
        };
        let Some(bytes) = transcript.bytes[i].get(..size) else {
            return WireReply::new(INVALID, "Invalid turn size");
        };
        let Ok(raw) = std::str::from_utf8(bytes) else {
            return WireReply::new(INVALID, "Invalid UTF-8");
        };
        if raw.trim().is_empty() || raw.chars().count() > 600 || raw.chars().any(char::is_control) {
            return WireReply::new(INVALID, "Invalid turn");
        }
        match session.turn(raw) {
            // Only "reset" may come after the last turn that fits.
            Ok(turn) if i == MAX_TURNS && turn.reply().kind != crate::session::Kind::Reset => {
                return WireReply::new(INVALID, "The conversation limit is 12 turns. Start a new chat, or type reset if you are in chat.py.");
            }
            Ok(turn) if i + 1 == count => {
                let json = if deliver {
                    turn.json()
                } else {
                    turn.reply().json()
                };
                return WireReply::new(0, &json);
            }
            Ok(_) => {}
            Err(reason) => return WireReply::new(INVALID, reason),
        }
    }
    WireReply::new(INVALID, "Empty transcript")
}

// SAFETY: Unique prefixed symbol. Input and output have no borrowed pointers.
#[unsafe(no_mangle)]
pub extern "C" fn corollary_session_reply_v1(transcript: Transcript) -> WireReply {
    catch_unwind(|| replay(transcript, false))
        .unwrap_or_else(|_| WireReply::new(FAILED, "Session replay failed"))
}

/// Add the prompt decision and HTTP extension. The raw reply ABI stays available.
// SAFETY: Unique prefixed symbol. All data crosses by value.
#[unsafe(no_mangle)]
pub extern "C" fn corollary_session_delivery_v1(transcript: Transcript) -> WireReply {
    catch_unwind(|| replay(transcript, true))
        .unwrap_or_else(|_| WireReply::new(FAILED, "Session replay failed"))
}
