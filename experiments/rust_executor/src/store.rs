//! Where big files live (ADR 0253): downloads in the Hugging Face cache, and
//! what is made from them in its `assets` folder. Every worktree uses the same
//! ones, so nothing is copied.
use std::{env, fs, path::{Path, PathBuf}};

fn home() -> Option<PathBuf> {
    env::var_os("HF_HOME").map(PathBuf::from).or_else(|| Some(PathBuf::from(env::var_os("USERPROFILE").or_else(|| env::var_os("HOME"))?).join(".cache/huggingface")))
}

/// A file of a pinned or any downloaded snapshot: `models--a--b`, `vocab.txt`.
pub(crate) fn cached(repository: &str, revision: Option<&str>, file: &str) -> Option<PathBuf> {
    let hub = env::var_os("HF_HUB_CACHE").map(PathBuf::from).or_else(|| Some(home()?.join("hub")))?;
    let all = hub.join(repository).join("snapshots");
    let found = match revision {
        Some(r) => vec![all.join(r)],
        None => fs::read_dir(all).ok()?.flatten().map(|d| d.path()).collect(),
    };
    found.into_iter().map(|d| d.join(file)).find(|p| p.is_file())
}

/// Files made here. `COROLLARY_STORE` names another folder.
pub fn made() -> Option<PathBuf> {
    env::var_os("COROLLARY_STORE").map(PathBuf::from).or_else(|| {
        Some(env::var_os("HF_ASSETS_CACHE").map(PathBuf::from).or_else(|| Some(home()?.join("assets")))?.join("corollary"))
    })
}

/// A pinned source: in this checkout, or in the one this worktree belongs to.
pub(crate) fn source(root: &Path, name: &str) -> Option<PathBuf> {
    root.ancestors().take(4).map(|d| d.join("data_sources/archives").join(name)).find(|p| p.is_file())
}
