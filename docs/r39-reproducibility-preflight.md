# R39 enabling checkpoint — reproducible environment and preflight

Status: environment/preflight work for the current reduced package, not final
R39 release of the complete simulator. A fresh virtual environment on this
existing Windows host is **not** an independent clean-machine/clean-OS test.

The wrong-interpreter full-regression attempt during R24 failed because system
Python lacked SciPy. The new preflight checks the tested Python minor version,
all exact dependency pins and import smoke tests before starting long work.
It reports the executable and lock hash. Version mismatches fail explicitly;
no modules are silently skipped or automatically installed by the preflight.

## Fresh environment reproduction

Use a new, empty environment path rather than overwriting an existing one:

```powershell
python -m venv .venv-r39-check
.venv-r39-check/Scripts/python.exe -m pip install -r simulation/requirements-supported-release.txt
.venv-r39-check/Scripts/python.exe simulation/scripts/check_supported_environment.py --output simulation/results/my-environment-check
.venv-r39-check/Scripts/python.exe simulation/scripts/run_parallel_regression.py --output simulation/results/my-fresh-regression --workers 4
.venv-r39-check/Scripts/python.exe -m simulation.src.odm_sim.r38_explorer --port 8767
```

The checked host uses Python 3.14.6. All 14 dependency pins installed into the
new environment and import smoke checks passed. Evidence:
`simulation/results/r39-fresh-environment-v1/environment.json`.
Installation used the configured package index/cache; it did not reuse the
old virtual environment's site-packages. This is not an offline wheel archive
or support claim for other operating systems/Python versions.

Full fresh-environment regression completed: **1,356 tests passed**, zero
failures, errors or skips, exact discovered/executed test-ID coverage, and no
source changes during the 527.95-second run. Evidence is retained in
`simulation/results/r39-fresh-regression-v1/regression.json` and per-module logs.
This verifies the source manifest recorded there, not future edits.
The package still depends on retained reference
scenario/checkpoint files in this repository; a final standalone distribution,
full-mechanism user guide and clean-machine acceptance remain R39 obligations.
