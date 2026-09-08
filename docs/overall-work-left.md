# Overall work remaining

Assessment: 2026-09-08. This replaces judging progress by stage numbers alone.
The estimate below is the start-of-assessment baseline; the fixed-material
cable checkpoint completed in this assessment advances package 1, not all of it.

## Bottom line

There are approximately **13 substantial work packages**, comprising roughly
**25–46 checkpoint-sized pieces**, left to reach the requested integrated,
parameterized and empirically checked 3D simulation. This is a planning range,
not a measured percentage or a calendar promise. Some packages can overlap;
discovering a bad material law, unsuitable architecture or unstable coupling
can add work. A checkpoint can be much larger than a chat turn.

We are past basic scaffolding and many isolated component benchmarks. We are
**not yet at the integrated prototype or empirical-validation stage**. The
remaining work contains difficult integration rather than just more detail
and a nicer renderer. Counting existing tests or stage headings as a percent
complete would be misleading.

## Deliverables and dependencies

| Package | Remaining checkpoint estimate | Finish condition |
|---|---:|---|
| 1. Distributed cable dynamics and transport | 3–5 | Moving-endpoint dynamics, slack pickup, mesh/time convergence, then mass/momentum/strain-energy transport during payout/retrieval |
| 2. Drivetrain, brake and electrical dynamics | 2–4 | Independent rotor/clutch/limiter states, housing reactions, bus/regeneration limits and physical stop response |
| 3. Attachment and target feedback | 2–3 | Flight/contact/keeper/retention states actually act on the evolving tether and body; material/contact uncertainties remain explicit |
| 4. Environment and structure | 1–3 | Moving contacts, obstacles, support deformation and relevant structural compliance feed back without hidden constraints |
| 5. Harness and body fidelity | 3–5 | Parameterized attachment routing, strap/contact loads and body motion; off-centre loads and pressures are not replaced by a rigid-yoke assumption |
| 6. Control and sensing feedback | 2–3 | Hand-command and fault logic drives real mechanical states; sensor biases, delays and the common-mode blind spot are addressed |
| 7. Continuous end-to-end event | 2–4 | Both launches through capture, retrieval and stop share one clock/state with no reconstructed handoffs |
| 8. Integrated robustness campaign | 2–4 | Nominal, boundary and compound faults; solver convergence, stress scenarios and explicit failure regions |
| 9. Complete parameter schema and design tradeoffs | 2–3 | Exact dimensions/details propagate consistently; motors fixed as specified, other parts varied with provenance, mass/cost/performance constraints |
| 10. Measurement plan and data acquisition | 1–2 | Required measurements and vendor/test evidence identified and actually obtained; synthetic data stays labeled synthetic |
| 11. Calibration and held-out validation | 2–4 | Fit only on designated data, test separately on held-out cases, report uncertainty and model discrepancy |
| 12. Auditable 3D interface | 2–4 | Synchronized mechanics, harness/anchor/cable geometry, controls, forces, states and uncertainty; renderer does not invent physics |
| 13. Reproducible final delivery | 1–2 | Scenario catalog, manifests, regression commands, verification/validation reports and honest scope matrix |

Packages 1–8 principally complete Stage 12A. Packages 9–11 cover the parameter
and evidence work needed for Stage 12B. Packages 12–13 complete Stage 12C.
These are not new isolated tracks allowed to remain disconnected at the end.

The main dependency chain is:

`dynamic cable → cable transport/drive coupling → attachment/environment/body feedback → continuous event → integrated validation`

Parameter schema, evidence collection and renderer scaffolding can progress
alongside this chain. Final rendering and calibrated predictions depend on the
actual integrated states and evidence, not on independently plausible assets.

## What can be done without hardware now

Implement and test numerical mechanics, coupling, controller/fault cases,
parameter plumbing, uncertainty sweeps, recorded-state visualization and the
measurement protocol. Unknown quantities can be varied as assumptions; they
cannot be relabeled as measured values.

What cannot honestly be finished solely by more software work is empirical
validation of the chosen cable, motor/ESC, clutch/brake, target attachment and
harness behavior. Traceable measurements or sufficiently applicable external
data are necessary. Lead times for those data cannot be inferred from this
repository. Consequently I am not giving a day/week completion promise.

## Largest risks to the estimate

- **Wrong model laws:** the slack-damping mismatch already demonstrates that
  two passing components can disagree physically.
- **Stiff dynamics and runtime:** fine cable meshes can demand far smaller
  steps than the body controller. Stable subcycling, an implicit scheme or a
  validated reduction may be needed rather than brute-force fine steps.
- **Contact and transport events:** capture, slip, slack pickup and material
  entering/leaving the active cable require more than smooth ODE integration.
- **Feedback-induced changes:** a component that works with prescribed
  endpoints may behave differently when the body and capstan respond.
- **Unmeasured inputs:** the cable file currently labels EA, density and
  damping as provisional. Matching those assumptions does not verify a rope.
- **Actual feasibility:** 120 kg person plus system mass, component cost,
  pack mass, heat, strength and controllability may conflict. The simulator
  must expose an infeasible design rather than assume a suitable part exists.

## Immediate execution

The implementation completed in this assessment is the fixed-material dynamic cable benchmark:
internal node masses and motion, both moving endpoints, endpoint inertial
reactions, external work, gravity and slack pickup. It retains both explicit
slack-force laws. The conservative oscillator and freefall limits must pass;
slack-pickup predictions must be checked separately for timestep and mesh
sensitivity before connecting this model to a person or drive. All seven
benchmark gates and the 706-test regression passed; the model is still isolated.

After that: payout/material transport, then capstan/guide/termination coupling.
No user measurement is needed to implement these numerical gates. Measurements
are needed later to decide whether the resulting predictions describe the
actual hardware.

Progress and evidence for this step are recorded in
[the dynamic cable benchmark report](stage-12a3-dynamic-cable.md). The main
stage roadmap remains [remaining-work-roadmap.md](remaining-work-roadmap.md).

Subsequent computer-only progress: [transport and guide balances](stage-12a3-transport.md)
and [finite inventory/restart accounting](stage-12a3-storage.md) advance
package 1 further. They do not complete geometry-compatible elastic payout,
drive coupling or empirical validation. The original range should not be
reinterpreted as a precise counter decremented by each new file or test suite.

The [taut moving-domain cable core](stage-12a3-ale-cable.md) now advances
geometry and elastic forces together in 1D. It passes analytic refinement
and the earlier solver's zero-payout standing-mode comparison, but not yet
slack/3D, reel, or person coupling. This is further package-1 progress, not
completion of the full integrated simulator.

The [two-span finite feed coupling](stage-12a3-joined-cable.md) adds exact
restarts and shared moving-interface forces/transport between two evolving
taut spans. This removes the infinite prescribed feed-state assumption for
that benchmark, but does not yet model wound storage or a physical guide.

The [stationary point-guide checkpoint](stage-12a3-guide-boundary.md) further
adds constrained endpoint motion, reactions and required contact power. Its
ideal frictionless limit solves feed dynamically. Finite-radius/friction,
reel/drive mechanics and restartable integration of this boundary remain
separate work; the final hardware-fidelity requirement is unchanged.
