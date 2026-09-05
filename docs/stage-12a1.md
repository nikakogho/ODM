# Stage 12A-1 — restartable shared timeline reference

## What this adds

The supported-ascent simulation can now advance one physics tick at a time,
save its complete running state as JSON, reload it, and continue. The body,
both lines, both drives, controller timers, battery, temperatures, accumulated
work, and output/event history survive that boundary together.

Think of this as making a reliable save game for the physics calculation.
It prevents future subsystem handoffs from quietly starting a fresh motor,
forgetting a pending fault timer, resetting cable length, or resetting heat.

This is **the first integration checkpoint, not completion of Stage 12A**.
The distributed cable, A6 nonlinear attachment, Stage 11 environment/structure,
and Stage 11B supervisor are explicitly disabled. Enabling those flags is
rejected rather than silently pretending to implement them.

The reference remains a 120 kg person plus 40 kg carried system, with the
Flipsky 63100 140KV motor. Existing unbought geometry and component parameters
remain replaceable. No new hardware recommendation or purchase is made here.

## Verification result

The numerical campaign passes 20/20 equivalence and development gates. All
51 focused tests pass. The full **627/627 repository regression** passes, with
zero failures, errors or skips, exact test-ID coverage, and no source changes
during the run. Four isolated test processes complete it in 333.35 s.
Checkpoint sealing separately repeats the numerical campaign and compares it
with the saved evidence.

- The new solver reproduces all **21,040 numeric values in 526 saved samples**
  exactly. It also matches the unchanged solver's complete summary and events.
- Eleven chained JSON restarts span 0 to 10 seconds, including an initial
  restart, single-tick restart, controller boundaries, active ascent, overshoot,
  and settling. Final traces and summaries remain exactly equal.
- A separate stress test performs 64 repeated randomly spaced restarts.
- Nine before/on/after boundaries check controller scheduling. Single-tick,
  batched, and interleaved independent runs agree.
- Remote timeout, dual-drive power loss, and a stuck encoder reproduce the
  **legacy** fault traces, events and summaries exactly after a restart near
  fault onset. These are not the new Stage 11B coupled fault campaign.
- Halving the physics timestep from 1 ms to 0.5 ms changes final position by
  **0.01147 mm**, peak line tension by **0.1584 N**, and the sampled height-band
  event time by **0 s**. This is a two-resolution check, not an estimated
  convergence order or proof that every future stiff mode is resolved.

The supported reference finishes at a 0.496986 m rise after 10.48 s. The
physics-step maximum overshoot is 60.6396 mm; the older 20 ms plotted samples
show 60.6386 mm. This small difference is sampling, not a changed trajectory.
Peak line tension remains 803.242 N and peak phase current 24.2428 A.

Nominal maximum linear/angular momentum residuals are 2.07e-13 N s and
8.68e-11 N m s. The inherited nominal mechanical-energy residual is 0.1400 J;
the thermal ledger residual is 1.34e-9 J. **The mechanical-energy gate in this
checkpoint applies to the nominal reference, not all fault cases.**

## Important new finding: the fault energy ledger needs correction

Exact equivalence exposed a problem inherited from the older ascent code.
The dual-drive power-loss run reports a 25.7247 J maximum mechanical-energy
residual; the remote-timeout run reports 1.2367 J. The position histories
matching exactly does not make those residuals acceptable.

Inspection identifies inconsistent energy boundaries. The inherited energy
function includes body, projectiles, joint and axial-cable energy, but excludes
drive rotational energy and brake heat. The tension-times-retrieval work
already measures energy crossing that boundary. Subtracting the external
brake's dissipated energy again is inconsistent with that control volume.

`energy_boundary_diagnostic.json` performs a three-timestep, read-only check
of this explanation. It does not change the motion or erase the old residual.
At 1, 0.5 and 0.25 ms, the inherited maximum discrepancies are 25.7247,
25.4505 and 25.3143 J. With the consistent body/cable boundary, they are
0.016974, 0.016998 and 0.017016 J. Thus the dominant discrepancy follows the
extra brake term, but the smaller residual does **not** vanish with refinement.
That remaining error must not be described as solved numerical convergence.
The diagnosis must be followed by explicit body/cable and drive/brake energy
ledgers, actuator work/heat accounting, and refinement tests before treating
the upcoming physically coupled fault cases as validated.

