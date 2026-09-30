# Fixed-housing bank derivative cost review

The common 1.2 s prefix took 444.436 s in its cycle driver plus 223.278 s
initialization. Extending that unchanged implementation blindly to the
13 s arming candidate is not justified. The testable optimization is only
the numerical Jacobian: skip mechanical mass solves for columns that cannot
affect acceleration in the supported bank, using the existing rates-only RHS.

Full mechanical columns remain for coordinates, velocities, the first three
electrical states, finite thermal stores and active pad positions/velocities.
Other columns still evaluate the same complete heat/electrical/pneumatic RHS.
The fixed-housing/no-moving-piston guard is mandatory. The adapter's known
capacity-friction law, rather than arbitrary state-dependent external forces,
defines this scope. No state is removed from the common integrator and no
force, flow, tolerance, heat gate or event law is changed. This is opt-in,
not the default derivative or an already qualified performance improvement.

Acceptance: compare the whole Jacobian to the full finite-difference oracle,
then complete matched intervals at held, releasing and moving service states.
Compare all states/events/energy and measured total interval cost. Reject a
speedup that loses the physical or numerical gates. Allow 10 minutes per
matched-state investigation; do not launch another long mission beforehand.

Initial focused test receipt `work/n10-fixed-bank-jacobian-tests-v1` fails
because the new test supplies NumPy scalar thermal energies to a contract
requiring native finite numbers. It also unintentionally discovers eight
imported fixture test methods (11 total). Preserve that failed receipt; fix
the test data and module import before claiming the new three checks pass.

The corrected selected run (`work/n10-fixed-bank-jacobian-tests-v3`) contains
six unique new/legacy derivative checks, all passing with unchanged sources
in 9.519 s. Full-matrix parity covers both unconstrained-port and held-port
coordinate layouts with active pad-force dependence and thermal fade. A
separate earlier five-test receipt also includes the active-air-subspace
checks; do not add those counts as independent coverage.

The next matched-interval benchmark explicitly imports historical physical
parameters/states as new diagnostic initial data. It checks envelope integrity
and exact parameter/state copies but does **not** overwrite the historical
source manifest or call the import a qualified cross-source restart. Both
methods run against identical current sources. Its initial, preloaded and
late-release inputs are all supported/held states; released/moving coverage
will still be required before applying the optimization to a full service run.
The interval report must identify `fixed-bank`, not silently report `finite`.

`work/n10-fixed-bank-benchmark-v1` completes all three matched intervals in
529.853 s total, including initialization, with unchanged sources. All end-
state arrays match exactly, as do events/modes; mass and energy gates pass.
The preloaded pair takes 8.772/4.720 s (full/partitioned), and the late-release
pair 9.275/6.705 s. The initial 89.102/9.076 s pair is affected by first-use
setup and is **not** a defensible 9.8x steady-state speedup. Host contention
also limits generalization of these wall-clock costs.

This is useful but not sufficient: held states are covered, released/moving
intervals are not yet. Nor does the measured cost justify blindly running a
13 s arming plus movement cycle with 10 ms solver restarts. The next bounded
question is batching intervals while the integral controller is inactive,
preserving every 10 ms observation/memory tick and the same command function.
Motion-active sampling and all physical event boundaries must remain intact.
This may remove redundant restarts, not lower the control rate or discard
state/history. Validate the batch against the unbatched common trajectory.

The service schedule now owns `charge_before_release_s` explicitly (default
0.2 s preserves the previous timing). New fresh-bank options also record the
release wait, derivative method and inactive batch interval in results and
checkpoints. Timing is validated before expensive physical initialization;
the temporal-pair comparator rejects mismatched numerical settings.

The inactive-memory utility retains each original 10 ms tick. Delayed updates
must have exactly one accepted physical observation, cannot cross into active
motion, and leave the integral output unchanged. A tick at an actual event
boundary uses the current post-event state. Twenty-six selected schedule,
controller and comparison checks pass in 1.265 s; eleven selected wrapper/
sampling/comparison checks pass in 0.958 s. These overlapping suites must not
be summed as unique coverage. The 50 ms common-interval comparison and a
synthetic released/moving interval comparison are still required.

The moving datum is explicitly synthetic: it sets 0.1 m/s paid/payload motion,
consistent shaft speeds, an equilibrated 1.8 mm active piston clearance and
the actual release guard. It does not claim to have performed the release
transition or reached that motion through a controller. Its sole purpose is
to challenge the derivative shortcut outside the previously held subspace.

The released/moving pair now passes (`work/n10-fixed-bank-moving-v1`): all
declared state/event/mass/energy checks pass at unchanged sources, with
23.273 s full versus 3.651 s partitioned interval costs; 257.207 s total
including initialization. As before, first-use setup prevents interpreting
that ratio as a universal performance claim.

The inactive batching comparison **fails** (`work/n10-inactive-batch-probe-v1`).
Both intervals complete and preserve all five sample/memory ticks, energy,
mass and other state gates. Maximum velocity disagreement is 3.37411e-7
against the prospective 1e-7 limit. Costs are 14.658 s (10 ms) and 11.490 s
(50 ms). Do not relax that gate or call the optimization qualified. The modest
benefit does not justify making further batching refinement the critical path.
Park 50 ms batching and reject it in the service driver for now. The next
whole service candidate uses the original **10 ms** interval/control timing
and the checked fixed-bank derivative, with the existing 1800 s cycle budget.
