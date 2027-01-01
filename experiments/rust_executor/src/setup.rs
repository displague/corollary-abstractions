//! Makes, once, the files the conversation needs from the pinned downloads:
//! the word book from Open English WordNet (CC BY 4.0), and the published
//! MiniLM (Apache 2.0) in our own format with a point for each meaning. They
//! lie in the shared cache, where every worktree finds them (ADR 0253), and are
//! never distributed.
use crate::{encoder::Points, json::Json, meaning, store, unzip, words, world};
use std::{collections::HashMap, fs, path::{Path, PathBuf}};

const GET: &str = "hf download wikimedia/wikipedia 20231101.simple/train-00000-of-00001.parquet --repo-type dataset --revision b04c8d1ceb2f5cd4588862100d08de323dccfbaa";
const WORDNET: usize = 9_986_555;

/// What was made. Nothing is made twice.
pub fn run(root: &Path, say: &dyn Fn(&str)) -> Result<(), String> {
    let beside = &store::made().ok_or("I can't find a home folder to keep files in.")?;
    fs::create_dir_all(beside).map_err(|e| format!("{}: {e}", beside.display()))?;
    let book = beside.join(words::FILE);
    if !book.is_file() {
        let archive = store::source(root, "english-wordnet-2025-json.zip");
        let Some(raw) = archive.and_then(|a| fs::read(a).ok()) else {
            return Err("Words and their meanings are off: data_sources/archives/english-wordnet-2025-json.zip is not there.".into());
        };
        if raw.len() != WORDNET {
            return Err("The WordNet archive is not the one this was built with.".into());
        }
        say("Making the word book from Open English WordNet...");
        let text = book_of(&raw).ok_or("I can't read the WordNet archive.")?;
        put(&book, text.as_bytes())?;
    }
    let core = beside.join(meaning::FILE);
    if !core.is_file() {
        let Some((model, vocab)) = published(root) else {
            return Err("Matching by meaning is off: the published all-MiniLM-L6-v2 (model.safetensors and vocab.txt) is not in the Hugging Face cache or data_sources/archives/all-MiniLM-L6-v2.".into());
        };
        say("Reading the published MiniLM...");
        let raw = fs::read(&model).map_err(|e| e.to_string())?;
        let names = fs::read_to_string(&vocab).map_err(|e| e.to_string())?;
        put(&core, &convert(&raw, &names).ok_or("I can't read the MiniLM file.")?)?;
    }
    let glosses = beside.join(words::POINTS);
    if !glosses.is_file() {
        say("Placing each meaning of the word book. This takes a minute or two, once...");
        let points = Points::load(&core).ok_or("I can't read the MiniLM file I made.")?;
        let text = fs::read_to_string(&book).map_err(|e| e.to_string())?;
        let all = words::glosses(&text);
        let size = all.len().div_ceil(std::thread::available_parallelism().map_or(4, |n| n.get().div_ceil(2))).max(1);
        let parts: Vec<Vec<u8>> = std::thread::scope(|s| {
            let runs: Vec<_> = all.chunks(size).map(|c| s.spawn(|| c.iter().flat_map(|g| small(&points.of(g))).collect())).collect();
            runs.into_iter().map(|r| r.join().unwrap_or_default()).collect()
        });
        put(&glosses, &parts.concat())?;
    }
    // The trained readers: one file on the disk, however many folders name it.
    for (folder, model) in crate::models::files() {
        let to = beside.join(model.file);
        if model.own(&to).is_none()
            && let Some(from) = store::source(root, &format!("{folder}/{}", model.file)).filter(|f| model.own(f).is_some())
        {
            let _ = fs::remove_file(&to);
            fs::hard_link(&from, &to).or_else(|_| fs::copy(&from, &to).map(|_| ())).map_err(|e| format!("{}: {e}", to.display()))?;
        }
    }
    let index = beside.join(world::FILE);
    if !index.is_file() {
        if world::articles().is_none() {
            return Err(format!("Knowledge of the world is off: Simple English Wikipedia is not in the Hugging Face cache. To get it (157 MB):\n  {GET}\nThen run this again."));
        }
        say("Making an index of Simple English Wikipedia...");
        put(&index, &world::make().ok_or("I can't read the article file.")?)?;
    }
    Ok(())
}

