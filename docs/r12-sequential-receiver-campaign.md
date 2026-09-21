# R12: sequential receiver campaign without repeated process startup

The inventory and articulated kernels currently use `njit(cache=False)`.
Starting a separate Python process for every phase/audit therefore does not
reuse its compiled in-memory kernels. This is a startup-overhead observation,
not proof that compilation explains all runtime or that the solver is fast.

`scripts/run_receiver_timing_chain.py` executes the existing application,
audit, unloading, audit, guard/hold and final audit sequentially in one Python
interpreter. It does not enable a new disk cache, change equations/tolerances,
run competing physics jobs, or pass an invented physical state between phases.
Each component still reads the predecessor's saved files and performs its own
source/state/provenance checks. A complete source/command manifest is written
before work, and failures stop the chain while retaining prior outputs.

An existing brake trace can be supplied only with the matching timing profile;
it is independently re-audited. Optional `--reference-unload` requires exact
byte agreement of both full unloading case files with a passing fresh-process
reference. This includes states, clocks, events and numerical ledgers, not
merely an endpoint norm. Per-component elapsed times are recorded; do not infer
a speedup until an appropriate timing comparison has actually been made.

Five dispatcher/comparison tests cover argument/stdout restoration, failure
propagation, unknown-component refusal, a real subprocess timing-mismatch
refusal before output creation, and detection of changed replay state. Most
dispatch is mocked: these tests alone do **not** establish physics equivalence.
The actual file-backed campaign and fresh-process comparison are separate gates.
Those gates now pass for `work/r06-delayed-receiver-chain-8-v1`: all five
executed components pass, the source snapshot is unchanged, and both complete
unloading files exactly match the independent fresh-process reference.
Recorded chain elapsed time is 651.169 s. This is not a matched speed benchmark.
The focused source-frozen checkpoint `work/r13-receiver-timing-selected-v1`
passes all 21 selected timing, activation, unloading, trace and dispatch tests.

This is an execution improvement for the narrow receiver branch, not completion
of whole-system R12 runtime qualification or R39 reproducibility.
