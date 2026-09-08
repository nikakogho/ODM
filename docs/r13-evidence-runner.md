# Focused verification evidence audit

The original focused runner recorded hashes of implementation modules only.
It did not bind test fixtures or scenario files and did not record executed test
IDs. Historical focused reports remain evidence for their declared tests with
that narrower source guard; they are not retroactively upgraded.

The runner now hashes `src/**/*.py`, `tests/**/*.py`, and `scenarios/*.json`,
records expected and executed IDs, requires exact unique coverage and rejects
an empty suite. Its own SHA-256 is retained in each report. Full-regression
coverage is still not implied by a focused run.

Two runner tests verify nested discovery/execution IDs and manifest inclusion
of actual fixture and scenario files. Together with four topology-selection
tests, the upgraded runner passed six tests with unchanged inputs and exact
coverage in `simulation/results/r13d-evidence-runner/verification`.

This is an evidence-quality improvement, not a new physical checkpoint or an
R13 seal. The 995-test full regression used the broader manifest already.
