# Stage 10, A6 and 11 — consolidated review

## What we have now

We have a tested set of increasingly detailed simulation components and a
short supported-ascent model. We can examine cable waves and slack pickup,
the capstan/storage arrangement, target contact and keeper retention,
environmental forces and structural compliance, and sensor/fault supervision.

We do not yet have one complete, continuously coupled simulation of pressing
the hand control, firing both lines, making contact, retaining the attachments,
taking up slack, moving the person, and stopping after failures. Joining those
components on one clock is the central Stage 12A task. The distinction matters:
passing each component's tests does not establish how all components behave
when they interact.

The 120 kg person plus 40 kg carried-system case remains the 160 kg worst-case
mass boundary. The known Flipsky 63100 140KV motor remains fixed. Unbought
gearboxes, batteries, cable, target, harness/yoke, brakes and geometry remain
editable candidates. No new parts were selected or purchased in this segment.

## Checkpoint record

| Checkpoint | Main addition | Model gates | Focused tests | Commit |
|---|---|---:|---:|---|
| 10A | Distributed cable, wave/sag/pendulum/bending references | 18/18 | 29/29 | `7d95e6c` |
| 10B | Guides, terminations, capstan, storage and reduced moving comparison | 18/18 | 35/35 | `eb0e4fb` |
| A6 | Target contact, wall-layer proxies, keeper and uncertainty | 19/19 | 36/36 | `f52a898` |
| 11A | Wind, temperature, reduced structure and external contact | 19/19 | 35/35 | `faa2486` |
| 11B | Sensor and supervisory fault campaign | 23/23 | 55/55 | This checkpoint |

That is **97 declared model gates and 190 focused tests** across this segment.
Earlier checkpoints each passed the full suite that existed at that point:
415, 450, 486 and 521 tests respectively. The final regression passed
**576/576 tests** on 2026-09-05 in **1470.293 s**, with no failures, errors,
skips, or changes to the model/scenario/test source manifest during the run.

The current artifact audit checks 37 JSON files and 88,319 numeric values,
finds no nonfinite values, confirms all five checkpoint checksums and source
hashes, and verifies that the figures read those exact result files.

## How to read the visual evidence

![Six panels showing cable convergence, slack pickup, target contact, wind response, supported ascent and fault outcomes](../simulation/results/stage_10_11_review/checkpoint-evidence.png)

Read these as six separate tests with their own time and length scales:

1. **Cable accuracy:** adding segments reduces error against the wave equation.
   This checks the numerical approximation, not the actual rope material.
2. **Slack pickup:** tension briefly exceeds its final static value. A model
   that only calculates the final load would miss this transient.
3. **Attachment contact:** the target feels a millisecond-scale load pulse.
   The candidate keeper and wall response have to be checked against that
   pulse, rather than just the weight held afterward.
4. **Wind:** lateral displacement changes with wind speed and the provisional
   temperature-dependent properties. These are reduced overlay results.
5. **Supported ascent:** the moving model follows a 0.50 m command, peaks at
   **0.56064 m at 6.54 s**, then settles to **0.49699 m**. Its **60.64 mm
   overshoot** must remain visible; final position alone is insufficient.
6. **Fault outcomes:** 18 named cases reach a stop-command/feedback state and
   ten are explicitly hazardous or lack brake confirmation. Those ten still
   pass their tests when the hazard is recognized correctly.

![Stage 11B fault detection latency by case, with hazardous outcomes marked separately](../simulation/results/stage_10_11_review/fault-detection-timeline.png)

The second figure shows detection timing, not stopping time. The brake and
body have not been reintegrated after these new faults. A zero-delay marker
means that an immediately observable injected fault happened on a sampling
boundary. The tests also check an injection between samples.

## Important findings

**The constant-radius capstan and separate storage spool remain the selected
simulation topology.** The storage spool can change radius as it fills while
the loaded capstan's torque mapping stays separate. Stage 10B checks traction,
guide reactions, termination stretch, winding capacity and payout energy.
Low friction is an explicit rejected case.

**Cable transients matter.** The detailed slack test peaks near 638 N and ends
near 556 N. The distributed model is benchmarked, but the inherited moving
body model still uses its low-frequency reduction. Fast launch/contact events
must not inherit a slow-motion approximation without another comparison.

**The candidate attachment has narrow useful regions.** The A6 nominal case is
retained, but only 25.61% of a deliberately broad 4,096-sample parameter box
retains. This fraction is not a success probability. The input distribution
and material data are unmeasured. The model distinguishes misses, marginal
conditions, rebound, pullout and damage-screen failures.

**Detection is not the same as successful recovery.** The Stage 11B supervisor
detects all 28 named fault injections within its 150 ms ceiling. Ten cases
retain a hazard classification. All 128 nominal noise seeds avoid a false
trip at the declared small noise levels. The wider 4,096-trace sensor campaign
contains both nuisance-trigger regions and no-trip regions.

