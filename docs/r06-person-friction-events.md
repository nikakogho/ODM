# R06 brake/clutch events with an articulated person

The previous fixed-friction-phase implementation assumed the final two state
coordinates were clutch/brake heat. That assumption is false after appending
person coordinates, velocities and body/strap heat. Reusing it unchanged would
corrupt body state. The new explicit-layout phase validates the two heat slots
against the actual-current drivetrain prefix and leaves person state intact.

Three phase tests pass: exact old-layout derivative/force parity across 12
states, agreement with actual Coulomb selection with the person attached,
non-mutation and heat ownership, and rejection/probing of capacity crossings.
Three event tests also pass (119.90 s): exact old-layout event/state parity,
separate-person brake arrest with a second solver/half step, and invalid input
rejection. These are bounded software checks, not full supported stopping.

The first-event solver retains the actual continuous state, original physical
heat ownership, signed numerical cable defect, fixed friction mode and event
identity. It uses the existing exact carrier lock map. It returns at the first
zero-slip or capacity root; it does not hide a mode switch or project real slip
away. Geometric closure is measured on accepted solver states, not on numerical
Jacobian perturbations.

The full-stiffness supported-person campaign `work/r06-person-brake-event-v1`
starts from a **fresh, explicitly perturbed reference**: 1 mm/s payout, motor and
gear exactly synchronous with that payout, otherwise the supported 120+40 kg
fixture. A 150 N m assumed brake is applied instantaneously. It compares 8/16
cells and 16-cell temporal refinement over a maximum 5 ms. This is not a saved
lift-to-stop continuation, a finite-actuator model, or fall-arrest certification.
The campaign was running when this protocol was recorded.

## Full-stiffness first-event result

V1 passes all nine declared gates. The brake reaches zero reel slip at
approximately **1.179 microseconds**, with about **1.27 microjoules** of brake
heat. Mesh event-time difference is 1.05e-16 s; tighter-tolerance full-state
difference is 7.72e-10. Accepted cable closure is below 6.67e-16 m and total
energy error below 4.66e-10 J. A separate command-callback test passes exact
constant-command parity and proves the callback receives a non-mutating copy.

The very short event is **not a claim that a human or real brake stops in a
microsecond**. Only the small imposed reel-rate perturbation is arrested here;
the person starts at rest, the drive remains powered, and brake torque is
applied as an ideal step. Finite actuator response, subsequent load transfer,
brake-only holding and the actual saved moving-person trajectory remain to be
joined. The result validates event localization and heat ownership under this
precisely limited perturbation, not realistic stopping performance.

## Continuous events and finite capacity (21 September 2026)

`person_event_continuation.py` now continues the same appended-person state
through a friction event and into the next mode. Physical heat, signed cable
defect and roundoff-only projection work are separate ledgers. The existing
full-mass-matrix event synchronizer is used; real slip is not projected away.
Pure command/capacity callbacks receive absolute simulation time and copied
state. The first-event solver also supports a time-varying capacity callback.

The focused suite passed **14 tests in 61.502 s**: old-layout exact event and
derivative parity, second-solver/half-step person arrest, body/drive heat
ownership, invalid inputs, constant callback parity, event-to-hold continuity,
and a finite-ramp whole-interval versus split-interval comparison. These tests
include soft fixtures and are not a supported-person braking qualification.

`brake_capacity_profile.Profile` is an explicitly assumed delayed linear
capacity envelope. Its default 150 N m over 50 ms is **not measured actuator
performance**, coil dynamics, or a qualified purchasable brake. It reproduces
the earlier Stage 4 envelope without claiming additional hardware evidence.
The new `run_person_brake_ramp.py` campaign continues actual saved, verified
moving-person states for the first 5 ms of that ramp, retaining the powered
position controller. It requires fresh output and records source/input hashes,
8/16-cell comparison, tolerance refinement, energy and heat checks.

Limitations remain explicit:

- No persistent, source-bound hybrid checkpoint schema yet.
- No automatic free-port activation across a delayed command discontinuity.
  The present ramp starts at the interval boundary with an explicitly known
  reel-slip sign; delayed activation requires a scheduled split/mode update.
- No claim of completed motor-unloading, brake-only hold, electromagnetic
  response, finite receiver strength, tissue safety or full lifecycle coverage.
- Any unresolved zero-time event, unchanged event mode or event-budget overflow
  fails instead of silently skipping time.

### Saved moving-person ramp result

`work/r06-person-moving-brake-ramp-v2` passes seven declared gates and 11
focused tests. The 5 ms continuation starts at the previous 100 ms moving
endpoint, with every physical coordinate and heat state retained. The brake
capacity reaches only **15 N m**, not 150 N m. It generates about **0.02847 J**
of heat; the reel is still slipping and the powered person is still rising.
No arrest event occurs. This is consistent with testing the beginning of brake
application, not a completed stop. Mesh differences are 2.32e-8 m in person
position and 5.99e-7 m/s in person speed; temporal full-state difference is
3.14e-6 (mixed coordinate diagnostic), energy error below 4.66e-10 J.

V1 is retained as a runner-construction failure: it attempted to deserialize
a nonexistent policy class before any continuation case ran. V2 rebuilds the
existing policy from the unchanged initial fixture and checks its serialized
parameters against the parent before using the saved moving state.

The next application campaign extends to the entire 50 ms ramp in 5 ms
continuous chunks. Unlike V2's local energy difference alone, it imports the
parent's accumulated numerical defect and checks against the original pre-lift
energy reference as well. Actual-current monitoring and every saved temporal
comparison are included. These are prospective requirements, not a passed run.

