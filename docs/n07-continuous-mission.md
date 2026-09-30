# N07 — continuous single-line mission (reduced checkpoint complete)

## Current-inventory follow-up, 30 September evening

Completed numerical seal: `work/n10-current-package-seal-v1/summary.json`.
All nine checks pass, including supported 1e-7/1e-8 tolerance and 2/1 ms
maximum-step comparison to 35.18 s and exact motion/hold replay endpoints.
The 0.495549 m supported rise is reproducible. The free-body geometry failure
is preserved, not converted to a full-machine pass. Both suffixes use the
same normal launch prefix; launch has its own tolerance-only comparison.

The historical checkpoint below does not qualify the changed 66.743 kg
package. A new explicit reduced adapter retains that original complete listed
inventory plus the 120 kg person, including the distinct clutch input/output
rotor inertias. Initial air is sealed carried mass, guide/traverse components
are rigid inventory, and the free cable is an equivalent one-cell span. The
annulus radius is up to 9.03% above the selected single-layer radius. These
are declared diagnostic reductions, not completion of the air, tooth-clutch,
single-layer/curved-guide or full mission joins.

Nine focused reduction/support tests pass (`n10-current-inventory-tests-v3`).
V1 retains a missing electrical-side rotor-inertia update; V2 retains a
five-result unpacking error. Their otherwise passing legacy model checks
are not counted as a passing combined regression.

`work/n10-current-package-launch-v1` reaches the receiver and retains it at
0.877043 s, completing to 2 s with unchanged sources and an energy residual
below 2.87e-6 J. Peak cable tension is 4152.894 N and paid material is
11.944027 m. This is the conditional 500 J force profile, not a selected
launcher. The actual same-state continuation now runs two branches: retained
guides and all transverse/attitude guides removed at lift start. Both record
each strap's actual tension and geometry and explicit fixed-coordinate lists.

The first free branch expires its interval budget during cold compilation
before any physical advancement. It is retained as failed, not a physical
instability. The separate warmup helper evaluates the unchanged RHS without
advancing the state, records setup cost, and preserves the 120 s physical
interval budget. Body/equipment review
uses actual saved poses and oriented box proxies; seven focused support/
geometry-review checks pass. Overlaps will flag missing geometry/contact
physics rather than inventing a contact force after the fact.

### Geometry defect found before mission completion

The initial recorded-body review found the original battery box overlapping
the rigid torso proxy by a 0.125 m separating-axis projection margin. Both
running suffixes were deliberately stopped; their termination receipts identify
the last durable join checkpoint. Neither is a completed supported or free
mission. The tighter original launch also retains a cold-compilation interval
timeout before advancement; there is no useful reason to repeat that layout.

A bounded search moves **only the battery**, from `[0, 0.22, -0.20]` to
`[0, 0.30, 0]` m in assembly coordinates. It preserves the person, every strap,
all masses and all other components. Of 126 positions, 31 clear the body and
every other rigid equipment box by at least 0.01 m; the minimum-translation
choice has minimum projection clearance 0.04 m. This does not supply mounts,
wire routing, dynamic clearance or fitted human geometry.

Evidence: `work/n10-battery-layout-v1`, two selected layout tests, and five
selected initial-body/review tests in `work/n10-relocated-preflight-tests-v1`.
The latter also verifies that the old battery overlap is still rejected.
The corrected launch requires this initial preflight, compiles its unchanged
RHS without advancing the physical state, then retains the original 120 s
interval budget. Its new launch and mission results must be assessed on their
own source-bound artifacts; they cannot inherit the original layout's pass.

### Actual supported/free outcomes

`work/n10-relocated-supported-v1` completes at 35.18 s with 0.495549 m person
rise and more than ten seconds of isolated holding. All of its stated current,
energy, travel, hold and continuity checks pass; recorded body/equipment boxes
do not intersect. The physical actuator and cable reductions remain in force.

The corresponding free branch is **not a wearable pass**. Its guide-release
checkpoint is at 16.98 s (the first subsequently recorded free frame is 17.00 s).
By the 17.08 s observation the equipment has rotated 19.194 degrees and the
battery, rear frame bar, left limiter and left disconnect proxies intersect
the torso box. This is the first sampled intersection, not an exact contact
onset time. The later nominal run reaches only about 0.10 m rise and rejects
brake handover at 32 s, but motion after the first intersection is outside this
no-contact model's useful predictive scope.

