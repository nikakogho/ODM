# Stage 12A-2 — reduced energy boundaries and owned coupling ports

Simulation-only checkpoint. This is an energy-accounting and numerical-coupling
gate, not hardware approval or a completed launch-to-stop simulation. The
reference remains a 120 kg person plus 40 kg carried system, already supported
and attached at the start. The Flipsky 63100 140 KV remains the motor assumption;
this work does not add measured motor or gearbox data.

## What changed, in plain language

The previous simulation kept an account of energy going into the person and
cables, but also subtracted heat generated in the external brake. That counted
the brake's effect twice. Removing that subtraction was necessary, but did not
explain everything: retrieving cable changes its effective stiffness, and that
change has an energy term too. The damping calculation also needed to use the
current paid-out length, including when tension clips to zero.

The new implementation separates three accounts:

| Account | What it includes | What crosses its boundary |
|---|---|---|
| Body and reduced cable | Body motion, gravitational potential, joint and cable elastic energy | Cable-retrieval work, moving-length material term, contact work and constraints |
| Equivalent drivetrain rotor | Output-referred rotational kinetic energy | Motor/gearbox work, high-side cable work, tail-side work, brake heat |
| Electrical and thermal | Battery, motor copper/friction loss, ESC loss and cooling | Electrical input and converted mechanical work |

These are not three independent energy sources. The interfaces must agree;
their numerical mismatch is reported rather than filled with invented heat.
The campaign also samples a combined body/cable/rotor balance using the actual
initial and final rotor kinetic energies. Its external inputs are motor work,
tail work, contact/constraint work and moving-length flux; its losses are
motor friction, gearbox loss, brake heat and internal damping. No interface
correction is added to make this combined residual vanish. This additional
check is sampled at output boundaries, not claimed as an every-physics-tick peak.

## Equations and sign conventions

Paid-out cable length `L` increases during payout. Capstan angle and speed in
the drive account are positive during retrieval. Thus `Ldot = -r * omega`.
`chord` is the distance between physical cable endpoints; `radial = chord_dot`.
The retained projectile endpoint is stationary in this checkpoint. If both
endpoints move, `-T * radial` is their combined force power, not the body's
power alone; Stage 12A-3 must split those endpoint ports explicitly.
For a cable with axial rigidity `EA` and a series termination spring `kt`:

```text
k(L) = 1 / (L / EA + 1 / kt)
dk/dL = -k(L)^2 / EA
c(L) = k(L)^2 [c_cable (L/EA)^2 + c_termination / kt^2]
e = max(0, chord - L)
edot = radial - Ldot
T = max(0, k e + c edot), when e > 0; otherwise T = 0
U = 0.5 k e^2
D = (T - k e) edot, when e > 0; otherwise D = 0
P_material = 0.5 (dk/dL) e^2 Ldot
P_retrieval = -T Ldot
P_body_endpoint = -T radial
Udot + P_body_endpoint + D = P_retrieval + P_material
```

`D` is nonnegative, including the clipped fast-relaxation branch. It cannot
always be replaced with `c * edot^2`: if that would produce negative tension,
the force is clipped and the dissipative law changes. The moving-length term
is a property of this variable-stiffness reduction, not new energy created by
the motor. In a future distributed cable it must be replaced or recovered by
the actual material/strain energy crossing the transport boundary. It must
not be included twice.

The body/cable residual is:

```text
E_initial + W_external + W_retrieval + W_material + W_constraint
          - E_internal_damping - E_current
```

Brake heat is deliberately absent from this account. For the separate rotor:

```text
Delta K_rotor = W_drive - W_net_cable_load - W_brake
net_load_torque = (T_high - T_tail) r
W_high_cable = W_net_cable_load + W_tail
```

Both tensions are retained; a tail tension greater than high-side tension
must not silently become a zero net torque. Tail work is an external storage
boundary here, not a simulated storage spool.

## Braking, reversing and the motor

The reduced rotor integrator resolves a zero-speed event within the time step.
If the applied load is inside the brake/stiction holding interval, the
remaining interval has zero motion and zero friction work. Otherwise motion
reverses and friction changes sign. An independent analytic test starts with
`J = 2 kg m^2`, `omega = 3 rad/s`, and `4 N m` brake torque: stopping takes
1.5 s, displacement is 2.25 rad, and all 9 J of initial kinetic energy becomes
brake heat. A 3 s numerical step must not keep dissipating after the stop.

Gear efficiency is selected from shaft **power direction**, not just torque
sign. This matters when the motor applies positive torque while moving
backward. Electromagnetic torque is `Kt * I`; the reduced no-load friction
torque opposes shaft velocity. Its heat is tracked separately from winding
`I^2 R` and gearbox loss. Controller feedforward uses the inverse branch and
the intended direction at rest, so it can leave the holding interval during
the return from overshoot. The current loop, control gains and completion
criteria remain inherited rather than retuned for a convenient result.