**Redundant sensors can share an error.** A dedicated test adds a slowly growing
equal bias to both tension channels and shows that their difference check does
not detect it. An independently validated load observer or independent sensing
principle is still needed for that fault. Assuming two sensors automatically
solve common-cause faults would be incorrect.

## Audit corrections made

- A6's contact law originally lost energy when its unloading force was clipped;
  penetration-scaled damping fixed the ledger without relaxing the gate.
- 11A's contact separation event was initially detected a whole step late;
  interpolation fixed the restitution comparison without relaxing the gate.
- 11B's original sensor range masked overload/rate cases; the range is now an
  explicit compatible input, and saturation has its own test.
- 11B's delay/uncertainty checks now exercise sampled histories and the actual
  supervisor. They no longer repeat a classification formula as their oracle.
- Hazard status now comes from observations and persists through later faults.
  It does not depend on a case name or the expected answer.
- Watchdog ages grow from the failure time. Missing brake confirmation remains
  latched even if feedback appears late.
- Baseline capstan, retention and environment values now read sealed upstream
  data. Remaining nominal temperature assumptions are explicit inputs.
- Sealing now recomputes the current audit, and the full regression preserves
  a source manifest to detect edits during execution.
- Git now preserves exact bytes under `simulation/`. The previous Windows
  line-ending conversion could change result-file hashes on a fresh checkout.
  Existing saved results were restaged with their tested bytes; their numerical
  contents and the model/test sources were not changed. The index-to-working-
  file byte comparison is checked before committing.

The detailed issue/disposition table is in [Stage 11B](stage-11b.md).

## What still needs work

| Remaining issue | Required evidence or implementation | Stage |
|---|---|---|
| Separate component histories and overlays | One continuous state/time integration with no hidden reset at launch, capture or retrieval | 12A |
| Distributed cable not in the moving body integrator | Couple transport, mass, slack, waves, guides, capstan and terminations; repeat mesh/time refinement | 12A |
| New fault commands do not affect body motion | Integrate stopping, brake/limiter failures, cut/detached lines and both motor axes; close energy and momentum | 12A |
| Environment modes remain outside the moving integrator | Apply wind and structural/contact reactions to evolving body/cable/target states | 12A |
| Full articulated person and dynamic harness contact are incomplete | Exact segment/mass/pose inputs, dynamic routed webbing, connectors/sliding, distributed body contact and load sharing | 12A–12B |
| Ascent overshoot | Declare settling/overshoot limits and tune/retest the integrated controller under parameter variation | 12A |
| Common-mode bias and observer assumptions | Independent observer/reference validation, asymmetric-motion tests and uncertainty thresholds | 12A–12B |
| Assumed brake feedback and supply availability | Actual actuator/sensor response models, shared/independent supply faults, stop and hold metrics | 12A–12B |
| Structure and wall damage use proxies | Selected-material evidence and validated reduced compliance or finite-element submodels | 12B |
| Candidate cable/target/keeper properties are unmeasured | Traceable coupon/subsystem data; wet/dirty/worn/temperature and rate dependence where relevant | 12B |
| Geometry and parts are still candidates | Exact dimensions, inertia, gearing, battery/BMS, ESC, brake and harness data in validated inputs | 12B |
| No empirical outcome distribution | Calibrate with one dataset and assess held-out data; report failure regions and uncertainty | 12B |
| Final explanatory 3D interface | Saved-state renderer synchronized with forces, events, model limits, inputs and solver evidence | 12C |

There are additional unmodeled effects in each checkpoint's `not_modeled`
list: cable wear/creep, groove escape, random winding and fouling, selected-wall
fracture/delamination, environmental contamination, scheduler and bus timing,
wiring/connector faults, and human-interface behavior. They need explicit
scope decisions and evidence before any final claim that the simulation covers
the intended real-world use case.

## Next segment

The next software step is Stage 12A. Its first checkpoint should define the
combined state/input contract and reproduce the existing supported reference
with all new effects disabled. Then enable cable, attachment, environment and
supervisory feedback one at a time, with invariant and refinement checks after
each addition. Finish with full launch-to-stop scenarios and deliberately
failed cases, retaining state continuity throughout.

Exact hardware measurements can arrive later. Until they do, the simulator
can run with declared provisional inputs and uncertainty bounds. It cannot
complete empirical calibration and held-out validation by inventing data.

## Files and reproduction

- [Stage 10A report](stage-10a.md)
- [Stage 10B report](stage-10b.md)
- [Stage A6 report](stage-a6.md)
- [Stage 11A report](stage-11a.md)
- [Stage 11B report](stage-11b.md)
- [Roadmap](remaining-work-roadmap.md)
- [Artifact audit](../simulation/results/stage_10_11_review/artifact-audit.json)
- [Final regression record](../simulation/results/stage_11b/verification/regression.json)

The plots are generated directly from saved result files, and their source
hashes are recorded in `figure-source-manifest.json`. For plot reproduction,
the local `.venv-reports` environment contains Matplotlib 3.11.1. The simulation
and regression themselves use the existing Python environment and do not
depend on Matplotlib.