`work/n10-released-prefix-check-v1` branches from the **actual unchanged**
16.98 s physical checkpoint, changes only declared numerical settings, and
repeats the next 0.1 s at 1e-7/1e-8 with 2/1 ms maximum steps. Both reproduce
the intersection; maximum position difference is 1.32e-11 m and angle-coordinate
difference 1.67e-11 rad. Its explicitly truncated runs retain a failed full-
mission verdict; their separately declared short-prefix comparison passes.

`work/n10-release-load-path-v1` recovers the existing equations' constraint
reactions at that checkpoint: approximately 438 N fore/aft support force,
carrier restraint torque `[521.177, 0.207, 313.368]` Nm and person restraint
torque `[-106.211, 0, 0]` Nm. Both vertical cradle forces are zero at the exact
release instant; the person later falls back onto the cradle. This is not an
unreleased vertical-support artifact. Ideal clutch torque is about 87.6 Nm,
inside its assumed 120 Nm capacity, so that capacity limit is not this failure.

The runtime has **two** tension-only point straps. The separate old eight-
branch static/structure candidates have not been joined to this 66.743 kg
moving package. They must not be described as its harness. The required next
physical detail is an actual load-carrying harness/contact/pickup geometry.
The entire initial gas weighs only 0.699 N; this weight comparison does not
bound transient exhaust impulse and does not close the moving-air join.

The broader selected regression now passes 85 tests in 91.598 s. Its retained
first attempt had nine stale source-bound fixture errors. Unit fixtures now
construct an explicitly synthetic current model rather than relabelling an
old trajectory; the actual mission/restart artifacts remain separate evidence.
Two load-reaction tests independently compare the algebraic projection with
a direct saddle-point solve. Supported refinement and longer exact replays
are separate numerical seal obligations, not implied by those test counts.

## Historical reduced checkpoint

The entry is N06's source-bound retained-projectile restart at 2 s, not N05's
fresh equilibrium. Its 10.689014 m paid material, approximately 2.204 m slack,
receiver deflection, circuit/rotor state, dissipated work and clock survive.
`scripts/n07_mission.py` records a digest of that exact handoff state.

The launch bench becomes two explicit unilateral vertical cradle contacts for
the carrier and rigid person. Their initial potential is zero, so activating
their compliance changes no stored energy or velocity. They can push upward
when compressed but cannot pull either body down. Transverse and attitude
guides remain; this is an early supported integration witness, not N13 free
suspension. The cradles are declared test supports, not invisible person lift.

Sequence under investigation:

1. Require actual receiver retention and zero relative drive/drum speed.
2. Engage the finite-capacity drive, release the drum brake and retrieve actual
   excess material. Slow retrieval near slack exhaustion.
3. Detect tension, ramp preload and require actual separation from both
   supports. Do not reinitialize rope extension or strap rest lengths.
4. Settle, retrieve the remaining material needed for about 0.5 m person rise,
   stop, apply the sampled brake command, unload motor/mesh and isolate only
   after actual current/torque guards pass.
5. Hold for more than ten seconds. A miss/failure inhibits weight transfer.

The final focused regression has 84 passing tests (`work/n07-regression-v3`,
45.64 s), covering the join, passive support, current/energy ownership,
small-step reference agreement, restart integrity and independently clocked
controller decisions and the seal/replay checks. These counts
are not a full N16 regression or a complete-mission qualification.

## Retained diagnostic failures and fixes

1. `work/n07-slack-probe-v1`: deliberately short 6 s horizon. Its complete-
   mission gate fails even though the covered slack recovery is numerically
   sound. No full lift is inferred from it.
2. `work/n07-full-probe-v1`: unreachable preload handoff. The minimum take-up
   speed and proportional gain supplied only about 8.25 N near zero speed,
   while the controller waited for 30 N. The diagnostic was stopped and its
   incomplete status retained. The corrected 5 N detection threshold is below
   the available 6.25 N feedback contribution; input validation rejects the
   earlier combination. This is a controller fix, not an acceptance-gate change.
3. `work/n07-full-probe-v2`: full mission completed in 603.68 s wall time,
   finishing at 28.64001 s simulation time and 0.502015 m person rise. Current
   peaked at 48.8295 A and energy error stayed below 6.374e-6 J, but hold speed
   reached **0.008233 m/s**, failing the unchanged 0.005 m/s limit. The fixed
   1.5 s stop dwell applied the brake with about 0.010 m/s person motion still
   present. The resulting small-amplitude bounce is a device/control failure,
   not a numerical success to relabel. A fresh-process hold restart reproduced
   its complete final physical state and controller exactly.