pub(crate) fn small(p: &[f32]) -> Vec<u8> {
    p.iter().map(|x| ((x * 400.0).round().clamp(-127.0, 127.0) as i8) as u8).collect()
}

fn put(path: &Path, raw: &[u8]) -> Result<(), String> {
    let draft = path.with_extension("part");
    fs::write(&draft, raw).and_then(|()| fs::rename(&draft, path)).map_err(|e| format!("{}: {e}", path.display()))
}

fn published(root: &Path) -> Option<(PathBuf, PathBuf)> {
    let (repository, pair) = ("models--sentence-transformers--all-MiniLM-L6-v2", ["model.safetensors", "vocab.txt"]);
    let here = || Some((store::source(root, &format!("all-MiniLM-L6-v2/{}", pair[0]))?, store::source(root, &format!("all-MiniLM-L6-v2/{}", pair[1]))?));
    store::cached(repository, None, pair[0]).zip(store::cached(repository, None, pair[1])).or_else(here)
}

/// Is everything in place that can be?
pub fn done() -> bool {
    store::made().is_some_and(|d| [words::FILE, meaning::FILE, words::POINTS, world::FILE].iter().all(|f| d.join(f).is_file()))
}

/// One line for each meaning and each word. Indexes count the meanings.
fn book_of(raw: &[u8]) -> Option<String> {
    let clean = |t: &str| t.replace(['\t', '\n', '\r'], " ");
    let files = unzip::files(raw)?;
    let read = |name: &str, raw: &[u8]| -> Option<(String, Json)> { Some((name.trim_end_matches(".json").to_owned(), Json::read(std::str::from_utf8(raw).ok()?).ok()?)) };
    let mut all: Vec<_> = files.iter().map(|(n, raw)| read(n, raw)).collect::<Option<_>>()?;
    all.sort_by(|a, b| a.0.cmp(&b.0));
    let synsets: Vec<(&str, &str, &Json)> = all
        .iter()
        .filter(|(n, _)| ["noun.", "verb.", "adj.", "adv."].iter().any(|p| n.starts_with(p)))
        .flat_map(|(n, j)| if let Json::Map(m) = j { m.iter().map(|(id, s)| (n.as_str(), id.as_str(), s)).collect() } else { vec![] })
        .collect();
    let index: HashMap<&str, usize> = synsets.iter().enumerate().map(|(i, s)| (s.1, i)).collect();
    let texts = |s: &Json, k: &str| s.get(k).and_then(Json::list).unwrap_or(&[]).iter().filter_map(Json::text).map(clean).collect::<Vec<_>>();
    let links = |s: &Json, k: &str| texts(s, k).iter().filter_map(|t| index.get(t.as_str())).map(ToString::to_string).collect::<Vec<_>>().join(",");
    let mut out = String::new();
    for (file, _, s) in &synsets {
        let example = s.get("example").and_then(Json::list).and_then(|l| l.iter().find_map(Json::text)).map(clean).unwrap_or_default();
        out += &format!("S\t{file}\t{}\t{}\t{}\t{}\t{example}\n", texts(s, "members").join("|"), texts(s, "definition").first()?, links(s, "hypernym"), links(s, "mero_part"));
    }
    for (_, entries) in all.iter().filter(|(n, _)| n.starts_with("entries-")) {
        let Json::Map(m) = entries else { return None };
        for (word, e) in m {
            let Json::Map(kinds) = e else { return None };
            for (pos, e) in kinds {
                let pos = &pos[..1];
                let senses = e.get("sense").and_then(Json::list)?;
                let (mut ids, mut against) = (vec![], vec![]);
                for s in senses {
                    let Some(i) = s.get("synset").and_then(Json::text).and_then(|t| index.get(t)) else { continue };
                    ids.push(i.to_string());
                    against.extend(texts(s, "antonym").iter().filter_map(|a| Some(format!("{i}={}", a.split_once('%')?.0.replace('_', " ")))));
                }
                out += &format!("W\t{}\t{pos}\t{}\t{}\n", clean(word), ids.join(","), against.join("|"));
                for form in texts(e, "form") {
                    out += &format!("F\t{form}\t{}\t{pos}\n", clean(word));
                }
            }
        }
    }
    Some(out)
}

