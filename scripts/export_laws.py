"""Export the scaling laws of the corpus for the Rust session.

    python scripts/export_laws.py           write experiments/rust_executor/src/laws.tsv
    python scripts/export_laws.py --check   fail if the file is out of date
"""
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT/"experiments"))
OUT = ROOT/"experiments/rust_executor/src/laws.tsv"


def text():
    from scale_laws import ALIASES, laws
    from natural_language import ALIASES as EVERYDAY
    rows = []
    for law in laws():
        inputs = ",".join(f"{k}:{v}" for k, v in law.powers.items())
        rows.append(("law", law.output, inputs, law.formula, law.statement_id,
                     "; ".join(law.conditions)))
    rows += [("name", k, v) for k, v in sorted({**EVERYDAY, **ALIASES}.items())]
    if any("\t" in x or "\n" in x for r in rows for x in r):
        raise ValueError("A field contains a separator")
    return "".join("\t".join(r) + "\n" for r in rows)


def current():
    return OUT.is_file() and OUT.read_bytes().replace(b"\r\n", b"\n") == text().encode()


if __name__ == "__main__":
    if "--check" in sys.argv:
        sys.exit(0 if current() else "laws.tsv is out of date. Run scripts/export_laws.py")
    OUT.write_text(text(), encoding="utf-8", newline="\n")
