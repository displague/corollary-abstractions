//! What a message means, as the nearest of our own examples (ADR 0252). The
//! published MiniLM turns a sentence into a point, and near points mean much
//! the same. It never writes anything.
use crate::encoder::Points;
use std::{collections::HashMap, path::{Path, PathBuf}, sync::{Mutex, OnceLock}};

pub(crate) const FILE: &str = "ordinary-meaning-v1.bin";
pub(crate) const WIDE: usize = 384;

static BESIDE: OnceLock<PathBuf> = OnceLock::new();
static POINTS: OnceLock<Option<Points>> = OnceLock::new();
static RECENT: OnceLock<Mutex<HashMap<String, Vec<f32>>>> = OnceLock::new();

/// The folder the word list came from. The other files lie there, too.
pub(crate) fn lies(dictionary: &Path) {
    if let Some(folder) = dictionary.parent() {
        let _ = BESIDE.set(folder.to_owned());
    }
}

pub(crate) fn beside() -> Option<&'static Path> {
    static FOLDER: OnceLock<Option<PathBuf>> = OnceLock::new();
    let beside = BESIDE.get()?;
    // One made place serves every build. Files beside the program come first.
    FOLDER.get_or_init(|| if beside.join(FILE).is_file() { Some(beside.clone()) } else { crate::store::made() }).as_deref()
}

/// A file beside the program, or the one in the shared place. A build from before
/// that place has some of them and not the newer ones.
pub(crate) fn place(file: &str) -> Option<PathBuf> {
    nearest(BESIDE.get()?, crate::store::made(), file)
}

fn nearest(here: &Path, made: Option<PathBuf>, file: &str) -> Option<PathBuf> {
    Some(here.join(file)).filter(|p| p.is_file()).or_else(|| made.map(|m| m.join(file)))
}

fn points() -> Option<&'static Points> {
    POINTS.get_or_init(|| Points::load(&beside()?.join(FILE))).as_ref()
}

pub(crate) fn ready() -> bool {
    points().is_some()
}

pub(crate) fn point(text: &str) -> Option<Vec<f32>> {
    let recent = RECENT.get_or_init(Mutex::default);
    if let Some(p) = recent.lock().ok()?.get(text) {
        return Some(p.clone());
    }
    let p = points()?.of(text);
    let mut recent = recent.lock().ok()?;
    if recent.len() > 4000 {
        recent.clear();
    }
    recent.insert(text.to_owned(), p.clone());
    Some(p)
}

pub(crate) fn near(a: &[f32], b: &[f32]) -> f32 {
    a.iter().zip(b).map(|(a, b)| a * b).sum()
}

/// Examples with a label each, placed once.
pub(crate) struct Examples<L: 'static>(Vec<(Vec<f32>, L)>);

impl<L: Copy + PartialEq + Send + Sync> Examples<L> {
    pub(crate) fn new(all: &[(String, L)]) -> Option<Self> {
        let points = points()?;
        let size = all.len().div_ceil(8).max(1);
        let placed: Vec<Vec<f32>> = std::thread::scope(|s| {
            let runs: Vec<_> = all.chunks(size).map(|c| s.spawn(|| c.iter().map(|(t, _)| points.of(t)).collect::<Vec<_>>())).collect();
            runs.into_iter().flat_map(|r| r.join().unwrap_or_default()).collect()
        });
        Some(Self(placed.into_iter().zip(all.iter().map(|a| a.1)).collect()))
    }

    /// Each label with its nearest example, best first.
    pub(crate) fn rank(&self, point: &[f32]) -> Vec<(f32, L)> {
        let mut all: Vec<(f32, L)> = self.0.iter().map(|(p, l)| (near(p, point), *l)).collect();
        all.sort_by(|a, b| b.0.total_cmp(&a.0));
        let mut out: Vec<(f32, L)> = vec![];
        for (s, l) in all {
            if !out.iter().any(|o| o.1 == l) {
                out.push((s, l));
            }
        }
        out
    }
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn a_file_missing_beside_the_program_is_looked_for_in_the_shared_place() {
        let here = std::env::temp_dir().join(format!("corollary-place-{}", std::process::id()));
        std::fs::create_dir_all(&here).unwrap();
        std::fs::write(here.join("old.bin"), "x").unwrap();
        let shared = PathBuf::from("shared");
        assert_eq!(nearest(&here, Some(shared.clone()), "old.bin"), Some(here.join("old.bin")));
        assert_eq!(nearest(&here, Some(shared.clone()), "new.bin"), Some(shared.join("new.bin")));
        std::fs::remove_dir_all(&here).unwrap();
    }
}
