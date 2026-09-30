# N10 bounded integral controller candidate

The retained zero- and double-loss-estimate cases fail the unchanged motor-stop
gate before brake transfer (`n10-uncompensated-adaptive-v1`,
`n10-double-loss-adaptive-v1`). Inverting a guessed velocity-dependent loss law
is not a robust default: it creates a tracking bias when underestimated and
can create negative effective damping when overestimated.

The candidate uses the existing gravity/trajectory feedforward and position/
velocity feedback, plus a bounded integral correction sampled every 10 ms.
It does not use a gearbox-loss estimate. Physical loss, current, backlash,
thermal and actuator states are unchanged. Integral gain is 4000 N/(m s),
bound +/-200 N; proportional/derivative gains stay 4000 N/m and 1000 N s/m.
The integral freezes outside authorized motion/settling. This clamp is not
a general saturation-aware antiwindup claim. Actual-current gates remain.
At authorized unloading, the actual force request is retained and smoothly
ramped to zero, avoiding a feedback-to-feedforward discontinuity.

`work/n10-integral-screen-v2` retains all 24 collapsed point-mass trials.
Only the 4000 gain passes every direction/loss combination (actual fractions
0/0.06/0.12). This is a candidate-selection screen, not elastic drivetrain
qualification. The prior V1 tool failure is retained. The default `Parameters`
changed only after this screen to the selected gain; the screen's hash records
the exact source at its execution, not a claim that it is still current.

First full-plant question: does this policy complete the same 120 kg, +/-0.4 m
service motions with original stop, current, energy and hold gates? Run one
normal descent before paying for refinement/retrieval. Budget 1800 s per run,
including compilation; unchanged 120 s per-interval budget. No source editing
of physical dependencies while running. Normal/refined passing pairs and
controller-memory restart evidence are required before promotion.

The first full-plant attempt fails at t=0 before any motion: initial JIT
compilation takes the first interval beyond its 120 s computational budget
(`work/n10-pi-descent-v1`, 154.301 s overall). No conclusion about control
performance follows. The next runner explicitly prepares the exact initial
RHS without advancing physical state, reports that preparation separately,
and still includes it in the 1800 s total budget. The integration interval
budget and every physical/numerical acceptance gate stay unchanged.

The prepared V2 run reaches motor-stop but fails tracking: it has paid about
7.7 mm too far, with the actual stop/transfer inhibition preserved. Energy,
current, preload and release checks pass (`work/n10-pi-descent-v2`, 374.462 s).
The original collapsed screen omitted drivetrain inertia. The actual one-cell
mass matrix, projected along rigid-taut paid/payload motion and the geared
motor/output motion, gives **162.051564 kg effective inertia**, including
38.535645 kg reflected motor inertia. This is not extra gravitational load:
the fixed housing's weight stays on its external support.

The next policy uses that initial-configuration inertia for acceleration
feedforward, while retaining the actual flexible/backlash/current plant and
the same 120 kg gravitational feedforward. It is an explicit rigid-taut
controller estimate, not a replacement plant or an exact inverse loss law.
`work/n10-integral-inertia-screen-v1` passes six direction/loss cases with this
estimate. The old full-plant failure remains; full-plant qualification and
its restarted controller history are still required.

The actual inertia-feedforward descent now passes every original single-run
gate (`work/n10-pi-inertia-descent-v1`, 440.828 s including 94.499 s recorded
RHS preparation). Paid travel is 0.400414899 m, a 0.415 mm final error.
No stop window or brake margin was relaxed. The unchanged refined descent,
fresh-process 0.4-to-2.8 s controller-memory replay and continuous retrieval
are the next qualification witnesses, not results already established.

The missing-inertia control screen separately reproduces the direction of
the retained full-plant overshoot (about 6.0 mm versus about 7.7 mm); it is
not an exact surrogate for elastic/current/rotor dynamics. The corrected
six-case screen is therefore explanatory evidence, not merely a chosen gain.
Thirteen new/legacy inertia/controller-comparison tests pass, source-frozen
(`work/n10-inertia-feedforward-tests-v1`).

The fresh-process motion/settling replay passes, including exact physical
endpoint and exact sampled-controller memory/index at 2.8 s. Maximum replay
energy error is 3.958e-9 J (`work/n10-pi-motion-restart-v1`, 304.932 s).
This is a real 0.4-to-2.8 s replay, not only a serialization unit test.

After that witness, screen actual plant loss fractions 0 and 0.12 with the
same controller (not different estimates of a fixed 0.06 plant), initially
in descent and then the limiting direction as needed. Explicit new fixtures
change only the true loss fraction; initial rest state and every physical
acceptance gate remain unchanged. Budget 1800 s per physical run. The wrapper
is included in source manifests and cannot leak its override to another run.
Passing endpoint screens still require temporal pairs before broad robustness
credit; a failure stays a design outcome rather than a numerical pass.

