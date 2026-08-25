# Current-stage audit and Stage 8 readiness decision

## Decision

Stage 7 is ready to be used as the planar development dependency for Stage 8A.
It is **not** hardware-predictive and it does not establish that a person can be
lifted safely. The audit found correctness defects in the old Stage 7 evidence;
they were corrected and a new hashed run was generated. The audited run passes
all 17 Stage 7 development checks.

The original Stage 8 description mixed two changes that are easier to verify
separately. It is now split into:

1. **Stage 8A, 3D mechanics kernel:** rigid-body 3D geometry, constraints,
   unilateral cables, provisional reduced harness and conservation ledgers.
2. **Stage 8B, coupled 3D dual-winch system:** reconnect Stage 5/I1 motor, ESC,
   battery, gearbox, clutch, brake, limiter, controller and thermal states to
   the exact Stage 8A cable state.

This audit authorizes and starts Stage 8A only. Stage 8B, A5 and I2 remain
future approval gates.

## What was examined

The review covered the roadmap and all completed Stage R, Track A and I1
documents; every current scenario schema; the Stage 6 and Stage 7 dependency
chain; the Stage 7 equations, runner, tests and saved histories; the exact-input
template; and the assumptions that would be inherited by a 3D model.

"All possible problems" here means every identifiable modeling, numerical,
data, integration and interpretation problem in the current repository. It
cannot mean every unknown physical failure that could exist in an unbuilt
system. Unknowns are therefore retained as explicit gates instead of being
silently treated as solved.

## Problems found and corrected now

| ID | Problem found | Why it mattered | Correction and evidence |
|---|---|---|---|
| C-01 | Stage 7 accepted only a Stage 6 scenario hash, not the Stage 6 model-source hash. | A changed Stage 6 equation could leave a stale reference result looking valid. | The Stage 7 loader now checks both hashes and refuses stale dependencies. |
| C-02 | Stage 7 validation did not reject every non-finite vector/scalar, negative limit damping, or invalid solver/mechanics value. | `NaN` or a negative passive term can evade ordinary plausibility checks and poison a run. | Finite, positive and non-negative validation now covers cases, mechanics, gates and solver inputs. |
| C-03 | The reduced harness acceptance checked resultant force but not resultant moment. | A force split can preserve force while applying the wrong body torque. | Per-line force **and moment** closure are now calculated, saved and gated. Worst audited moment error is `1.82e-12 N m`. |
| C-04 | There was no independent whole-body linear-momentum ledger. | An equal-and-opposite internal-force error can be hidden by other checks. | Linear momentum is now compared with RK4-integrated external impulse in every dynamic case. |
| C-05 | The line-cut impulse/work ledger used endpoint-style integration across a force discontinuity. | It created a false `0.291 N s` momentum residual even though the mechanical equations were correct. | External impulse, torque impulse, actuator work and damping loss now use the same RK4 stage quadrature as the state update. The audited line-cut residual is `3.53e-8 N s`. |
| C-06 | Joint-limit damping was absent from the damping-energy ledger. | Any case entering the provisional soft limit would appear to destroy unexplained energy. | Base and limit damping are both included in dissipated work. |
| C-07 | The old pendulum benchmark integrated a separate scalar oscillator. | It verified RK4, but not the actual Stage 7 articulated equations and cable mode. | `single_left_line_pendulum` now runs through the real Stage 7 multibody solver; half-period error is `0.000591 s`. |
| C-08 | Time-step refinement used only the easy centred case. | Symmetry makes that case unusually insensitive and does not exercise rotations or discontinuities. | The audit now refines centred, shifted-pickup and line-cut cases. Worst final-COM change is `1.29e-4 m`. |
| C-09 | A shifted-pickup command was described like a static endpoint even though only translation was balanced. | The body has a nonzero initial moment and immediately rotates; calling this equilibrium is misleading. | Command text says translational force balance only, and results explicitly record whether rotational equilibrium exists. Centred is true; shifted is false. |
| C-10 | Stage 8 combined a new 3D solver with re-coupling all hardware/control physics. | A failure would be hard to localize and a passing animation could hide a bad mechanics kernel. | The roadmap now has separately gated Stage 8A and Stage 8B. |
| C-11 | Generic two-cable equilibrium in 3D was not called out as underactuated. | Two non-collinear cable forces cannot balance an arbitrary 3D force; many attractive target poses are statically infeasible. | Stage 8A solves the two-vector force plane and deliberately rejects a non-coplanar case rather than inventing a third force. |
| C-12 | A componentwise 3D rotation-vector spring would not produce the exact gradient of its stated energy at finite rotation. | The torque and potential-energy ledgers would disagree as 3D rotation grows. | Stage 8A maps the rotation-vector energy gradient through the inverse SO(3) Jacobian transpose before applying joint torque. |
| C-13 | The exact-input template stopped at mostly planar body geometry. | Exact dimensions arriving later would require an informal side channel. | It now reserves 3D segment COM/inertia/joint/pose fields and a full coordinate-frame/CAD/line-path/chassis/contact geometry block. |