/// The published file in the format the other readers use, without any ends.
fn convert(raw: &[u8], vocab: &str) -> Option<Vec<u8>> {
    let size = u64::from_le_bytes(raw.get(..8)?.try_into().ok()?) as usize;
    let head = Json::read(std::str::from_utf8(raw.get(8..8 + size)?).ok()?).ok()?;
    let body = raw.get(8 + size..)?;
    let number = |j: &Json| if let Json::Number(n) = j { n.parse::<usize>().ok() } else { None };
    let tensor = |name: &str| -> Option<(Vec<usize>, Vec<f32>)> {
        let t = head.get(name)?;
        (t.get("dtype")?.text()? == "F32").then_some(())?;
        let at: Vec<usize> = t.get("data_offsets")?.list()?.iter().filter_map(number).collect();
        let cells = body.get(at[0]..at[1])?.chunks_exact(4).map(|b| f32::from_le_bytes([b[0], b[1], b[2], b[3]])).collect();
        Some((t.get("shape")?.list()?.iter().filter_map(number).collect(), cells))
    };
    let floats = |x: &[f32]| x.iter().flat_map(|v| v.to_le_bytes()).collect::<Vec<u8>>();
    let whole = |x: usize| (x as u32).to_le_bytes();
    let matrix = |name: &str, most: usize| -> Option<Vec<u8>> {
        let (shape, cells) = tensor(name)?;
        let (rows, cols) = (shape[0].min(most), shape[1]);
        let cells = &cells[..rows * cols];
        let scales: Vec<f32> = cells.chunks_exact(cols).map(|r| r.iter().fold(1e-9f32, |m, v| m.max(v.abs())) / 127.0).collect();
        let small = cells.chunks_exact(cols).zip(&scales).flat_map(|(r, s)| r.iter().map(move |v| ((v / s).round() as i8) as u8));
        Some([&whole(rows)[..], &whole(cols), &floats(&scales), &small.collect::<Vec<u8>>()].concat())
    };
    let plain = |name: &str| Some(floats(&tensor(name)?.1));
    let line = |k: String| Some([matrix(&format!("{k}.weight"), usize::MAX)?, plain(&format!("{k}.bias"))?].concat());
    let norm = |k: String| Some([plain(&format!("{k}.weight"))?, plain(&format!("{k}.bias"))?].concat());
    let names = vocab.lines().collect::<Vec<_>>().join("\n");
    let (count, layers) = (tensor("embeddings.word_embeddings.weight")?.0[0], 6);
    let mut out = [b"CRE1", &whole(count)[..], &whole(names.len()), names.as_bytes(), &whole(layers)].concat();
    out.extend(matrix("embeddings.word_embeddings.weight", usize::MAX)?);
    out.extend(matrix("embeddings.position_embeddings.weight", 256)?);
    out.extend(matrix("embeddings.token_type_embeddings.weight", usize::MAX)?);
    out.extend(norm("embeddings.LayerNorm".into())?);
    for i in 0..layers {
        let q = |k: &str| format!("encoder.layer.{i}.{k}");
        for k in ["attention.self.query", "attention.self.key", "attention.self.value", "attention.output.dense"] {
            out.extend(line(q(k))?);
        }
        out.extend(norm(q("attention.output.LayerNorm"))?);
        out.extend(line(q("intermediate.dense"))?);
        out.extend(line(q("output.dense"))?);
        out.extend(norm(q("output.LayerNorm"))?);
    }
    // The place where the other readers say how a word is written. It adds nothing.
    let (rows, cols) = (384, crate::encoder::SHAPES);
    out.extend([&whole(rows)[..], &whole(cols), &floats(&vec![0.0; rows]), &vec![0u8; rows * cols], &floats(&vec![0.0; rows])].concat());
    Some(out)
}
