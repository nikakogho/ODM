# Balanced initial tail-load preparation

The older relaxed fixed-end fixtures have endpoint reactions of 13.2517 N
(32 mesh) and 13.2080 N (64 mesh), despite their authored pre-relaxation 40 N
extension. Applying a constant 40 N force to those states is a load jump.

The new static preparation preserves every reference length and therefore
material mass. It moves the trailing endpoint along its initial lead direction,
relaxes the free nodes with the same elastic/contact potentials, and solves for
the requested endpoint-reaction magnitude. A damped, taut continuation keeps
the static Newton iterations inside the intended tensile preparation branch;
this is not an added dynamic constraint or a runtime state projection.

The first continuation predictor displaced the whole wrapped path and produced
singular trial systems. That failure is retained. Restricting the predictor to
the free trailing lead and checking taut trial iterates fixes the preparation;
the final equations and force tolerance are unchanged.

Two focused tests pass in `r13-prepared-load-focused-v3`: three independent
straight-string force/extension targets, fixed reference-length/input ownership,
fixed leading endpoint and invalid-input rejection. The 32/64 capstan fixtures
in `r13-prepared-40N-tail-v2` both pass actual loaded force-balance checks:

| Mesh | Endpoint movement | Tail reaction | Largest free-node imbalance |
|---|---:|---:|---:|
| 32 | 45.9701 micrometres | 40.0000000008 N | 5.90e-9 N |
| 64 | 46.2539 micrometres | 39.9999999922 N | 1.18e-8 N |

This authors a balanced initial state. It does not simulate the preceding
pretensioning process, infer a measured cable length, or establish dynamic
contact convergence. Actual load-history effects remain outside this elastic
reference model.

The post-integration full regression in `r13-prepared-tail-full` passed all
1,156 discovered tests in 538.609 seconds with exact executed-test coverage.
This checks software regression, not the outstanding dynamic convergence gate.