## Open problems and how each is contained

These are real problems, but they do not invalidate the *development* question
answered by Stage 7 or the Stage 8A mechanics-kernel question. Each one blocks
the stronger claim shown in the last column.

| ID | Open problem | Current containment | Required resolution / blocking gate |
|---|---|---|---|
| O-01 | Body masses, dimensions, principal inertias and joint laws are Grade-D placeholders. | Every value is an editable scenario input; total modeled mass remains the 120 kg person plus provisional 40 kg system allowance. | Measure/select and bound these before hardware prediction; expand segmentation in Stage 9. |
| O-02 | The "lumbar" is two rigid assemblies with one reduced joint, not an anatomical human. | No injury, comfort or biological-load claim is made. | Stage 9 body model plus validated biomechanical criteria; physical validation remains mandatory. |
| O-03 | The reduced harness is only a wrench-equivalent upper/lower force split. | Force and moment closure prove what abstraction is applied; it is labelled provisional. | Exact harness make/size/fit, body transform, webbing routes, connectors, friction and pressure/contact in Stage 9. |
| O-04 | Ground, wall, equipment, self-contact and obstacles are absent. | Large-rotation tails are interpreted only as missing-contact flags. | Add measured 3D contact geometry and converged contact laws before those trajectories are predictive. |
| O-05 | Line cutting is instantaneous. | The impulse/energy discontinuity is explicit; computed jerk is not interpreted as a real jerk value. | Add a measured finite release/fracture law and high-rate output before transient-load claims. |
| O-06 | Stage 7 and Stage 8A command ideal cable rest lengths. | They answer mechanics questions only and expose actuator power, tension and command speed. | Stage 8B must use Stage 5/I1 motor/controller/drivetrain states with no ideal override. |
| O-07 | Cable is massless, straight and axial; no sag, bending, torsion, guide contact or helical winding. | Axial stiffness, damping, slack and unilateral tension are explicit. | Stage 10, selected by sensitivity analysis and checked for mesh/time-step convergence. |
| O-08 | Anchors are fixed kinematic points with no compliance or failure. | Anchor reactions are outputs; structural adequacy is never inferred. | Exact receiver/wall/fastener geometry, compliance, fatigue and failure data before hardware prediction. |
| O-09 | The earlier 22.2 kN structural-anchor screen is not demonstrated. A3's 2.594 kN proof is synthetic and I1's 300 N seat check is not structural proof. | The three values remain explicitly separate in A3/I1 documents and logic. | Select the actual requirement for the build context and qualify the complete anchor/load path independently. |
| O-10 | Arbitrary-wall attachment is unsolved; current baseline is an engineered receiver. | Simulation rejects the idea that capture is a universal Boolean. | A5/A6 need exact target layers, attachment geometry, contact/capture and post-capture failure data. |
| O-11 | Exact owned 63100 shaft/mount SKU, motor R/L/inertia/pole pairs/thermal map and Dual 75100 revision/firmware remain unknown. | The motor family and 140 KV are fixed; unknown fields remain `null` or Grade D. | Measure the owned parts and obtain exact documentation before Stage 8B hardware-prediction runs. |
| O-12 | Battery, BMS, fuse, contactor, precharge, wiring, regen and thermal design are candidates, not selected hardware. | Stage 5 values are labelled screens and faults are explicit. | Select/order-code the pack and protection system, then enter verified maps/limits in Stage 8B. |
| O-13 | Gearbox, limiter, brake, clutch, capstan, storage and rope have no final order codes or measured maps. | Stage 4C uses a feasible architecture and explicit provisional limits. | Vendor drawings, full ratings, efficiency/loss maps, interfaces and sample tests before hardware prediction. |
| O-14 | Pulley/guide, frame, bearing, chassis and motor-mount reactions are not in the body model. | The current output is cable endpoint load, not frame strength. | Add exact 3D frames and structural/load-path model in Stage 8B/11. |
| O-15 | Independent backup/fall-arrest and rescue dynamics are not modeled. | They remain a mandatory boundary, not credited to the working winches. | Select rated independent hardware and add credible backup/fault/rescue states before any human-use claim. |
| O-16 | A4 replays approved A2/A3 event durations rather than simulating two simultaneous projectiles. | A4 is explicitly a sequencing/interlock model only. | A5 must solve both launch channels, recoil, tether and contact on the 3D body timeline. |
| O-17 | I1 mirrors one side and uses provisional target geometry. | It verifies state continuity and permissions, not full bilateral 3D mechanics. | Stage 8B/A5/I2 must share both exact line paths and all body/launcher states. |
| O-18 | No 3D wind, aerodynamic body model, launcher recoil, cable drag or target orientation exists yet. | Not included in Stage 8A claims. | A5 plus later environment sensitivity sweeps before I2. |
| O-19 | No independent solver implementation has cross-checked the custom RK4 mechanics. | Analytic limits, reductions, symmetries, conservation and step refinement provide development verification. | Reproduce benchmark cases in the selected high-fidelity solver before committing to Stages 9-12. |
| O-20 | No structured uncertainty or Monte Carlo campaign has propagated all provisional ranges. | Exact inputs and confidence grades remain visible; point results are not treated as tolerances. | Stage 12 uncertainty/robustness campaign after influential parameters and scenarios are defined. |
| O-21 | Exact component cost, availability and manufacturability have not been revalidated against current vendors. | The architecture uses standard components plus simple adapter/cartridge work; no purchase is recommended by this run. | Vendor RFQs, order-code drawings and current quotations are a later sourcing task, not a simulation gate. |

