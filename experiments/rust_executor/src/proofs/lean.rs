//! One pinned Lean, started directly. `elan` is never asked, as it may download.
use std::{
    collections::BTreeMap,
    env,
    io::{Read, Write},
    path::PathBuf,
    process::{Command, Stdio},
    sync::{LazyLock, Mutex},
    thread,
    time::{Duration, Instant},
};

const VERSION: &str = "4.33.0";
const LIMIT: Duration = Duration::from_secs(8);
/// What ordinary mathematics in Lean rests on. Nothing else may be assumed.
const AXIOMS: [&str; 3] = ["propext", "Classical.choice", "Quot.sound"];

static LEAN: LazyLock<Option<PathBuf>> = LazyLock::new(|| {
    let name = if cfg!(windows) { "lean.exe" } else { "lean" };
    let path = env::var_os("COROLLARY_LEAN").map(PathBuf::from).or_else(|| {
        let home = env::var_os("ELAN_HOME").map(PathBuf::from).or_else(|| {
            Some(PathBuf::from(env::var_os(if cfg!(windows) { "USERPROFILE" } else { "HOME" })?).join(".elan"))
        })?;
        Some(home.join("toolchains").join(format!("leanprover--lean4---v{VERSION}")).join("bin").join(name))
    })?;
    path.is_file().then_some(path)
});

/// The same claim is asked once per process: every request replays the chat.
static KNOWN: LazyLock<Mutex<BTreeMap<String, bool>>> = LazyLock::new(Default::default);

pub(super) fn version() -> Option<&'static str> {
    LEAN.as_ref().map(|_| VERSION)
}

/// Whether Lean accepts the theorem `t`. None without Lean.
pub(super) fn accepts(code: &str) -> Option<bool> {
    let lean = LEAN.as_ref()?;
    if let Some(&known) = KNOWN.lock().ok()?.get(code) {
        return Some(known);
    }
    let accepted = run(lean, code)?;
    let mut known = KNOWN.lock().ok()?;
    if known.len() > 500 {
        known.clear();
    }
    known.insert(code.to_owned(), accepted);
    Some(accepted)
}

fn run(lean: &PathBuf, code: &str) -> Option<bool> {
    let mut command = Command::new(lean);
    command.args(["--stdin", "-DmaxHeartbeats=400000"]).env_remove("LEAN_PATH").env_remove("LEAN_SYSROOT");
    command.stdin(Stdio::piped()).stdout(Stdio::piped()).stderr(Stdio::null());
    #[cfg(windows)]
    std::os::windows::process::CommandExt::creation_flags(&mut command, 0x0800_0000); // No window.
    let mut child = command.spawn().ok()?;
    let mut input = child.stdin.take()?;
    let _ = input.write_all(format!("{code}\n#print axioms t\n").as_bytes());
    drop(input);
    let mut output = child.stdout.take()?;
    let reader = thread::spawn(move || {
        let mut text = String::new();
        let _ = output.read_to_string(&mut text);
        text
    });
    let start = Instant::now();
    let status = loop {
        match child.try_wait() {
            Ok(Some(status)) => break Some(status),
            Ok(None) if start.elapsed() < LIMIT => thread::sleep(Duration::from_millis(10)),
            _ => {
                let _ = child.kill();
                let _ = child.wait();
                break None;
            }
        }
    };
    let text = reader.join().ok()?;
    Some(status.is_some_and(|s| s.success()) && sound(&text))
}

/// Lean names everything a proof assumed. `sorry` shows up here as well.
fn sound(text: &str) -> bool {
    if text.contains("error") {
        return false;
    }
    if text.contains("'t' does not depend on any axioms") {
        return true;
    }
    text.split_once("'t' depends on axioms: [")
        .and_then(|(_, t)| t.split_once(']'))
        .is_some_and(|(list, _)| list.split(',').all(|a| AXIOMS.contains(&a.trim())))
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn only_the_standard_axioms_count() {
        assert!(sound("'t' does not depend on any axioms"));
        assert!(sound("'t' depends on axioms: [propext, Quot.sound]"));
        assert!(!sound("'t' depends on axioms: [propext, sorryAx]"));
        assert!(!sound("'t' depends on axioms: [Lean.ofReduceBool]"));
        assert!(!sound(""));
    }

    #[test]
    fn lean_accepts_a_proof_and_refuses_a_bad_one() {
        if LEAN.is_none() {
            return;
        }
        assert_eq!(accepts("theorem t (a b : Int) : a + b = b + a := by grind"), Some(true));
        assert_eq!(accepts("theorem t (a b : Int) : a + b = b := by grind"), Some(false));
        assert_eq!(accepts("theorem t (a b : Int) : a + b = b := by sorry"), Some(false));
    }
}
