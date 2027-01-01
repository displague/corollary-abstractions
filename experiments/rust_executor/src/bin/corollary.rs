//! The whole program: `corollary` to chat here, `corollary serve` for both
//! OpenAI-style APIs. Same session, same answers (ADR 0251).
use corollary_executor::v1::{
    grammar::EWT_TRAIN_PIN as PIN,
    language::Resources,
    serve::{MODEL, Service, said},
    session::{Kind, Predicates},
    setup,
};
use std::{
    env, fs,
    io::{self, IsTerminal, Write},
    net::TcpListener,
    path::PathBuf,
    sync::Arc,
};

const HELP: &str = "corollary              chat here
corollary setup        get ready to talk: needed once
corollary serve        answer OpenAI-style requests on this computer
    --port N           another port than 8377

In a chat: \"reset\" starts again, \"exit\" leaves.
Settings: COROLLARY_NAMES=off turns names and greetings off.
          COROLLARY_LIBRARY=off turns the library of formulas and laws off.
          COROLLARY_LEAN names the Lean program to use.";

/// The project folder, and this program.
fn places() -> Result<(PathBuf, PathBuf), String> {
    let exe = env::current_exe().map_err(|e| e.to_string())?;
    // The data lies beside the sources, wherever this is started from.
    let root: PathBuf = exe
        .ancestors()
        .chain(env::current_dir().ok().iter().flat_map(|d| d.ancestors()).collect::<Vec<_>>())
        .find(|d| d.join(PIN.source).is_file())
        .ok_or(format!("I can't find {}. Run this from inside the project.", PIN.source))?
        .to_owned();
    Ok((root, exe))
}

fn ready() -> Result<(), String> {
    let (root, exe) = places()?;
    let beside = exe.parent().ok_or("this program has no folder")?;
    setup::run(&root, beside, &|t| println!("{t}"))?;
    println!("Ready.");
    Ok(())
}

fn load() -> Result<Service, String> {
    let (root, exe) = places()?;
    let text = fs::read_to_string(root.join(PIN.source)).map_err(|e| e.to_string())?;
    let resources = Resources::from_pinned_conllu(PIN, &text).map_err(|e| format!("{e:?}"))?;
    let senses = exe.with_file_name("ordinary-senses-v9.tsv");
    if !senses.is_file() {
        return Err("The word list and trained readers are not in place yet. Run this once, from the project folder:\n  python scripts/ordinary_native.py --qualify".into());
    }
    if ["ordinary-words-v1.tsv", "ordinary-meaning-v1.bin", "ordinary-glosses-v1.bin"].iter().any(|f| !exe.with_file_name(f).is_file()) {
        eprintln!("I can do sums but hardly talk yet. Run this once, from the project folder:\n  .\\corollary setup");
    }
    Ok(Service::new(resources, Predicates::load(&senses)?))
}

fn main() {
    let args: Vec<String> = env::args().skip(1).collect();
    let args: Vec<&str> = args.iter().map(String::as_str).collect();
    let done = match args[..] {
        [] | ["chat"] => load().and_then(|s| chat(&s)),
        ["setup"] => ready(),
        ["serve"] => load().and_then(|s| serve(s, 8377)),
        ["serve", "--port", n] => match n.parse() {
            Ok(n) => load().and_then(|s| serve(s, n)),
            Err(_) => Err(format!("{n} is not a port")),
        },
        ["-h" | "--help" | "help"] => {
            println!("{HELP}");
            Ok(())
        }
        _ => Err(format!("I don't know that command.\n\n{HELP}")),
    };
    if let Err(e) = done {
        eprintln!("{e}");
        std::process::exit(1);
    }
}

fn chat(service: &Service) -> Result<(), String> {
    let here = io::stdin().is_terminal();
    if here {
        println!("Ask me something, or tell me some amounts. \"What can you do?\" lists more. \"exit\" leaves.");
    }
    let mut client = service.client();
    loop {
        if here {
            print!("> ");
            io::stdout().flush().map_err(|e| e.to_string())?;
        }
        let mut line = String::new();
        if io::stdin().read_line(&mut line).map_err(|e| e.to_string())? == 0 {
            return Ok(());
        }
        let typed = line.trim();
        if typed.is_empty() {
            continue;
        }
        if matches!(typed.to_ascii_lowercase().as_str(), "exit" | "quit" | "/exit" | "/quit") {
            return Ok(());
        }
        let typed = if typed == "/new" { "reset" } else { typed };
        match said(typed).and_then(|t| client.turn(&t).map_err(str::to_owned)) {
            Ok(d) => {
                println!("{}", d.reply().text);
                if d.reply().kind == Kind::Reset {
                    client = service.client();
                }
            }
            Err(e) => println!("{e}. Type \"reset\" to start again."),
        }
    }
}

fn serve(service: Service, port: u16) -> Result<(), String> {
    // This computer only.
    let listener = TcpListener::bind(("127.0.0.1", port)).map_err(|e| format!("I can't use port {port}: {e}. Try --port with another number."))?;
    println!("{MODEL}:");
    for (what, on) in service.works() {
        println!("  {} {what}", if on { "ON " } else { "OFF" });
    }
    println!("Ready on http://{}/v1 (Ctrl+C stops it)", listener.local_addr().map_err(|e| e.to_string())?);
    Arc::new(service).run(&listener).map_err(|e| e.to_string())
}
