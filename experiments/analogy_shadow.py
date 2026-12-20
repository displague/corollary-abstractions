"""Run only the analogy module on the retained release revision, with one shadow lookup."""
from hashlib import sha256
from pathlib import Path
import subprocess
import sys
from time import perf_counter
import unittest
from unittest.mock import patch


class Recording(unittest.TextTestResult):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.ids = []

    def addSuccess(self, test):
        self.ids.append(test.id())
        super().addSuccess(test)


def main():
    def check_tree():
        head = subprocess.check_output(["git", "rev-parse", "HEAD"], text=True).strip()
        if head != "03f4ef0f2a555053e352420d708a0c9227f7606d" or subprocess.check_output(
                ["git", "status", "--porcelain"]):
            raise ValueError("run from a clean release reference checkout")

    check_tree()
    start = perf_counter()
    suite = unittest.defaultTestLoader.discover("tests", pattern="test_corpus_analogy_split.py")
    import corpus_analogy_split as cas
    from analogy_cost import fast_control
    if Path(cas.__file__).resolve() != Path.cwd() / "experiments/corpus_analogy_split.py":
        raise ValueError("expected the reference's control registry")
    calls = 0
    elapsed = 0.

    def measured(row, ctx):
        nonlocal calls, elapsed
        calls += 1
        then = perf_counter()
        value = fast_control(row, ctx)
        elapsed += perf_counter() - then
        return value

    with patch.dict(cas.BLIND_CONTROLS, {"nearest_authored_template": measured}):
        result = unittest.TextTestRunner(verbosity=2, resultclass=Recording).run(suite)
    total = perf_counter() - start
    check_tree()
    digest = sha256("".join(f"{name}\tok\n" for name in result.ids).encode()).hexdigest()
    print(f"module={total:.3f}s lookup={elapsed:.3f}s calls={calls} digest={digest}")
    if (not result.wasSuccessful() or result.skipped or result.testsRun != 45 or calls < 1090
            or digest != "5552524b2e82eaeff10cf6493c4fbf8cfdf9711e65cfa9eecaf39fd4cfd84b76"):
        raise ValueError("analogy replay mismatch")


if __name__ == "__main__":
    main()
