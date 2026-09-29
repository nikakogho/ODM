# N09 retained-result and reporting audit

The direct-route campaign V1 reached the end of integration but failed in
postprocessing before retaining a trajectory. Its log is not qualification
evidence. V2 saves raw results before clearance analysis; injected reporting
failure and native/JSON representation tests cover that order of operations.
The unchanged physical campaign must be rerun. No acceptance gate is relaxed.

## Strict refinement comparison

`scripts/n09_retrieval_comparison.py` now rejects nonfinite, nonnumeric and
schema-changing sampled outputs, different physical source snapshots and
different physical configurations. Only the declared cable cell count and
partition may differ in a mesh comparison. Four focused tests pass.

`work/n09-routed-strict-post-audit-v1/summary.json` rechecks the retained old
ideal-inlet 16/32 trajectories without modifying them. It still fails the
0.005 rad guide-phase gate. This is a stronger audit, not new dynamics and
not a pass for the obsolete route.

## Corrected-layout fresh-process hold restart

`work/n09-direct-restart-v1` contains the initial checkpoint, uninterrupted
100 ms hold, 40 ms prefix, fresh-process 60 ms suffix, worker log and original
failed summary. That summary compared native tuples to JSON-decoded lists
for discrete state, falsely reporting a mismatch despite identical numerical
states. It is preserved unchanged.

`scripts/n09_state_comparison.py` normalizes representation on both sides,
requires equal schemas and finite equal-shaped state vectors, and checks all
continuous and discrete continuation fields. Two regression tests cover
representation parity, real state/mode changes and shape rejection.

`work/n09-direct-restart-reaudit-v1/summary.json` verifies complete unchanged
hold legs, current physical-source identity, strict checkpoint import and
input/source hashes before comparison. It passes: all q, v, circuit, clock,
heat and projection-work differences are exactly zero; all discrete state
agrees. This credits only the retained 100 ms supported stationary hold.
Preload, travel, switching, fault and long-hold restarts remain unqualified.

N09 remains open. Reporting defects do not establish a physics defect, but
neither missing trajectories nor failed comparisons earn simulation credit.
