//! The trained files the session loads, named in one list (ADR 0243).
//!
//! The list is compiled in. A file on disk is used only if it is the one the
//! program was tested with, so changing a model means changing its line here.
use std::{fs, path::Path};

const LIST: &str = include_str!("models.tsv");

pub(crate) struct Model {
    pub(crate) file: &'static str,
    bytes: usize,
    pin: u64,
}

impl Model {
    /// The model for a job. The list is part of the program, so a missing job
    /// is a mistake in the program.
    pub(crate) fn of(job: &str) -> Self {
        all().find(|(name, _)| *name == job).expect("a job on the list").1
    }

    /// The bytes of this model at `path`, or in the shared place (ADR 0253). None if it is missing or changed.
    pub(crate) fn read(&self, path: &Path) -> Option<Vec<u8>> {
        // No folder at all means: without it.
        let named = path.parent().is_some_and(|p| !p.as_os_str().is_empty());
        self.own(path).or_else(|| self.own(&crate::store::made().filter(|_| named)?.join(path.file_name()?)))
    }

    /// The same from this file only.
    pub(crate) fn own(&self, path: &Path) -> Option<Vec<u8>> {
        let raw = fs::read(path).ok()?;
        (raw.len() == self.bytes && crate::grammar::fingerprint(&raw) == self.pin).then_some(raw)
    }
}

/// Each file, and its folder under `data_sources/archives`.
pub(crate) fn files() -> Vec<(&'static str, Model)> {
    LIST.lines().filter(|l| !l.starts_with('#')).filter_map(|l| l.split('\t').nth(1)).zip(all().map(|(_, m)| m)).collect()
}

fn all() -> impl Iterator<Item = (&'static str, Model)> {
    LIST.lines().filter(|l| !l.starts_with('#')).map(|line| {
        let cells: Vec<_> = line.split('\t').collect();
        let [job, _, file, bytes, pin, _, _, _] = cells[..] else {
            panic!("a bad line in models.tsv: {line}");
        };
        let bytes = bytes.parse().expect("a size");
        let pin = u64::from_str_radix(pin, 16).expect("a fingerprint");
        (job, Model { file, bytes, pin })
    })
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn every_line_reads_and_no_job_or_file_is_named_twice() {
        let (jobs, files): (Vec<_>, Vec<_>) = all().map(|(j, m)| (j, m.file)).unzip();
        assert_eq!(jobs, ["counting", "stories", "second", "answers", "answers-second"]);
        assert!(files[0] != files[1] && files[1] != files[2] && files[0] != files[2]);
    }

    #[test]
    fn a_changed_file_is_not_used() {
        let path = std::env::temp_dir().join(format!("corollary-models-{}", std::process::id()));
        let good = Model { file: "", bytes: 3, pin: crate::grammar::fingerprint(b"abc") };
        for (text, used) in [("abc", true), ("abd", false), ("abcd", false)] {
            fs::write(&path, text).unwrap();
            assert_eq!(good.read(&path).is_some(), used, "{text}");
        }
        fs::remove_file(&path).unwrap();
        assert!(good.read(&path).is_none());
    }
}