The underlying motor conversion is bidirectional; resistance, friction and
inertia belong in separate storage/loss elements. This separation follows
[MIT's permanent-magnet motor modeling notes](https://ocw.mit.edu/courses/2-141-modeling-and-simulation-of-dynamic-systems-fall-2006/307d7151ccf4eba25289e17da2a3fe56_dcpmm_basics.pdf).
Constant gearbox efficiencies and the zero-speed holding interval are our
provisional reduced model, not manufacturer-certified breakaway behavior.

If the battery cannot accept the requested regenerative power, or requested
discharge exceeds the algebraic battery model, the new layer raises an
explicit scope error. It does **not** silently discard power, claim a safe
stop, or assume an unmodeled dump resistor exists. A disconnected clutch or
tripped limiter is likewise rejected: the free motor rotor is not yet a
state in this supported reference.

## Owned state and reproducibility

`stage12a2_owned_kernel.py` is reproducibly extracted from the sealed reference
and its force-evaluation helpers. New force and energy calls route through an
instance-owned `PhysicsPorts` object. Stepping no longer temporarily patches
module functions; the pre-timeline reconstruction still uses the historical
adapter and remains a separate limitation. A test makes the old global force
lookup and global patch context throw if the owned running kernel touches them.

`legacy` mode keeps the inherited numerical operations, providing an exact
off-switch reference. `consistent` mode enables the declared corrections.
JSON restarts include the energy ledgers and controller/event memory, bind the
mode, inputs and source bytes, reject changed or noncanonical state, and carry
explicit false hardware/motion/support-release authorization flags.

The campaign source checks retain the old sealed hashes for old files and
allow newly added modules. A checkpoint is sealed only after a fresh campaign
matches the saved one and the complete regression passes against unchanged
sources. Hashes are reproducibility checks, not malicious-tampering protection.

## Verification results and outstanding issues

The completed numerical campaign passes **20/20 acceptance gates**. The fresh
full regression passes **670/670 tests**, including **43 focused tests** for
this stage, with zero failures, errors, skips or expected failures. Test-ID
coverage is exact and source hashes are unchanged during the 594.36 s
regression run. These counts are software/model verification, not validation
of real hardware. The sealing command independently repeats the campaign and
requires exact agreement with both saved numerical artifacts before issuing
the checkpoint.

The saved campaign and regression are the authoritative pass/fail evidence.
The accepted default for the new layer is **0.5 ms**, with 0.25 ms used for
refinement. A 1 ms power-loss run failed the fixed 0.02 J interface-work gate
(0.03554 J); the corresponding 0.5 and 0.25 ms discrepancies were 0.01756 and
0.00873 J. The tolerance was not raised. The coarse failure stays in the
campaign as an explicitly unaccepted resolution, not a hidden discarded run.
The legacy off-switch retains its original 1 ms default. Explicitly requesting
1 ms in the new API is possible for diagnostics, but is outside this accepted
fault-resolution contract.
The 0.02 J limit is a numerical acceptance bound for this reduction, not a
human-safety criterion or a tolerance supplied by a hardware manufacturer.
Only the stated 0.5 and 0.25 ms configurations are exercised as accepted runs;
a different timestep, hardware parameter set, geometry or controller still
requires its own gates. Editable inputs are not universal validation.

The campaign runs nominal motion and dual-drive power loss at 1, 0.5 and
0.25 ms, plus heartbeat-loss and stuck-encoder faults. It checks motion,
body/rotor/electrical/thermal residuals, passive heat, coupling refinement,
the old trace, controller-boundary restarts and a restart during brake buildup.
Unit tests add 1,000 seeded cable states, 2,000 seeded drivetrain states,
four motion/torque quadrants, analytic derivatives, static holding, reversal,
time partition invariance, battery limits and corrupted restart inputs.

| Problem or limitation | Disposition |
|---|---|
| Brake heat subtracted twice | Separate body and rotor boundaries |
| Variable cable stiffness term absent | Explicit moving-length term; derivative/identity tests |
| Damping used the reference length | Evaluate at the same current length as cable force |
| Zero-tension relaxation ignored | Passive clipped-law loss, including slack boundary tests |
| Finite step crosses zero speed | Resolve stop/reversal within the step |
| Gearbox torque-sign branch wrong during reverse motion | Power-direction branch and matching inverse feedforward |
| No-load friction absent from thermal/electrical account | Separate electromagnetic work and friction heat |
| Tail-side work hidden | Explicit signed tail boundary; no storage spool claim |
| Tail-dominated slack retrieval outside the supported case | Component port permits signed net load; inherited ascent-controller feedforward still assumes high-side tension exceeds tail tension |
| Global force adapter could interfere across worlds | Instance-owned running ports; legacy pre-run reconstruction remains |
| Body/drive are operator-split | Report interface work mismatch and require timestep refinement; not exact fully coupled dynamics |
| Nominal overshoot is about 61 mm | Remains an open control-performance issue; not tuned away in this checkpoint |
| Battery cannot absorb regeneration | Reject unsupported power allocation; dump-load/current-control response remains future work |
| Limiter opens or clutch disengages | Reject unsupported independent-rotor state; do not certify fault coverage for it |
| Limiter trip detection near its threshold | Still inherited screening, not a validated new shaft-torque/slip model; the campaign does not qualify threshold-edge behavior |
| Generic current-loop and efficiency maps | Provisional; motor inductance, switching, bus transients and measured four-quadrant limits remain absent |
| Legacy `dual_drive_power_loss` scenario name | Means drive-current command loss with current decay and brake application, not a modeled disconnected DC bus or controller brownout |
| Zero-speed gearbox/brake torque sharing | Reduced holding interval defines motion/work; individual static reaction sharing and housing loads are not resolved |
| Equivalent inertia without housing reaction | Energy tests do not establish full physical angular-momentum coupling |
| Body/harness simplification | Two rigid body segments and physical pelvic-yoke eyes, not deformable harness straps or tissue pressure |
| Initial attachment/support reconstructed | Still not continuous launch/capture/retrieval/stop |
| Internal tests mistaken for empirical validation | Hardware-predictive and physical authorization flags remain false |

### Development failures retained in the record

The first owned-kernel extraction missed one qualified global line-force
lookup; the routing list was corrected and the explicit no-global-lookup test
now exercises it. The first reverse-motion integration stalled above target:
correcting gearbox branches alone was insufficient without matching controller
feedforward and velocity-opposing motor friction. Those were corrected without
relaxing completion criteria.

One randomized cable test initially generated an impossible negative chord
length; the model correctly rejected it. The valid-state generator was fixed,
and invalid-length rejection remains a separate test. The first campaign also
used the wrong expected terminal-state string in its report check; every
recorded fault actually ended in `I2_2C_FAULT_BRAKE_HELD`. The report assertion
was fixed. Neither of these test-harness corrections changes simulated physics.

`failed_audit.json` retains the exploratory 1 ms campaign, including its real
interface-tolerance failure and the obsolete terminal-string assertion. The
later accepted campaign keeps the coarse failure as a named rejection while
requiring the same energy tolerance at the finer resolution. A regression run
whose source hashes changed during the timestep-default update was not used
for sealing; the final seal requires a fresh unchanged-source regression.

## Numerical interpretation

The accepted 0.5 ms reference produces these results; they describe this
already-supported scenario and provisional parameters only:

| Quantity | Nominal ascent | Drive-command loss at 2.5 s |
|---|---:|---:|
| Final rise from supported start | 0.497000 m | 0.055068 m |
| Maximum overshoot above nominal 0.5 m target | 60.56 mm | Not applicable |
| Peak line tension | 803.20 N | 939.75 N |
| Descent after the fault | Not applicable | 11.20 mm |
| Maximum body/cable energy residual | 0.00000924 J | 0.00020153 J |
| Maximum interface-work mismatch | 0.00322679 J | 0.01756414 J |
| Maximum sampled combined mechanical residual | 0.00321827 J | 0.01763517 J |
| Accumulated brake heat, both axes | 0.00044498 J | 19.71201 J |

The old approximately 25.7 J fault residual was not evidence of 25.7 J of
unexplained physical energy: its body/cable account wrongly included external
brake heat. The new fault trajectory and brake heat also change because the
reduced reverse-motion/friction law is corrected. Comparing the old and new
brake numbers is therefore not an isolated accounting-only ablation. The
legacy off-switch is the separate exact equivalence check.

Halving 0.5 ms to 0.25 ms changes final position by approximately 0.005 mm in
the nominal case and 0.129 mm in the drive-command-loss case; the corresponding
peak-tension differences are approximately 0.038 N and 0.719 N. The remaining
interface error is roughly first-order in timestep, consistent with an
operator-split body/drive integrator rather than a fully simultaneous solve.

![Recorded energy-port verification](../simulation/results/stage_12a2/energy_ports/energy-ports-verification.png)

## Next gate

Stage 12A-3 couples distributed cable, guides, terminations and physical moving
endpoints. Its off-switch must recover this reduced model; transport/material
energy and high-/tail-side work must reconcile before its additional physics
can be accepted. Attachment/environment feedback, full supervisory feedback,
and a reset-free launch-to-stop scenario remain later Stage 12A checkpoints.
Measured calibration and held-out validation remain Stage 12B; the auditable
combined 3D interface remains Stage 12C.

## Reproduction

```powershell
python simulation/scripts/extract_stage12a2_ports.py --check
python -m unittest simulation.tests.test_stage12a2_energy_ports -v
python simulation/scripts/run_stage_12a2.py
python simulation/scripts/run_parallel_regression.py --output simulation/results/stage_12a2/verification --workers 4
python simulation/scripts/run_stage_12a2.py --seal
.venv-reports/Scripts/python.exe simulation/scripts/render_stage_12a2_report.py
```