The V3 correction requires a full second in which accepted-step/midpoint
speeds of the carrier, person, projectile and paid material all remain below
0.001 m/s before brake transfer, after at least the original 1.5 s stop dwell.
A 12 s stop timeout rejects a controller that cannot settle. This does not
reset velocities, add damping or change the 0.005 m/s hold acceptance gate.
State-dependent phase decisions use a persisted 20 ms clock, independent of
the integration interval and retries. The 5 ms brake ramp clock is separate.
These are exact-state controller reductions; sensor realism remains N12.

## Completed V3 qualification

`work/n07-seal-v3/summary.json` passes every category: engineering outcomes,
event/output refinement, fresh-process restarts, focused regression and miss
inhibition. The nominal run finishes at 31.18 s with 0.495932368 m person rise,
10.5 s isolated hold, peak hold speed 0.000220438 m/s and peak current
48.829472 A. Maximum energy discrepancy is 6.370e-6 J. Overshoot and projection-
work checks pass separately; projection work cannot disguise added energy.

The finer suffix uses rtol=1e-8 and maximum step 1 ms, versus 1e-7 and 2 ms.
Maximum phase/port event time difference is 2.402e-12 s; final body position
difference is 5.15e-11 m. Both fresh-process resumes (settle and isolated hold)
match the full final physical state and controller exactly. The suffix
comparison deliberately uses the same N06 final state; N06's separate sealed
campaign supplies launch refinement. This is not a new fully refined
distributed-cable trajectory from time zero.

Wall times including compilation: nominal 634.14 s, refined 995.28 s, settle
resume 425.55 s and hold resume 278.29 s. These overlap on the same host and
are not clean isolated throughput benchmarks. They exceed the ten-minute
exploratory target in the full/refined runs but remain inside the explicitly
declared 30-minute mission budget. The additional cost was justified to finish
the first joined mission and discriminate the hold-controller failure; further
same-case tolerance polishing is not the next priority. N09/N16 must revisit
runtime as spatial detail grows.

The trace exporter verifies identical q/v/circuit and time at the N06/N07
handoff, plus the source history digest. The resulting 1,590-frame nominal
trace starts before launch, without resetting slack, stretch or energy.
`work/n07-replay-v3/replay.html` shows nominal, miss and retained failed-hold
cases. Browser checks confirmed final time, rise, current, isolation, zero
cradle reaction, line/receiver force and the miss's inhibited final state.
The guides/cradle are visible; the old failed trace remains labelled failed.

## Reproduction and remaining limits

```text
python -m scripts.n07_mission --from-launch work/n06-qualification-v2/hit --output NEW_NOMINAL
python -m scripts.n07_mission --from-launch work/n06-qualification-v2/hit --output NEW_REFINED --tolerance 1e-8 --maximum-step .001
python -m scripts.n07_mission --resume NEW_NOMINAL/settle-boundary.json --output NEW_SETTLE_RESUME
python -m scripts.n07_mission --resume NEW_NOMINAL/hold-boundary.json --output NEW_HOLD_RESUME
python -m scripts.n07_mission --from-launch work/n06-qualification-v2/miss --output NEW_MISS
python -m scripts.n07_qualification --output NEW_TESTS
python -m scripts.n07_seal --nominal NEW_NOMINAL --refined NEW_REFINED --resume NEW_SETTLE_RESUME --resume NEW_HOLD_RESUME --miss NEW_MISS --regression NEW_TESTS --output NEW_SEAL
```

Use the pinned repository environment and one BLAS/OpenMP thread. All output
paths must be fresh. Replay generation uses `n07_trace` followed by
`n07_replay`; the latter also accepts `--failed-hold` to retain the comparison.

Exact-state control, rigid person, one-cell slack and ideal transverse/attitude
guides remain declared reductions. N08/N09, N11 and N12 must address them.
The N06 actuator and failure-law uncertainties are inherited, not solved by
integration. A missed capture inhibits weight transfer; its subsequent safe
projectile recovery is not established. N07 is not a hardware, arbitrary-wall,
free-suspension or full-system acceptance gate.
