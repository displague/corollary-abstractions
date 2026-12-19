"""Check the ratio contract offline with a directly installed Lean 4.32.2.

Before running: both theorem names must inhabit the independently stated
target below. The valid reversed and restricted theorems must each be
rejected as implementations. Any unexpected acceptance fails this check.
This checks the reviewed Lean file, not arbitrary untrusted Lean code.
"""

import os
from pathlib import Path
import re
import subprocess


# Keep this literal target independent of the theorems in Ratio.lean.
CHECKS = """
namespace Contract

def Expected : Prop :=
  ∀ (amount volume k l : Rat), 0 < amount → 0 < volume → 0 < k → 0 < l →
    0 < (amount * k) / (volume * l) ∧
    (amount * k) / (volume * l) = (amount / volume) * (k / l)

-- Each negative candidate must itself typecheck before its use is tested.
theorem swapped (x y k l : Rat) (hx : 0 < x) (hy : 0 < y) (hk : 0 < k) (hl : 0 < l) :
    0 < (x * l) / (y * k) ∧ (x * l) / (y * k) = (x / y) * (l / k) :=
  Scaling.ratio x y l k hx hy hl hk

theorem restricted (x y k l : Rat) (hx : 0 < x) (hy : 0 < y)
    (hk : 0 < k ∧ 1 < k) (hl : 0 < l) :
    0 < (x * k) / (y * l) ∧ (x * k) / (y * l) = (x / y) * (k / l) :=
  Scaling.ratio x y k l hx hy hk.left hl

example : Expected := by
  have flipped := swapped
  have strict := restricted
  fail_if_success exact flipped
  fail_if_success exact strict
  exact Scaling.density

example : Expected := Scaling.molarity

#print axioms Scaling.density
#print axioms Scaling.molarity
end Contract
"""


def main():
    root = Path(os.environ.get("ELAN_HOME", str(Path.home() / ".elan")))
    binary = "lean.exe" if os.name == "nt" else "lean"
    lean = root / "toolchains" / "leanprover--lean4---v4.32.2" / "bin" / binary
    if not lean.is_file():
        raise SystemExit(f"Missing installed Lean compiler at {lean}. No download attempted.")
    source = Path(__file__).with_name("Ratio.lean").read_text(encoding="utf-8")
    result = subprocess.run(
        [lean, "-DwarningAsError=true", "--stdin"], input=source + CHECKS,
        encoding="utf-8", timeout=90, stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
    )
    print(result.stdout, end="")
    result.check_returncode()
    for theorem in ("Scaling.density", "Scaling.molarity"):
        report = re.search(rf"'{re.escape(theorem)}' depends on axioms: \[([^]]*)\]",
                           result.stdout)
        allowed = {"propext", "Classical.choice", "Quot.sound"}
        if not report or not set(report[1].split(", ")) <= allowed:
            raise SystemExit(f"Unexpected or missing axiom report for {theorem}")
    print("PASS  density and molarity inhabit Expected. Both negative controls rejected.")


if __name__ == "__main__":
    main()