## Stage 7 audited evidence

The canonical run is
`simulation/results/stage_07/candidate_audited_harness/summary.json`.

| Check | Audited result | Gate |
|---|---:|---:|
| Development checks | 17 / 17 pass | all pass |
| Complete repository test suite | 175 / 175 pass | all pass |
| Stage 6 final-position reduction difference | effectively zero | `< 0.002 m` |
| Actual-solver pendulum half-period error | `0.000591 s` | `< 0.003 s` |
| Worst linear-momentum residual | `3.53e-8 N s` | `< 0.05 N s` |
| Worst angular-momentum residual | `1.48e-8 N m s` in line cut | `< 0.5 N m s` |
| Worst energy residual | `8.30e-5 J` in line cut | `< 0.5 J` |
| Worst half-step final-COM change | `1.29e-4 m` in line cut | `< 0.001 m` |
| Worst half-step peak-tension change | `0.00711 N` | `< 5 N` |

## Readiness logic

Stage 7 is ready for Stage 8A because its dependency fingerprints are current,
its difficult cases converge, all three whole-body ledgers close, the harness
wrench closes, the actual solver passes its analytic limits, and every known
abstraction is explicitly bounded.

It is not ready for a full-real-hardware claim because O-01 through O-21 remain
open. Those issues are assigned to concrete later gates; advancing the mechanics
model does not waive any of them.

## Reproduction

```powershell
python simulation/scripts/run_stage_07.py --run-id candidate_audited_harness
python simulation/scripts/run_stage_08a.py --run-id candidate_mechanics_kernel
python -m unittest discover -s simulation/tests -v
```

The saved summaries record scenario/model/dependency hashes, solver step,
platform, Python version and UTC generation time. The audit visualization is an
explanatory view of those saved results; it is not an independent source of
physics.