## State, units and ownership contract

| Group | Authoritative running values | Units / meaning |
|---|---|---|
| Clock | `initial_time`, `index`, `dt`, `state.time_s` | Seconds; integer `index` is the next tick to process |
| Body | `state.body_state_26` | Two sets of position (m), quaternion `(w,x,y,z)`, linear velocity (m/s), world angular velocity (rad/s) |
| Projectiles/attachment | `state.projectiles[left/right]` | Position, orientation, velocity, keeper flags, contact history; retained rigid constraints in this reference |
| Cable transport | projectile paid length, output angle/speed; axis retrieved length | m, rad, rad/s; positive axis speed retrieves, positive projectile output speed pays out |
| Drives | `state.axes[left/right]` | Current/command/integral, shaft speed, clutch/limiter state, fault history, heat/work totals |
| Battery | state SOC, bus voltage, battery temperature | Fraction, V, degrees C |
| Controller | `phase`, `phase_start`, timers, target tensions, desired speed/acceleration, brake fraction | Seconds, N, m/s, m/s², fraction |
| Accounting | impulse, work, loss, cooling and extrema fields | N s, N m s, J, and explicitly named SI quantities |
| Diagnostics | evaluations, samples, events | Preserved history and cached evaluations, not additional physical states |

The world frame remains right-handed: x lateral/right, y up, z forward.
Harness/yoke eyes are expressed in the lower-body local frame and rotated to
world space for both line geometry and force/moment application. Body indices
0–12 describe the lower body and 13–25 the upper body; each 13-value block
uses 3 position, 4 quaternion, 3 linear-velocity and 3 angular-velocity values.

The extracted controller's `phase` owns the live phase. The inherited
`state.supervisor_state` and projectile `last_*` values are legacy caches that
the old solver refreshes at finalization; consumers must not mistake them for
live sensing. Live forces come from the current force evaluation. The next
coupling interfaces must make this distinction explicit.

### Scheduler and integration order

At each tick, the unchanged algorithm:

1. Evaluates the current body/line state and executes a controller update when
   the integer schedule requires it, preserving debounce and phase timers.
2. Evaluates forces and constraints, records scheduled output, and checks
   terminal conditions.
3. Advances body/retained-projectile mechanics with RK4.
4. Advances drive currents/speeds, cable transport, brake work, and heat.
5. Updates battery quantities, advances the absolute clock, and accumulates
   momentum/energy diagnostics.

This is the existing split mechanical/electrical algorithm, **not a newly
fully coupled integrator**. Serializing its state does not improve its physics
order. Its ordering and residuals remain subjects of later verification.

The initial absolute time is 72.3352 s and the final time is 82.8152 s. The
starting state is still reconstructed and settled with the Stage 10B procedure
before this reference timeline. That timestamp is inherited bookkeeping, not
proof of a continuous launch-to-ascent event. Resume performs no reconstruction
or settling.

### Input changes and restart rules

Fresh runs consume the editable upstream scenarios and computed physical yoke
geometry. A restart is bound to exact configuration, geometry, case, timestep,
and source bytes. Changing a harness point, mass, command, or component requires
an explicit new run; it cannot silently reinterpret an old saved state.
This preserves the user's freedom to change the design without allowing a
mid-event mass/geometry reset to masquerade as continuous physics.

## Adversarial review and fixes