`rotor_unload_adapter.py` reuses the existing motor-unloading controller with
the actual rotating drivetrain's relative shaft coordinates/current/bus. It
does not substitute the reduced reference plant for the real joined plant.
Two unit tests pass: exact reference-command parity over five times without
state mutation, and correct layout/relative-coordinate handling with malformed
input rejection. It has not yet qualified unloading the supported person.

### Full application after the person stop

`work/r06-person-stopped-brake-ramp-v1` passes **nine gates and 11 tests**.
It starts at the verified 0.7 s stopped-person endpoint and continues to
0.75 s, completing the assumed 50 ms ramp. The brake reaches zero reel slip
at about 0.7003182 s and remains locked. At that instant capacity is about
0.955 N m, because the motor still supports almost all of the load. This is
**not a test of arresting a falling person with a 0.955 N m brake**.

The full ramp reaches 150 N m available capacity. Actual current peaks below
65.739 A. Original pre-lift energy-reference and local-continuation checks both
pass, including the carried numerical-defect and projection-work ledgers.
Mesh endpoint person-position difference is 3.27e-7 m, speed difference
6.53e-8 m/s; maximum saved temporal full-state difference is 1.88e-7.
No physical state or strap preload was reset at the handover boundary.

The next campaign, `run_braked_rotor_unload.py`, keeps both friction ports
engaged while reducing motor preload over a declared 150 ms horizon. It
checks the same full plant at three mesh/tolerance settings, original energy,
current, and final sampled rotor/current/mesh-torque quietness. Three quiet
samples spanning 10 ms are **not** a continuous dwell certificate or permission
to disconnect anything. No clutch disconnection or electrical isolation occurs
in that campaign; subsequent guarded switching remains separate work.

### Powered unloading result

`work/r06-person-braked-unload-v1` passes eight declared gates and the two
adapter tests. It continues to 0.9 s without resetting any physical state.
Final motor current is about 8.66 microamps and gearbox mesh torque is about
-0.000940 N m. Maximum saved temporal full-state difference is 2.40e-6 and
person mesh-position difference is 3.34e-7 m. Original energy-reference checks
pass. Both friction ports stay locked; electrical supply remains connected.

The person's total speed briefly reaches about 1.314 mm/s during unloading
and ends at 0.666 mm/s. The earlier 1 mm/s stopping threshold is an endpoint
criterion, not a claim that the compliant person stays motionless throughout
transfer. The quiet-motor criterion passes only for the stated saved samples.
An additional saved-state reaction recomputation is being run to directly
check the brake load instead of inferring it from the small motor current.

The reaction recomputation `work/r06-person-transfer-reactions-v1` passes six
checks: the final brake reaction is **109.629 N m**, below the assumed 150 N m
capacity, while mesh torque is below 0.001 N m. This is a recomputation using
the same physical equations, not an independent physical model. The inspected
`work/r06-person-transfer-visual-v1/load-transfer.png` shows this load transfer,
current unloading and residual person speed separately.

### Explicit switching boundary and sampled guard

The continuation now has a separate `command_boundary` operation. It chooses
the new friction mode while preserving the entire physical state, clock and
energy ledgers exactly; command records cannot claim projection work. Ordered
event history must form a continuous mode chain. The operation does **not**
itself authorize disconnecting a load: its caller owns the supervisor and
command/topology provenance. No persistent restart certificate is implied.

Seventeen focused tests pass after this extension (54.312 s), including the
existing missing/stale/repeated/uncertain observation guard tests, ramp split
parity and explicit command switching. A new unit test initially constructed
a supposedly stationary state using a fixture whose default payout was
0.1 m/s. The selector correctly returned a slipping brake. The test fixture
was corrected to zero initial speed; a separate test explicitly verifies that
real moving slip is not erased by a command boundary.

The prospective actual-plant switching campaigns use 1 ms observations over
12 ms, the existing 10 ms quiet guard, and a separate 1 mm/s person/carrier
translation check. Nominal eligible switching opens the ideal clutch and
isolates the battery/ESC with the existing snubber path, followed by a 20 ms
hold. Missing observations must refuse switching and leave both friction
ports engaged. These are ideal scheduled switch tests, not a realistic clutch
release-time, relay contact, brake fault or endurance qualification.

Both actual switching campaigns now pass **eight gates and 17 tests each**:

- `work/r06-person-isolated-hold-v1`: the guard permits disconnection in all
  three numerical cases; the clutch becomes free, the brake remains locked,
  and the battery/ESC are isolated with the existing snubber path. The same
  state continues for a 20 ms hold to 0.932 s. Final person total speed is
  0.963 mm/s. Temporal full-state difference is 3.99e-9 and original energy
  accounting passes.
- `work/r06-person-missing-observations-v1`: every case refuses disconnection,
  retains both locked ports and stays powered. Temporal full-state difference
  is 1.27e-10. Missing data cannot manufacture guard dwell.

These establish a **short simulated isolated brake-only hold** after the
continuous lift/stop/application/unload sequence. They do not establish
indefinite holding, realistic switch timing, measured sensing, brake-failure
tolerance, real receiver strength or suitability for lifting a person.

The separate `work/r25-person-lifecycle-chain-v1` audit passes six checks and
three fault-injection tests. At each numerical setting it joins 103 saved
states over 0.932 s, verifies exact physical equality at all three campaign
boundaries, preserves earlier event history and nondecreasing heat, checks
the parent-file hash links and independently recomputes all four endpoint
energies against the original pre-lift reference. Maximum error is below
2.10e-9 J. Boundary state resets, altered clocks/events and internal heat resets
are rejected by tests. This is a continuous **ideal-anchor** chain, not a
full launch-to-attachment lifecycle or a compliant-receiver lifecycle.
