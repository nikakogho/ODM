"""Run the repository suite and preserve evidence with a source-change guard."""
from __future__ import annotations

import argparse
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
import platform
import sys
import time
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT.parent))


def manifest():
    files = [*ROOT.joinpath("src").rglob("*.py"), *ROOT.joinpath("tests").rglob("*.py"), *ROOT.joinpath("scripts").rglob("*.py"), *ROOT.joinpath("scenarios").glob("*.json")]
    return {str(path.relative_to(ROOT)): hashlib.sha256(path.read_bytes()).hexdigest() for path in sorted(files)}


class Tee:
    def __init__(self, file): self.file = file
    def write(self, value):
        self.file.write(value); self.file.flush()
        sys.stdout.write(value); sys.stdout.flush()
    def flush(self): self.file.flush(); sys.stdout.flush()


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    args.output.mkdir(parents=True, exist_ok=True)
    before = manifest()
    start = time.perf_counter()
    started_utc = datetime.now(timezone.utc).isoformat()
    suite = unittest.defaultTestLoader.discover(str(ROOT / "tests"))
    with (args.output / "regression.log").open("w", encoding="utf-8") as logfile:
        result = unittest.TextTestRunner(stream=Tee(logfile), verbosity=2).run(suite)
    after = manifest()
    changed = sorted(name for name in before.keys() | after.keys() if before.get(name) != after.get(name))
    report = {
        "started_utc": started_utc, "completed_utc": datetime.now(timezone.utc).isoformat(),
        "elapsed_s": time.perf_counter() - start, "python": platform.python_version(),
        "platform": platform.platform(), "tests_run": result.testsRun,
        "failures": len(result.failures), "errors": len(result.errors), "skipped": len(result.skipped),
        "expected_failures": len(result.expectedFailures), "unexpected_successes": len(result.unexpectedSuccesses),
        "sources_changed_during_run": changed,
        "passed": result.wasSuccessful() and not changed,
        "source_manifest": before,
    }
    (args.output / "regression.json").write_text(json.dumps(report, indent=2, allow_nan=False) + "\n", encoding="utf-8")
    return 0 if report["passed"] else 1


if __name__ == "__main__": raise SystemExit(main())