| Problem found or tested | Resolution / remaining limit |
|---|---|
| Nested lambda default lost its loop-variable binding during extraction | Fixed extraction; unchanged-solver and full-trace equality tests cover the executed result |
| Python immutable-tuple sharing changed graph IDs after restart | Serialize tuples by value while preserving contained mutable references; byte-exact boundary tests now pass |
| Mutable axis aliases could split on JSON reload | Typed object-graph serialization preserves reference identity; independently tested |
| Interrupted step might leave partially updated physics | Mark the running instance unusable; only an earlier valid snapshot can restart it |
| Missing controller timer or energy total could go unnoticed | Require every initialized loop-state field, not just a minimal body/drive snapshot |
| Changed source/input, clock, scheduler, cable length, capstan angle or velocity sign | Reject restart with an explicit error |
| Unsupported classes, cycles, dangling references, extra fields, NaN or infinite physics | Reject; no pickle, dynamic imports, or executable snapshot input |
| Initial minimum-tracker infinity values | Only three named positive-infinity reduction sentinels are allowed; never physical infinities |
| Legacy eye adapter temporarily modifies module functions | Serialize calls through this API and restore on exceptions; concurrent direct old-solver calls remain unsupported |
| Copying the loop could create model drift | Mechanical extraction is reproducible, source-hash bound and tested against the untouched old function |
| Exact equality could be mistaken for accuracy | Separate equivalence gates, refinement results, open faults and physical validation claims |
| Fault brake loss counted across inconsistent energy boundaries | Diagnosed and retained visibly; correction is the immediate next gate |
| Windows regression paths use backslashes | Normalize separators when checking test coverage during sealing; verified against the saved 627-test manifest |

Hashes establish reproducibility and accidental-change detection, not the
authenticity of a maliciously rewritten-and-rehashed result. The codec is for
local simulation artifacts, not an adversarial network protocol. It is also
intentionally verbose and retains historical output; compact long-duration
storage is future work.

## Remaining path through Stage 12A

1. **12A-2: energy boundaries and explicit coupling interfaces.** Correct the
   body/cable versus drive/brake ledger; test braking, power loss, regeneration,
   variable cable stiffness/damping and step refinement. Remove reliance on
   temporary global force routing for the new coupling layer.
2. **12A-3: distributed cable and physical endpoints.** Couple the verified
   cable/guide/termination model to evolving body, capstan and attachment
   endpoints, with stable substeps or a validated reduction.
3. **12A-4: attachment, environment and structure feedback.** Introduce A6
   contact/keeper states and selected environmental/contact modes one at a
   time; validate off-switch reductions and energy/action–reaction closure.
4. **12A-5: supervisory feedback and continuous event.** Drive the actual
   evolving mechanics from measured signals and stop commands; address the
   common-mode bias blind spot, then unite deployment, flight, capture,
   retention, retrieval and stop without state resets.
5. **12A-6: integrated scenario and failure campaign.** Nominal and difficult
   cases, individual/compound failures, parameter and numerical refinement,
   explicit pass/fail explanations and model-scope audit.

Stage 12B still requires traceable measured properties and held-out validation;
unknown geometry, materials, friction, stiffness, motor/controller maps and
thermal properties cannot be replaced by more internally consistent tests.
Stage 12C remains the synchronized auditable 3D interface. Dynamic harness
straps/contact pressures and richer body articulation remain explicit work,
not capabilities implied by the current rigid pelvic yoke.

## Recorded-state figures

![Restart continuity](../simulation/results/stage_12a1/shared_timeline_reference/restart-continuity.png)

![Fault energy-boundary diagnosis](../simulation/results/stage_12a1/shared_timeline_reference/energy-boundary-diagnosis.png)

## Reproduction

```powershell
python simulation/scripts/extract_stage12a_supported_kernel.py --check
python -m unittest simulation.tests.test_stage12a_shared_timeline -v
python simulation/scripts/run_stage_12a1.py
python simulation/scripts/diagnose_stage12a_energy_boundary.py
python simulation/scripts/run_parallel_regression.py --output simulation/results/stage_12a1/verification --workers 4
python simulation/scripts/run_stage_12a1.py --seal
.venv-reports/Scripts/python.exe simulation/scripts/render_stage_12a1_report.py
```

The parallel regression enumerates all tests, executes each file in a separate
process, and verifies exact test-ID coverage and unchanged source hashes. The
one older test group that writes a temporary shared scenario runs alone.
Sealing reruns the numerical campaign, requires exact agreement with the saved
campaign, and checks the full regression against current source bytes.
