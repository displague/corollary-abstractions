"""Run the interactive Corollary session from the repository root."""

from pathlib import Path
import sys


if __name__ == "__main__":
    sys.path.insert(0, str(Path(__file__).resolve().parent / "experiments"))
    from scale_chat import main

    main()
