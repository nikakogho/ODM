"""Run every discovered test in process-isolated file groups, checking coverage.

The legacy I1 test briefly creates a scenario in the shared scenario folder;
run that group alone. All other groups use isolated temporary directories or
read-only inputs. Exact test IDs, not just counts, must match full discovery.
"""
from __future__ import annotations
import argparse
from concurrent.futures import ProcessPoolExecutor, as_completed
from datetime import datetime, timezone
import io
import json
from pathlib import Path
import platform
import sys
import time
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT.parent))
from run_regression import manifest


def test_ids(suite):
    result = []
    for item in suite:
        result.extend(test_ids(item) if isinstance(item, unittest.TestSuite) else [item.id()])
    return result


def run_group(filename):
    started = time.perf_counter()
    suite = unittest.defaultTestLoader.discover(str(ROOT / "tests"), pattern=filename)
    expected = test_ids(suite)
    log = io.StringIO()
    class Tracking(unittest.TextTestResult):
        def startTest(self, test):
            self.executed_ids.append(test.id())
            super().startTest(test)
        executed_ids = None
        def __init__(self, *args, **kwargs):
            super().__init__(*args, **kwargs)
            self.executed_ids = []
    result = unittest.TextTestRunner(stream=log, verbosity=2, resultclass=Tracking).run(suite)
    return {"filename": filename, "elapsed_s": time.perf_counter()-started, "tests_run": result.testsRun,
            "failures": len(result.failures), "errors": len(result.errors), "skipped": len(result.skipped),
            "expected_failures": len(result.expectedFailures), "unexpected_successes": len(result.unexpectedSuccesses),
            "passed": result.wasSuccessful() and sorted(expected) == sorted(result.executed_ids),
            "test_ids": result.executed_ids, "log": log.getvalue()}


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--workers", type=int, default=4)
    args = parser.parse_args()
    if not 1 <= args.workers <= 8: parser.error("workers must be between 1 and 8")
    args.output.mkdir(parents=True, exist_ok=True)
    before = manifest()
    started = time.perf_counter()
    started_utc = datetime.now(timezone.utc).isoformat()
    expected = test_ids(unittest.defaultTestLoader.discover(str(ROOT / "tests")))
    names = sorted(p.name for p in (ROOT / "tests").glob("test*.py"))
    groups = []
    def accept(row):
        (args.output / (row["filename"] + ".log")).write_text(row.pop("log"), encoding="utf-8")
        groups.append(row)
        print(json.dumps({k: row[k] for k in ("filename", "tests_run", "passed", "elapsed_s")}), flush=True)
    isolated = "test_integration_i1.py"
    if isolated in names:
        accept(run_group(isolated)); names.remove(isolated)
    with ProcessPoolExecutor(max_workers=args.workers) as executor:
        futures = {executor.submit(run_group, name): name for name in names}
        for future in as_completed(futures): accept(future.result())
    actual = [name for row in groups for name in row["test_ids"]]
    after = manifest()
    changed = sorted(name for name in before.keys() | after.keys() if before.get(name) != after.get(name))
    totals = {key: sum(row[key] for row in groups) for key in ("tests_run", "failures", "errors", "skipped", "expected_failures", "unexpected_successes")}
    report = {"started_utc": started_utc, "completed_utc": datetime.now(timezone.utc).isoformat(),
              "elapsed_s": time.perf_counter()-started, "python": platform.python_version(), "platform": platform.platform(),
              "workers": args.workers, **totals, "sources_changed_during_run": changed, "source_manifest": before,
              "test_id_coverage_exact": sorted(expected) == sorted(actual) and len(set(actual)) == len(actual),
              "expected_test_count": len(expected), "groups": sorted(groups, key=lambda row: row["filename"])}
    report["passed"] = all(row["passed"] for row in groups) and not changed and report["test_id_coverage_exact"]
    (args.output / "regression.json").write_text(json.dumps(report, indent=2, allow_nan=False) + "\n", encoding="utf-8")
    with (args.output / "regression.log").open("w", encoding="utf-8") as output:
        for row in report["groups"]: output.write((args.output / (row["filename"] + ".log")).read_text(encoding="utf-8"))
    print(json.dumps({k: report[k] for k in ("tests_run", "passed", "elapsed_s", "test_id_coverage_exact")}))
    return 0 if report["passed"] else 1


if __name__ == "__main__": raise SystemExit(main())