The corrected descent's refined run passes in 579.718 s. Its 401-sample
comparison passes all state/output, event, phase and controller-memory gates:
paid-length discrepancy 1.463e-11 m, current 1.849e-7 A, event time 2.299e-10 s,
integral-memory discrepancy 1.616e-8 N. See
`work/n10-pi-inertia-descent-comparison-v1`. Continuous retrieval is now running
from that actual source-bound normal endpoint at 4 s; no stores or clock reset.

The source-bound plot `work/n10-pi-control-figure-v1/controller-stop-comparison.png`
was rendered and visually checked. It shows the retained failed traces ending
at inhibited transfer, not fabricated continuations, alongside the corrected
descent's actual late-motion, transfer and hold.

Feedback still observes exact state; sampled integral memory alone does not
complete N12 sensors/control qualification. The clutch is still ideal, and
re-engagement/synchronization remains a separate unresolved issue.

Continuous retrieval now passes all original physical gates from the actual
4 s descent endpoint through 8 s (`work/n10-pi-inertia-retrieve-v1`, 279.363 s).
Travel is -0.400105498 m. Its refined continuation and unchanged-parent pair
are running, followed by a third-cycle guard/cycle attempt. No new synchronizer
is justified solely by the old controller's failed third-cycle guard.

The true-plant loss endpoint descents both pass single-run gates with unchanged
control: fraction 0 gives 0.400716985 m in 541.547 s; fraction 0.12 gives
0.399630367 m in 340.332 s. See `work/n10-pi-loss-zero-v1` and
`work/n10-pi-loss-high-v1`. The refined pairs are now required before calling
these time-qualified endpoint results. These are provisional loss bounds,
not measured motor/gearbox calibration or a continuous envelope guarantee.

The retrieval refined pair now passes all physical, temporal, discrete-phase
and integral-memory gates (`work/n10-pi-inertia-retrieve-comparison-v1`):
401 clocks, maximum paid-length difference 1.512e-11 m, current difference
2.836e-7 A, memory difference 1.868e-9 N. The actual 8 s endpoint passes the
unchanged re-engagement guard (gear relative speed 2.974e-16 rad/s), and the
third descent completes to 12 s without physical reset. Its single-run paid
travel is 0.400358522 m in 316.914 s wall time; refinement remains in progress.

The true 0.12 loss endpoint temporal pair also passes all original gates
(`work/n10-pi-loss-high-comparison-v1`), with 7.823e-12 m paid-length discrepancy
and 1.325e-7 A current discrepancy. Its refined run took 628.661 s. The zero-
loss pair remains in progress. No extra synchronization hardware is selected:
the corrected normal cycle no longer exhibits the old failed third-cycle
entry. Finite-actuator and fault sequencing still require explicit joins.

The third-cycle refined run and pair pass (579.508 s wall for refinement):
paid-length discrepancy 1.375e-11 m, current 1.734e-7 A, memory 1.642e-8 N.
This establishes three consecutive supported cycles through 12 s, not endurance.
The true-zero-loss descent pair also passes (659.633 s refined), with
1.891e-11 m paid-length and 1.109e-7 A current discrepancy. Both loss-bound
retrieval pairs are now scheduled using unchanged controllers and fresh
declared fixtures, completing the direction-by-loss screen rather than
assuming descent bounds cover lifting.

The saved-state plot `work/n10-three-cycle-figure-v3/three-cycles.png` has
explicit all-state parent-continuity checks and source/input hashes. It shows
paid line and actual current, not a fabricated full-person 3D animation.

Both true-plant loss retrieval pairs now pass unchanged gates. Zero loss:
556.294/686.962 s normal/refined, -0.400709736 m travel, maximum paired paid
length error 1.947e-11 m and current 1.109e-7 A. Fraction 0.12 loss:
430.832/461.840 s, -0.398471124 m, paired paid length error 1.407e-11 m and
current 2.679e-7 A. The same controller handles both directions at the two
declared loss endpoints; this is not a continuous uncertain-parameter proof.
Receipts: `work/n10-pi-retrieve-loss-zero-comparison-v1` and
`work/n10-pi-retrieve-loss-high-comparison-v1`.

The new [release-pressure audit](n10-air-supply-design-review.md) limits all
three-cycle hardware interpretations: numerical pad clearance occurs below
the catalogue full-release pressure. Controller/refinement evidence remains
valid for its explicit plant, but actual caliper release is not established.
